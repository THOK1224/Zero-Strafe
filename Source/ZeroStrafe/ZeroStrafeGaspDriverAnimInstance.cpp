/**
 *******************************************************************************
 * @file  ZeroStrafeGaspDriverAnimInstance.cpp
 * @brief GASP Motion Matching 驱动层原生动画实例实现（直接调用 PoseSearch C++ API）。
 *******************************************************************************
 */
#include "ZeroStrafeGaspDriverAnimInstance.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "Animation/AnimationAsset.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimSequenceBase.h"
#include "Animation/BlendSpace.h"
#include "Animation/MirrorDataTable.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "IObjectChooser.h"
#include "PoseSearch/PoseSearchContext.h"
#include "PoseSearch/PoseSearchDatabase.h"
#include "PoseSearch/PoseSearchDerivedData.h"
#include "PoseSearch/PoseSearchSchema.h"

namespace
{
	constexpr const TCHAR* GaspDbPaths[16] = {
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Dense/PSD_Dense_Stand_Idles.PSD_Dense_Stand_Idles"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_TurnInPlace.PSD_Extreme_Sparse_Stand_TurnInPlace"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Walk_Starts.PSD_Extreme_Sparse_Stand_Walk_Starts"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Walk_Loops.PSD_Extreme_Sparse_Stand_Walk_Loops"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Walk_Pivots.PSD_Sparse_Stand_Walk_Pivots"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Walk_Stops.PSD_Sparse_Stand_Walk_Stops"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Run_Starts.PSD_Extreme_Sparse_Stand_Run_Starts"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Run_Loops.PSD_Extreme_Sparse_Stand_Run_Loops"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Run_Pivots.PSD_Sparse_Stand_Run_Pivots"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Run_Stops.PSD_Sparse_Stand_Run_Stops"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Sprint_Starts.PSD_Extreme_Sparse_Stand_Sprint_Starts"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Sprint_Loops.PSD_Extreme_Sparse_Stand_Sprint_Loops"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Sprint_Pivots.PSD_Sparse_Stand_Sprint_Pivots"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Sprint_Stops.PSD_Sparse_Stand_Sprint_Stops"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Jumps.PSD_Extreme_Sparse_Jumps"),
		TEXT("/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Idle_Lands.PSD_Extreme_Sparse_Stand_Idle_Lands"),
	};

	const UPoseSearchDatabase* LoadGaspDb(const TCHAR* AssetPath)
	{
		return Cast<UPoseSearchDatabase>(FSoftObjectPath(AssetPath).TryLoad());
	}

	void AddDbIfValid(TArray<const UPoseSearchDatabase*>& Out, const UPoseSearchDatabase* Db)
	{
		if (Db)
		{
			Out.Add(Db);
		}
	}

	float GetReferenceGaitSpeed(EGaspLocomotionTag Tag)
	{
		switch (Tag)
		{
		case EGaspLocomotionTag::WalkStart:
		case EGaspLocomotionTag::WalkLoop:
		case EGaspLocomotionTag::WalkPivot:
		case EGaspLocomotionTag::WalkStop:
			return 240.f;
		case EGaspLocomotionTag::SprintStart:
		case EGaspLocomotionTag::SprintLoop:
		case EGaspLocomotionTag::SprintPivot:
		case EGaspLocomotionTag::SprintStop:
			return 720.f;
		default:
			return 480.f;
		}
	}

	float GetAnimAssetLength(const UAnimationAsset* Asset)
	{
		if (const UAnimSequenceBase* Seq = Cast<UAnimSequenceBase>(Asset))
		{
			return Seq->GetPlayLength();
		}
		return 1.f;
	}
}

/* ============================================================================
 *
 * 【第 1 层】FZeroStrafeGaspDriverAnimInstanceProxy：PoseSearch + Warping
 *
 * ==========================================================================*/

