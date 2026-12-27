// 波次按游戏时间推进。重开由关卡重载统一清理角色、油桶及定时器。
#include "ZeroStrafeWaveManager.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeBossBase.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeGameMode.h"
#include "ZeroStrafeHUD.h"
#include "Engine/World.h"
#include "Engine/TargetPoint.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"

AZeroStrafeWaveManager::AZeroStrafeWaveManager()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AZeroStrafeWaveManager::BeginPlay()
{
	Super::BeginPlay();
	if (auto* PC = UGameplayStatics::GetPlayerController(this, 0)) PC->ClientSetHUD(AZeroStrafeHUD::StaticClass());
	BeginEncounters();
}

void AZeroStrafeWaveManager::BeginEncounters()
{
	if (!LoadGroups())
	{
		bSetupFailed = true;
		UE_LOG(LogZeroStrafe, Error, TEXT("Invalid wave data or missing tagged TargetPoints"));
		return;
	}
	StartWave();
}

bool AZeroStrafeWaveManager::LoadGroups()
{
	auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	if (!Mode || !Mode->Weapons || !Mode->Enemies || !Mode->Waves) return false;
	TArray<FZeroStrafeWaveConfigRow*> Rows;
	Mode->Waves->GetAllRows(TEXT("Arena"), Rows);
	Rows.Sort([](const FZeroStrafeWaveConfigRow& A, const FZeroStrafeWaveConfigRow& B)
	{
		return A.WaveIndex == B.WaveIndex ? A.SpawnIntervalSec < B.SpawnIntervalSec : A.WaveIndex < B.WaveIndex;
	});
	int32 BossOffset = 0;
	int32 BossWave = 0;
	for (const auto* Row : Rows)
	{
		if (Row->WaveIndex < 1 || Row->Count <= 0 || Row->SpawnIntervalSec < 0 || Row->DelayAfterWaveSec < 0) return false;
		const auto* Enemy = Mode->Enemies->FindRow<FZeroStrafeEnemyStatsRow>(Row->EnemyRowName, TEXT("Arena"));
		if (!Enemy || Enemy->MaxHealth <= 0 || Enemy->BurstCount < 1 ||
			Row->BossFlag != (Enemy->RoleType == EZeroStrafeRole::Boss)) return false;
		const auto* Weapon = Mode->Weapons->FindRow<FZeroStrafeWeaponStatsRow>(Enemy->WeaponRowName, TEXT("Arena"));
		if (!Weapon || Weapon->FireRateRPM <= 0 || Weapon->MagazineSize <= 0 || Weapon->ReloadDurationSec <= 0) return false;

		FGroup& Group = Groups.AddDefaulted_GetRef();
		Group.Row = *Row;
		Group.Enemy = *Enemy;
		Group.Weapon = *Weapon;
		TArray<AActor*> Points;
		UGameplayStatics::GetAllActorsOfClassWithTag(this, ATargetPoint::StaticClass(), Row->SpawnGroup, Points);
		if (Points.IsEmpty())
		{
			UE_LOG(LogZeroStrafe, Error, TEXT("Missing spawn group %s"), *Row->SpawnGroup.ToString());
			return false;
		}
		Points.Sort([](const AActor& A, const AActor& B)
		{
			const FVector L = A.GetActorLocation(), R = B.GetActorLocation();
			return L.X == R.X ? L.Y < R.Y : L.X < R.X;
		});
		for (auto* Point : Points) Group.Points.Add(Point->GetActorTransform());
		// 同波同入口的两只 Boss 分用左右两个点，第二行的间隔为入场延时。
		if (Row->BossFlag)
		{
			if (BossWave != Row->WaveIndex)
			{
				BossOffset = 0;
				BossWave = Row->WaveIndex;
			}
			const int32 Offset = BossOffset++;
			Group.Due = Offset * Row->SpawnIntervalSec;
			Group.Points.Swap(0, Offset % Points.Num());
		}
		FinalWave = FMath::Max(FinalWave, Row->WaveIndex);
	}
	for (int32 Index = 1; Index <= FinalWave; ++Index)
	{
		if (!Groups.ContainsByPredicate([Index](const FGroup& G){ return G.Row.WaveIndex == Index; })) return false;
	}
	return FinalWave > 0;
}

