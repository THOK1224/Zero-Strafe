/**
 *******************************************************************************
 * @file  ZeroStrafeLilyAnimInstance.cpp
 * @brief 主角 Lily 原生动画实例实现：GASP Motion Matching 运行时重定向 +
 *        UE5 原生 Inertialization + 上半身持枪分层 + 地面 Foot IK +
 *        Aim Pitch 俯仰联动 + 射击枪口对准 + 左手护木 Two-Bone IK + KawaiiPhysics。
 *******************************************************************************
 */
#include "ZeroStrafeLilyAnimInstance.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeGaspDriverAnimInstance.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkeletalMeshSocket.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Retargeter/IKRetargeter.h"
#include "TwoBoneIK.h"

namespace
{
	// SM_HeroRifle 护木握持点与枪口位置（WeaponSocket 局部空间，单位 cm：+X 枪口方向，-Y 枪身左侧，+Z 枪身上方）
	const FVector ForegripSocketLocalOffset(25.0f, -1.5f, 1.5f);
	const FVector MuzzleSocketLocalOffset(57.0f, 0.0f, 4.9f);

	UAnimSequence* LoadLilyAnim(const TCHAR* AssetPath)
	{
		return Cast<UAnimSequence>(FSoftObjectPath(AssetPath).TryLoad());
	}

	bool IsHairBoneName(const FString& Name)
	{
		return Name.Contains(TEXT("Bone_Hair"));
	}

	bool IsSkirtAnyBoneName(const FString& Name)
	{
		return Name.StartsWith(TEXT("スカート_"));
	}

	void ApplyDefaultHairPhysics(FAnimNode_KawaiiPhysics& Node)
	{
		Node.BoneForwardAxis = EBoneForwardAxis::Y_Negative;
		Node.DummyBoneLength = 4.0f;
		Node.TargetFramerate = 60;
		Node.TeleportDistanceThreshold = 150.0f;
		Node.TeleportRotationThreshold = 60.0f;
		Node.Gravity = FVector(0,0,-980);
		Node.PhysicsSettings.Damping = 0.24f;
		Node.PhysicsSettings.Stiffness = 0.12f;
		Node.PhysicsSettings.WorldDampingLocation = 0.80f;
		Node.PhysicsSettings.WorldDampingRotation = 0.80f;
		Node.PhysicsSettings.Radius = 2.5f;
		Node.PhysicsSettings.LimitAngle = 45.0f;
	}

	void ApplyDefaultSkirtPhysics(FAnimNode_KawaiiPhysics& Node)
	{
		Node.BoneForwardAxis = EBoneForwardAxis::Y_Negative;
		Node.DummyBoneLength = 4.0f;
		Node.TargetFramerate = 60;
		Node.TeleportDistanceThreshold = 150.0f;
		Node.TeleportRotationThreshold = 60.0f;
		Node.Gravity = FVector(0,0,-650);
		Node.PhysicsSettings.Damping = 0.22f;
		Node.PhysicsSettings.Stiffness = 0.14f;
		Node.PhysicsSettings.WorldDampingLocation = 0.84f;
		Node.PhysicsSettings.WorldDampingRotation = 0.84f;
		Node.PhysicsSettings.Radius = 3.5f;
		Node.PhysicsSettings.LimitAngle = 42.0f;
	}

	void AddSphereLimitIfPresent(
		TArray<FSphericalLimit>& Limits,
		const FReferenceSkeleton& RefSkel,
		const TCHAR* BoneName,
		const FVector& OffsetLoc,
		float Radius)
	{
		if (RefSkel.FindBoneIndex(BoneName) == INDEX_NONE)
		{
			return;
		}
		FSphericalLimit Limit;
		Limit.DrivingBone.BoneName = FName(BoneName);
		Limit.OffsetLocation = OffsetLoc;
		Limit.Radius = Radius;
		Limit.LimitType = ESphericalLimitType::Outer;
		Limits.Add(Limit);
	}

	void AddCapsuleLimitIfPresent(
		TArray<FCapsuleLimit>& Limits,
		const FReferenceSkeleton& RefSkel,
		const TCHAR* BoneName,
		const FVector& OffsetLoc,
		const FRotator& OffsetRot,
		float Radius,
		float Length)
	{
		if (RefSkel.FindBoneIndex(BoneName) == INDEX_NONE)
		{
			return;
		}
		FCapsuleLimit Limit;
		Limit.DrivingBone.BoneName = FName(BoneName);
		Limit.OffsetLocation = OffsetLoc;
		Limit.OffsetRotation = OffsetRot;
		Limit.Radius = Radius;
		Limit.Length = Length;
		Limits.Add(Limit);
	}

	void PopulateHairBodyLimits(FAnimNode_KawaiiPhysics& Node, const FReferenceSkeleton& RefSkel)
	{
		Node.SphericalLimits.Reset();
		Node.CapsuleLimits.Reset();
		AddSphereLimitIfPresent(Node.SphericalLimits, RefSkel, TEXT("頭"), FVector(0.f, -8.f, 0.f), 11.5f);
		AddSphereLimitIfPresent(Node.SphericalLimits, RefSkel, TEXT("首"), FVector(0.f, -4.f, 0.f), 6.5f);
		AddSphereLimitIfPresent(Node.SphericalLimits, RefSkel, TEXT("上半身1"), FVector(0.f, -6.f, 0.f), 12.0f);
		AddSphereLimitIfPresent(Node.SphericalLimits, RefSkel, TEXT("上半身2"), FVector(0.f, -4.f, 0.f), 11.0f);
	}

	void PopulateSkirtBodyLimits(FAnimNode_KawaiiPhysics& Node, const FReferenceSkeleton& RefSkel)
	{
		Node.SphericalLimits.Reset();
		Node.CapsuleLimits.Reset();
		AddSphereLimitIfPresent(Node.SphericalLimits, RefSkel, TEXT("腰"), FVector::ZeroVector, 10.5f);
		AddSphereLimitIfPresent(Node.SphericalLimits, RefSkel, TEXT("下半身"), FVector::ZeroVector, 11.5f);
		AddCapsuleLimitIfPresent(Node.CapsuleLimits, RefSkel, TEXT("足D_L"), FVector(0.f, 20.5f, 0.f), FRotator(0.f, 0.f, 90.f), 7.5f, 34.f);
		AddCapsuleLimitIfPresent(Node.CapsuleLimits, RefSkel, TEXT("足D_R"), FVector(0.f, 20.5f, 0.f), FRotator(0.f, 0.f, 90.f), 7.5f, 34.f);
	}

	bool PopulateRootBones(FAnimNode_KawaiiPhysics& Node, const TArray<FName>& Roots)
	{
		Node.RootBone = FBoneReference();
		Node.AdditionalRootBones.Reset();
		if (Roots.IsEmpty())
		{
			return false;
		}
		Node.RootBone.BoneName = Roots[0];
		for (int32 i = 1; i < Roots.Num(); ++i)
		{
			FKawaiiPhysicsRootBoneSetting Setting;
			Setting.RootBone.BoneName = Roots[i];
			Node.AdditionalRootBones.Add(Setting);
		}
		return true;
	}

	FCompactPoseBoneIndex FindCompactBone(const FBoneContainer& BoneContainer, const TCHAR* PrimaryName, const TCHAR* FallbackName = nullptr)
	{
		const FReferenceSkeleton& RefSkel = BoneContainer.GetReferenceSkeleton();
		int32 MeshIdx = RefSkel.FindBoneIndex(PrimaryName);
		if (MeshIdx == INDEX_NONE && FallbackName)
		{
			MeshIdx = RefSkel.FindBoneIndex(FallbackName);
		}
		if (MeshIdx == INDEX_NONE)
		{
			return FCompactPoseBoneIndex(INDEX_NONE);
		}
		return BoneContainer.GetCompactPoseIndexFromSkeletonPoseIndex(FSkeletonPoseBoneIndex(MeshIdx));
	}

	float ComputeActionFadeWeight(float Elapsed, float Duration)
	{
		if (Elapsed < 0.f || Duration <= KINDA_SMALL_NUMBER || Elapsed >= Duration)
		{
			return 0.f;
		}
		const float FadeIn = FMath::Clamp(Elapsed / 0.06f, 0.f, 1.f);
		const float FadeOut = FMath::Clamp((Duration - Elapsed) / 0.10f, 0.f, 1.f);
		return FMath::Min(FadeIn, FadeOut);
	}

	void AdvanceActionTimer(float& Timer, const UAnimSequence* Seq, float DeltaSeconds)
	{
		if (Timer < 0.f)
		{
			return;
		}
		Timer += DeltaSeconds;
		const float Duration = Seq ? Seq->GetPlayLength() : 0.f;
		if (Duration <= KINDA_SMALL_NUMBER || Timer >= Duration)
		{
			Timer = -1.f;
		}
	}

	void SampleSequencePose(const UAnimSequence* Seq, float SampleTime, bool bLoop, FPoseContext& OutPose)
	{
		if (Seq && Seq->GetPlayLength() > KINDA_SMALL_NUMBER)
		{
			const float Len = Seq->GetPlayLength();
			const float T = bLoop ? FMath::Fmod(FMath::Max(0.f, SampleTime), Len) : FMath::Clamp(SampleTime, 0.f, Len);
			FAnimationPoseData PoseData(OutPose);
			Seq->GetAnimationPose(PoseData, FAnimExtractContext(static_cast<double>(T), false));
		}
		else
		{
			OutPose.ResetToRefPose();
		}
	}

	void BlendLocalPoses(FCompactPose& InOutBase, const FCompactPose& Target, float Alpha)
	{
		const float W = FMath::Clamp(Alpha, 0.f, 1.f);
		if (W <= KINDA_SMALL_NUMBER)
		{
			return;
		}
		const int32 NumBones = InOutBase.GetNumBones();
		if (Target.GetNumBones() != NumBones)
		{
			return;
		}
		if (W >= 1.f - KINDA_SMALL_NUMBER)
		{
			InOutBase.CopyBonesFrom(Target);
			return;
		}
		for (int32 i = 0; i < NumBones; ++i)
		{
			const FCompactPoseBoneIndex Idx(i);
			FTransform& A = InOutBase[Idx];
			const FTransform& B = Target[Idx];
			A.SetTranslation(FMath::Lerp(A.GetTranslation(), B.GetTranslation(), W));
			A.SetRotation(FQuat::FastLerp(A.GetRotation(), B.GetRotation(), W).GetNormalized());
			A.SetScale3D(FMath::Lerp(A.GetScale3D(), B.GetScale3D(), W));
		}
	}