void FZeroStrafeGaspDriverAnimInstanceProxy::SetupWarpingNodes()
{
	OrientationWarpingNode.Mode = EWarpingEvaluationMode::Manual;
	OrientationWarpingNode.RotationAxis = EAxis::Z;
	OrientationWarpingNode.DistributedBoneOrientationAlpha = 0.5f;
	OrientationWarpingNode.RotationInterpSpeed = 12.f;
	OrientationWarpingNode.SpineBones.Reset();
	for (const TCHAR* BoneName : { TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03") })
	{
		FBoneReference Ref;
		Ref.BoneName = FName(BoneName);
		OrientationWarpingNode.SpineBones.Add(Ref);
	}
	OrientationWarpingNode.IKFootRootBone.BoneName = TEXT("ik_foot_root");
	OrientationWarpingNode.IKFootBones.Reset();
	for (const TCHAR* FootName : { TEXT("ik_foot_l"), TEXT("ik_foot_r") })
	{
		FBoneReference Ref;
		Ref.BoneName = FName(FootName);
		OrientationWarpingNode.IKFootBones.Add(Ref);
	}

	StrideWarpingNode.Mode = EWarpingEvaluationMode::Manual;
	StrideWarpingNode.bDisableIfMissingRootMotion = false;
	StrideWarpingNode.PelvisBone.BoneName = TEXT("pelvis");
	StrideWarpingNode.IKFootRootBone.BoneName = TEXT("ik_foot_root");
	StrideWarpingNode.FootDefinitions.Reset();
	auto AddFootDef = [](TArray<FStrideWarpingFootDefinition>& Out, const TCHAR* IK, const TCHAR* FK, const TCHAR* Thigh)
	{
		FStrideWarpingFootDefinition Def;
		Def.IKFootBone.BoneName = FName(IK);
		Def.FKFootBone.BoneName = FName(FK);
		Def.ThighBone.BoneName = FName(Thigh);
		Out.Add(Def);
	};
	AddFootDef(StrideWarpingNode.FootDefinitions, TEXT("ik_foot_l"), TEXT("foot_l"), TEXT("thigh_l"));
	AddFootDef(StrideWarpingNode.FootDefinitions, TEXT("ik_foot_r"), TEXT("foot_r"), TEXT("thigh_r"));

	TrajectoryData.RotateTowardsMovementSpeed = 12.f;
	TrajectoryData.MaxControllerYawRate = 120.f;
	TrajectoryData.BendVelocityTowardsAcceleration = 0.25f;
}

void FZeroStrafeGaspDriverAnimInstanceProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);
	SetupWarpingNodes();
	PoseHistory.Initialize_AnyThread(16, 0.04f);
	bNeedHistoryReset = true;
	bNeedHistoryCacheBones = true;
	Inertializer.Reset();

	const FAnimationInitializeContext InitCtx(this);
	OrientationWarpingNode.Initialize_AnyThread(InitCtx);
	StrideWarpingNode.Initialize_AnyThread(InitCtx);
}

void FZeroStrafeGaspDriverAnimInstanceProxy::CacheBones()
{
	FAnimInstanceProxy::CacheBones();
	const FBoneContainer& BoneContainer = GetRequiredBones();
	if (!BoneContainer.IsValid())
	{
		return;
	}

	bNeedHistoryCacheBones = true;
	RequiredHistoryBones.Reset();

	const FAnimationCacheBonesContext CacheCtx(this);
	OrientationWarpingNode.CacheBones_AnyThread(CacheCtx);
	StrideWarpingNode.CacheBones_AnyThread(CacheCtx);

	const USkeleton* SkelAsset = BoneContainer.GetSkeletonAsset();
	bWarpingConfigured = SkelAsset
		&& OrientationWarpingNode.IsValidToEvaluate(SkelAsset, BoneContainer)
		&& StrideWarpingNode.IsValidToEvaluate(SkelAsset, BoneContainer);
}

