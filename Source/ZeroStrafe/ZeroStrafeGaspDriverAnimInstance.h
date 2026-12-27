/**
 *******************************************************************************
 * @file  ZeroStrafeGaspDriverAnimInstance.h
 * @brief GASP Motion Matching 驱动层原生动画实例（挂于隐藏的 SKM_UEFN_Mannequin）：
 *        直接调用 UE 5.9 UPoseSearchLibrary::MotionMatch + FPoseHistory +
 *        PoseSearchTrajectoryLibrary + 五次多项式 Inertialization +
 *        OrientationWarping / StrideWarping，无需 AnimBlueprint NodeData。
 *******************************************************************************
 */
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/TrajectoryTypes.h"
#include "BoneControllers/AnimNode_OrientationWarping.h"
#include "BoneControllers/AnimNode_StrideWarping.h"
#include "PoseSearch/PoseSearchHistory.h"
#include "PoseSearch/PoseSearchLibrary.h"
#include "PoseSearch/PoseSearchTrajectoryLibrary.h"
#include "ZeroStrafeInertializer.h"
#include "ZeroStrafeGaspDriverAnimInstance.generated.h"

class UMirrorDataTable;
class UPoseSearchDatabase;

UENUM()
enum class EGaspLocomotionTag : uint8
{
	Idle = 0,
	TurnInPlace,
	WalkStart,
	WalkLoop,
	WalkPivot,
	WalkStop,
	RunStart,
	RunLoop,
	RunPivot,
	RunStop,
	SprintStart,
	SprintLoop,
	SprintPivot,
	SprintStop,
	Jump,
	Land
};

struct FZeroStrafeGaspDriverAnimInstanceProxy : public FAnimInstanceProxy
{
	FZeroStrafeGaspDriverAnimInstanceProxy() = default;
	explicit FZeroStrafeGaspDriverAnimInstanceProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void CacheBones() override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	bool HasValidMatch() const { return bHasValidMatch; }
	bool IsGroundedLocomotion() const { return !bIsFalling; }
	bool IsMoving() const { return GroundSpeed > 15.f; }
	float GetGroundSpeed() const { return GroundSpeed; }
	float GetLastSearchCost() const { return LastSearchCost; }
	FName GetActiveDatabaseName() const { return ActiveDatabaseName; }
	FName GetActiveAnimName() const { return ActiveAnimName; }
	EGaspLocomotionTag GetMovementTag() const { return CurrentTag; }

private:
	void SetupWarpingNodes();
	void GatherDatabasesForTag(EGaspLocomotionTag Tag, TArray<const UPoseSearchDatabase*>& OutDatabases) const;
	EGaspLocomotionTag SelectLocomotionTag(float DeltaSeconds);
	void ApplyWarpingNodes(FPoseContext& Output);

	// UE 5.9 PoseSearch 运行时历史与检索状态（无 NodeData 依赖）
	UE::PoseSearch::FPoseHistory PoseHistory;
	FPoseSearchBlueprintResult CurrentSearchResult;
	TArray<FBoneIndexType> RequiredHistoryBones;
	bool bNeedHistoryReset = true;
	bool bNeedHistoryCacheBones = true;

	// 当前播放状态 + 惯性混合器
	TObjectPtr<const UAnimationAsset> PlayingAnimAsset = nullptr;
	TObjectPtr<const UMirrorDataTable> PlayingMirrorTable = nullptr;
	float PlayingTime = 0.f;
	float PlayingRate = 1.f;
	bool bPlayingLoop = true;
	bool bPlayingMirrored = false;
	FZeroStrafePoseInertializer Inertializer;

	// UE 5.9 原生 Orientation / Stride Warping 节点（Manual 模式，无 NodeData 依赖）
	FAnimNode_OrientationWarping OrientationWarpingNode;
	FAnimNode_StrideWarping StrideWarpingNode;
	FAnimationUpdateSharedContext SharedUpdateContext;

	// 预测轨迹数据
	FTransformTrajectory CachedTrajectory;
	FPoseSearchTrajectoryData TrajectoryData;
	float DesiredControllerYawLastUpdate = 0.f;

