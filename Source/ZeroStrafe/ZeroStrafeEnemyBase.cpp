// 白模阶段以胶囊移动和射线遮挡驱动三类敌人的战斗状态。
#include "ZeroStrafeEnemyBase.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeGameMode.h"
#include "ZeroStrafeWaveManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

// 初始化与生命管理
AZeroStrafeEnemyBase::AZeroStrafeEnemyBase()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCharacterMovement()->bRunPhysicsWithNoController = true;
	GetCharacterMovement()->MaxAcceleration = 6000;
	GetCapsuleComponent()->InitCapsuleSize(40, 90);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	Body->SetupAttachment(RootComponent);
	Head->SetupAttachment(RootComponent);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	Body->SetStaticMesh(Cylinder.Object);
	Body->SetRelativeLocation(FVector(0, 0, -23));
	Body->SetRelativeScale3D(FVector(.72, .72, 1.34));
	Head->SetStaticMesh(Sphere.Object);
	Head->SetRelativeLocation(FVector(0, 0, 65));
	Head->SetRelativeScale3D(FVector(.5));
}

void AZeroStrafeEnemyBase::InitializeEnemy(FName Id, const FZeroStrafeEnemyStatsRow& Row, const FZeroStrafeWeaponStatsRow& Gun,
	AZeroStrafeWaveManager* WaveManager, AZeroStrafeCharacter* Target)
{
	EnemyId = Id;
	Stats = Row;
	Weapon = Gun;
	Manager = WaveManager;
	Player = Target;
	Health = Stats.MaxHealth;
	Ammo = {Weapon.MagazineSize, Weapon.MaxReserveAmmo};
	GetCharacterMovement()->MaxWalkSpeed = Stats.MoveSpeed;
	Side = FMath::RandBool() ? 1 : -1;
	bMelee = Id == TEXT("iM_Zombie_Melee");
	bShooter = Id == TEXT("iM_Zombie_Shooter");
	if (IsPatrol())
	{
		PatrolOrigin = GetActorLocation();
		const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
		if (auto* Model = bMelee ? Mode->ZombieMeleeMesh.Get() : Mode->ZombieShooterMesh.Get())
		{
			Body->SetStaticMesh(Model);
			Body->SetRelativeLocation(FVector(0,0,-90));
			Body->SetRelativeScale3D(FVector::OneVector);
			Head->SetVisibility(false);
		}
		else if (auto* Marker = bMelee ? Mode->MeleeMarker.Get() : Mode->ShooterMarker.Get())
		{
			Head->SetMaterial(0, Marker);
		}
		RestScale = Body->GetRelativeScale3D();
		if (bShooter && Mode->ZombieGrowl.IsValid())
			UGameplayStatics::PlaySoundAtLocation(this, Mode->ZombieGrowl.Get(), PatrolOrigin);
		return;
	}
	if (EnemyId == TEXT("ZywOo"))
	{
		Manager->OnAliveChanged.AddUObject(this, &AZeroStrafeEnemyBase::AliveChanged);
	}
	const FLinearColor Color = Id == TEXT("iM") ? FLinearColor(.9f,.38f,.04f) :
		Id == TEXT("NiKo") ? FLinearColor(.8f,.03f,.06f) :
		Id == TEXT("ZywOo") ? FLinearColor(.02f,.42f,.9f) :
		Id == TEXT("PhoebeChibi") ? FLinearColor(1,.7f,.1f) : FLinearColor(.52f,.04f,.82f);
	if (auto* Material = Body->CreateDynamicMaterialInstance(0)) Material->SetVectorParameterValue(TEXT("Color"), Color);
}

bool AZeroStrafeEnemyBase::IsHeadHit(const FHitResult& Hit) const
{
	return Hit.BoneName == TEXT("head") || (Stats.RoleType != EZeroStrafeRole::Boss &&
		Hit.ImpactPoint.Z >= GetActorLocation().Z + 42);
}

