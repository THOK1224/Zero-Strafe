#include "ZeroStrafeCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/Controller.h"
#include "EnhancedInputComponent.h"
#include "InputActionValue.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeGameMode.h"
#include "ZeroStrafeHubManager.h"
#include "ZeroStrafeEnemyBase.h"
#include "ZeroStrafeGaspDriverAnimInstance.h"
#include "ZeroStrafeStardustTracer.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

AZeroStrafeCharacter::AZeroStrafeCharacter()
{
	GetCapsuleComponent()->InitCapsuleSize(42.f, 96.0f);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.0f, 500.0f, 0.0f);
	GetCharacterMovement()->JumpZVelocity = 500.f;
	GetCharacterMovement()->AirControl = 0.35f;
	GetCharacterMovement()->MaxWalkSpeed = 500.f;
	GetCharacterMovement()->MinAnalogWalkSpeed = 20.f;
	GetCharacterMovement()->BrakingDecelerationWalking = 2000.f;
	GetCharacterMovement()->BrakingDecelerationFalling = 1500.0f;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->SocketOffset = FVector(0, 65, 65);
	CameraBoom->bUsePawnControlRotation = true;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;

	Rifle = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rifle"));
	Rifle->SetupAttachment(RootComponent);
	Rifle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Rifle->SetStaticMesh(Cube.Object);
	Rifle->SetRelativeScale3D(FVector(.9, .08, .12));
	StardustTracer = CreateDefaultSubobject<UZeroStrafeStardustTracerComponent>(TEXT("StardustTracer"));
	LocomotionDriverMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("LocomotionDriverMesh"));
	LocomotionDriverMesh->SetupAttachment(RootComponent);
	LocomotionDriverMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	LocomotionDriverMesh->SetCastShadow(false);
	LocomotionDriverMesh->SetHiddenInGame(true);
	LocomotionDriverMesh->SetVisibility(false);
	LocomotionDriverMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	LocomotionDriverMesh->SetComponentTickEnabled(false);
	CancelInspection();
}

void AZeroStrafeCharacter::BeginPlay()
{
	Super::BeginPlay();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	const FName WeaponSocket(TEXT("WeaponSocket"));
	if (GetMesh() && GetMesh()->DoesSocketExist(WeaponSocket) &&
		Rifle->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetNotIncludingScale, WeaponSocket))
	{
		// 枪口朝插槽局部 +X，检视结束也回到插槽原点。
		RifleRestLocation = FVector::ZeroVector;
		if (Rifle->GetStaticMesh() != GetDefault<AZeroStrafeCharacter>()->Rifle->GetStaticMesh())
		{
			Rifle->SetRelativeScale3D(FVector::OneVector);
		}
	}
	OnResetDynamicsRequested.Broadcast();
	const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	const auto* Row = Mode && Mode->Weapons ? Mode->Weapons->FindRow<FZeroStrafeWeaponStatsRow>(
		TEXT("HeroRifle_DaniaAKM"), TEXT("Player")) : nullptr;
	if (!Row || Row->FireRateRPM <= 0 || Row->MagazineSize <= 0 || Row->MaxReserveAmmo < 0 || Row->ReloadDurationSec <= 0)
	{
		UE_LOG(LogZeroStrafe, Error, TEXT("Invalid HeroRifle_DaniaAKM"));
		return;
	}
	Weapon = *Row;
	Magazine = {Weapon.MagazineSize, Weapon.MaxReserveAmmo};
	CameraBoom->TargetArmLength = Weapon.SpringArmLengthDefault;
	FollowCamera->SetFieldOfView(Weapon.DefaultFOV);
	// 默认非战斗自由朝向跑动，进入开镜/开火态时平滑切回越肩瞄准朝向
	bFreeOrientActive = true;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.0f, 540.0f, 0.0f);
	bUseControllerRotationYaw = false;
	InitLocomotionDriver();
}