	void ApplyCSChainDeltaRotation(
		FCompactPose& LocalPose,
		FCSPose<FCompactPose>& RefCSPose,
		FCompactPoseBoneIndex BoneIdx,
		const FQuat& DeltaQuatCS,
		FQuat& InOutAccumParentDeltaCS)
	{
		if (!BoneIdx.IsValid() || DeltaQuatCS.Equals(FQuat::Identity, 1e-5f))
		{
			return;
		}
		const FBoneContainer& Container = LocalPose.GetBoneContainer();
		const FCompactPoseBoneIndex ParentIdx = Container.GetParentBoneIndex(BoneIdx);
		const FQuat RefParentRotCS = ParentIdx.IsValid()
			? RefCSPose.GetComponentSpaceTransform(ParentIdx).GetRotation()
			: FQuat::Identity;
		const FQuat EffParentRotCS = (InOutAccumParentDeltaCS * RefParentRotCS).GetNormalized();
		const FQuat LocalDelta = (EffParentRotCS.Inverse() * DeltaQuatCS * EffParentRotCS).GetNormalized();
		FTransform& LocalTM = LocalPose[BoneIdx];
		LocalTM.SetRotation((LocalDelta * LocalTM.GetRotation()).GetNormalized());
		InOutAccumParentDeltaCS = (DeltaQuatCS * InOutAccumParentDeltaCS).GetNormalized();
	}

	FQuat MakeCSPitchUpQuat(float Degrees)
	{
		return FQuat(FVector(1.f, 0.f, 0.f), FMath::DegreesToRadians(Degrees));
	}

	FQuat MakeCSLeanRightQuat(float Degrees)
	{
		return FQuat(FVector(0.f, 1.f, 0.f), FMath::DegreesToRadians(-Degrees));
	}

	FQuat MakeCSYawRightQuat(float Degrees)
	{
		return FQuat(FVector(0.f, 0.f, 1.f), FMath::DegreesToRadians(Degrees));
	}

	float ResolveStateBlendDuration(ELilyLocomotionState From, ELilyLocomotionState To)
	{
		if (To == ELilyLocomotionState::Dead) return 0.20f;
		if (To == ELilyLocomotionState::Dash || From == ELilyLocomotionState::Dash) return 0.14f;
		if (To == ELilyLocomotionState::JumpStart || To == ELilyLocomotionState::JumpLand) return 0.12f;
		return 0.16f;
	}

#if WITH_EDITOR
	FTransform ComputeAnimBoneCS(const USkeleton* Skeleton, const UAnimSequence* Anim, int32 BoneIndex)
	{
		const FReferenceSkeleton& RefSkel = Skeleton->GetReferenceSkeleton();
		TArray<int32> Chain;
		for (int32 Cur = BoneIndex; Cur != INDEX_NONE; Cur = RefSkel.GetParentIndex(Cur))
		{
			Chain.Add(Cur);
		}
		FTransform Accum = FTransform::Identity;
		const FAnimExtractContext ExtractCtx(0.0, false);
		for (int32 i = Chain.Num() - 1; i >= 0; --i)
		{
			const int32 Idx = Chain[i];
			FTransform Local = RefSkel.GetRefBonePose()[Idx];
			if (Anim)
			{
				Anim->GetBoneTransform(Local, FSkeletonPoseBoneIndex(Idx), ExtractCtx, true);
			}
			Accum = Local * Accum;
		}
		return Accum;
	}
#endif
}

/* ============================================================================
 *
 * 【第 1 层】FZeroStrafeLilyAnimInstanceProxy：GASP 重定向、动态持枪与物理驱动
 *
 * ==========================================================================*/

void FZeroStrafeLilyAnimInstanceProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);

	BaseInertializer.Reset();

	ApplyDefaultHairPhysics(HairPhysicsNode);
	ApplyDefaultSkirtPhysics(SkirtPhysicsNode);
	HairPhysicsNode.OnInitializeAnimInstance(this, InAnimInstance);
	SkirtPhysicsNode.OnInitializeAnimInstance(this, InAnimInstance);
}

void FZeroStrafeLilyAnimInstanceProxy::UpdateRetargetProcessor(const USkeletalMesh* TargetMesh)
{
	if (!TargetMesh || !DriverSourceMeshAsset || !RetargeterAsset)
	{
		return;
	}
	if (RetargetProcessor.IsInitialized() &&
		RetargetInitializedTargetMesh.Get() == TargetMesh &&
		RetargetInitializedAsset.Get() == RetargeterAsset)
	{
		return;
	}
	FRetargetInitParameters Params;
	Params.SourceSkeletalMesh = DriverSourceMeshAsset;
	Params.TargetSkeletalMesh = TargetMesh;
	Params.RetargeterAsset = RetargeterAsset;
	Params.bSuppressWarnings = true;
	RetargetProcessor.Initialize(Params);
	RetargetInitializedTargetMesh = TargetMesh;
	RetargetInitializedAsset = RetargeterAsset;
	UE_LOG(LogZeroStrafe, Log, TEXT("LilyAnimInstance RTG_UEFNToLily initialized: ok=%d"), RetargetProcessor.IsInitialized() ? 1 : 0);
}

void FZeroStrafeLilyAnimInstanceProxy::SampleFootGroundTraces(const AZeroStrafeCharacter* OwnerChar, float DeltaSeconds)
{
	if (!OwnerChar || !OwnerChar->GetWorld() || !OwnerChar->GetMesh() || !OwnerChar->GetCapsuleComponent() ||
		bIsFalling || bIsRolling || bIsDead)
	{
		SmoothedFootOffsetZL = FMath::FInterpTo(SmoothedFootOffsetZL, 0.f, DeltaSeconds, 12.f);
		SmoothedFootOffsetZR = FMath::FInterpTo(SmoothedFootOffsetZR, 0.f, DeltaSeconds, 12.f);
		SmoothedFootNormalCSL = FMath::VInterpTo(SmoothedFootNormalCSL, FVector::UpVector, DeltaSeconds, 10.f);
		SmoothedFootNormalCSR = FMath::VInterpTo(SmoothedFootNormalCSR, FVector::UpVector, DeltaSeconds, 10.f);
		bFootHitL = false;
		bFootHitR = false;
		return;
	}

	const USkeletalMeshComponent* SkelComp = OwnerChar->GetMesh();
	const UWorld* World = OwnerChar->GetWorld();
	const float CapsuleBottomZ = OwnerChar->GetActorLocation().Z - OwnerChar->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(LilyFootIK), false, OwnerChar);

	auto TraceOneFoot = [&](const TCHAR* BoneName, float& InOutOffsetZ, FVector& InOutNormalCS, bool& OutHit)
	{
		const int32 BoneIdx = SkelComp->GetBoneIndex(BoneName);
		if (BoneIdx == INDEX_NONE)
		{
			OutHit = false;
			InOutOffsetZ = FMath::FInterpTo(InOutOffsetZ, 0.f, DeltaSeconds, 12.f);
			return;
		}
		const FVector FootWorld = SkelComp->GetBoneTransform(BoneName, RTS_World).GetLocation();
		const FVector Start(FootWorld.X, FootWorld.Y, CapsuleBottomZ + 45.f);
		const FVector End(FootWorld.X, FootWorld.Y, CapsuleBottomZ - 55.f);
		FHitResult Hit;
		const bool bHit = World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Query)
			&& Hit.bBlockingHit
			&& Hit.ImpactNormal.Z > 0.55f
			&& !Cast<APawn>(Hit.GetActor());
		OutHit = bHit;
		const float TargetOffsetZ = bHit ? FMath::Clamp(Hit.ImpactPoint.Z - CapsuleBottomZ, -22.f, 18.f) : 0.f;
		const FVector TargetNormalCS = bHit
			? SkelComp->GetComponentTransform().InverseTransformVectorNoScale(Hit.ImpactNormal).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)
			: FVector::UpVector;
		InOutOffsetZ = FMath::FInterpTo(InOutOffsetZ, TargetOffsetZ, DeltaSeconds, 14.f);
		InOutNormalCS = FMath::VInterpTo(InOutNormalCS, TargetNormalCS, DeltaSeconds, 12.f).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	};

	TraceOneFoot(TEXT("足首D_L"), SmoothedFootOffsetZL, SmoothedFootNormalCSL, bFootHitL);
	TraceOneFoot(TEXT("足首D_R"), SmoothedFootOffsetZR, SmoothedFootNormalCSR, bFootHitR);
}

void FZeroStrafeLilyAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	const UZeroStrafeLilyAnimInstance* LilyAnim = Cast<UZeroStrafeLilyAnimInstance>(InAnimInstance);
	if (LilyAnim)
	{
		RetargeterAsset = LilyAnim->RetargeterUEFNToLily.Get();
		DriverSourceMeshAsset = LilyAnim->DriverSourceMesh.Get();
		SeqIdleADS = LilyAnim->AnimIdleADS.Get();
		SeqJogFwd = LilyAnim->AnimJogFwd.Get();
		SeqJogBwd = LilyAnim->AnimJogBwd.Get();
		SeqJogLeft = LilyAnim->AnimJogLeft.Get();
		SeqJogRight = LilyAnim->AnimJogRight.Get();
		SeqJogFwdLeft = LilyAnim->AnimJogFwdLeft.Get();
		SeqJogFwdRight = LilyAnim->AnimJogFwdRight.Get();
		SeqJogBwdLeft = LilyAnim->AnimJogBwdLeft.Get();
		SeqJogBwdRight = LilyAnim->AnimJogBwdRight.Get();
		SeqWalkFwd = LilyAnim->AnimWalkFwd.Get();
		SeqWalkBwd = LilyAnim->AnimWalkBwd.Get();
		SeqWalkLeft = LilyAnim->AnimWalkLeft.Get();
		SeqWalkRight = LilyAnim->AnimWalkRight.Get();
		SeqJumpStart = LilyAnim->AnimJumpStart.Get();
		SeqJumpFall = LilyAnim->AnimJumpFall.Get();
		SeqJumpLand = LilyAnim->AnimJumpLand.Get();
		SeqDash = LilyAnim->AnimDash.Get();
		SeqDeath = LilyAnim->AnimDeath.Get();
		SeqFire = LilyAnim->AnimFire.Get();
		SeqReload = LilyAnim->AnimReload.Get();
		SeqHitReact = LilyAnim->AnimHitReact.Get();
	}

	const float ClampedDt = FMath::Clamp(DeltaSeconds, 0.f, 0.1f);
	LastDeltaSeconds = ClampedDt;
	BreathClock += ClampedDt;

	float TargetAimPitch = 0.f;
	bDriverPoseValid = false;
	ActiveGaspDbName = NAME_None;
	ActiveGaspAnimName = NAME_None;

	const AZeroStrafeCharacter* OwnerChar = InAnimInstance ? Cast<AZeroStrafeCharacter>(InAnimInstance->TryGetPawnOwner()) : nullptr;
	if (OwnerChar)
	{
		const FVector Vel = OwnerChar->GetVelocity();
		GroundSpeed = Vel.Size2D();
		LocalForward = FVector::DotProduct(Vel, OwnerChar->GetActorForwardVector());
		LocalRight = FVector::DotProduct(Vel, OwnerChar->GetActorRightVector());
		const UCharacterMovementComponent* MoveComp = OwnerChar->GetCharacterMovement();
		bIsFalling = MoveComp && MoveComp->IsFalling();
		bIsRolling = OwnerChar->IsRolling();
		bIsSprinting = OwnerChar->IsSprinting();
		bIsAiming = OwnerChar->IsAiming();
		bIsCombatAimActive = OwnerChar->IsCombatAimActive();
		bIsInspecting = OwnerChar->IsInspecting();
		bIsReloading = OwnerChar->IsReloading();
		bIsDead = OwnerChar->GetHealth() <= 0.f;
		TargetAimPitch = FMath::Clamp(OwnerChar->GetAimPitchDeg(), -60.f, 60.f);

		const FVector AimWorld = OwnerChar->GetAimTargetWorld();
		const USkeletalMeshComponent* SkelComp = OwnerChar->GetMesh();
		if (SkelComp && !AimWorld.IsNearlyZero())
		{
			AimTargetCS = SkelComp->GetComponentTransform().InverseTransformPosition(AimWorld);
			bHasAimTargetCS = true;
		}
		else
		{
			bHasAimTargetCS = false;
		}

		// 采样隐藏的 GASP 驱动网格 ComponentSpace 姿态（去缩放），供 Evaluate 运行时重定向
		if (SkelComp)
		{
			UpdateRetargetProcessor(SkelComp->GetSkeletalMeshAsset());
		}
		if (const USkeletalMeshComponent* DriverMesh = OwnerChar->GetLocomotionDriverMesh())
		{
			const UZeroStrafeGaspDriverAnimInstance* DriverAnim = Cast<UZeroStrafeGaspDriverAnimInstance>(DriverMesh->GetAnimInstance());
			const TArray<FTransform>& SrcTransforms = DriverMesh->GetComponentSpaceTransforms();
			if (DriverAnim && DriverAnim->HasValidMatch() && SrcTransforms.Num() > 0 && RetargetProcessor.IsInitialized())
			{
				DriverPoseCS.Reset();
				DriverPoseCS.Append(SrcTransforms);
				for (FTransform& TM : DriverPoseCS)
				{
					TM.SetScale3D(FVector::OneVector);
				}
				RetargetProcessor.ApplySourceScaleToPose(DriverPoseCS);
				bDriverPoseValid = true;
				ActiveGaspDbName = DriverAnim->GetActiveDatabaseName();
				ActiveGaspAnimName = DriverAnim->GetActiveAnimName();
			}
		}

		SampleFootGroundTraces(OwnerChar, ClampedDt);
	}
	else
	{
		GroundSpeed = 0.f;
		LocalForward = 0.f;
		LocalRight = 0.f;
		bIsFalling = false;
		bIsRolling = false;
		bIsSprinting = false;
		bIsAiming = false;
		bIsCombatAimActive = false;
		bIsInspecting = false;
		bIsReloading = false;
		bIsDead = false;
		bHasAimTargetCS = false;
		bFootHitL = false;
		bFootHitR = false;
	}

	SmoothedGroundSpeed = FMath::FInterpTo(SmoothedGroundSpeed, GroundSpeed, ClampedDt, 14.f);
	SmoothedLocalForward = FMath::FInterpTo(SmoothedLocalForward, LocalForward, ClampedDt, 14.f);
	SmoothedLocalRight = FMath::FInterpTo(SmoothedLocalRight, LocalRight, ClampedDt, 14.f);

	if (SmoothedGroundSpeed > 12.f)
	{
		float TargetAngle = FMath::RadiansToDegrees(FMath::Atan2(SmoothedLocalRight, SmoothedLocalForward));
		if (TargetAngle < 0.f)
		{
			TargetAngle += 360.f;
		}
		if (MoveWeight < 0.05f)
		{
			MoveAngleDeg360 = TargetAngle;
		}
		else
		{
			const float DeltaAng = FMath::FindDeltaAngleDegrees(MoveAngleDeg360, TargetAngle);
			MoveAngleDeg360 = FMath::Fmod(MoveAngleDeg360 + DeltaAng * FMath::Clamp(ClampedDt * 14.f, 0.f, 1.f) + 360.f, 360.f);
		}
	}

	const float TargetMoveWeight = FMath::SmoothStep(15.f, 150.f, SmoothedGroundSpeed);
	MoveWeight = FMath::FInterpTo(MoveWeight, TargetMoveWeight, ClampedDt, 12.f);

	const float TargetWalkRing = (bIsAiming && GroundSpeed < 360.f) ? 1.f : 0.f;
	WalkRingAlpha = FMath::FInterpTo(WalkRingAlpha, TargetWalkRing, ClampedDt, 10.f);

	const UAnimSequence* JogRing[8] = {
		SeqJogFwd, SeqJogFwdRight, SeqJogRight, SeqJogBwdRight,
		SeqJogBwd, SeqJogBwdLeft, SeqJogLeft, SeqJogFwdLeft
	};
	const UAnimSequence* WalkRing[4] = { SeqWalkFwd, SeqWalkRight, SeqWalkBwd, SeqWalkLeft };

	auto ComputeWeightedCycleLen = [&](const UAnimSequence* const* Ring, int32 Count) -> float
	{
		const float SectorDeg = 360.f / static_cast<float>(Count);
		const float Pos = FMath::Fmod(MoveAngleDeg360, 360.f) / SectorDeg;
		const int32 IdxA = FMath::FloorToInt(Pos) % Count;
		const int32 IdxB = (IdxA + 1) % Count;
		const float Blend = Pos - FMath::FloorToFloat(Pos);
		const float LenA = (Ring[IdxA] && Ring[IdxA]->GetPlayLength() > 0.1f) ? Ring[IdxA]->GetPlayLength() : 0.9f;
		const float LenB = (Ring[IdxB] && Ring[IdxB]->GetPlayLength() > 0.1f) ? Ring[IdxB]->GetPlayLength() : LenA;
		return FMath::Max(0.35f, FMath::Lerp(LenA, LenB, Blend));
	};

	const float JogCycleLen = ComputeWeightedCycleLen(JogRing, 8);
	const float WalkCycleLen = ComputeWeightedCycleLen(WalkRing, 4);
	const float EffectiveCycleLen = FMath::Lerp(JogCycleLen, WalkCycleLen, WalkRingAlpha);
	const float RefSpeed = FMath::Lerp(480.f, 260.f, WalkRingAlpha);
	LocomotionPlayRate = FMath::Clamp(SmoothedGroundSpeed / RefSpeed, 0.65f, 1.55f);

	IdleTime += ClampedDt;
	if (MoveWeight > 0.01f && !bIsFalling && !bIsRolling && !bIsDead)
	{
		LocomotionPhase = FMath::Fmod(LocomotionPhase + (ClampedDt * LocomotionPlayRate) / EffectiveCycleLen, 1.f);
	}

	// Procedural Lean
	float TargetLeanFwd = 0.f;
	float TargetLeanRight = 0.f;
	if (!bIsDead && !bIsRolling && !bIsFalling && ClampedDt > KINDA_SMALL_NUMBER)
	{
		const float AccelFwd = (LocalForward - PrevLocalForward) / ClampedDt;
		const float AccelRight = (LocalRight - PrevLocalRight) / ClampedDt;
		TargetLeanFwd = FMath::Clamp((SmoothedLocalForward / 850.f) * 6.5f + (AccelFwd / 2600.f) * 3.5f, -7.f, 9.5f);
		TargetLeanRight = FMath::Clamp((SmoothedLocalRight / 600.f) * 4.5f + (AccelRight / 2600.f) * 3.5f, -7.5f, 7.5f);
		if (bIsAiming)
		{
			TargetLeanFwd *= 0.55f;
			TargetLeanRight *= 0.65f;
		}
	}
	PrevLocalForward = LocalForward;
	PrevLocalRight = LocalRight;
	SmoothedLeanFwdDeg = FMath::FInterpTo(SmoothedLeanFwdDeg, TargetLeanFwd, ClampedDt, 8.f);
	SmoothedLeanRightDeg = FMath::FInterpTo(SmoothedLeanRightDeg, TargetLeanRight, ClampedDt, 8.f);

	// 宏状态机判定
	const bool bJustJumped = bIsFalling && !bWasFalling;
	const bool bJustLanded = !bIsFalling && bWasFalling;
	bWasFalling = bIsFalling;

	if (bJustJumped)
	{
		JumpStartTime = 0.f;
		FallLoopTime = 0.f;
	}
	if (bJustLanded && !bIsDead && !bIsRolling && SeqJumpLand)
	{
		JumpLandTime = 0.f;
	}
	else if (JumpLandTime >= 0.f)
	{
		JumpLandTime += ClampedDt;
		const float LandDur = SeqJumpLand ? FMath::Min(SeqJumpLand->GetPlayLength(), 0.28f) : 0.f;
		if (JumpLandTime >= LandDur || GroundSpeed > 180.f)
		{
			JumpLandTime = -1.f;
		}
	}

	if (bIsDead)
	{
		CurrentState = ELilyLocomotionState::Dead;
		DeathTime += ClampedDt;
	}
	else
	{
		DeathTime = 0.f;
		if (bIsRolling && SeqDash)
		{
			CurrentState = ELilyLocomotionState::Dash;
			RollTime += ClampedDt;
		}
		else
		{
			RollTime = 0.f;
			if (bIsFalling)
			{
				JumpStartTime += ClampedDt;
				FallLoopTime += ClampedDt;
				const float StartLen = SeqJumpStart ? SeqJumpStart->GetPlayLength() : 0.f;
				CurrentState = (SeqJumpStart && JumpStartTime < StartLen * 0.9f)
					? ELilyLocomotionState::JumpStart
					: ELilyLocomotionState::JumpFall;
			}
			else if (SeqJumpLand && JumpLandTime >= 0.f && JumpLandTime < 0.24f)
			{
				CurrentState = ELilyLocomotionState::JumpLand;
			}
			else
			{
				CurrentState = ELilyLocomotionState::Grounded;
			}
		}
	}

	const bool bUseGaspNow = bDriverPoseValid
		&& CurrentState != ELilyLocomotionState::Dash
		&& CurrentState != ELilyLocomotionState::Dead;
	bGaspPoseActive = bUseGaspNow;

	// 使用五次多项式惯性混合器处理宏状态或 GASP↔Fallback 切换
	if (CurrentState != PrevEvaluatedState || bGaspPoseActive != bPrevGaspPoseActive)
	{
		const float Duration = ResolveStateBlendDuration(PrevEvaluatedState, CurrentState);
		BaseInertializer.Request(Duration);
		PrevEvaluatedState = CurrentState;
		bPrevGaspPoseActive = bGaspPoseActive;
	}

	const bool bCanAimAndHold = !bIsDead && !bIsRolling;
	AimPitchWeight = FMath::FInterpTo(AimPitchWeight, bCanAimAndHold ? 1.f : 0.f, ClampedDt, 12.f);
	SmoothedAimPitch = FMath::FInterpTo(SmoothedAimPitch, TargetAimPitch, ClampedDt, 16.f);

	const bool bWantCombatAim = bCanAimAndHold && bIsCombatAimActive && !bIsReloading && !bIsInspecting && ReloadActionTime < 0.f;
	CombatAimAlpha = FMath::FInterpTo(CombatAimAlpha, bWantCombatAim ? 1.f : 0.f, ClampedDt, bWantCombatAim ? 18.f : 5.5f);
	AdsStanceAlpha = FMath::FInterpTo(AdsStanceAlpha, (bCanAimAndHold && bIsAiming) ? 1.f : 0.f, ClampedDt, 14.f);

	const bool bWantLeftHandIK = bHasWeaponSocket && bCanAimAndHold && !bIsReloading && !bIsInspecting && ReloadActionTime < 0.f;
	LeftHandIKAlpha = FMath::FInterpTo(LeftHandIKAlpha, bWantLeftHandIK ? 1.f : 0.f, ClampedDt, 12.f);

	RecoilKickBackCm = FMath::FInterpTo(RecoilKickBackCm, 0.f, ClampedDt, 20.f);
	RecoilKickPitchDeg = FMath::FInterpTo(RecoilKickPitchDeg, 0.f, ClampedDt, 18.f);

	AdvanceActionTimer(FireActionTime, SeqFire, ClampedDt);
	AdvanceActionTimer(ReloadActionTime, SeqReload, ClampedDt);
	AdvanceActionTimer(HitReactActionTime, SeqHitReact, ClampedDt);

	if (bPendingPhysicsReset)
	{
		bPendingPhysicsReset = false;
		BaseInertializer.Reset();
		if (bHairPhysicsReady) HairPhysicsNode.ResetDynamics(ETeleportType::ResetPhysics);
		if (bSkirtPhysicsReady) SkirtPhysicsNode.ResetDynamics(ETeleportType::ResetPhysics);
	}

	if (bHairPhysicsReady) HairPhysicsNode.PreUpdate(InAnimInstance);
	if (bSkirtPhysicsReady) SkirtPhysicsNode.PreUpdate(InAnimInstance);
}

void FZeroStrafeLilyAnimInstanceProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);

	const FAnimationUpdateContext UpdateCtx(this, DeltaSeconds);
	if (bHairPhysicsReady) HairPhysicsNode.UpdateInternal(UpdateCtx);
	if (bSkirtPhysicsReady) SkirtPhysicsNode.UpdateInternal(UpdateCtx);
}

void FZeroStrafeLilyAnimInstanceProxy::CacheBones()
{
	FAnimInstanceProxy::CacheBones();

	const FBoneContainer& BoneContainer = GetRequiredBones();
	if (!BoneContainer.IsValid())
	{
		return;
	}

	CompactToTargetBoneIndexMap.Reset();
	const TArray<FBoneIndexType>& RequiredBonesArray = BoneContainer.GetBoneIndicesArray();
	for (int32 CompactIdx = 0; CompactIdx < RequiredBonesArray.Num(); ++CompactIdx)
	{
		CompactToTargetBoneIndexMap.Emplace(CompactIdx, RequiredBonesArray[CompactIdx]);
	}

	CacheProceduralBones(BoneContainer);
	RebuildUpperBodyMask(BoneContainer);
	ConfigurePhysicsNodes(BoneContainer);
}

void FZeroStrafeLilyAnimInstanceProxy::CacheProceduralBones(const FBoneContainer& InBoneContainer)
{
	IdxPelvis = FindCompactBone(InBoneContainer, TEXT("腰"), TEXT("pelvis"));
	IdxSpine0 = FindCompactBone(InBoneContainer, TEXT("上半身"), TEXT("spine_01"));
	IdxSpine1 = FindCompactBone(InBoneContainer, TEXT("上半身2"), TEXT("spine_03"));
	IdxSpine2 = FindCompactBone(InBoneContainer, TEXT("上半身1"), TEXT("spine_05"));
	IdxHead = FindCompactBone(InBoneContainer, TEXT("頭"), TEXT("head"));
	HeadRestCS = FQuat::Identity;
	for (auto Index = IdxHead; Index.IsValid(); Index = InBoneContainer.GetParentBoneIndex(Index))
	{
		HeadRestCS = InBoneContainer.GetRefPoseTransform(Index).GetRotation() * HeadRestCS;
	}

	IdxClavicleR = FindCompactBone(InBoneContainer, TEXT("肩_R"), TEXT("clavicle_r"));
	IdxUpperArmR = FindCompactBone(InBoneContainer, TEXT("腕_R"), TEXT("upperarm_r"));
	IdxLowerArmR = FindCompactBone(InBoneContainer, TEXT("ひじ_R"), TEXT("lowerarm_r"));
	IdxHandR = FindCompactBone(InBoneContainer, TEXT("手首_R"), TEXT("hand_r"));

	IdxUpperArmL = FindCompactBone(InBoneContainer, TEXT("腕_L"), TEXT("upperarm_l"));
	IdxLowerArmL = FindCompactBone(InBoneContainer, TEXT("ひじ_L"), TEXT("lowerarm_l"));
	IdxHandL = FindCompactBone(InBoneContainer, TEXT("手首_L"), TEXT("hand_l"));

	IdxThighL = FindCompactBone(InBoneContainer, TEXT("足D_L"), TEXT("thigh_l"));
	IdxCalfL = FindCompactBone(InBoneContainer, TEXT("ひざD_L"), TEXT("calf_l"));
	IdxFootL = FindCompactBone(InBoneContainer, TEXT("足首D_L"), TEXT("foot_l"));

	IdxThighR = FindCompactBone(InBoneContainer, TEXT("足D_R"), TEXT("thigh_r"));
	IdxCalfR = FindCompactBone(InBoneContainer, TEXT("ひざD_R"), TEXT("calf_r"));
	IdxFootR = FindCompactBone(InBoneContainer, TEXT("足首D_R"), TEXT("foot_r"));

	bHasWeaponSocket = false;
	WeaponSocketRelTM = FTransform::Identity;
	if (const USkeleton* SkelAsset = InBoneContainer.GetSkeletonAsset())
	{
		if (const USkeletalMeshSocket* Socket = SkelAsset->FindSocket(TEXT("WeaponSocket")))
		{
			WeaponSocketRelTM = Socket->GetSocketLocalTransform();
			bHasWeaponSocket = true;
		}
	}
}

void FZeroStrafeLilyAnimInstanceProxy::ConfigurePhysicsNodes(const FBoneContainer& InBoneContainer)
{
	const USkeleton* SkelAsset = InBoneContainer.GetSkeletonAsset();
	if (!SkelAsset)
	{
		bHairPhysicsReady = false;
		bSkirtPhysicsReady = false;
		return;
	}

	if (ConfiguredSkeleton.Get() != SkelAsset)
	{
		ConfiguredSkeleton = SkelAsset;
		const FReferenceSkeleton& RefSkel = SkelAsset->GetReferenceSkeleton();
		const int32 NumBones = RefSkel.GetNum();

		TArray<FName> HairRoots;
		TArray<FName> SkirtRoots;
		for (int32 i = 0; i < NumBones; ++i)
		{
			const FName BoneName = RefSkel.GetBoneName(i);
			const FString BoneStr = BoneName.ToString();
			const int32 ParentIdx = RefSkel.GetParentIndex(i);
			const FString ParentStr = (ParentIdx != INDEX_NONE) ? RefSkel.GetBoneName(ParentIdx).ToString() : FString();

			if (IsHairBoneName(BoneStr) && !IsHairBoneName(ParentStr))
			{
				HairRoots.Add(BoneName);
			}
			else if (IsSkirtAnyBoneName(BoneStr) && !IsSkirtAnyBoneName(ParentStr))
			{
				SkirtRoots.Add(BoneName);
			}
		}

		ApplyDefaultHairPhysics(HairPhysicsNode);
		ApplyDefaultSkirtPhysics(SkirtPhysicsNode);
		PopulateHairBodyLimits(HairPhysicsNode, RefSkel);
		PopulateSkirtBodyLimits(SkirtPhysicsNode, RefSkel);
		bHairPhysicsReady = PopulateRootBones(HairPhysicsNode, HairRoots);
		bSkirtPhysicsReady = PopulateRootBones(SkirtPhysicsNode, SkirtRoots);

		UE_LOG(LogZeroStrafe, Log, TEXT("LilyAnimInstance configured KawaiiPhysics: hair_chains=%d skirt_chains=%d"),
			HairRoots.Num(), SkirtRoots.Num());
	}

	const FAnimationInitializeContext InitCtx(this);
	const FAnimationCacheBonesContext CacheCtx(this);
	if (bHairPhysicsReady)
	{
		HairPhysicsNode.Initialize_AnyThread(InitCtx);
		HairPhysicsNode.CacheBones_AnyThread(CacheCtx);
	}
	if (bSkirtPhysicsReady)
	{
		SkirtPhysicsNode.Initialize_AnyThread(InitCtx);
		SkirtPhysicsNode.CacheBones_AnyThread(CacheCtx);
	}
}

void FZeroStrafeLilyAnimInstanceProxy::RebuildUpperBodyMask(const FBoneContainer& InBoneContainer)
{
	const int32 NumCompactBones = InBoneContainer.GetCompactPoseNumBones();
	UpperBodyMask.Init(false, NumCompactBones);

	const FReferenceSkeleton& RefSkel = InBoneContainer.GetReferenceSkeleton();
	int32 SpineRootRefIdx = RefSkel.FindBoneIndex(TEXT("上半身"));
	if (SpineRootRefIdx == INDEX_NONE)
	{
		SpineRootRefIdx = RefSkel.FindBoneIndex(TEXT("spine_01"));
	}
	if (SpineRootRefIdx == INDEX_NONE)
	{
		return;
	}

	for (int32 CompactIdx = 0; CompactIdx < NumCompactBones; ++CompactIdx)
	{
		const int32 MeshIdx = InBoneContainer.MakeMeshPoseIndex(FCompactPoseBoneIndex(CompactIdx)).GetInt();
		for (int32 Cur = MeshIdx; Cur != INDEX_NONE; Cur = RefSkel.GetParentIndex(Cur))
		{
			if (Cur == SpineRootRefIdx)
			{
				UpperBodyMask[CompactIdx] = true;
				break;
			}
		}
	}
}

void FZeroStrafeLilyAnimInstanceProxy::EvaluateDirectionalRing(
	const UAnimSequence* const* Ring,
	int32 RingCount,
	float AngleDeg360,
	float Phase,
	FPoseContext& OutPose) const
{
	const float SectorDeg = 360.f / static_cast<float>(RingCount);
	const float Pos = FMath::Fmod(FMath::Max(0.f, AngleDeg360), 360.f) / SectorDeg;
	const int32 IdxA = FMath::FloorToInt(Pos) % RingCount;
	const int32 IdxB = (IdxA + 1) % RingCount;
	const float RawAlpha = Pos - FMath::FloorToFloat(Pos);
	const float SmoothAlpha = FMath::SmoothStep(0.f, 1.f, RawAlpha);

	const UAnimSequence* SeqA = Ring[IdxA] ? Ring[IdxA] : SeqIdleADS;
	const UAnimSequence* SeqB = Ring[IdxB] ? Ring[IdxB] : SeqA;

	const float LenA = (SeqA && SeqA->GetPlayLength() > KINDA_SMALL_NUMBER) ? SeqA->GetPlayLength() : 1.f;
	SampleSequencePose(SeqA, Phase * LenA, true, OutPose);

	if (SeqB && SeqB != SeqA && SmoothAlpha > KINDA_SMALL_NUMBER)
	{
		FPoseContext PoseB(OutPose);
		const float LenB = (SeqB && SeqB->GetPlayLength() > KINDA_SMALL_NUMBER) ? SeqB->GetPlayLength() : 1.f;
		SampleSequencePose(SeqB, Phase * LenB, true, PoseB);
		BlendLocalPoses(OutPose.Pose, PoseB.Pose, SmoothAlpha);
	}
}

