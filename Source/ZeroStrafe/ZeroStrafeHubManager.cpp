// Sector-01 据点、捷径、终端与屋顶决战。
#include "ZeroStrafeHubManager.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeEnemyBase.h"
#include "ZeroStrafeGameMode.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TargetPoint.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

void AZeroStrafeHubManager::BeginEncounters()
{
	const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	bSetupFailed = !Mode || !Mode->Enemies || !Mode->Weapons;
	// VO 是本地素材，缺少语音时终端仍可补给。
	Voices.Remove(nullptr);
	if (Voices.Num() != 50) UE_LOG(LogZeroStrafe, Warning, TEXT("Sector-01 terminal VO: %d / 50 loaded"), Voices.Num());
	int32 Beacons = 0;
	for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
	{
		if (It->Tags.Num() != 2) continue;
		const FName Kind = It->Tags[0], Zone = It->Tags[1];
		if (Kind == "Spawn") Spawns.FindOrAdd(Zone).Add(It->GetActorTransform());
		else if (Kind == "Patrol") Patrols.AddDefaulted_GetRef().Center = It->GetActorTransform();
		else if (Kind == "Exit") Exits.Add(Zone, It->GetActorLocation());
		else if (Kind == "Summit") Summit = It->GetActorLocation();
		else if (Kind == "Beacon" || Kind == "Shortcut" || Kind == "Supply" || Kind == "Range")
		{
			Nodes.Add(*It);
			if (Kind == "Beacon") ++Beacons;
		}
	}
	for (auto Node : Nodes)
	{
		const FName Zone = Node->Tags[1];
		if (Node->ActorHasTag("Beacon")) bSetupFailed |= Spawns.FindRef(Zone).Num() != 3;
		if (Node->ActorHasTag("Range")) bSetupFailed |= Spawns.FindRef(Zone).Num() != 3;
		if (Node->ActorHasTag("Shortcut")) bSetupFailed |= !Exits.Contains(Zone);
	}
	bSetupFailed |= Beacons != 3 || Summit.IsZero() || Spawns.FindRef("Roof").Num() != 2;
	if (bSetupFailed) UE_LOG(LogZeroStrafe, Error, TEXT("Invalid Sector-01 encounter data"));
	if (!Voices.IsEmpty()) VoiceIndex = FMath::RandHelper(Voices.Num());
}

void AZeroStrafeHubManager::SetGateLocked(FName Gate, bool bLocked)
{
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag("Shield") || !It->ActorHasTag(Gate)) continue;
		It->SetActorHiddenInGame(!bLocked);
		It->GetStaticMeshComponent()->SetVisibility(bLocked);
		It->SetActorEnableCollision(bLocked);
	}
}

ATargetPoint* AZeroStrafeHubManager::Nearby() const
{
	if (!Player.IsValid() || Player->IsFinished() || bSetupFailed) return nullptr;
	for (auto Node : Nodes)
	{
		if (Node.IsValid() && Node->GetDistanceTo(Player.Get()) <= 285.f) return Node.Get();
	}
	return nullptr;
}

FString AZeroStrafeHubManager::GetPrompt() const
{
	if (ActiveZone == "Trial") return FString::Printf(TEXT("Time trial  /  %.1fs  /  %d left"), FMath::Max(0.f,TrialEnd-Elapsed), AliveEnemies+Pending.Num());
	if (auto* Node = Nearby())
	{
		if (Node->ActorHasTag("Range") && ActiveZone.IsNone()) return TEXT("[F] Clear three targets in 20s  /  +250 pts");
		if (Node->ActorHasTag("Shortcut")) return TEXT("[F] One-way return to plaza");
		if (Node->ActorHasTag("Supply")) return NextSupply > Elapsed ?
			FString::Printf(TEXT("Terminal recharging  %.0fs"), NextSupply-Elapsed) :
			TEXT("[F] Transmission + health / ammo / boost");
		if (Captured.Contains(Node->Tags[1])) return TEXT("Beacon online");
		if (ActiveZone.IsNone()) return TEXT("[F] Start beacon encounter");
	}
	if (bFinale) return TEXT("Rooftop  /  Defeat both bosses");
	if (!ActiveZone.IsNone()) return FString::Printf(TEXT("Clear %s  /  %d hostiles"), *ActiveZone.ToString(), AliveEnemies);
	FString Prompt = TEXT("Capture 3 beacons or reach the west helipad");
	if (Player.IsValid())
	{
		for (auto Node : Nodes)
		{
			if (Node.IsValid() && Node->ActorHasTag("Beacon") && !Captured.Contains(Node->Tags[1]))
				Prompt += FString::Printf(TEXT("   %s %.0fm"), *Node->Tags[1].ToString(), Node->GetDistanceTo(Player.Get())*.01f);
		}
	}
	return Prompt;
}

bool AZeroStrafeHubManager::Interact()
{
	auto* Node = Nearby();
	if (!Node) return false;
	Player->CancelInspection();
	const FName Zone = Node->Tags[1];
	if (Node->ActorHasTag("Range") && ActiveZone.IsNone())
	{
		TrialEnd = Elapsed + 20.f;
		StartFight(Zone, false);
	}
	else if (Node->ActorHasTag("Supply") && Elapsed >= NextSupply)
	{
		Player->Resupply();
		if (!Voices.IsEmpty())
		{
			UGameplayStatics::PlaySound2D(this, Voices[VoiceIndex]);
			VoiceIndex = (VoiceIndex + 1) % Voices.Num();
		}
		NextSupply = Elapsed + 25;
	}
	else if (Node->ActorHasTag("Shortcut"))
	{
		Player->GetCharacterMovement()->StopMovementImmediately();
		Player->TeleportTo(Exits[Zone], Player->GetActorRotation());
	}
	else if (Node->ActorHasTag("Beacon") && ActiveZone.IsNone() && !Captured.Contains(Zone))
	{
		StartFight(Zone, false);
	}
	return true;
}