void FZeroStrafeGaspDriverAnimInstanceProxy::GatherDatabasesForTag(EGaspLocomotionTag Tag, TArray<const UPoseSearchDatabase*>& OutDatabases) const
{
	OutDatabases.Reset();
	switch (Tag)
	{
	case EGaspLocomotionTag::Idle:
		AddDbIfValid(OutDatabases, DbStandIdles);
		break;
	case EGaspLocomotionTag::TurnInPlace:
		AddDbIfValid(OutDatabases, DbStandTurnInPlace);
		AddDbIfValid(OutDatabases, DbStandIdles);
		break;
	case EGaspLocomotionTag::WalkStart:
		AddDbIfValid(OutDatabases, DbWalkStarts);
		AddDbIfValid(OutDatabases, DbWalkLoops);
		break;
	case EGaspLocomotionTag::WalkLoop:
		AddDbIfValid(OutDatabases, DbWalkLoops);
		break;
	case EGaspLocomotionTag::WalkPivot:
		AddDbIfValid(OutDatabases, DbWalkPivots);
		AddDbIfValid(OutDatabases, DbWalkLoops);
		break;
	case EGaspLocomotionTag::WalkStop:
		AddDbIfValid(OutDatabases, DbWalkStops);
		AddDbIfValid(OutDatabases, DbStandIdles);
		break;
	case EGaspLocomotionTag::RunStart:
		AddDbIfValid(OutDatabases, DbRunStarts);
		AddDbIfValid(OutDatabases, DbRunLoops);
		break;
	case EGaspLocomotionTag::RunLoop:
		AddDbIfValid(OutDatabases, DbRunLoops);
		break;
	case EGaspLocomotionTag::RunPivot:
		AddDbIfValid(OutDatabases, DbRunPivots);
		AddDbIfValid(OutDatabases, DbRunLoops);
		break;
	case EGaspLocomotionTag::RunStop:
		AddDbIfValid(OutDatabases, DbRunStops);
		AddDbIfValid(OutDatabases, DbStandIdles);
		break;
	case EGaspLocomotionTag::SprintStart:
		AddDbIfValid(OutDatabases, DbSprintStarts);
		AddDbIfValid(OutDatabases, DbSprintLoops);
		break;
	case EGaspLocomotionTag::SprintLoop:
		AddDbIfValid(OutDatabases, DbSprintLoops);
		break;
	case EGaspLocomotionTag::SprintPivot:
		AddDbIfValid(OutDatabases, DbSprintPivots);
		AddDbIfValid(OutDatabases, DbSprintLoops);
		break;
	case EGaspLocomotionTag::SprintStop:
		AddDbIfValid(OutDatabases, DbSprintStops);
		AddDbIfValid(OutDatabases, DbStandIdles);
		break;
	case EGaspLocomotionTag::Jump:
		AddDbIfValid(OutDatabases, DbJumps);
		break;
	case EGaspLocomotionTag::Land:
		AddDbIfValid(OutDatabases, DbIdleLands);
		AddDbIfValid(OutDatabases, DbStandIdles);
		break;
	}
	if (OutDatabases.IsEmpty())
	{
		AddDbIfValid(OutDatabases, DbStandIdles);
	}
}

