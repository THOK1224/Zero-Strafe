/**
 *******************************************************************************
 * @file  ZeroStrafeLilyAnimInstance.cpp
 * @brief 主角 Lily 原生动画实例、KawaiiPhysics 驱动与 WeaponSocket 自动装配实现。
 *******************************************************************************
 */
#include "ZeroStrafeLilyAnimInstance.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMeshSocket.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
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
		Node.PhysicsSettings.Damping = 0.16f;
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
		// スカート 20 链每段已约 3 cm（小于碰撞半径 3.5 cm），无需额外 BoneSubdivisionCount
		Node.TargetFramerate = 60;
		Node.TeleportDistanceThreshold = 150.0f;
		Node.TeleportRotationThreshold = 60.0f;
		Node.PhysicsSettings.Damping = 0.18f;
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
		// 頭/首/上半身1/上半身2 均沿局部 -Y 向上延伸，球心按骨段中心微调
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
		// 足D_L / 足D_R 沿局部 +Y 向下延伸约 41 cm；FCapsuleLimit 沿局部 Z 轴拉伸，绕 X 旋 90° 对齐 +Y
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
 * 【第 1 层】FZeroStrafeLilyAnimInstanceProxy：动画求值与 KawaiiPhysics 驱动
 *
 * ==========================================================================*/

void FZeroStrafeLilyAnimInstanceProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);
	ApplyDefaultHairPhysics(HairPhysicsNode);
	ApplyDefaultSkirtPhysics(SkirtPhysicsNode);
	HairPhysicsNode.OnInitializeAnimInstance(this, InAnimInstance);
	SkirtPhysicsNode.OnInitializeAnimInstance(this, InAnimInstance);
}

void FZeroStrafeLilyAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	const UZeroStrafeLilyAnimInstance* LilyAnim = Cast<UZeroStrafeLilyAnimInstance>(InAnimInstance);
	if (LilyAnim)
	{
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
		SeqJumpFall = LilyAnim->AnimJumpFall.Get();
		SeqDash = LilyAnim->AnimDash.Get();
		SeqDeath = LilyAnim->AnimDeath.Get();
		SeqFire = LilyAnim->AnimFire.Get();
		SeqReload = LilyAnim->AnimReload.Get();
		SeqHitReact = LilyAnim->AnimHitReact.Get();
	}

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
		bIsAiming = OwnerChar->IsAiming();
		bIsDead = OwnerChar->GetHealth() <= 0.f;
	}
	else
	{
		GroundSpeed = 0.f;
		LocalForward = 0.f;
		LocalRight = 0.f;
		bIsFalling = false;
		bIsRolling = false;
		bIsAiming = false;
		bIsDead = false;
	}

	const float ClampedDt = FMath::Clamp(DeltaSeconds, 0.f, 0.1f);
	BaseLoopTime += ClampedDt;
	if (bIsRolling)
	{
		RollTime += ClampedDt;
	}
	else
	{
		RollTime = 0.f;
	}
	if (bIsDead)
	{
		DeathTime += ClampedDt;
	}
	else
	{
		DeathTime = 0.f;
	}

	AdvanceActionTimer(FireActionTime, SeqFire, ClampedDt);
	AdvanceActionTimer(ReloadActionTime, SeqReload, ClampedDt);
	AdvanceActionTimer(HitReactActionTime, SeqHitReact, ClampedDt);

	if (bPendingPhysicsReset)
	{
		bPendingPhysicsReset = false;
		if (bHairPhysicsReady)
		{
			HairPhysicsNode.ResetDynamics(ETeleportType::ResetPhysics);
		}
		if (bSkirtPhysicsReady)
		{
			SkirtPhysicsNode.ResetDynamics(ETeleportType::ResetPhysics);
		}
	}

	if (bHairPhysicsReady)
	{
		HairPhysicsNode.PreUpdate(InAnimInstance);
	}
	if (bSkirtPhysicsReady)
	{
		SkirtPhysicsNode.PreUpdate(InAnimInstance);
	}
}

void FZeroStrafeLilyAnimInstanceProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);

	const FAnimationUpdateContext UpdateCtx(this, DeltaSeconds);
	if (bHairPhysicsReady)
	{
		HairPhysicsNode.UpdateInternal(UpdateCtx);
	}
	if (bSkirtPhysicsReady)
	{
		SkirtPhysicsNode.UpdateInternal(UpdateCtx);
	}
}