void AZeroStrafeCharacter::InitLocomotionDriver()
{
	if (!LocomotionDriverMesh)
	{
		return;
	}
	USkeletalMesh* UefnMesh = Cast<USkeletalMesh>(
		FSoftObjectPath(TEXT("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin.SKM_UEFN_Mannequin")).TryLoad());
	if (!UefnMesh)
	{
		LocomotionDriverMesh->SetComponentTickEnabled(false);
		return;
	}
	if (GetMesh())
	{
		LocomotionDriverMesh->SetRelativeLocationAndRotation(GetMesh()->GetRelativeLocation(), GetMesh()->GetRelativeRotation());
	}
	LocomotionDriverMesh->SetSkeletalMeshAsset(UefnMesh);
	LocomotionDriverMesh->SetAnimInstanceClass(UZeroStrafeGaspDriverAnimInstance::StaticClass());
	LocomotionDriverMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	LocomotionDriverMesh->SetComponentTickEnabled(true);
	if (GetMesh())
	{
		GetMesh()->AddTickPrerequisiteComponent(LocomotionDriverMesh);
	}
	UE_LOG(LogZeroStrafe, Log, TEXT("LocomotionDriverMesh initialized with SKM_UEFN_Mannequin + GaspDriverAnimInstance"));
}

void AZeroStrafeCharacter::UpdateCharacterOrientation(float DeltaSeconds)
{
	UCharacterMovementComponent* MoveComp = GetCharacterMovement();
	if (!MoveComp)
	{
		return;
	}
	if (bRolling)
	{
		bFreeOrientActive = false;
		MoveComp->bOrientRotationToMovement = false;
		bUseControllerRotationYaw = false;
		if (!RollDirection.IsNearlyZero())
		{
			const FRotator RollRot(0.f, RollDirection.Rotation().Yaw, 0.f);
			SetActorRotation(FMath::RInterpTo(GetActorRotation(), RollRot, DeltaSeconds, 18.f));
		}
		return;
	}
	if (IsCombatAimActive())
	{
		bFreeOrientActive = false;
		MoveComp->bOrientRotationToMovement = false;
		if (Controller)
		{
			const float TargetYaw = Controller->GetControlRotation().Yaw;
			const float CurYaw = GetActorRotation().Yaw;
			const float YawDiff = FMath::Abs(FMath::FindDeltaAngleDegrees(CurYaw, TargetYaw));
			if (YawDiff < 1.5f)
			{
				bUseControllerRotationYaw = true;
			}
			else
			{
				bUseControllerRotationYaw = false;
				const FRotator SmoothRot = FMath::RInterpTo(
					FRotator(0.f, CurYaw, 0.f),
					FRotator(0.f, TargetYaw, 0.f),
					DeltaSeconds,
					20.f);
				SetActorRotation(SmoothRot);
			}
		}
		return;
	}

	bFreeOrientActive = true;
	bUseControllerRotationYaw = false;
	MoveComp->bOrientRotationToMovement = true;
}

void AZeroStrafeCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	PlayerInputComponent->BindKey(EKeys::LeftShift, IE_Pressed, this, &AZeroStrafeCharacter::StartSprint);
	PlayerInputComponent->BindKey(EKeys::LeftShift, IE_Released, this, &AZeroStrafeCharacter::StopSprint);
	PlayerInputComponent->BindKey(EKeys::RightMouseButton, IE_Pressed, this, &AZeroStrafeCharacter::StartAim);
	PlayerInputComponent->BindKey(EKeys::RightMouseButton, IE_Released, this, &AZeroStrafeCharacter::StopAim);
	PlayerInputComponent->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &AZeroStrafeCharacter::StartFire);
	PlayerInputComponent->BindKey(EKeys::LeftMouseButton, IE_Released, this, &AZeroStrafeCharacter::StopFire);
	PlayerInputComponent->BindKey(EKeys::LeftControl, IE_Pressed, this, &AZeroStrafeCharacter::Roll);
	PlayerInputComponent->BindKey(EKeys::R, IE_Pressed, this, &AZeroStrafeCharacter::Reload);
	PlayerInputComponent->BindKey(EKeys::F, IE_Pressed, this, &AZeroStrafeCharacter::Inspect);
	PlayerInputComponent->BindKey(EKeys::G, IE_Pressed, this, &AZeroStrafeCharacter::ToggleGodMode);
	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Started, this, &AZeroStrafeCharacter::DoJumpStart);
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
		EnhancedInputComponent->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AZeroStrafeCharacter::Move);
		EnhancedInputComponent->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &AZeroStrafeCharacter::Look);
		EnhancedInputComponent->BindAction(LookAction, ETriggerEvent::Triggered, this, &AZeroStrafeCharacter::Look);
	}
	else
	{
		UE_LOG(LogZeroStrafe, Error, TEXT("'%s' Failed to find an Enhanced Input component."), *GetNameSafe(this));
	}
}

void AZeroStrafeCharacter::Move(const FInputActionValue& Value)
{
	const FVector2D MovementVector = Value.Get<FVector2D>();
	DoMove(MovementVector.X, MovementVector.Y);
}