void FZeroStrafeLilyAnimInstanceProxy::EvaluateGroundedPose(FPoseContext& OutPose) const
{
	if (MoveWeight <= KINDA_SMALL_NUMBER)
	{
		SampleSequencePose(SeqIdleADS, IdleTime, true, OutPose);
		return;
	}

	const UAnimSequence* JogRing[8] = {
		SeqJogFwd, SeqJogFwdRight, SeqJogRight, SeqJogBwdRight,
		SeqJogBwd, SeqJogBwdLeft, SeqJogLeft, SeqJogFwdLeft
	};
	const UAnimSequence* WalkRing[4] = { SeqWalkFwd, SeqWalkRight, SeqWalkBwd, SeqWalkLeft };

	if (WalkRingAlpha <= KINDA_SMALL_NUMBER)
	{
		EvaluateDirectionalRing(JogRing, 8, MoveAngleDeg360, LocomotionPhase, OutPose);
	}
	else if (WalkRingAlpha >= 1.f - KINDA_SMALL_NUMBER)
	{
		EvaluateDirectionalRing(WalkRing, 4, MoveAngleDeg360, LocomotionPhase, OutPose);
	}
	else
	{
		EvaluateDirectionalRing(JogRing, 8, MoveAngleDeg360, LocomotionPhase, OutPose);
		FPoseContext WalkPose(OutPose);
		EvaluateDirectionalRing(WalkRing, 4, MoveAngleDeg360, LocomotionPhase, WalkPose);
		BlendLocalPoses(OutPose.Pose, WalkPose.Pose, WalkRingAlpha);
	}

	if (MoveWeight < 1.f - KINDA_SMALL_NUMBER)
	{
		FPoseContext IdlePose(OutPose);
		SampleSequencePose(SeqIdleADS, IdleTime, true, IdlePose);
		BlendLocalPoses(IdlePose.Pose, OutPose.Pose, MoveWeight);
		OutPose.Pose.CopyBonesFrom(IdlePose.Pose);
	}
}

void FZeroStrafeLilyAnimInstanceProxy::EvaluateBaseStatePose(ELilyLocomotionState State, FPoseContext& OutPose) const
{
	switch (State)
	{
	case ELilyLocomotionState::Dead:
		SampleSequencePose(SeqDeath, DeathTime, false, OutPose);
		break;
	case ELilyLocomotionState::Dash:
		SampleSequencePose(SeqDash, RollTime, false, OutPose);
		break;
	case ELilyLocomotionState::JumpStart:
		SampleSequencePose(SeqJumpStart ? SeqJumpStart : SeqJumpFall, JumpStartTime, false, OutPose);
		break;
	case ELilyLocomotionState::JumpFall:
		SampleSequencePose(SeqJumpFall, FallLoopTime, true, OutPose);
		break;
	case ELilyLocomotionState::JumpLand:
		SampleSequencePose(SeqJumpLand ? SeqJumpLand : SeqIdleADS, FMath::Max(0.f, JumpLandTime), false, OutPose);
		break;
	case ELilyLocomotionState::Grounded:
	default:
		EvaluateGroundedPose(OutPose);
		break;
	}
}