EGaspLocomotionTag FZeroStrafeGaspDriverAnimInstanceProxy::SelectLocomotionTag(float DeltaSeconds)
{
	const bool bJustLanded = !bIsFalling && bWasFalling;
	bWasFalling = bIsFalling;
	if (bJustLanded)
	{
		LandTimer = 0.25f;
	}
	else if (LandTimer >= 0.f)
	{
		LandTimer -= DeltaSeconds;
	}

	if (bIsFalling)
	{
		return EGaspLocomotionTag::Jump;
	}
	if (LandTimer > 0.f && GroundSpeed < 120.f)
	{
		return EGaspLocomotionTag::Land;
	}

	const float YawRateDeg = DeltaSeconds > KINDA_SMALL_NUMBER
		? FMath::Abs(FMath::FindDeltaAngleDegrees(PrevActorYaw, ActorYaw)) / DeltaSeconds
		: 0.f;
	PrevActorYaw = ActorYaw;

	const float AccelMag = Accel2D.Size();
	const bool bHasMoveIntent = AccelMag > 50.f;
	const float VelAccelDot = (GroundSpeed > 25.f && AccelMag > 25.f)
		? FVector::DotProduct(Velocity2D.GetSafeNormal(), Accel2D.GetSafeNormal())
		: 1.f;
	const bool bIsPivoting = bHasMoveIntent && GroundSpeed > 180.f && VelAccelDot < -0.35f;
	const bool bIsStarting = bHasMoveIntent && GroundSpeed < 160.f;
	const bool bIsStopping = !bHasMoveIntent && GroundSpeed > 60.f && PrevGroundSpeed >= GroundSpeed - 20.f;

	if (GroundSpeed < 20.f && !bHasMoveIntent)
	{
		return (YawRateDeg > 40.f) ? EGaspLocomotionTag::TurnInPlace : EGaspLocomotionTag::Idle;
	}

	const bool bUseSprint = bIsSprinting && !bIsAiming && GroundSpeed > 560.f;
	const bool bUseWalk = bIsAiming || (!bIsSprinting && GroundSpeed < 340.f && AccelMag < 1800.f);

	if (bUseSprint)
	{
		if (bIsPivoting) return EGaspLocomotionTag::SprintPivot;
		if (bIsStopping) return EGaspLocomotionTag::SprintStop;
		if (bIsStarting) return EGaspLocomotionTag::SprintStart;
		return EGaspLocomotionTag::SprintLoop;
	}
	if (bUseWalk)
	{
		if (bIsPivoting) return EGaspLocomotionTag::WalkPivot;
		if (bIsStopping) return EGaspLocomotionTag::WalkStop;
		if (bIsStarting) return EGaspLocomotionTag::WalkStart;
		return EGaspLocomotionTag::WalkLoop;
	}

	if (bIsPivoting) return EGaspLocomotionTag::RunPivot;
	if (bIsStopping) return EGaspLocomotionTag::RunStop;
	if (bIsStarting) return EGaspLocomotionTag::RunStart;
	return EGaspLocomotionTag::RunLoop;
}