void AZeroStrafeCharacter::Look(const FInputActionValue& Value)
{
	const FVector2D LookAxisVector = Value.Get<FVector2D>();
	DoLook(LookAxisVector.X, LookAxisVector.Y);
}

void AZeroStrafeCharacter::DoMove(float Right, float Forward)
{
	if (GetController() && !bRolling && !bFinished)
	{
		const FRotator Rotation = GetController()->GetControlRotation();
		const FRotator YawRotation(0, Rotation.Yaw, 0);

		const FVector ForwardDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);
		const FVector RightDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

		AddMovementInput(ForwardDirection, Forward);
		AddMovementInput(RightDirection, Right);
	}
}

void AZeroStrafeCharacter::DoLook(float Yaw, float Pitch)
{
	if (GetController() && !bFinished)
	{
		AddControllerYawInput(Yaw);
		AddControllerPitchInput(Pitch);
	}
}

void AZeroStrafeCharacter::DoJumpStart()
{
	if (!bFinished && !bRolling) Jump();
}

void AZeroStrafeCharacter::DoJumpEnd()
{
	StopJumping();
}

// 移动和镜头
void AZeroStrafeCharacter::StartSprint()
{
	bSprinting = !bFinished && !bRolling && !bAiming;
}

void AZeroStrafeCharacter::StopSprint()
{
	bSprinting = false;
}

void AZeroStrafeCharacter::StartAim()
{
	if (bFinished || bRolling) return;
	CancelInspection();
	StopSprint();
	bAiming = true;
}

void AZeroStrafeCharacter::StopAim()
{
	bAiming = false;
}

void AZeroStrafeCharacter::Roll()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (bFinished || Now - RollStart < 1.f || !GetCharacterMovement()->IsMovingOnGround()) return;
	CancelInspection();
	StopSprint();
	StopAim();
	RollDirection = (GetPendingMovementInputVector() + GetLastMovementInputVector()).GetSafeNormal2D();
	if (RollDirection.IsNearlyZero()) RollDirection = GetActorForwardVector();
	RollStart = Now;
	bRolling = true;
	OnRollStarted.Broadcast();
	OnResetDynamicsRequested.Broadcast();
	UE_LOG(LogZeroStrafe, Log, TEXT("Roll t=%.3f"), Now);
}

void AZeroStrafeCharacter::EndRoll()
{
	if (!bRolling) return;
	bRolling = false;
	GetCharacterMovement()->StopMovementImmediately();
	OnRollEnded.Broadcast();
	OnResetDynamicsRequested.Broadcast();
}

bool AZeroStrafeCharacter::IsInvulnerable() const
{
	return bGodMode || (bRolling && ZeroStrafe::Invulnerable(GetWorld()->GetTimeSeconds() - RollStart));
}

void AZeroStrafeCharacter::ToggleGodMode()
{
	bGodMode = !bGodMode;
	if (bGodMode)
	{
		Health = 100.f;
	}
	UE_LOG(LogZeroStrafe, Log, TEXT("GodMode=%d"), bGodMode ? 1 : 0);
}

bool AZeroStrafeCharacter::IsCombatAimActive() const
{
	if (bFinished || bRolling)
	{
		return false;
	}
	const float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : -10.f;
	return bAiming || bFiring || (Now - LastFireTime < 0.75f);
}

float AZeroStrafeCharacter::GetAimPitchDeg() const
{
	const FRotator AimRot = Controller ? Controller->GetControlRotation() : GetBaseAimRotation();
	return FRotator::NormalizeAxis(AimRot.Pitch - GetActorRotation().Pitch);
}

void AZeroStrafeCharacter::UpdateAimTargetWorld()
{
	if (!FollowCamera || !GetWorld())
	{
		return;
	}
	const float Range = Weapon.MaxRangeCm > 100.f ? Weapon.MaxRangeCm : 10000.f;
	const FVector View = FollowCamera->GetComponentLocation();
	const FVector Dir = FollowCamera->GetForwardVector();
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(HeroAimTarget), false, this);
	FHitResult Hit;
	GetWorld()->LineTraceSingleByChannel(Hit, View, View + Dir * Range, ECC_Visibility, Query);
	const FVector Candidate = Hit.bBlockingHit ? Hit.ImpactPoint : Hit.TraceEnd;
	// 限制最小瞄准距离 >= 180 cm，防止贴墙时枪口反向折腕
	const FVector FromActor = Candidate - (GetActorLocation() + FVector(0.f, 0.f, 55.f));
	if (FromActor.SizeSquared() < 180.f * 180.f)
	{
		AimTargetWorld = View + Dir * 400.f;
	}
	else
	{
		AimTargetWorld = Candidate;
	}
}

void AZeroStrafeCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished || !Weapon.MagazineSize) return;
	const float Now = GetWorld()->GetTimeSeconds();
	if (bRolling)
	{
		if (Now - RollStart < ZeroStrafe::RollDuration)
		{
			ConsumeMovementInputVector();
			AddMovementInput(RollDirection);
			if (GetCharacterMovement()->IsMovingOnGround()) GetCharacterMovement()->Velocity = RollDirection * 1050.f;
		}
		else EndRoll();
	}
	GetCharacterMovement()->MaxWalkSpeed = bRolling ? 1050.f : ZeroStrafe::WalkingSpeed(bSprinting, bAiming);
	UpdateCharacterOrientation(DeltaSeconds);
	CameraBoom->TargetArmLength = FMath::FInterpTo(CameraBoom->TargetArmLength,
		bAiming ? Weapon.SpringArmLengthAim : Weapon.SpringArmLengthDefault, DeltaSeconds, 12.f);
	FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView,
		bAiming ? Weapon.AimFOV : Weapon.DefaultFOV, DeltaSeconds, 12.f));
	if (Controller && !Recoil.IsNearlyZero())
	{
		const FRotator Recovery = Recoil * FMath::Min(1.f, DeltaSeconds * Weapon.RecoilRecoveryRate);
		Controller->SetControlRotation(Controller->GetControlRotation() - Recovery);
		Recoil -= Recovery;
	}
	if (IsInspecting())
	{
		InspectAge += DeltaSeconds;
		const float Blend = FMath::Clamp(FMath::Min(InspectAge, 2.f - InspectAge) * 4.f, 0.f, 1.f);
		Rifle->SetRelativeLocationAndRotation(RifleRestLocation + FVector(-44, 37, 18) * Blend,
			FRotator(0, Blend * 90, 180.f * InspectAge));
		if (InspectAge >= 2.f) CancelInspection();
	}
	Magazine.Update(Now, Weapon.MagazineSize);
	UpdateAimTargetWorld();
	if (bFiring) Fire();
	UE_LOG(LogZeroStrafe, VeryVerbose, TEXT("Speed=%.1f Aim=%d Arm=%.1f FOV=%.1f Ammo=%d/%d"),
		GetVelocity().Size2D(), bAiming, CameraBoom->TargetArmLength, FollowCamera->FieldOfView, Magazine.Loaded, Magazine.Reserve);
}

// 武器和受击
void AZeroStrafeCharacter::Inspect()
{
	if (bFinished || bRolling) return;
	auto* Hub = Cast<AZeroStrafeHubManager>(UGameplayStatics::GetActorOfClass(this, AZeroStrafeHubManager::StaticClass()));
	if (Hub && Hub->Interact()) return;
	if (!bFiring && !bAiming && !Magazine.ReloadUntil) InspectAge = 0;
}

void AZeroStrafeCharacter::Resupply()
{
	Health = 100.f;
	Magazine = {Weapon.MagazineSize, Weapon.MaxReserveAmmo};
	BoostUntil = GetWorld()->GetTimeSeconds() + 20.f;
}

void AZeroStrafeCharacter::CancelInspection()
{
	InspectAge = -1.f;
	Rifle->SetRelativeLocationAndRotation(RifleRestLocation, FRotator::ZeroRotator);
}

void AZeroStrafeCharacter::StartFire()
{
	if (bFinished) return;
	CancelInspection();
	bFiring = true;
	Fire();
}

void AZeroStrafeCharacter::StopFire()
{
	bFiring = false;
}

void AZeroStrafeCharacter::Reload()
{
	if (bFinished)
	{
		UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
		return;
	}
	if (Magazine.Reload(GetWorld()->GetTimeSeconds(), Weapon.MagazineSize, Weapon.ReloadDurationSec))
	{
		CancelInspection();
		OnReloadStarted.Broadcast();
		UE_LOG(LogZeroStrafe, Log, TEXT("Reload %d/%d until %.3f"), Magazine.Loaded, Magazine.Reserve, Magazine.ReloadUntil);
	}
}