float AZeroStrafeEnemyBase::TakeDamage(float Damage, const FDamageEvent& Event, AController* InstigatorController, AActor* Causer)
{
	if (Health <= 0 || Damage <= 0 || !Player.IsValid() || Player->IsFinished()) return 0;
	const float Applied = Super::TakeDamage(Damage, Event, InstigatorController, Causer);
	Health = FMath::Max(0.f, Health - Applied);
	if (!Health)
	{
		SetActorEnableCollision(false);
		if (Manager.IsValid())
		{
			Manager->OnAliveChanged.RemoveAll(this);
			if (IsPatrol())
			{
				Manager->Score += Stats.ScoreValue;
				const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
				if (auto* Sound = Mode->ZombieDeath.Get()) UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
			}
			else Manager->EnemyKilled(Stats.ScoreValue);
		}
		Destroy();
	}
	else if (EnemyId == TEXT("NiKo") && Causer && !Whiffs && GetWorld()->GetTimeSeconds() >= WhiffReady)
	{
		const FVector Source = (Causer->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		const double Dot = FVector::DotProduct(GetActorForwardVector(), Source);
		if (ZeroStrafe::BackHit(Dot, Stats.SpecialMechanicParam1))
		{
			Whiffs = Stats.BurstCount;
			BurstShots = 0;
			NextBurst = GetWorld()->GetTimeSeconds();
			UE_LOG(LogZeroStrafe, Log, TEXT("State_Whiff dot=%.4f shots=%d"), Dot, Whiffs);
		}
	}
	return Applied;
}

void AZeroStrafeEnemyBase::AliveChanged(int32 Count)
{
	if (!Health || bClutch == (Count == 1)) return;
	bClutch = Count == 1;
	GetCharacterMovement()->MaxWalkSpeed = Stats.MoveSpeed * (bClutch ? Stats.SpecialMechanicParam3 : 1.f);
	Body->SetRenderCustomDepth(bClutch);
	Head->SetRenderCustomDepth(bClutch);
	Body->SetCustomDepthStencilValue(1);
	Head->SetCustomDepthStencilValue(1);
	const float Now = GetWorld()->GetTimeSeconds();
	if (NextBurst > Now) NextBurst = Now + (NextBurst - Now) * (bClutch ? .5f : 2.f);
	UE_LOG(LogZeroStrafe, Log, TEXT("Clutch=%d speed=%.1f"), bClutch, GetCharacterMovement()->MaxWalkSpeed);
}

// 移动和射击
void AZeroStrafeEnemyBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Player.IsValid() || Player->IsFinished() || Health <= 0) return;
	const FVector ToPlayer = Player->GetActorLocation() - GetActorLocation();
	if (IsPatrol() && ToPlayer.SizeSquared2D() > FMath::Square(3200.f) && Lunge <= 0)
	{
		const bool bRing = FMath::Min(FMath::Abs(PatrolOrigin.X), FMath::Abs(PatrolOrigin.Y)) > 3000.;
		const bool bAlongX = FMath::Abs(PatrolOrigin.X) > FMath::Abs(PatrolOrigin.Y);
		const FVector Along = bAlongX != bRing ? FVector::ForwardVector : FVector::RightVector;
		const FVector Travel = PatrolOrigin + Along * (500.f * Side) - GetActorLocation();
		if (Travel.Size2D() < 90.f) Side *= -1;
		SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), Travel.GetSafeNormal2D().Rotation(), DeltaSeconds, 180.f));
		Advance(Travel);
		return;
	}
	// 保留绕背窗口，禁止精英瞬间转身。
	SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), ToPlayer.GetSafeNormal2D().Rotation(), DeltaSeconds, 180.f));
	CombatTick(DeltaSeconds, ToPlayer);
}