bool FZeroStrafeLilyAnimInstanceProxy::EvaluateGaspRetargetedPose(ELilyLocomotionState State, FPoseContext& OutPose)
{
	if (!bGaspPoseActive || !RetargetProcessor.IsInitialized() || DriverPoseCS.IsEmpty() || CompactToTargetBoneIndexMap.IsEmpty())
	{
		return false;
	}

	// 1) 运行时重定向：UEFN_Mannequin (GASP Motion Matching) -> SK_Lily
	OutPose.ResetToRefPose();
	FRetargetRunParameters Params;
	Params.SourceGlobalPose = &DriverPoseCS;
	Params.DeltaTime = LastDeltaSeconds;
	Params.LOD = GetLODLevel();
	Params.QualityTier = 0;
	const TArray<FTransform>& RetargetedPose = RetargetProcessor.RunRetargeter(Params);
	if (RetargetedPose.IsEmpty())
	{
		return false;
	}

	FCSPose<FCompactPose> ComponentPose;
	ComponentPose.InitPose(OutPose.Pose);
	const FCompactPose& CompactPose = ComponentPose.GetPose();
	for (const TPair<int32, int32>& Pair : CompactToTargetBoneIndexMap)
	{
		const FCompactPoseBoneIndex CompactBoneIdx(Pair.Key);
		const int32 TargetBoneIdx = Pair.Value;
		if (CompactPose.IsValidIndex(CompactBoneIdx) && RetargetedPose.IsValidIndex(TargetBoneIdx))
		{
			FTransform SafeTM = RetargetedPose[TargetBoneIdx];
			SafeTM.SetScale3D(FVector::OneVector);
			ComponentPose.SetComponentSpaceTransform(CompactBoneIdx, SafeTM);
		}
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(ComponentPose, OutPose.Pose);

	// 严格保持全骨缩放为 1.0，防止重定向或父级变换引入异常缩放
	const int32 NumBones = OutPose.Pose.GetNumBones();
	for (int32 i = 0; i < NumBones; ++i)
	{
		OutPose.Pose[FCompactPoseBoneIndex(i)].SetScale3D(FVector::OneVector);
	}
	if (NumBones > 0)
	{
		// Lily 子骨使用根骨自身的参考轴，清零旋转会使整个骨架水平翻倒。
		const FCompactPoseBoneIndex Root(0);
		OutPose.Pose[Root] = OutPose.Pose.GetBoneContainer().GetRefPoseTransform(Root);
	}

	// 2) 上半身持枪分层。GASP 的骨盆俯仰会叠加到持枪姿势与程序前倾上。
	if (UpperBodyMask.Num() == NumBones)
	{
		FPoseContext HoldPose(OutPose);
		EvaluateBaseStatePose(State, HoldPose);
		for (int32 i = 0; i < NumBones; ++i)
		{
			if (!UpperBodyMask[i])
			{
				continue;
			}
			const FCompactPoseBoneIndex Idx(i);
			// 躯干保留适度 GASP 律动，避免蹲起过渡动作抬偏持枪仰角
			float HoldAlpha = 1.0f;
			if (Idx == IdxSpine0) HoldAlpha = 0.72f;
			else if (Idx == IdxSpine1) HoldAlpha = 0.85f;
			FTransform& Dst = OutPose.Pose[Idx];
			const FTransform& Src = HoldPose.Pose[Idx];
			Dst.SetTranslation(FMath::Lerp(Dst.GetTranslation(), Src.GetTranslation(), HoldAlpha));
			Dst.SetRotation(FQuat::FastLerp(Dst.GetRotation(), Src.GetRotation(), HoldAlpha).GetNormalized());
			Dst.SetScale3D(FVector::OneVector);
		}
		if (State == ELilyLocomotionState::Grounded && IdxPelvis.IsValid() && IdxHead.IsValid())
		{
			FCSPose<FCompactPose> Mixed;
			Mixed.InitPose(OutPose.Pose);
			FTransform Hip = Mixed.GetComponentSpaceTransform(IdxPelvis);
			const FVector Spine = Mixed.GetComponentSpaceTransform(IdxHead).GetLocation() - Hip.GetLocation();
			const double Pitch = FMath::Atan2(Spine.Y, Spine.Z);
			const double Excess = Pitch - FMath::Clamp(Pitch, -0.24, 0.18);
			Hip.SetRotation(FQuat(FVector::ForwardVector, Excess) * Hip.GetRotation());
			FVector Position = Hip.GetLocation();
			Position.Y = FMath::Lerp(Position.Y, -4., MoveWeight * .75);
			Position.Z = FMath::Lerp(Position.Z, 96., MoveWeight * .6);
			Hip.SetLocation(Position);
			OutPose.Pose[IdxPelvis] = Hip.GetRelativeTransform(Mixed.GetComponentSpaceTransform(OutPose.Pose.GetParentBoneIndex(IdxPelvis)));
		}
	}
	return true;
}

void FZeroStrafeLilyAnimInstanceProxy::EvaluateCurrentBasePose(FPoseContext& OutPose)
{
	if (!EvaluateGaspRetargetedPose(CurrentState, OutPose))
	{
		EvaluateBaseStatePose(CurrentState, OutPose);
	}
}

const UAnimSequence* FZeroStrafeLilyAnimInstanceProxy::SelectUpperBodyAction(float& OutTime, float& OutAlpha) const
{
	if (bIsDead || bIsRolling)
	{
		return nullptr;
	}
	if (SeqReload && ReloadActionTime >= 0.f)
	{
		OutTime = ReloadActionTime;
		OutAlpha = ComputeActionFadeWeight(ReloadActionTime, SeqReload->GetPlayLength());
		return SeqReload;
	}
	if (SeqHitReact && HitReactActionTime >= 0.f)
	{
		OutTime = HitReactActionTime;
		OutAlpha = ComputeActionFadeWeight(HitReactActionTime, SeqHitReact->GetPlayLength()) * 0.75f;
		return SeqHitReact;
	}
	if (SeqFire && FireActionTime >= 0.f)
	{
		OutTime = FireActionTime;
		OutAlpha = ComputeActionFadeWeight(FireActionTime, SeqFire->GetPlayLength()) * 0.85f;
		return SeqFire;
	}
	return nullptr;
}

void FZeroStrafeLilyAnimInstanceProxy::ApplyUpperBodyOverlay(FPoseContext& Output) const
{
	const FBoneContainer& BoneContainer = Output.Pose.GetBoneContainer();
	float ActionTime = 0.f;
	float ActionAlpha = 0.f;
	const UAnimSequence* ActionSeq = SelectUpperBodyAction(ActionTime, ActionAlpha);
	if (!ActionSeq || ActionAlpha <= KINDA_SMALL_NUMBER || UpperBodyMask.Num() != Output.Pose.GetNumBones())
	{
		return;
	}

	FCompactPose ActionPose;
	ActionPose.SetBoneContainer(&BoneContainer);
	FBlendedCurve ActionCurve;
	ActionCurve.InitFrom(BoneContainer);
	UE::Anim::FStackAttributeContainer ActionAttrs;
	FAnimationPoseData ActionPoseData(ActionPose, ActionCurve, ActionAttrs);
	ActionSeq->GetAnimationPose(ActionPoseData, FAnimExtractContext(static_cast<double>(ActionTime), false));

	const int32 NumBones = Output.Pose.GetNumBones();
	if (ActionSeq->IsValidAdditive())
	{
		const FTransform AdditiveIdentity(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);
		for (int32 i = 0; i < NumBones; ++i)
		{
			const FCompactPoseBoneIndex BoneIdx(i);
			if (!UpperBodyMask[i])
			{
				ActionPose[BoneIdx] = AdditiveIdentity;
			}
			else
			{
				ActionPose[BoneIdx].SetScale3D(FVector::ZeroVector);
			}
		}
		FAnimationPoseData BasePoseData(Output);
		FAnimationRuntime::AccumulateAdditivePose(BasePoseData, ActionPoseData, ActionAlpha, ActionSeq->GetAdditiveAnimType());
		Output.Pose.NormalizeRotations();
	}
	else
	{
		for (int32 i = 0; i < NumBones; ++i)
		{
			if (!UpperBodyMask[i])
			{
				continue;
			}
			const FCompactPoseBoneIndex BoneIdx(i);
			FTransform& Dst = Output.Pose[BoneIdx];
			const FTransform& Src = ActionPose[BoneIdx];
			Dst.SetTranslation(FMath::Lerp(Dst.GetTranslation(), Src.GetTranslation(), ActionAlpha));
			Dst.SetRotation(FQuat::FastLerp(Dst.GetRotation(), Src.GetRotation(), ActionAlpha).GetNormalized());
		}
	}
}

void FZeroStrafeLilyAnimInstanceProxy::ApplyProceduralAimAndStance(FPoseContext& Output) const
{
	if (bIsDead)
	{
		return;
	}

	FCSPose<FCompactPose> RefCSPose;
	RefCSPose.InitPose(Output.Pose);

	const float Stabilize = FMath::Max(AdsStanceAlpha, CombatAimAlpha * 0.65f);
	const float SwayScale = FMath::Lerp(1.f, 0.28f, Stabilize) * AimPitchWeight;
	const float BreathPitch = FMath::Sin(BreathClock * 2.15f) * 0.55f * SwayScale;
	const float BreathRoll = FMath::Cos(BreathClock * 1.40f) * 0.30f * SwayScale;
	const float StrideAngle = LocomotionPhase * 2.f * PI;
	const float MoveSwayYaw = FMath::Sin(StrideAngle) * 1.05f * MoveWeight * SwayScale;
	const float MoveSwayPitch = FMath::Cos(StrideAngle * 2.f) * 0.65f * MoveWeight * SwayScale;

	const float PitchBlend = FMath::Lerp(0.35f, 1.0f, CombatAimAlpha);
	const float EffAimPitch = SmoothedAimPitch * AimPitchWeight * PitchBlend;
	const float RecoilSpinePitch = RecoilKickPitchDeg * 0.30f;

	float CombatYawDeg = 0.f;
	if (CombatAimAlpha > KINDA_SMALL_NUMBER && bHasWeaponSocket && bHasAimTargetCS && IdxHandR.IsValid())
	{
		const FTransform InitWeaponCS = WeaponSocketRelTM * RefCSPose.GetComponentSpaceTransform(IdxHandR);
		const FVector InitMuzzlePos = InitWeaponCS.TransformPosition(MuzzleSocketLocalOffset);
		const FVector InitBarrelDir = InitWeaponCS.GetUnitAxis(EAxis::X);
		const FVector InitDesiredDir = AimTargetCS - InitMuzzlePos;
		if (InitBarrelDir.SizeSquared2D() > 1e-4f && InitDesiredDir.SizeSquared2D() > 100.f)
		{
			const float CurYaw = FMath::RadiansToDegrees(FMath::Atan2(-InitBarrelDir.X, InitBarrelDir.Y));
			const float DesYaw = FMath::RadiansToDegrees(FMath::Atan2(-InitDesiredDir.X, InitDesiredDir.Y));
			const float DeltaYaw = FMath::FindDeltaAngleDegrees(CurYaw, DesYaw);
			CombatYawDeg = FMath::Clamp(DeltaYaw, -55.f, 55.f) * CombatAimAlpha;
		}
	}

	FQuat SpineAccum = FQuat::Identity;
	{
		const FQuat DeltaSpine0 =
			MakeCSPitchUpQuat(EffAimPitch * 0.20f - SmoothedLeanFwdDeg * 0.40f) *
			MakeCSLeanRightQuat(SmoothedLeanRightDeg * 0.40f);
		ApplyCSChainDeltaRotation(Output.Pose, RefCSPose, IdxSpine0, DeltaSpine0.GetNormalized(), SpineAccum);
	}
	{
		const FQuat DeltaSpine1 =
			MakeCSPitchUpQuat(EffAimPitch * 0.30f - SmoothedLeanFwdDeg * 0.60f) *
			MakeCSLeanRightQuat(SmoothedLeanRightDeg * 0.60f) *
			MakeCSYawRightQuat(CombatYawDeg * 0.32f);
		ApplyCSChainDeltaRotation(Output.Pose, RefCSPose, IdxSpine1, DeltaSpine1.GetNormalized(), SpineAccum);
	}
	{
		const FQuat DeltaSpine2 =
			MakeCSPitchUpQuat(EffAimPitch * 0.25f + BreathPitch * 0.55f + MoveSwayPitch * 0.50f + RecoilSpinePitch) *
			MakeCSLeanRightQuat(BreathRoll * 0.50f) *
			MakeCSYawRightQuat(MoveSwayYaw * 0.45f + CombatYawDeg * 0.42f);
		ApplyCSChainDeltaRotation(Output.Pose, RefCSPose, IdxSpine2, DeltaSpine2.GetNormalized(), SpineAccum);
	}
	{
		FQuat HeadAccum = SpineAccum;
		FQuat DeltaHead = MakeCSPitchUpQuat(EffAimPitch * 0.25f);
		if (bGaspPoseActive && IdxHead.IsValid())
		{
			// 抵消持枪分层带给头部的侧倾，保留视线俯仰和部分原动作。
			const FQuat HeadCS = SpineAccum * RefCSPose.GetComponentSpaceTransform(IdxHead).GetRotation();
			const FQuat LookCS = MakeCSPitchUpQuat(EffAimPitch * .8f) * HeadRestCS;
			DeltaHead = FQuat::Slerp(DeltaHead, LookCS * HeadCS.Inverse(), .75f);
		}
		ApplyCSChainDeltaRotation(Output.Pose, RefCSPose, IdxHead, DeltaHead, HeadAccum);
	}

	if (AimPitchWeight > KINDA_SMALL_NUMBER && !bIsInspecting && ReloadActionTime < 0.f && IdxHandR.IsValid())
	{
		FCSPose<FCompactPose> PostSpineCS;
		PostSpineCS.InitPose(Output.Pose);

		FQuat RightArmAccum = FQuat::Identity;
		if (AdsStanceAlpha > KINDA_SMALL_NUMBER && IdxClavicleR.IsValid())
		{
			const FQuat ClavAds = MakeCSYawRightQuat(-2.0f * AdsStanceAlpha) * MakeCSPitchUpQuat(1.2f * AdsStanceAlpha);
			ApplyCSChainDeltaRotation(Output.Pose, PostSpineCS, IdxClavicleR, ClavAds.GetNormalized(), RightArmAccum);
		}

		FQuat UpperAimFix = FQuat::Identity;
		FQuat HandAimFix = FQuat::Identity;
		if (CombatAimAlpha > KINDA_SMALL_NUMBER && bHasWeaponSocket && bHasAimTargetCS)
		{
			const FTransform HandRCS = PostSpineCS.GetComponentSpaceTransform(IdxHandR);
			const FTransform WeaponCS = WeaponSocketRelTM * HandRCS;
			const FVector MuzzlePosCS = WeaponCS.TransformPosition(MuzzleSocketLocalOffset);
			const FVector CurrentBarrelDir = WeaponCS.GetUnitAxis(EAxis::X).GetSafeNormal();
			const FVector DesiredBarrelDir = (AimTargetCS - MuzzlePosCS).GetSafeNormal();
			if (!CurrentBarrelDir.IsNearlyZero() && !DesiredBarrelDir.IsNearlyZero())
			{
				const FQuat RawFix = FQuat::FindBetweenNormals(CurrentBarrelDir, DesiredBarrelDir);
				FVector Axis = FVector::UpVector;
				float AngleRad = 0.f;
				RawFix.ToAxisAndAngle(Axis, AngleRad);
				const float ClampedAngle = FMath::Min(AngleRad, FMath::DegreesToRadians(48.f)) * CombatAimAlpha;
				if (ClampedAngle > 1e-4f)
				{
					UpperAimFix = FQuat(Axis, ClampedAngle * 0.35f);
					HandAimFix = FQuat(Axis, ClampedAngle * 0.65f);
				}
			}
		}

		if (IdxUpperArmR.IsValid() && !UpperAimFix.Equals(FQuat::Identity, 1e-5f))
		{
			ApplyCSChainDeltaRotation(Output.Pose, PostSpineCS, IdxUpperArmR, UpperAimFix, RightArmAccum);
		}

		const float HandPitch = BreathPitch * 0.45f + MoveSwayPitch * 0.50f + RecoilKickPitchDeg * 0.70f;
		const float HandYaw = MoveSwayYaw * 0.55f;
		const float HandRoll = BreathRoll * 0.50f - 1.5f * AdsStanceAlpha;
		const FQuat HandFineDelta =
			MakeCSPitchUpQuat(HandPitch) *
			MakeCSYawRightQuat(HandYaw) *
			MakeCSLeanRightQuat(HandRoll);
		const FQuat TotalHandDelta = (HandFineDelta * HandAimFix).GetNormalized();
		ApplyCSChainDeltaRotation(Output.Pose, PostSpineCS, IdxHandR, TotalHandDelta, RightArmAccum);
	}
}

void FZeroStrafeLilyAnimInstanceProxy::ApplyFootIK(FComponentSpacePoseContext& CSPoseContext) const
{
	if (bIsFalling || bIsRolling || bIsDead || (!bFootHitL && !bFootHitR))
	{
		return;
	}
	const float PelvisDropZ = FMath::Clamp(FMath::Min(SmoothedFootOffsetZL, SmoothedFootOffsetZR), -22.f, 0.f);
	if (!bGaspPoseActive && FMath::Abs(PelvisDropZ) < 0.25f && FMath::Abs(SmoothedFootOffsetZL) < 0.25f && FMath::Abs(SmoothedFootOffsetZR) < 0.25f)
	{
		return;
	}

	if (IdxPelvis.IsValid() && FMath::Abs(PelvisDropZ) >= 0.25f)
	{
		FTransform PelvisCS = CSPoseContext.Pose.GetComponentSpaceTransform(IdxPelvis);
		PelvisCS.AddToTranslation(FVector(0.f, 0.f, PelvisDropZ));
		TArray<FBoneTransform> PelvisTransforms;
		PelvisTransforms.Emplace(IdxPelvis, PelvisCS);
		CSPoseContext.Pose.LocalBlendCSBoneTransforms(PelvisTransforms, 1.0f);
	}

	auto SolveLeg = [&](FCompactPoseBoneIndex ThighIdx, FCompactPoseBoneIndex CalfIdx, FCompactPoseBoneIndex FootIdx, float OffsetZ, const FVector& NormalCS)
	{
		if (!ThighIdx.IsValid() || !CalfIdx.IsValid() || !FootIdx.IsValid())
		{
			return;
		}
		FTransform Thigh = CSPoseContext.Pose.GetComponentSpaceTransform(ThighIdx);
		FTransform Calf = CSPoseContext.Pose.GetComponentSpaceTransform(CalfIdx);
		FTransform Foot = CSPoseContext.Pose.GetComponentSpaceTransform(FootIdx);
		FVector TargetLoc = Foot.GetLocation() + FVector(0.f, 0.f, OffsetZ - PelvisDropZ);

		// 限制拉伸在腿长 98% 以内
		const float UpperLen = (Calf.GetLocation() - Thigh.GetLocation()).Size();
		const float LowerLen = (Foot.GetLocation() - Calf.GetLocation()).Size();
		const float MaxReach = FMath::Max(1.f, (UpperLen + LowerLen) * 0.98f);
		if (bGaspPoseActive && CurrentState == ELilyLocomotionState::Grounded)
		{
			// 将长腿源骨架的摆脚高度压缩到持枪步态，保留离地相位和坡面高度。
			const double Floor = 10. + OffsetZ;
			TargetLoc.Z = Floor + 13. * FMath::Tanh(FMath::Max(0., TargetLoc.Z - Floor) / 30.);
			const FVector Stride = (TargetLoc - Thigh.GetLocation()).GetClampedToMaxSize2D(MaxReach * .46f);
			TargetLoc = Thigh.GetLocation() + Stride;
		}
		const FVector ToTarget = TargetLoc - Thigh.GetLocation();
		const float Dist = ToTarget.Size();
		if (Dist > MaxReach && Dist > KINDA_SMALL_NUMBER)
		{
			TargetLoc = Thigh.GetLocation() + (ToTarget / Dist) * MaxReach;
		}

		// 膝盖引导朝向角色前方（组件空间 +Y）
		const FVector JointTarget = (Thigh.GetLocation() + TargetLoc) * .5 + FVector(0.f, UpperLen, 0.f);
		AnimationCore::SolveTwoBoneIK(Thigh, Calf, Foot, JointTarget, TargetLoc, false, 1.0f, 1.0f);

		// 柔和对齐坡面法线（限幅 <= 25°）
		const FQuat SlopeRot = FQuat::FindBetweenNormals(FVector::UpVector, NormalCS);
		FVector Axis = FVector::UpVector;
		float AngleRad = 0.f;
		SlopeRot.ToAxisAndAngle(Axis, AngleRad);
		const float ClampedRad = FMath::Min(AngleRad, FMath::DegreesToRadians(25.f));
		if (ClampedRad > 1e-4f)
		{
			Foot.SetRotation((FQuat(Axis, ClampedRad) * Foot.GetRotation()).GetNormalized());
		}

		TArray<FBoneTransform> LegTransforms;
		LegTransforms.Reserve(3);
		LegTransforms.Emplace(ThighIdx, Thigh);
		LegTransforms.Emplace(CalfIdx, Calf);
		LegTransforms.Emplace(FootIdx, Foot);
		LegTransforms.Sort(FCompareBoneTransformIndex());
		CSPoseContext.Pose.LocalBlendCSBoneTransforms(LegTransforms, 1.0f);
	};

	SolveLeg(IdxThighL, IdxCalfL, IdxFootL, SmoothedFootOffsetZL, SmoothedFootNormalCSL);
	SolveLeg(IdxThighR, IdxCalfR, IdxFootR, SmoothedFootOffsetZR, SmoothedFootNormalCSR);
}

void FZeroStrafeLilyAnimInstanceProxy::ApplyArmIKAndPhysics(FPoseContext& Output)
{
	const FBoneContainer& BoneContainer = Output.Pose.GetBoneContainer();
	const USkeleton* SkelAsset = BoneContainer.GetSkeletonAsset();
	const bool bDoFootIK = !bIsFalling && !bIsRolling && !bIsDead && (bFootHitL || bFootHitR);
	const bool bDoRecoilIK = (RecoilKickBackCm > 0.02f) && !bIsDead && !bIsRolling && !bIsInspecting && ReloadActionTime < 0.f
		&& IdxUpperArmR.IsValid() && IdxLowerArmR.IsValid() && IdxHandR.IsValid();
	const bool bDoLeftHandIK = (LeftHandIKAlpha > 0.01f) && bHasWeaponSocket
		&& IdxUpperArmL.IsValid() && IdxLowerArmL.IsValid() && IdxHandL.IsValid() && IdxHandR.IsValid();
	const bool bEvalHair = bHairPhysicsReady && HairPhysicsNode.IsValidToEvaluate(SkelAsset, BoneContainer);
	const bool bEvalSkirt = bSkirtPhysicsReady && SkirtPhysicsNode.IsValidToEvaluate(SkelAsset, BoneContainer);

	if (!bDoFootIK && !bDoRecoilIK && !bDoLeftHandIK && !bEvalHair && !bEvalSkirt)
	{
		return;
	}

	FComponentSpacePoseContext CSPoseContext(this);
	CSPoseContext.Pose.InitPose(Output.Pose);

	// 1) 地面射线 Foot IK（腰部下沉 + 双腿贴地与坡面微倾）
	if (bDoFootIK)
	{
		ApplyFootIK(CSPoseContext);
	}

	// 2) 开火右臂短促后坐回退
	if (bDoRecoilIK)
	{
		FTransform UpperR = CSPoseContext.Pose.GetComponentSpaceTransform(IdxUpperArmR);
		FTransform LowerR = CSPoseContext.Pose.GetComponentSpaceTransform(IdxLowerArmR);
		FTransform HandR = CSPoseContext.Pose.GetComponentSpaceTransform(IdxHandR);
		const FTransform WeaponCS = bHasWeaponSocket ? (WeaponSocketRelTM * HandR) : HandR;
		const FVector MuzzleFwdCS = bHasWeaponSocket ? WeaponCS.GetUnitAxis(EAxis::X) : FVector(0.f, 1.f, 0.f);
		const FVector DesiredHandR = HandR.GetLocation() - MuzzleFwdCS * RecoilKickBackCm;
		const FVector JointTargetR = LowerR.GetLocation() + FVector(-6.f, -8.f, -12.f);

		AnimationCore::SolveTwoBoneIK(UpperR, LowerR, HandR, JointTargetR, DesiredHandR, false, 1.0f, 1.0f);

		TArray<FBoneTransform> RightTransforms;
		RightTransforms.Reserve(3);
		RightTransforms.Emplace(IdxUpperArmR, UpperR);
		RightTransforms.Emplace(IdxLowerArmR, LowerR);
		RightTransforms.Emplace(IdxHandR, HandR);
		RightTransforms.Sort(FCompareBoneTransformIndex());
		CSPoseContext.Pose.LocalBlendCSBoneTransforms(RightTransforms, 1.0f);
	}

	// 3) 左手护木 Two-Bone IK
	if (bDoLeftHandIK)
	{
		const FTransform HandRCS = CSPoseContext.Pose.GetComponentSpaceTransform(IdxHandR);
		const FTransform WeaponCS = WeaponSocketRelTM * HandRCS;
		FVector ForegripCS = WeaponCS.TransformPosition(ForegripSocketLocalOffset);

		FTransform UpperL = CSPoseContext.Pose.GetComponentSpaceTransform(IdxUpperArmL);
		FTransform LowerL = CSPoseContext.Pose.GetComponentSpaceTransform(IdxLowerArmL);
		FTransform HandL = CSPoseContext.Pose.GetComponentSpaceTransform(IdxHandL);

		const float UpperLen = (LowerL.GetLocation() - UpperL.GetLocation()).Size();
		const float LowerLen = (HandL.GetLocation() - LowerL.GetLocation()).Size();
		const float MaxReach = FMath::Max(1.f, (UpperLen + LowerLen) * 0.96f);
		const FVector ToTarget = ForegripCS - UpperL.GetLocation();
		const float TargetDist = ToTarget.Size();
		if (TargetDist > MaxReach && TargetDist > KINDA_SMALL_NUMBER)
		{
			ForegripCS = UpperL.GetLocation() + (ToTarget / TargetDist) * MaxReach;
		}

		const FVector JointTargetL = LowerL.GetLocation() + FVector(10.f, -4.f, -18.f);
		AnimationCore::SolveTwoBoneIK(UpperL, LowerL, HandL, JointTargetL, ForegripCS, false, 1.0f, 1.0f);

		TArray<FBoneTransform> LeftTransforms;
		LeftTransforms.Reserve(3);
		LeftTransforms.Emplace(IdxUpperArmL, UpperL);
		LeftTransforms.Emplace(IdxLowerArmL, LowerL);
		LeftTransforms.Emplace(IdxHandL, HandL);
		LeftTransforms.Sort(FCompareBoneTransformIndex());
		CSPoseContext.Pose.LocalBlendCSBoneTransforms(LeftTransforms, LeftHandIKAlpha);
	}

	// 4) KawaiiPhysics 头发与裙摆模拟
	if (bEvalHair)
	{
		TArray<FBoneTransform> HairTransforms;
		HairPhysicsNode.EvaluateSkeletalControl_AnyThread(CSPoseContext, HairTransforms);
		if (HairTransforms.Num() > 0)
		{
			CSPoseContext.Pose.LocalBlendCSBoneTransforms(HairTransforms, 1.0f);
		}
	}

	if (bEvalSkirt)
	{
		TArray<FBoneTransform> SkirtTransforms;
		SkirtPhysicsNode.EvaluateSkeletalControl_AnyThread(CSPoseContext, SkirtTransforms);
		if (SkirtTransforms.Num() > 0)
		{
			CSPoseContext.Pose.LocalBlendCSBoneTransforms(SkirtTransforms, 1.0f);
		}
	}

	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(CSPoseContext.Pose, Output.Pose);
}

bool FZeroStrafeLilyAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	const FBoneContainer& BoneContainer = Output.Pose.GetBoneContainer();
	if (!BoneContainer.IsValid())
	{
		Output.ResetToRefPose();
		return true;
	}

	// 评估基础姿态并应用速度连续五次多项式惯性混合
	EvaluateCurrentBasePose(Output);
	BaseInertializer.Apply(Output.Pose, LastDeltaSeconds);

	ApplyUpperBodyOverlay(Output);
	ApplyProceduralAimAndStance(Output);
	ApplyArmIKAndPhysics(Output);
	return true;
}