void AZeroStrafeCharacter::Fire()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (!Controller || bRolling || !Magazine.Shoot(Now, Weapon.FireRateRPM, GetWorld()->GetDeltaSeconds())) return;
	LastFireTime = Now;
	const float Spread = bAiming ? Weapon.AimSpreadAngle : Weapon.BaseSpreadAngle;
	const FVector View = FollowCamera->GetComponentLocation();
	const FVector Direction = FMath::VRandCone(FollowCamera->GetForwardVector(), FMath::DegreesToRadians(Spread));
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(HeroShot), false, this);
	FHitResult Hit;
	// 先求准星落点，再从枪口检查近处掩体。
	GetWorld()->LineTraceSingleByChannel(Hit, View, View + Direction * Weapon.MaxRangeCm, ECC_Visibility, Query);
	const UStaticMesh* MeshAsset = Rifle->GetStaticMesh();
	const bool bIsHeroMesh = MeshAsset && MeshAsset != GetDefault<AZeroStrafeCharacter>()->Rifle->GetStaticMesh();
	const FVector MuzzleLocal = MeshAsset
		? FVector(MeshAsset->GetBoundingBox().Max.X, 0.f, bIsHeroMesh ? 4.9f : 0.f)
		: FVector::ZeroVector;
	const FVector Muzzle = MeshAsset ? Rifle->GetComponentTransform().TransformPosition(MuzzleLocal)
		: Rifle->GetComponentLocation();
	const FVector Target = Hit.bBlockingHit ? Hit.ImpactPoint : Hit.TraceEnd;
	FHitResult Block;
	if (GetWorld()->LineTraceSingleByChannel(Block, Muzzle, Target, ECC_Visibility, Query)) Hit = Block;
	const FVector FinalTarget = Hit.bBlockingHit ? Hit.ImpactPoint : Target;
	const auto* Enemy = Cast<AZeroStrafeEnemyBase>(Hit.GetActor());
	const bool bHead = Enemy && Enemy->IsHeadHit(Hit);
	const float Damage = Weapon.DamagePerShot * (bHead ? Weapon.HeadshotMultiplier : 1.f) * (Now < BoostUntil ? 1.25f : 1.f);
	if (Hit.GetActor())
	{
		UGameplayStatics::ApplyPointDamage(Hit.GetActor(), Damage, Direction, Hit, Controller, this, nullptr);
	}
	if (Enemy) LastHitTime = Now;
	if (StardustTracer)
	{
		StardustTracer->SpawnShotTracer(Muzzle, FinalTarget, Hit.bBlockingHit ? Hit.ImpactNormal : -Direction, Hit.bBlockingHit, bHead);
	}
	if (const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>())
	{
		if (auto* Sound = Mode->RifleFireSound.Get()) UGameplayStatics::PlaySoundAtLocation(this, Sound, Muzzle);
		if (bHead && Mode->HeadshotSound.IsValid()) UGameplayStatics::PlaySound2D(this, Mode->HeadshotSound.Get());
	}
	OnShot.Broadcast(Hit, Weapon.MuzzleVFXTag, Enemy != nullptr);
	const FRotator Kick(Weapon.RecoilPitchPerShot, FMath::FRandRange(-Weapon.RecoilYawRange, Weapon.RecoilYawRange), 0);
	Recoil += Kick;
	Controller->SetControlRotation(Controller->GetControlRotation() + Kick);
	UE_LOG(LogZeroStrafe, Verbose, TEXT("Shot t=%.3f spread=%.2f head=%d damage=%.1f loaded=%d"), Now, Spread, bHead, Damage, Magazine.Loaded);
	if (!Magazine.Loaded && !bFinished) Reload();
}

float AZeroStrafeCharacter::TakeDamage(float Damage, const FDamageEvent& Event, AController* InstigatorController, AActor* Causer)
{
	UE_LOG(LogZeroStrafe, Verbose, TEXT("Damage %.1f roll age=%.3f immune=%d"), Damage, GetWorld()->GetTimeSeconds() - RollStart, IsInvulnerable());
	if (!CanBeDamaged() || bFinished || Damage <= 0 || bGodMode || IsInvulnerable()) return 0;
	const float Applied = Super::TakeDamage(Damage, Event, InstigatorController, Causer);
	Health = FMath::Max(0.f, Health - Applied);
	if (Applied > 0) OnHitTaken.Broadcast(Applied);
	if (!Health) FinishMatch();
	return Applied;
}

void AZeroStrafeCharacter::FinishMatch()
{
	bFinished = true;
	EndRoll();
	StopFire();
	CancelInspection();
	GetCharacterMovement()->DisableMovement();
	UE_LOG(LogZeroStrafe, Log, TEXT("Match ended, HP=%.1f, R to restart"), Health);
}