void AZeroStrafeEnemyBase::Advance(const FVector& Desired)
{
	FVector Travel = Desired.GetSafeNormal2D();
	const FVector Origin = GetActorLocation();
	FHitResult Wall;
	if (GetWorld()->SweepSingleByChannel(Wall, Origin, Origin + Travel * 120, FQuat::Identity, ECC_Visibility,
		FCollisionShape::MakeSphere(38), FCollisionQueryParams(SCENE_QUERY_STAT(Steer), false, this)))
	{
		if (Wall.ImpactNormal.Z > .7f)
		{
			AddMovementInput(Travel, 1.f, true);
			return;
		}
		const FVector Tangent = FVector::CrossProduct(Wall.ImpactNormal, FVector::UpVector).GetSafeNormal();
		Travel = Tangent * Side;
	}
	AddMovementInput(Travel, 1.f, true);
}

void AZeroStrafeEnemyBase::CombatTick(float DeltaSeconds, const FVector& ToPlayer)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now < StunnedUntil) return;
	Ammo.Update(Now, Weapon.MagazineSize);
	const FVector Aim = ToPlayer.GetSafeNormal();
	if (Whiffs)
	{
		if (Now >= NextBurst)
		{
			Shoot(Aim.RotateAngleAxis((Whiffs % 2 ? 1 : -1) * Stats.SpecialMechanicParam2, FVector::UpVector), true);
			NextBurst = Now + 60.f / Weapon.FireRateRPM;
			if (--Whiffs == 0)
			{
				StunnedUntil = Now + Stats.SpecialMechanicParam3;
				WhiffReady = StunnedUntil + 4.f;
				UE_LOG(LogZeroStrafe, Log, TEXT("NiKo stunned until %.3f, cooldown until %.3f"), StunnedUntil, WhiffReady);
			}
		}
		return;
	}

	const bool bGrunt = EnemyId == TEXT("iM") || bShooter;
	const bool bSniper = EnemyId == TEXT("ZywOo");
	FHitResult Wall;
	FCollisionQueryParams Sight(SCENE_QUERY_STAT(Sight), false, this);
	Sight.AddIgnoredActor(Player.Get());
	const bool bVisible = FVector::DotProduct(GetActorForwardVector(), Aim) > .7 && ToPlayer.Size() <= Weapon.MaxRangeCm &&
		!GetWorld()->LineTraceSingleByChannel(Wall, GetActorLocation(), Player->GetActorLocation(), ECC_Visibility,
			Sight);
	const FVector Forward = ToPlayer.GetSafeNormal2D();
	const float RangeError = ToPlayer.Size2D() - Stats.PreferredRange;
	if (bMelee)
	{
		if (RangeError > 0 || !bVisible) Advance(Forward);
		if (bVisible && Now >= NextBurst)
		{
			NextBurst = Now + 60.f / Weapon.FireRateRPM;
			Lunge = .32f;
			UGameplayStatics::ApplyDamage(Player.Get(), Weapon.DamagePerShot, nullptr, this, nullptr);
			if (auto* Sound = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>()->ZombieHit.Get())
				UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
		}
		Lunge = FMath::Max(0.f, Lunge - DeltaSeconds);
		const float Alpha = FMath::Sin(PI * Lunge / .32f);
		Body->SetRelativeRotation(FRotator(-12.f * Alpha, 0, 0));
		Body->SetRelativeScale3D(RestScale * FVector(1+.06f*Alpha, 1, 1-.07f*Alpha));
		return;
	}
	if (bGrunt)
	{
		StrafeTime += DeltaSeconds;
		if (StrafeTime >= Stats.SpecialMechanicParam2)
		{
			Side *= -1;
			StrafeTime -= Stats.SpecialMechanicParam2;
		}
		const float Approach = FMath::Clamp(RangeError / Stats.PreferredRange * 3.f, -2.f, 3.f);
		Advance(Forward * Approach + GetActorRightVector() * Side * Stats.SpecialMechanicParam1);
		// 入场和被掩体卡住时不能原地射击。
		if (GetVelocity().Size2D() < Stats.MoveSpeed * .5f) return;
	}
	else if (LockStart < 0 && (!bVisible || RangeError > 100))
	{
		Advance(Forward);
	}
	if (bSniper)
	{
		Sniper(Now, Aim, bVisible);
		return;
	}
	if (!bVisible || Now < NextBurst || !Ammo.Shoot(Now, Weapon.FireRateRPM)) return;
	Shoot(Aim, false);
	if (++BurstShots >= Stats.BurstCount)
	{
		BurstShots = 0;
		NextBurst = Now + .75f;
	}
	if (!Ammo.Loaded) Ammo.Reload(Now, Weapon.MagazineSize, Weapon.ReloadDurationSec);
}