void FZeroStrafeLilyAnimInstanceProxy::TriggerFireAction()
{
	FireActionTime = 0.f;
	RecoilKickBackCm = FMath::Min(RecoilKickBackCm + 1.8f, 2.5f);
	RecoilKickPitchDeg = FMath::Min(RecoilKickPitchDeg + 3.0f, 5.5f);
}

void FZeroStrafeLilyAnimInstanceProxy::TriggerReloadAction()
{
	ReloadActionTime = 0.f;
}

void FZeroStrafeLilyAnimInstanceProxy::TriggerHitReactAction()
{
	HitReactActionTime = 0.f;
}

void FZeroStrafeLilyAnimInstanceProxy::TriggerRollAction()
{
	RollTime = 0.f;
	bPendingPhysicsReset = true;
}

/* ============================================================================
 *
 * 【第 2 层】UZeroStrafeLilyAnimInstance：资产加载、事件绑定与编辑器辅助
 *
 * ==========================================================================*/

UZeroStrafeLilyAnimInstance::UZeroStrafeLilyAnimInstance()
{
}

FAnimInstanceProxy* UZeroStrafeLilyAnimInstance::CreateAnimInstanceProxy()
{
	return &Proxy;
}

void UZeroStrafeLilyAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
	// Proxy 是类内值成员，随 UZeroStrafeLilyAnimInstance 自动析构。
}