void FZeroStrafeGaspDriverAnimInstanceProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	const UZeroStrafeGaspDriverAnimInstance* DriverAnim = Cast<UZeroStrafeGaspDriverAnimInstance>(InAnimInstance);
	if (DriverAnim)
	{
		DbStandIdles = DriverAnim->DbStandIdles.Get();
		DbStandTurnInPlace = DriverAnim->DbStandTurnInPlace.Get();
		DbWalkStarts = DriverAnim->DbWalkStarts.Get();
		DbWalkLoops = DriverAnim->DbWalkLoops.Get();
		DbWalkPivots = DriverAnim->DbWalkPivots.Get();
		DbWalkStops = DriverAnim->DbWalkStops.Get();
		DbRunStarts = DriverAnim->DbRunStarts.Get();
		DbRunLoops = DriverAnim->DbRunLoops.Get();
		DbRunPivots = DriverAnim->DbRunPivots.Get();
		DbRunStops = DriverAnim->DbRunStops.Get();
		DbSprintStarts = DriverAnim->DbSprintStarts.Get();
		DbSprintLoops = DriverAnim->DbSprintLoops.Get();
		DbSprintPivots = DriverAnim->DbSprintPivots.Get();
		DbSprintStops = DriverAnim->DbSprintStops.Get();
		DbJumps = DriverAnim->DbJumps.Get();
		DbIdleLands = DriverAnim->DbIdleLands.Get();
	}

	const float ClampedDt = FMath::Clamp(DeltaSeconds, 0.f, 0.1f);
	LastDeltaSeconds = ClampedDt;

	const AZeroStrafeCharacter* OwnerChar = InAnimInstance ? Cast<AZeroStrafeCharacter>(InAnimInstance->TryGetPawnOwner()) : nullptr;
	if (OwnerChar)
	{
		const FVector Vel = OwnerChar->GetVelocity();
		Velocity2D = FVector(Vel.X, Vel.Y, 0.f);
		PrevGroundSpeed = GroundSpeed;
		GroundSpeed = Velocity2D.Size();
		const UCharacterMovementComponent* MoveComp = OwnerChar->GetCharacterMovement();
		const FVector Accel = MoveComp ? MoveComp->GetCurrentAcceleration() : FVector::ZeroVector;
		Accel2D = FVector(Accel.X, Accel.Y, 0.f);
		bIsFalling = MoveComp && MoveComp->IsFalling();
		bIsAiming = OwnerChar->IsAiming();
		bIsSprinting = OwnerChar->IsSprinting();
		bIsFreeOrient = OwnerChar->IsFreeOrientMode();
		LastForward2D = OwnerChar->GetActorForwardVector().GetSafeNormal2D();
		ActorYaw = OwnerChar->GetActorRotation().Yaw;

		FTransformTrajectory OutTraj;
		UPoseSearchTrajectoryLibrary::PoseSearchGenerateTransformTrajectory(
			InAnimInstance,
			TrajectoryData,
			ClampedDt,
			CachedTrajectory,
			DesiredControllerYawLastUpdate,
			OutTraj,
			0.04f,
			10,
			0.20f,
			8);
		CachedTrajectory = OutTraj;
		PoseHistory.SetTrajectory(CachedTrajectory, 1.f);

		if (GroundSpeed > 35.f && !bIsFalling)
		{
			const FVector VelDir = Velocity2D / GroundSpeed;
			const float ForwardDot = FVector::DotProduct(LastForward2D, VelDir);
			const float RightDot = FVector::DotProduct(OwnerChar->GetActorRightVector().GetSafeNormal2D(), VelDir);
			const float MoveAngleDeg = FMath::RadiansToDegrees(FMath::Atan2(RightDot, ForwardDot));
			const float MaxWarp = bIsFreeOrient ? 22.f : 40.f;
			LocalOrientationAngleDeg = FMath::Clamp(MoveAngleDeg * 0.45f, -MaxWarp, MaxWarp);

			if (const USkeletalMeshComponent* SkelComp = GetSkelMeshComponent())
			{
				const FVector LocalVelDir = SkelComp->GetComponentTransform().InverseTransformVectorNoScale(VelDir);
				DesiredStrideDirCS = FVector(LocalVelDir.X, LocalVelDir.Y, 0.f).GetSafeNormal(UE_SMALL_NUMBER, FVector(0.f, 1.f, 0.f));
			}
		}
		else
		{
			LocalOrientationAngleDeg = 0.f;
		}
	}
	else
	{
		GroundSpeed = 0.f;
		Velocity2D = FVector::ZeroVector;
		Accel2D = FVector::ZeroVector;
		bIsFalling = false;
		bIsAiming = false;
		bIsSprinting = false;
		LocalOrientationAngleDeg = 0.f;
	}

	CurrentTag = SelectLocomotionTag(ClampedDt);
	const float RefSpeed = GetReferenceGaitSpeed(CurrentTag);
	DesiredStrideScale = (GroundSpeed > 25.f && !bIsFalling)
		? FMath::Clamp(GroundSpeed / RefSpeed, 0.78f, 1.32f)
		: 1.0f;

	OrientationWarpingNode.OrientationAngle = LocalOrientationAngleDeg;
	StrideWarpingNode.StrideScale = DesiredStrideScale;
	StrideWarpingNode.StrideDirection = DesiredStrideDirCS;

	GatherDatabasesForTag(CurrentTag, ActiveDatabases);
	if (CurrentTag != PrevTag)
	{
		PendingInterruptMode = EPoseSearchInterruptMode::InterruptOnDatabaseChange;
		PrevTag = CurrentTag;
	}
	else
	{
		PendingInterruptMode = EPoseSearchInterruptMode::DoNotInterrupt;
	}
}