void AZeroStrafeEnemyBase::Shoot(FVector Direction, bool bMiss)
{
#if WITH_DEV_AUTOMATION_TESTS
	if (bMiss) LastMissDirection = Direction;
#endif
	if (!bMiss) Direction = FMath::VRandCone(Direction, FMath::DegreesToRadians(Weapon.BaseSpreadAngle));
	const FVector Start = GetActorLocation();
	const FVector End = Start + Direction * Weapon.MaxRangeCm;
	FHitResult Hit;
	GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(EnemyShot), false, this));
	if (!bMiss && Hit.GetActor() == Player.Get())
	{
		UGameplayStatics::ApplyPointDamage(Player.Get(), Weapon.DamagePerShot, Direction, Hit, nullptr, this, nullptr);
	}
	DrawDebugLine(GetWorld(), Start, Hit.bBlockingHit ? Hit.ImpactPoint : End, FColor::Orange, false, .08f, 0, 1.5f);
	UE_LOG(LogZeroStrafe, Verbose, TEXT("%s t=%.3f speed=%.1f spread=%.2f whiff=%d"), *EnemyId.ToString(),
		GetWorld()->GetTimeSeconds(), GetVelocity().Size2D(), Weapon.BaseSpreadAngle, bMiss);
}

void AZeroStrafeEnemyBase::Sniper(float Now, const FVector& Aim, bool bVisible)
{
	if (LockStart < 0)
	{
		if (!bVisible || Now < NextBurst || Ammo.ReloadUntil || !Ammo.Loaded) return;
		LockStart = Now;
		LockedDirection = FVector::ZeroVector;
		UE_LOG(LogZeroStrafe, Log, TEXT("Red t=%.3f"), Now);
	}
	const auto Phase = ZeroStrafe::SniperPhase(Now - LockStart, Stats.SpecialMechanicParam1, Stats.SpecialMechanicParam2);
	if (Phase == ZeroStrafe::ESniperPhase::Red)
	{
		if (!bVisible)
		{
			LockStart = -1;
			LockedDirection = FVector::ZeroVector;
			UE_LOG(LogZeroStrafe, Log, TEXT("Red cancelled (LOS lost) t=%.3f"), Now);
			return;
		}
		DrawDebugLine(GetWorld(), GetActorLocation(), Player->GetActorLocation(), FColor::Red, false, 0, 0, 4);
		return;
	}
	if (LockedDirection.IsZero())
	{
		LockedDirection = Aim;
		UE_LOG(LogZeroStrafe, Log, TEXT("White t=%.3f"), Now);
	}
	if (Phase == ZeroStrafe::ESniperPhase::Flash)
	{
		DrawDebugLine(GetWorld(), GetActorLocation(), GetActorLocation() + LockedDirection * Weapon.MaxRangeCm, FColor::White, false, 0, 0, 9);
		return;
	}
	Shoot(LockedDirection, false);
	if (const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>())
	{
		if (auto* Sound = Mode->SniperFireSound.Get()) UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation());
	}
	UE_LOG(LogZeroStrafe, Log, TEXT("AWP t=%.3f"), Now);
	LockStart = -1;
	NextBurst = Now + ZeroStrafe::AttackInterval(Weapon.FireRateRPM, bClutch);
	if (--Ammo.Loaded == 0) Ammo.Reload(Now, Weapon.MagazineSize, Weapon.ReloadDurationSec);
}
