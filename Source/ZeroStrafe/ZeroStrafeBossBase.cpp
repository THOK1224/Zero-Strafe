// 白模技能以地面圆圈预警，射弹和冲撞都按本帧位移做扫掠。
#include "ZeroStrafeBossBase.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeGameMode.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

AZeroStrafeBossBase::AZeroStrafeBossBase()
{
	GetCapsuleComponent()->InitCapsuleSize(110, 120);
	Head->SetVisibility(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	Body->SetStaticMesh(Sphere.Object);
	Body->SetRelativeLocation(FVector::ZeroVector);
	Body->SetRelativeScale3D(FVector(2.4));
}

void AZeroStrafeBossBase::BeginPlay()
{
	Super::BeginPlay();
	const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	if (!Mode) return;
	UStaticMesh* Model = nullptr;
	if (EnemyId == TEXT("PhoebeChibi")) Model = Mode->PhoebeMesh.Get();
	else if (EnemyId == TEXT("PhrolovaChibi")) Model = Mode->PhrolovaMesh.Get();
	if (!Model) return;

	const FBox Bounds = Model->GetBoundingBox();
	if (Bounds.GetSize().Z <= UE_SMALL_NUMBER) return;
	// 正式模型以脚底为原点，白模球以中心为原点。统一到白模的 100 cm 基准高度。
	MeshScale = 100.f / Bounds.GetSize().Z;
	MeshBottom = Bounds.Min.Z;
	Body->EmptyOverrideMaterials();
	Body->SetStaticMesh(Model);
	UpdateBody(2.4f, 1.f);
}

void AZeroStrafeBossBase::UpdateBody(float Scale, float Stretch)
{
	const float Width = MeshScale * Scale / FMath::Sqrt(Stretch);
	const float Height = MeshScale * Scale * Stretch;
	Body->SetRelativeScale3D(FVector(Width, Width, Height));
	Body->SetRelativeLocation(FVector(0, 0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() - MeshBottom * Height));
}

void AZeroStrafeBossBase::CombatTick(float DeltaSeconds, const FVector& ToPlayer)
{
	const bool bSlammer = EnemyId == TEXT("PhoebeChibi");
	Age += DeltaSeconds;
	Cooldown -= DeltaSeconds;
	const float Distance = ToPlayer.Size2D();
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float BaseZ = (Skill == ESkill::Slam || Skill == ESkill::Ring) ? SlamGroundZ : (GetActorLocation().Z - HalfHeight);
	const FVector Ground(GetActorLocation().X, GetActorLocation().Y, BaseZ);
	const float Radius = bSlammer ? Stats.SpecialMechanicParam1 : 500.f;
	float Stretch = 1.f + FMath::Sin(Age * 9) * .07f;
	float Scale = 2.4f;
	Barrage(DeltaSeconds, ToPlayer);
	if (Skill == ESkill::Pursuit)
	{
		if (Cooldown <= 0 && Distance <= (bSlammer ? Radius * .85f : Stats.PreferredRange * 2))
		{
			Skill = bSlammer ? ESkill::Slam : ESkill::Charge;
			Age = 0;
			bHit = false;
			PrevRingFront = 0;
			Cooldown = Stats.SpecialMechanicParam2;
			Direction = ToPlayer.GetSafeNormal2D();
			GetCharacterMovement()->StopMovementImmediately();
			if (bSlammer)
			{
				SlamGroundZ = GetActorLocation().Z - HalfHeight;
				GetCharacterMovement()->SetMovementMode(MOVE_Flying);
			}
			UE_LOG(LogZeroStrafe, Log, TEXT("%s skill t=%.3f"), *EnemyId.ToString(), GetWorld()->GetTimeSeconds());
		}
		else if (Distance > (bSlammer ? Radius * .6f : Stats.PreferredRange)) Advance(ToPlayer);
	}
	if (Skill == ESkill::Slam)
	{
		DrawDebugCircle(GetWorld(), Ground, Radius, 64, FColor::Red, false, 0, 0, 10, FVector::ForwardVector, FVector::RightVector, false);
		const float JumpAlpha = FMath::Clamp(Age, 0.f, 1.f);
		const float Lift = FMath::Max(0.f, 400.f * FMath::Sin(PI * JumpAlpha));
		Scale += Lift * .004f;
		// 空中以脚底为基准同步缩放受击盒。先上移再放大，下降时先收缩，避免卡进地面。
		Stretch = 1.f;
		UCapsuleComponent* Capsule = GetCapsuleComponent();
		const float NewHalf = Scale * 50.f;
		const float NewRadius = NewHalf * (110.f / 120.f);
		const bool bGrowing = NewHalf > Capsule->GetUnscaledCapsuleHalfHeight();
		if (!bGrowing) Capsule->SetCapsuleSize(NewRadius, NewHalf);
		SetActorLocation(Ground + FVector(0, 0, NewHalf + Lift), true);
		if (bGrowing) Capsule->SetCapsuleSize(NewRadius, NewHalf);
		if (Age >= 1.f)
		{
			GetCharacterMovement()->SetMovementMode(MOVE_Walking);
			Skill = ESkill::Ring;
			Age = 0;
			PrevRingFront = 0;
		}
	}
	if (Skill == ESkill::Ring || Skill == ESkill::Fuse)
	{
		const bool bRing = Skill == ESkill::Ring;
		const float Front = bRing ? FMath::Min(1.f, Age / .4f) * Radius : Radius;
		DrawDebugCircle(GetWorld(), Ground, Front, 64, bRing ? FColor::Yellow : FColor::Red, false, 0, 0, 16,
			FVector::ForwardVector, FVector::RightVector, false);
		Stretch = 1.f - .35f * FMath::Exp(-Age * 7.f) * FMath::Cos(Age * 18.f);
		const bool bDone = Age >= (bRing ? .4f : 1.f);
		if (bRing)
		{
			// 仅在环形波前扫过玩家时判定，空中躲避不再提前锁死 bHit。
			constexpr float RingBand = 45.f;
			if (!bHit && Distance >= PrevRingFront - RingBand && Distance <= Front)
			{
				const float Foot = Player->GetActorLocation().Z - Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
				if (ZeroStrafe::InShockwave(Distance, Front, Foot - Ground.Z))
				{
					bHit = true;
					UGameplayStatics::ApplyDamage(Player.Get(), Stats.SpecialMechanicParam3, nullptr, this, nullptr);
				}
			}
			PrevRingFront = Front;
		}
		else if (!bHit && bDone)
		{
			// 延时球形爆炸使用 3D 距离判定，跳跃不可规避。
			bHit = true;
			if ((Player->GetActorLocation() - Ground).Size() <= Radius)
			{
				UGameplayStatics::ApplyDamage(Player.Get(), Stats.SpecialMechanicParam3, nullptr, this, nullptr);
			}
		}
		if (bDone)
		{
			if (!bRing) DrawDebugSphere(GetWorld(), Ground, Radius, 24, FColor::Purple, false, .25f, 0, 7);
			Skill = ESkill::Pursuit;
			Age = 0;
		}
	}
	else if (Skill == ESkill::Charge)
	{
		Charge(DeltaSeconds);
		Stretch = .8f;
	}
	UpdateBody(Scale, Stretch);
}

void AZeroStrafeBossBase::Charge(float DeltaSeconds)
{
	FHitResult Hit;
	AddActorWorldOffset(Direction * Stats.SpecialMechanicParam1 * DeltaSeconds, true, &Hit);
	if (Hit.bBlockingHit)
	{
		if (Hit.GetActor() == Player.Get() && !bHit)
		{
			bHit = true;
			UGameplayStatics::ApplyDamage(Player.Get(), Stats.SpecialMechanicParam3, nullptr, this, nullptr);
		}
		Direction = Direction.MirrorByVector(Hit.Normal.GetSafeNormal2D()).GetSafeNormal2D();
		UE_LOG(LogZeroStrafe, Verbose, TEXT("Bounce %s"), *GetActorLocation().ToString());
	}
	if (Age >= 2.f)
	{
		Skill = ESkill::Fuse;
		Age = 0;
		bHit = false;
	}
}

void AZeroStrafeBossBase::Barrage(float DeltaSeconds, const FVector& ToPlayer)
{
	OrbTimer -= DeltaSeconds;
	if (Skill == ESkill::Pursuit && OrbTimer <= 0 && ToPlayer.Size() < Weapon.MaxRangeCm)
	{
		const bool bRotate = EnemyId == TEXT("PhoebeChibi");
		const FVector Aim = ToPlayer.GetSafeNormal().RotateAngleAxis(Angle, FVector::UpVector);
		const FVector Velocity = FMath::VRandCone(Aim, FMath::DegreesToRadians(Weapon.BaseSpreadAngle)) * 950;
		Orbs.Add(FOrb{GetActorLocation(), Velocity});
		Angle += bRotate ? 360.f / Stats.BurstCount : 0;
		OrbTimer = 60.f / Weapon.FireRateRPM;
		if (++Fired == Stats.BurstCount)
		{
			Angle = 0;
			Fired = 0;
			OrbTimer = Weapon.ReloadDurationSec;
		}
	}
	for (int32 Index = Orbs.Num() - 1; Index >= 0; --Index)
	{
		FOrb& Orb = Orbs[Index];
		const FVector Step = Orb.Velocity * DeltaSeconds;
		FHitResult Hit;
		const bool bBlocked = GetWorld()->SweepSingleByChannel(Hit, Orb.Position, Orb.Position + Step, FQuat::Identity,
			ECC_Visibility, FCollisionShape::MakeSphere(18), FCollisionQueryParams(SCENE_QUERY_STAT(BossOrb), false, this));
		Orb.Position += Step;
		Orb.Distance += Step.Size();
		if (bBlocked || Orb.Distance >= Weapon.MaxRangeCm)
		{
			if (Hit.GetActor() == Player.Get()) UGameplayStatics::ApplyDamage(Player.Get(), Weapon.DamagePerShot, nullptr, this, nullptr);
			Orbs.RemoveAtSwap(Index);
			continue;
		}
		DrawDebugSphere(GetWorld(), Orb.Position, 18, 8, FColor::Magenta, false, 0, 0, 5);
	}
}