void FZeroStrafeGaspDriverAnimInstanceProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);
	using namespace UE::PoseSearch;

	if (PlayingAnimAsset)
	{
		const float Len = GetAnimAssetLength(PlayingAnimAsset);
		PlayingTime += DeltaSeconds * PlayingRate;
		if (Len > KINDA_SMALL_NUMBER)
		{
			PlayingTime = bPlayingLoop ? FMath::Fmod(FMath::Max(0.f, PlayingTime), Len) : FMath::Clamp(PlayingTime, 0.f, Len);
		}
		CurrentSearchResult.SelectedAnim = const_cast<UAnimationAsset*>(PlayingAnimAsset.Get());
		CurrentSearchResult.SelectedTime = PlayingTime;
		CurrentSearchResult.bIsMirrored = bPlayingMirrored;
	}

	const UObject* AnimContext = GetAnimInstanceObject();
	if (AnimContext && ActiveDatabases.Num() > 0)
	{
		TArray<TObjectPtr<const UPoseSearchDatabase>, TInlineAllocator<4>> DbObjs;
		TArray<const UObject*, TInlineAllocator<4>> AssetsToSearch;
		for (const UPoseSearchDatabase* Db : ActiveDatabases)
		{
			if (Db)
			{
				DbObjs.Add(Db);
				AssetsToSearch.Add(Db);
			}
		}

		if (AssetsToSearch.Num() > 0)
		{
			const FFloatInterval PlayRateRange(0.8f, 1.25f);
			const FFloatInterval PoseJumpThreshold(0.f, 0.f);
			FPoseSearchEvent EmptyEvent;
			FSearchContext SearchContext(0.f, PoseJumpThreshold, EmptyEvent);
			FChooserEvaluationContext ChooserCtx(const_cast<UObject*>(AnimContext));
			SearchContext.AddRole(GetCommonDefaultRole(DbObjs), &ChooserCtx, &PoseHistory);

			FSearchResults_Single SearchResults;
			FPoseSearchContinuingProperties ContinuingProps;
			ContinuingProps.InitFrom(CurrentSearchResult, PendingInterruptMode);

			PRAGMA_DISABLE_EXPERIMENTAL_WARNINGS
			UPoseSearchLibrary::MotionMatch(SearchContext, AssetsToSearch, ContinuingProps, SearchResults);
			PRAGMA_ENABLE_EXPERIMENTAL_WARNINGS

			const FSearchResult BestResult = SearchResults.GetBestResult();
			if (BestResult.IsValid())
			{
				const float WantedRate = CalculateWantedPlayRate(BestResult, SearchContext, PlayRateRange, PoseHistory.GetTrajectorySpeedMultiplier(), EmptyEvent);
				CurrentSearchResult.InitFrom(BestResult, WantedRate);

				if (const FPoseIndicesHistory* IndicesHist = PoseHistory.GetPoseIndicesHistory())
				{
					PRAGMA_DISABLE_DEPRECATION_WARNINGS
					const_cast<FPoseIndicesHistory*>(IndicesHist)->Update(BestResult, DeltaSeconds, 0.3f);
					PRAGMA_ENABLE_DEPRECATION_WARNINGS
				}

				const bool bSwitchedPose = CurrentSearchResult.SelectedAnim && !CurrentSearchResult.bIsContinuingPoseSearch;
				if (bSwitchedPose || !PlayingAnimAsset)
				{
					const UAnimationAsset* NewAsset = CurrentSearchResult.GetAnimationAssetForRole();
					if (NewAsset)
					{
						if (PlayingAnimAsset)
						{
							Inertializer.Request(0.18f);
						}
						PlayingAnimAsset = NewAsset;
						PlayingTime = CurrentSearchResult.SelectedTime;
						bPlayingLoop = CurrentSearchResult.bLoop;
						bPlayingMirrored = CurrentSearchResult.bIsMirrored;
						const UPoseSearchDatabase* ResDb = CurrentSearchResult.SelectedDatabase.Get();
						PlayingMirrorTable = (ResDb && ResDb->Schema)
							? ResDb->Schema->GetMirrorDataTable(CurrentSearchResult.Role)
							: nullptr;
					}
				}
				PlayingRate = FMath::Clamp(CurrentSearchResult.WantedPlayRate, 0.75f, 1.35f);
			}
		}
	}

	bHasValidMatch = (PlayingAnimAsset != nullptr);
	LastSearchCost = CurrentSearchResult.SearchCost;
	ActiveDatabaseName = CurrentSearchResult.SelectedDatabase ? CurrentSearchResult.SelectedDatabase->GetFName() : NAME_None;
	ActiveAnimName = PlayingAnimAsset ? PlayingAnimAsset->GetFName() : NAME_None;

	if (bWarpingConfigured)
	{
		const FAnimationUpdateContext UpdateCtx(this, DeltaSeconds, &SharedUpdateContext);
		OrientationWarpingNode.UpdateInternal(UpdateCtx);
		StrideWarpingNode.UpdateInternal(UpdateCtx);
	}
}