	// 游戏线程采样的角色运动状态
	float GroundSpeed = 0.f;
	float PrevGroundSpeed = 0.f;
	FVector Velocity2D = FVector::ZeroVector;
	FVector Accel2D = FVector::ZeroVector;
	FVector LastForward2D = FVector::ForwardVector;
	float ActorYaw = 0.f;
	float PrevActorYaw = 0.f;
	float LandTimer = -1.f;
	bool bIsFalling = false;
	bool bWasFalling = false;
	bool bIsAiming = false;
	bool bIsSprinting = false;
	bool bIsFreeOrient = true;
	bool bWarpingConfigured = false;
	bool bHasValidMatch = false;
	float LastSearchCost = MAX_flt;
	float LastDeltaSeconds = 0.f;
	float LocalOrientationAngleDeg = 0.f;
	float DesiredStrideScale = 1.f;
	FVector DesiredStrideDirCS = FVector(0.f, 1.f, 0.f);

	EGaspLocomotionTag CurrentTag = EGaspLocomotionTag::Idle;
	EGaspLocomotionTag PrevTag = EGaspLocomotionTag::Idle;
	TArray<const UPoseSearchDatabase*> ActiveDatabases;
	EPoseSearchInterruptMode PendingInterruptMode = EPoseSearchInterruptMode::DoNotInterrupt;
	FName ActiveDatabaseName = NAME_None;
	FName ActiveAnimName = NAME_None;

	// 16 个核心数据库快照
	const UPoseSearchDatabase* DbStandIdles = nullptr;
	const UPoseSearchDatabase* DbStandTurnInPlace = nullptr;
	const UPoseSearchDatabase* DbWalkStarts = nullptr;
	const UPoseSearchDatabase* DbWalkLoops = nullptr;
	const UPoseSearchDatabase* DbWalkPivots = nullptr;
	const UPoseSearchDatabase* DbWalkStops = nullptr;
	const UPoseSearchDatabase* DbRunStarts = nullptr;
	const UPoseSearchDatabase* DbRunLoops = nullptr;
	const UPoseSearchDatabase* DbRunPivots = nullptr;
	const UPoseSearchDatabase* DbRunStops = nullptr;
	const UPoseSearchDatabase* DbSprintStarts = nullptr;
	const UPoseSearchDatabase* DbSprintLoops = nullptr;
	const UPoseSearchDatabase* DbSprintPivots = nullptr;
	const UPoseSearchDatabase* DbSprintStops = nullptr;
	const UPoseSearchDatabase* DbJumps = nullptr;
	const UPoseSearchDatabase* DbIdleLands = nullptr;
};

UCLASS(Blueprintable)
class ZEROSTRAFE_API UZeroStrafeGaspDriverAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UZeroStrafeGaspDriverAnimInstance();

	virtual void NativeInitializeAnimation() override;

	bool HasValidMatch() const { return Proxy.HasValidMatch(); }
	bool IsGroundedLocomotion() const { return Proxy.IsGroundedLocomotion(); }
	float GetGroundSpeed() const { return Proxy.GetGroundSpeed(); }
	float GetLastSearchCost() const { return Proxy.GetLastSearchCost(); }
	FName GetActiveDatabaseName() const { return Proxy.GetActiveDatabaseName(); }
	FName GetActiveAnimName() const { return Proxy.GetActiveAnimName(); }
	EGaspLocomotionTag GetMovementTag() const { return Proxy.GetMovementTag(); }
	int32 GetLoadedDatabaseCount() const;

	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbStandIdles;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbStandTurnInPlace;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbWalkStarts;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbWalkLoops;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbWalkPivots;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbWalkStops;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbRunStarts;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbRunLoops;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbRunPivots;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbRunStops;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbSprintStarts;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbSprintLoops;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbSprintPivots;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbSprintStops;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbJumps;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<const UPoseSearchDatabase> DbIdleLands;

#if WITH_EDITOR
	UFUNCTION(BlueprintCallable, Category="ZeroStrafe|Editor")
	static int32 PrebuildAllGaspDatabases();
#endif

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	void LoadDefaultDatabases();

	FZeroStrafeGaspDriverAnimInstanceProxy Proxy;
};