void AZeroStrafeWaveManager::StartWave()
{
	++WaveIndex;
	Countdown = -1;
	ClearDelay = 0;
	for (FGroup& Group : Groups)
	{
		if (Group.Row.WaveIndex != WaveIndex) continue;
		Group.Due += Elapsed;
		ClearDelay = FMath::Max(ClearDelay, Group.Row.DelayAfterWaveSec);
	}
	UE_LOG(LogZeroStrafe, Log, TEXT("Wave %d start t=%.3f"), WaveIndex, Elapsed);
}

AZeroStrafeEnemyBase* AZeroStrafeWaveManager::SpawnEnemy(FGroup& Group)
{
	FTransform Point = Group.Points[Group.Spawned % Group.Points.Num()];
	// 西侧入口有一个标记点落在坡道下方，按可站立的静态表面抬升。
	FHitResult Floor;
	const FVector Origin = Point.GetLocation();
	if (GetWorld()->LineTraceSingleByObjectType(Floor, Origin + FVector(0, 0, 300), Origin - FVector(0, 0, 200),
		FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		const double Height = Floor.ImpactPoint.Z + (Group.Row.BossFlag ? 130 : 105);
		if (Height > Origin.Z) Point.SetLocation(FVector(Origin.X, Origin.Y, Height));
	}
	UClass* Type = Group.Row.BossFlag ? AZeroStrafeBossBase::StaticClass() : AZeroStrafeEnemyBase::StaticClass();
	auto* Enemy = GetWorld()->SpawnActorDeferred<AZeroStrafeEnemyBase>(Type, Point, this, nullptr,
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding);
	if (!Enemy) return nullptr;
	Enemy->InitializeEnemy(Group.Row.EnemyRowName, Group.Enemy, Group.Weapon, this, Player.Get());
	Enemy->FinishSpawning(Point);
	++Group.Spawned;
	if (!Enemy->IsPatrol()) ++AliveEnemies;
	UE_LOG(LogZeroStrafe, Log, TEXT("Spawn %s wave=%d alive=%d t=%.3f"), *Group.Row.EnemyRowName.ToString(), WaveIndex, AliveEnemies, Elapsed);
	return Enemy;
}

void AZeroStrafeWaveManager::EnemyKilled(int32 Points)
{
	Score += Points;
	--AliveEnemies;
	OnAliveChanged.Broadcast(AliveEnemies);
	UE_LOG(LogZeroStrafe, Log, TEXT("Killed wave=%d alive=%d score=%d"), WaveIndex, AliveEnemies, Score);
}

void AZeroStrafeWaveManager::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bSetupFailed || bVictory) return;
	if (!Player.IsValid()) Player = Cast<AZeroStrafeCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Player.IsValid() || Player->IsFinished()) return;
	Elapsed += DeltaSeconds;
	UpdateEncounters(DeltaSeconds);
}

void AZeroStrafeWaveManager::UpdateEncounters(float DeltaSeconds)
{
	if (Countdown >= 0)
	{
		Countdown -= DeltaSeconds;
		if (Countdown > 0) return;
		if (WaveIndex == FinalWave)
		{
			bVictory = true;
			Player->FinishMatch();
			UE_LOG(LogZeroStrafe, Log, TEXT("Victory score=%d t=%.3f"), Score, Elapsed);
			return;
		}
		StartWave();
	}

	bool bPending = false;
	const int32 BeforeSpawn = AliveEnemies;
	for (FGroup& Group : Groups)
	{
		if (Group.Row.WaveIndex != WaveIndex || Group.Spawned >= Group.Row.Count) continue;
		if (Elapsed >= Group.Due)
		{
			const bool bSpawned = SpawnEnemy(Group) != nullptr;
			Group.Due = Elapsed + (bSpawned ? Group.Row.SpawnIntervalSec : .25f);
		}
		bPending |= Group.Spawned < Group.Row.Count;
	}
	// 整批生成后再广播，避免同帧首个出场的狙击手短暂进入残局。
	if (AliveEnemies != BeforeSpawn) OnAliveChanged.Broadcast(AliveEnemies);
	if (!bPending && !AliveEnemies)
	{
		Countdown = ClearDelay;
		UE_LOG(LogZeroStrafe, Log, TEXT("Cleared wave=%d delay=%.2f"), WaveIndex, Countdown);
	}
}