void FZeroStrafeGaspDriverAnimInstanceProxy::ApplyWarpingNodes(FPoseContext& Output)
{
	if (!bWarpingConfigured || bIsFalling || GroundSpeed < 45.f)
	{
		return;
	}

	const FBoneContainer& BoneContainer = Output.Pose.GetBoneContainer();
	const USkeleton* SkelAsset = BoneContainer.GetSkeletonAsset();
	if (!SkelAsset)
	{
		return;
	}

	FComponentSpacePoseContext CSPose(this);
	CSPose.Pose.InitPose(Output.Pose);

	if (FMath::Abs(OrientationWarpingNode.OrientationAngle) > 0.5f && OrientationWarpingNode.IsValidToEvaluate(SkelAsset, BoneContainer))
	{
		TArray<FBoneTransform> WarpTransforms;
		OrientationWarpingNode.EvaluateSkeletalControl_AnyThread(CSPose, WarpTransforms);
		if (WarpTransforms.Num() > 0)
		{
			CSPose.Pose.LocalBlendCSBoneTransforms(WarpTransforms, 1.0f);
		}
	}

	if (FMath::Abs(StrideWarpingNode.StrideScale - 1.0f) > 0.02f && StrideWarpingNode.IsValidToEvaluate(SkelAsset, BoneContainer))
	{
		TArray<FBoneTransform> StrideTransforms;
		StrideWarpingNode.EvaluateSkeletalControl_AnyThread(CSPose, StrideTransforms);
		if (StrideTransforms.Num() > 0)
		{
			CSPose.Pose.LocalBlendCSBoneTransforms(StrideTransforms, 1.0f);
		}
	}

	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(CSPose.Pose, Output.Pose);
}

bool FZeroStrafeGaspDriverAnimInstanceProxy::Evaluate(FPoseContext& Output)
{
	const FBoneContainer& BoneContainer = Output.Pose.GetBoneContainer();
	if (!BoneContainer.IsValid())
	{
		Output.ResetToRefPose();
		return true;
	}

	if (const UAnimSequenceBase* Seq = Cast<UAnimSequenceBase>(PlayingAnimAsset.Get()))
	{
		FAnimationPoseData PoseData(Output);
		Seq->GetAnimationPose(PoseData, FAnimExtractContext(static_cast<double>(PlayingTime), true));
		if (bPlayingMirrored && PlayingMirrorTable)
		{
			FAnimationRuntime::MirrorPose(Output.Pose, *PlayingMirrorTable);
		}
	}
	else
	{
		Output.ResetToRefPose();
	}

	Inertializer.Apply(Output.Pose, LastDeltaSeconds);

	{
		FCSPose<FCompactPose> HistoryCS;
		HistoryCS.InitPose(Output.Pose);
		UE::PoseSearch::FComponentSpacePoseProvider PoseProvider(HistoryCS);
		PoseHistory.EvaluateComponentSpace_AnyThread(
			LastDeltaSeconds,
			PoseProvider,
			false,
			0.f,
			1.f,
			1.f,
			bNeedHistoryReset,
			bNeedHistoryCacheBones,
			RequiredHistoryBones,
			Output.Curve);
		bNeedHistoryReset = false;
		bNeedHistoryCacheBones = false;
	}

	ApplyWarpingNodes(Output);

	if (Output.Pose.GetNumBones() > 0)
	{
		const FCompactPoseBoneIndex Root(0);
		Output.Pose[Root] = Output.Pose.GetBoneContainer().GetRefPoseTransform(Root);
	}
	return true;
}