void UZeroStrafeLilyAnimInstance::LoadDefaultAnimAssets()
{
	if (!RetargeterUEFNToLily)
	{
		RetargeterUEFNToLily = Cast<UIKRetargeter>(
			FSoftObjectPath(TEXT("/Game/ZeroStrafe/GASP/RTG_UEFNToLily.RTG_UEFNToLily")).TryLoad());
	}
	if (!DriverSourceMesh)
	{
		DriverSourceMesh = Cast<USkeletalMesh>(
			FSoftObjectPath(TEXT("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin.SKM_UEFN_Mannequin")).TryLoad());
	}
	if (!AnimIdleADS)     AnimIdleADS     = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Idle_ADS.Lily_MF_Rifle_Idle_ADS"));
	if (!AnimJogFwd)      AnimJogFwd      = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Fwd.Lily_MF_Rifle_Jog_Fwd"));
	if (!AnimJogBwd)      AnimJogBwd      = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Bwd.Lily_MF_Rifle_Jog_Bwd"));
	if (!AnimJogLeft)     AnimJogLeft     = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Left.Lily_MF_Rifle_Jog_Left"));
	if (!AnimJogRight)    AnimJogRight    = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Right.Lily_MF_Rifle_Jog_Right"));
	if (!AnimJogFwdLeft)  AnimJogFwdLeft  = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Fwd_Left.Lily_MF_Rifle_Jog_Fwd_Left"));
	if (!AnimJogFwdRight) AnimJogFwdRight = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Fwd_Right.Lily_MF_Rifle_Jog_Fwd_Right"));
	if (!AnimJogBwdLeft)  AnimJogBwdLeft  = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Bwd_Left.Lily_MF_Rifle_Jog_Bwd_Left"));
	if (!AnimJogBwdRight) AnimJogBwdRight = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Jog_Bwd_Right.Lily_MF_Rifle_Jog_Bwd_Right"));
	if (!AnimWalkFwd)     AnimWalkFwd     = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Walk_Fwd.Lily_MF_Rifle_Walk_Fwd"));
	if (!AnimWalkBwd)     AnimWalkBwd     = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Walk_Bwd.Lily_MF_Rifle_Walk_Bwd"));
	if (!AnimWalkLeft)    AnimWalkLeft    = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Walk_Left.Lily_MF_Rifle_Walk_Left"));
	if (!AnimWalkRight)   AnimWalkRight   = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Walk_Right.Lily_MF_Rifle_Walk_Right"));
	if (!AnimJumpStart)   AnimJumpStart   = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Rifle_Jump_Start.Lily_MM_Rifle_Jump_Start"));
	if (!AnimJumpFall)    AnimJumpFall    = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Rifle_Jump_Fall_Loop.Lily_MM_Rifle_Jump_Fall_Loop"));
	if (!AnimJumpLand)    AnimJumpLand    = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Rifle_Jump_Fall_Land.Lily_MM_Rifle_Jump_Fall_Land"));
	if (!AnimDash)        AnimDash        = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Dash.Lily_MM_Dash"));
	if (!AnimDeath)       AnimDeath       = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Death_Front_01.Lily_MM_Death_Front_01"));
	if (!AnimFire)        AnimFire        = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Rifle_Fire.Lily_MM_Rifle_Fire"));
	if (!AnimReload)      AnimReload      = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Rifle_Reload.Lily_MM_Rifle_Reload"));
	if (!AnimHitReact)    AnimHitReact    = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_HitReact_Front_Med_01.Lily_MM_HitReact_Front_Med_01"));
}

void UZeroStrafeLilyAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	LoadDefaultAnimAssets();
	BindOwnerEvents();
}

void UZeroStrafeLilyAnimInstance::NativeUninitializeAnimation()
{
	UnbindOwnerEvents();
	Super::NativeUninitializeAnimation();
}

void UZeroStrafeLilyAnimInstance::BindOwnerEvents()
{
	UnbindOwnerEvents();
	AZeroStrafeCharacter* OwnerChar = Cast<AZeroStrafeCharacter>(TryGetPawnOwner());
	if (!OwnerChar)
	{
		return;
	}
	BoundOwner = OwnerChar;
	OwnerChar->OnResetDynamicsRequested.AddDynamic(this, &UZeroStrafeLilyAnimInstance::HandleResetDynamics);
	OwnerChar->OnShot.AddDynamic(this, &UZeroStrafeLilyAnimInstance::HandleShot);
	OwnerChar->OnReloadStarted.AddDynamic(this, &UZeroStrafeLilyAnimInstance::HandleReloadStarted);
	OwnerChar->OnHitTaken.AddDynamic(this, &UZeroStrafeLilyAnimInstance::HandleHitTaken);
	OwnerChar->OnRollStarted.AddDynamic(this, &UZeroStrafeLilyAnimInstance::HandleRollStarted);
}

void UZeroStrafeLilyAnimInstance::UnbindOwnerEvents()
{
	if (AZeroStrafeCharacter* OwnerChar = BoundOwner.Get())
	{
		OwnerChar->OnResetDynamicsRequested.RemoveDynamic(this, &UZeroStrafeLilyAnimInstance::HandleResetDynamics);
		OwnerChar->OnShot.RemoveDynamic(this, &UZeroStrafeLilyAnimInstance::HandleShot);
		OwnerChar->OnReloadStarted.RemoveDynamic(this, &UZeroStrafeLilyAnimInstance::HandleReloadStarted);
		OwnerChar->OnHitTaken.RemoveDynamic(this, &UZeroStrafeLilyAnimInstance::HandleHitTaken);
		OwnerChar->OnRollStarted.RemoveDynamic(this, &UZeroStrafeLilyAnimInstance::HandleRollStarted);
	}
	BoundOwner.Reset();
}

void UZeroStrafeLilyAnimInstance::HandleResetDynamics()
{
	Proxy.RequestResetDynamics();
}

void UZeroStrafeLilyAnimInstance::HandleShot(const FHitResult& Hit, FName MuzzleTag, bool bHitEnemy)
{
	Proxy.TriggerFireAction();
}

void UZeroStrafeLilyAnimInstance::HandleReloadStarted()
{
	Proxy.TriggerReloadAction();
}

void UZeroStrafeLilyAnimInstance::HandleHitTaken(float AppliedDamage)
{
	Proxy.TriggerHitReactAction();
}

void UZeroStrafeLilyAnimInstance::HandleRollStarted()
{
	Proxy.TriggerRollAction();
}

#if WITH_EDITOR
bool UZeroStrafeLilyAnimInstance::EnsureWeaponSocketFromAnim(
	USkeleton* Skeleton,
	UAnimSequence* ReferenceAnim,
	FName SocketName,
	FName RightHandBone,
	FName LeftHandBone,
	FName PalmHintBone,
	float PalmOffsetCm)
{
	if (!Skeleton)
	{
		UE_LOG(LogZeroStrafe, Error, TEXT("EnsureWeaponSocketFromAnim: Skeleton is null"));
		return false;
	}

	const FReferenceSkeleton& RefSkel = Skeleton->GetReferenceSkeleton();
	const int32 RightIdx = RefSkel.FindBoneIndex(RightHandBone);
	if (RightIdx == INDEX_NONE)
	{
		UE_LOG(LogZeroStrafe, Error, TEXT("EnsureWeaponSocketFromAnim: RightHandBone '%s' not found"), *RightHandBone.ToString());
		return false;
	}

	const FTransform RightCS = ComputeAnimBoneCS(Skeleton, ReferenceAnim, RightIdx);

	FVector MuzzleDirCS = FVector(0.f, 1.f, 0.f);
	const int32 LeftIdx = RefSkel.FindBoneIndex(LeftHandBone);
	if (LeftIdx != INDEX_NONE)
	{
		const FTransform LeftCS = ComputeAnimBoneCS(Skeleton, ReferenceAnim, LeftIdx);
		const FVector Delta = LeftCS.GetLocation() - RightCS.GetLocation();
		if (Delta.SizeSquared() > 1.0f)
		{
			MuzzleDirCS = Delta.GetSafeNormal();
		}
	}

	const FQuat TargetRotCS = FRotationMatrix::MakeFromXZ(MuzzleDirCS, FVector::UpVector).ToQuat();
	const FQuat RelativeQuat = (RightCS.GetRotation().Inverse() * TargetRotCS).GetNormalized();

	FVector RelativeLoc = FVector::ZeroVector;
	int32 PalmIdx = RefSkel.FindBoneIndex(PalmHintBone);
	if (PalmIdx == INDEX_NONE)
	{
		PalmIdx = RefSkel.FindBoneIndex(TEXT("人指１_R"));
	}
	if (PalmIdx != INDEX_NONE && PalmOffsetCm > 0.f)
	{
		const FTransform PalmCS = ComputeAnimBoneCS(Skeleton, ReferenceAnim, PalmIdx);
		const FVector PalmDirCS = (PalmCS.GetLocation() - RightCS.GetLocation()).GetSafeNormal();
		if (!PalmDirCS.IsNearlyZero())
		{
			const FVector TargetPosCS = RightCS.GetLocation() + PalmDirCS * PalmOffsetCm;
			RelativeLoc = RightCS.InverseTransformPosition(TargetPosCS);
		}
	}

	Skeleton->Modify();
	USkeletalMeshSocket* Socket = Skeleton->FindSocket(SocketName);
	if (!Socket)
	{
		Socket = NewObject<USkeletalMeshSocket>(Skeleton, NAME_None, RF_Transactional);
		Skeleton->Sockets.Add(Socket);
	}

	Socket->Modify();
	Socket->SocketName = SocketName;
	Socket->BoneName = RightHandBone;
	Socket->RelativeLocation = RelativeLoc;
	Socket->RelativeRotation = RelativeQuat.Rotator();
	Socket->RelativeScale = FVector::OneVector;
	Skeleton->MarkPackageDirty();

	UE_LOG(LogZeroStrafe, Log,
		TEXT("EnsureWeaponSocketFromAnim: '%s' on '%s' Loc=(%.2f,%.2f,%.2f) Rot=(P=%.2f,Y=%.2f,R=%.2f)"),
		*SocketName.ToString(), *RightHandBone.ToString(),
		Socket->RelativeLocation.X, Socket->RelativeLocation.Y, Socket->RelativeLocation.Z,
		Socket->RelativeRotation.Pitch, Socket->RelativeRotation.Yaw, Socket->RelativeRotation.Roll);
	return true;
}
#endif