void FZeroStrafeLilyAnimInstanceProxy::CacheBones()
{
	FAnimInstanceProxy::CacheBones();

	const FBoneContainer& BoneContainer = GetRequiredBones();
	if (!BoneContainer.IsValid())
	{
		return;
	}
	RebuildUpperBodyMask(BoneContainer);
	ConfigurePhysicsNodes(BoneContainer);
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

const UAnimSequence* FZeroStrafeLilyAnimInstanceProxy::SelectBaseSequence(bool& bOutLoop, float& OutTime) const
{
	if (bIsDead && SeqDeath)
	{
		bOutLoop = false;
		OutTime = FMath::Min(DeathTime, SeqDeath->GetPlayLength());
		return SeqDeath;
	}
	if (bIsRolling && SeqDash)
	{
		bOutLoop = false;
		OutTime = FMath::Min(RollTime, SeqDash->GetPlayLength());
		return SeqDash;
	}
	if (bIsFalling && SeqJumpFall)
	{
		bOutLoop = true;
		OutTime = BaseLoopTime;
		return SeqJumpFall;
	}

	if (GroundSpeed > 15.f)
	{
		bOutLoop = true;
		OutTime = BaseLoopTime;

		// 依据角色局部前后/左右速度选择 8 向跑动或 4 向瞄准行走
		const float AngleDeg = FMath::RadiansToDegrees(FMath::Atan2(LocalRight, LocalForward));
		if (bIsAiming && GroundSpeed < 360.f)
		{
			if (AngleDeg >= -45.f && AngleDeg <= 45.f && SeqWalkFwd) return SeqWalkFwd;
			if (AngleDeg > 45.f && AngleDeg < 135.f && SeqWalkRight) return SeqWalkRight;
			if (AngleDeg < -45.f && AngleDeg > -135.f && SeqWalkLeft) return SeqWalkLeft;
			if (SeqWalkBwd) return SeqWalkBwd;
		}

		if (AngleDeg >= -22.5f && AngleDeg < 22.5f && SeqJogFwd) return SeqJogFwd;
		if (AngleDeg >= 22.5f && AngleDeg < 67.5f && SeqJogFwdRight) return SeqJogFwdRight;
		if (AngleDeg >= 67.5f && AngleDeg < 112.5f && SeqJogRight) return SeqJogRight;
		if (AngleDeg >= 112.5f && AngleDeg < 157.5f && SeqJogBwdRight) return SeqJogBwdRight;
		if (AngleDeg >= -67.5f && AngleDeg < -22.5f && SeqJogFwdLeft) return SeqJogFwdLeft;
		if (AngleDeg >= -112.5f && AngleDeg < -67.5f && SeqJogLeft) return SeqJogLeft;
		if (AngleDeg >= -157.5f && AngleDeg < -112.5f && SeqJogBwdLeft) return SeqJogBwdLeft;
		if (SeqJogBwd) return SeqJogBwd;
	}

	bOutLoop = true;
	OutTime = BaseLoopTime;
	return SeqIdleADS;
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

bool FZeroStrafeLilyAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	const FBoneContainer& BoneContainer = Output.Pose.GetBoneContainer();
	if (!BoneContainer.IsValid())
	{
		Output.ResetToRefPose();
		return true;
	}

	bool bLoop = true;
	float EvalTime = 0.f;
	const UAnimSequence* BaseSeq = SelectBaseSequence(bLoop, EvalTime);
	if (BaseSeq && BaseSeq->GetPlayLength() > KINDA_SMALL_NUMBER)
	{
		const float PlayLen = BaseSeq->GetPlayLength();
		const float SampleTime = bLoop ? FMath::Fmod(EvalTime, PlayLen) : FMath::Clamp(EvalTime, 0.f, PlayLen);
		FAnimationPoseData PoseData(Output);
		BaseSeq->GetAnimationPose(PoseData, FAnimExtractContext(static_cast<double>(SampleTime), false));
	}
	else
	{
		Output.ResetToRefPose();
	}

	// 上半身动作叠加（换弹 / 受击 / 开火）
	// 重要：Lily_MM_Rifle_Fire 与 Lily_MM_HitReact_Front_Med_01 是 Additive 增量动画（未变化缩放增量为 0），
	// 必须走 FAnimationRuntime::AccumulateAdditivePose，禁止直接与基础姿态做 Scale 线性插值，否则上半身会坍缩归零。
	float ActionTime = 0.f;
	float ActionAlpha = 0.f;
	if (const UAnimSequence* ActionSeq = SelectUpperBodyAction(ActionTime, ActionAlpha))
	{
		if (ActionAlpha > KINDA_SMALL_NUMBER && UpperBodyMask.Num() == Output.Pose.GetNumBones())
		{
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
						// 增量动画不改动骨骼缩放，防止异常缩放分量传递到武器挂点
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
					// 绝对姿态动作叠加（如换弹）保持基础姿态骨骼缩放，防止单帧零缩放污染骨骼链
				}
			}
		}
	}

	// KawaiiPhysics 头发与裙摆模拟
	const USkeleton* SkelAsset = BoneContainer.GetSkeletonAsset();
	const bool bEvalHair = bHairPhysicsReady && HairPhysicsNode.IsValidToEvaluate(SkelAsset, BoneContainer);
	const bool bEvalSkirt = bSkirtPhysicsReady && SkirtPhysicsNode.IsValidToEvaluate(SkelAsset, BoneContainer);
	if (bEvalHair || bEvalSkirt)
	{
		FComponentSpacePoseContext CSPoseContext(this);
		CSPoseContext.Pose.InitPose(Output.Pose);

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

	return true;
}

void FZeroStrafeLilyAnimInstanceProxy::TriggerFireAction()
{
	FireActionTime = 0.f;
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
	if (!AnimJumpFall)    AnimJumpFall    = LoadLilyAnim(TEXT("/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MM_Rifle_Jump_Fall_Loop.Lily_MM_Rifle_Jump_Fall_Loop"));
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

	// 目标插槽在组件空间下：+X 对准枪口方向，+Z 尽量竖直向上
	const FQuat TargetRotCS = FRotationMatrix::MakeFromXZ(MuzzleDirCS, FVector::UpVector).ToQuat();
	const FQuat RelativeQuat = (RightCS.GetRotation().Inverse() * TargetRotCS).GetNormalized();

	// 将插槽原点向右手掌心方向微调，使步枪握把贴合手掌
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