/* ============================================================================
 *
 * 【第 2 层】UZeroStrafeGaspDriverAnimInstance：资产加载与 DDC 预构建
 *
 * ==========================================================================*/

UZeroStrafeGaspDriverAnimInstance::UZeroStrafeGaspDriverAnimInstance()
{
}

FAnimInstanceProxy* UZeroStrafeGaspDriverAnimInstance::CreateAnimInstanceProxy()
{
	return &Proxy;
}

void UZeroStrafeGaspDriverAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy)
{
}

void UZeroStrafeGaspDriverAnimInstance::LoadDefaultDatabases()
{
	TObjectPtr<const UPoseSearchDatabase>* Slots[16] = {
		&DbStandIdles, &DbStandTurnInPlace,
		&DbWalkStarts, &DbWalkLoops, &DbWalkPivots, &DbWalkStops,
		&DbRunStarts, &DbRunLoops, &DbRunPivots, &DbRunStops,
		&DbSprintStarts, &DbSprintLoops, &DbSprintPivots, &DbSprintStops,
		&DbJumps, &DbIdleLands
	};
	for (int32 i = 0; i < 16; ++i)
	{
		if (!(*Slots[i]))
		{
			*Slots[i] = LoadGaspDb(GaspDbPaths[i]);
		}
#if WITH_EDITOR
		if (*Slots[i])
		{
			// 非阻塞预热：BeginPlay 期间依赖可能仍在异步加载，不可传 WaitForCompletion
			UE::PoseSearch::FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
				*Slots[i], UE::PoseSearch::ERequestAsyncBuildFlag::ContinueRequest);
		}
#endif
	}
}

int32 UZeroStrafeGaspDriverAnimInstance::GetLoadedDatabaseCount() const
{
	const UPoseSearchDatabase* Slots[16] = {
		DbStandIdles, DbStandTurnInPlace,
		DbWalkStarts, DbWalkLoops, DbWalkPivots, DbWalkStops,
		DbRunStarts, DbRunLoops, DbRunPivots, DbRunStops,
		DbSprintStarts, DbSprintLoops, DbSprintPivots, DbSprintStops,
		DbJumps, DbIdleLands
	};
	int32 Count = 0;
	for (const UPoseSearchDatabase* Db : Slots)
	{
		if (Db) ++Count;
	}
	return Count;
}

void UZeroStrafeGaspDriverAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	SetRootMotionMode(ERootMotionMode::IgnoreRootMotion);
	LoadDefaultDatabases();
}

#if WITH_EDITOR
int32 UZeroStrafeGaspDriverAnimInstance::PrebuildAllGaspDatabases()
{
	using namespace UE::PoseSearch;
	int32 BuiltCount = 0;
	for (int32 i = 0; i < 16; ++i)
	{
		const UPoseSearchDatabase* Db = LoadGaspDb(GaspDbPaths[i]);
		if (!Db)
		{
			UE_LOG(LogZeroStrafe, Warning, TEXT("PrebuildAllGaspDatabases: missing db %s"), GaspDbPaths[i]);
			continue;
		}
		const EAsyncBuildIndexResult Res = FAsyncPoseSearchDatabasesManagement::RequestAsyncBuildIndex(
			Db, ERequestAsyncBuildFlag::NewRequest | ERequestAsyncBuildFlag::WaitForCompletion);
		const int32 NumPoses = Db->GetSearchIndex().GetNumPoses();
		if (Res == EAsyncBuildIndexResult::Success && NumPoses > 0)
		{
			++BuiltCount;
			UE_LOG(LogZeroStrafe, Log, TEXT("GASP DB ready [%d/16]: %s (poses=%d)"), i + 1, *Db->GetName(), NumPoses);
		}
		else
		{
			UE_LOG(LogZeroStrafe, Warning, TEXT("GASP DB build non-success [%d/16]: %s (res=%d poses=%d)"),
				i + 1, *Db->GetName(), static_cast<int32>(Res), NumPoses);
		}
	}
	return BuiltCount;
}
#endif