void AZeroStrafeHubManager::StartFight(FName Zone, bool bBosses)
{
	const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	ActiveZone = Zone;
	bFinale = bBosses;
	++WaveIndex;
	const auto& Points = Spawns[Zone];
	for (int32 Index = 0; Index < Points.Num(); ++Index)
	{
		const FName Id = bBosses ? (Index ? "PhrolovaChibi" : "PhoebeChibi") : (Index == 2 ? "NiKo" : "iM");
		const auto* Enemy = Mode->Enemies->FindRow<FZeroStrafeEnemyStatsRow>(Id, TEXT("Sector"));
		const auto* Weapon = Enemy ? Mode->Weapons->FindRow<FZeroStrafeWeaponStatsRow>(Enemy->WeaponRowName, TEXT("Sector")) : nullptr;
		if (!Weapon)
		{
			bSetupFailed = true;
			UE_LOG(LogZeroStrafe, Error, TEXT("Missing Sector combat row %s"), *Id.ToString());
			return;
		}
		auto& Group = Pending.AddDefaulted_GetRef();
		Group.Row.BossFlag = bBosses;
		Group.Row.EnemyRowName = Id;
		Group.Enemy = *Enemy;
		Group.Weapon = *Weapon;
		Group.Points.Add(Points[Index]);
		Group.Due = Elapsed + Index * .6f;
	}
}

void AZeroStrafeHubManager::UpdatePatrols()
{
	NextPatrolCheck = Elapsed + .25f;
	const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	for (FPatrol& Patrol : Patrols)
	{
		const double Distance = FVector::Dist2D(Player->GetActorLocation(), Patrol.Center.GetLocation());
		if (!Patrol.Members.IsEmpty())
		{
			for (auto Member : Patrol.Members)
				if (Member.IsValid() && Distance > 7800.) Member->Destroy();
			Patrol.Members.RemoveAll([](const auto& Member) { return !Member.IsValid(); });
			if (Patrol.Members.IsEmpty()) Patrol.ReadyAt = Elapsed + 35.f;
			continue;
		}
		if (Distance > 5400. || Elapsed < Patrol.ReadyAt) continue;
		for (int32 i = 0; i < 5; ++i)
		{
			FGroup Group;
			const FName Id = i == 4 ? "iM_Zombie_Shooter" : "iM_Zombie_Melee";
			const auto* Row = Mode->Enemies->FindRow<FZeroStrafeEnemyStatsRow>(Id, TEXT("Patrol"));
			const auto* Gun = Row ? Mode->Weapons->FindRow<FZeroStrafeWeaponStatsRow>(Row->WeaponRowName, TEXT("Patrol")) : nullptr;
			if (!Gun)
			{
				bSetupFailed = true;
				UE_LOG(LogZeroStrafe, Error, TEXT("Invalid patrol row %s"), *Id.ToString());
				return;
			}
			Group.Row.EnemyRowName = Id;
			Group.Enemy = *Row;
			Group.Weapon = *Gun;
			FTransform Point = Patrol.Center;
			Point.AddToTranslation(Point.TransformVectorNoScale(FVector((i%2)*340-170, (i-2)*185, 0)));
			Group.Points.Add(Point);
			if (auto* Enemy = SpawnEnemy(Group)) Patrol.Members.Add(Enemy);
		}
	}
}

void AZeroStrafeHubManager::UpdateEncounters(float DeltaSeconds)
{
	if (Elapsed >= NextPatrolCheck) UpdatePatrols();
	if (ActiveZone.IsNone())
	{
		if (Captured.Num() == 3 || FVector::Dist(Player->GetActorLocation(), Summit) < 480)
		{
			if (Captured.Num() == 3 && !Player->TeleportTo(Summit, Player->GetActorRotation())) return;
			StartFight("Roof", true);
		}
		return;
	}
	if (ActiveZone == "Trial" && Elapsed >= TrialEnd)
	{
		for (auto Enemy : TrialEnemies) if (Enemy.IsValid()) Enemy->Destroy();
		TrialEnemies.Reset();
		Pending.Reset();
		AliveEnemies = 0;
		ActiveZone = NAME_None;
		OnAliveChanged.Broadcast(0);
		return;
	}
	const int32 Before = AliveEnemies;
	for (int32 i = Pending.Num()-1; i >= 0; --i)
	{
		auto& Group = Pending[i];
		if (Elapsed < Group.Due) continue;
		if (auto* Enemy = SpawnEnemy(Group))
		{
			if (ActiveZone == "Trial") TrialEnemies.Add(Enemy);
			Pending.RemoveAtSwap(i);
		}
		else Group.Due = Elapsed + .25f;
	}
	if (Before != AliveEnemies) OnAliveChanged.Broadcast(AliveEnemies);
	if (!Pending.IsEmpty() || AliveEnemies) return;
	if (ActiveZone == "Trial")
	{
		Score += 250;
		TrialEnemies.Reset();
		ActiveZone = NAME_None;
	}
	else if (bFinale)
	{
		bVictory = true;
		Player->FinishMatch();
	}
	else
	{
		Captured.Add(ActiveZone);
		ActiveZone = NAME_None;
	}
}
