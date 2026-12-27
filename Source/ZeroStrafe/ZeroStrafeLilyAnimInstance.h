/**
 *******************************************************************************
 * @file  ZeroStrafeLilyAnimInstance.h
 * @brief 主角 Lily 原生 C++ 动画实例：GASP Motion Matching 运行时重定向底座 +
 *        UE5 原生 Inertialization + 上半身持枪分层 + 双腿地面 Foot IK +
 *        Aim Pitch 俯仰联动 + 射击枪口对准 + 左手护木 Two-Bone IK + KawaiiPhysics。
 *******************************************************************************
 */
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AnimNode_KawaiiPhysics.h"
#include "Retargeter/IKRetargetProcessor.h"
#include "ZeroStrafeInertializer.h"
#include "ZeroStrafeLilyAnimInstance.generated.h"

class AZeroStrafeCharacter;
class UAnimSequence;
class UIKRetargeter;
class USkeletalMesh;
class USkeleton;
struct FZeroStrafeLilyAnimInstanceProxy;

enum class ELilyLocomotionState : uint8
{
	Grounded = 0,
	JumpStart,
	JumpFall,
	JumpLand,
	Dash,
	Dead
};

struct FZeroStrafeLilyAnimInstanceProxy : public FAnimInstanceProxy
{
	FZeroStrafeLilyAnimInstanceProxy() = default;
	explicit FZeroStrafeLilyAnimInstanceProxy(UAnimInstance* InAnimInstance)
		: FAnimInstanceProxy(InAnimInstance)
	{
	}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual void CacheBones() override;
	virtual bool Evaluate(FPoseContext& Output) override;

	void EvaluateCurrentBasePose(FPoseContext& OutPose);

	void RequestResetDynamics() { bPendingPhysicsReset = true; }
	void TriggerFireAction();
	void TriggerReloadAction();
	void TriggerHitReactAction();
	void TriggerRollAction();

	// 供自动化测试与调试读取的只读状态
	float GetLocomotionPhase() const { return LocomotionPhase; }
	float GetMoveWeight() const { return MoveWeight; }
	float GetAimPitchDeg() const { return SmoothedAimPitch; }
	float GetLeftHandIKAlpha() const { return LeftHandIKAlpha; }
	float GetCombatAimAlpha() const { return CombatAimAlpha; }
	float GetAdsStanceAlpha() const { return AdsStanceAlpha; }
	float GetRecoilKickBackCm() const { return RecoilKickBackCm; }
	bool IsGaspMotionMatchingActive() const { return bGaspPoseActive; }
	FName GetActiveGaspDatabaseName() const { return ActiveGaspDbName; }
	FName GetActiveGaspAnimName() const { return ActiveGaspAnimName; }
	float GetFootIKOffsetZ(bool bLeft) const { return bLeft ? SmoothedFootOffsetZL : SmoothedFootOffsetZR; }

private:
	void ConfigurePhysicsNodes(const FBoneContainer& InBoneContainer);
	void CacheProceduralBones(const FBoneContainer& InBoneContainer);
	void RebuildUpperBodyMask(const FBoneContainer& InBoneContainer);
	void UpdateRetargetProcessor(const USkeletalMesh* TargetMesh);
	void SampleFootGroundTraces(const AZeroStrafeCharacter* OwnerChar, float DeltaSeconds);
	void EvaluateDirectionalRing(
		const UAnimSequence* const* Ring,
		int32 RingCount,
		float AngleDeg360,
		float Phase,
		FPoseContext& OutPose) const;
	void EvaluateGroundedPose(FPoseContext& OutPose) const;
	void EvaluateBaseStatePose(ELilyLocomotionState State, FPoseContext& OutPose) const;
	bool EvaluateGaspRetargetedPose(ELilyLocomotionState State, FPoseContext& OutPose);
	const UAnimSequence* SelectUpperBodyAction(float& OutTime, float& OutAlpha) const;
	void ApplyUpperBodyOverlay(FPoseContext& Output) const;
	void ApplyProceduralAimAndStance(FPoseContext& Output) const;
	void ApplyFootIK(FComponentSpacePoseContext& CSPoseContext) const;
	void ApplyArmIKAndPhysics(FPoseContext& Output);

	// 游戏线程采样的角色状态快照
	float GroundSpeed = 0.f;
	float SmoothedGroundSpeed = 0.f;
	float LocalForward = 0.f;
	float LocalRight = 0.f;
	float SmoothedLocalForward = 0.f;
	float SmoothedLocalRight = 0.f;
	float PrevLocalForward = 0.f;
	float PrevLocalRight = 0.f;
	float SmoothedLeanFwdDeg = 0.f;
	float SmoothedLeanRightDeg = 0.f;
	float MoveAngleDeg360 = 0.f;
	float MoveWeight = 0.f;
	float WalkRingAlpha = 0.f;
	float LocomotionPhase = 0.f;
	float LocomotionPlayRate = 1.f;

	float SmoothedAimPitch = 0.f;
	float AimPitchWeight = 1.f;
	float CombatAimAlpha = 0.f;
	float AdsStanceAlpha = 0.f;
	float LeftHandIKAlpha = 0.f;
	float RecoilKickBackCm = 0.f;
	float RecoilKickPitchDeg = 0.f;
	float BreathClock = 0.f;
	float LastDeltaSeconds = 0.f;
	FVector AimTargetCS = FVector(0.f, 1000.f, 130.f);
	bool bHasAimTargetCS = false;

	bool bIsFalling = false;
	bool bWasFalling = false;
	bool bIsRolling = false;
	bool bIsSprinting = false;
	bool bIsAiming = false;
	bool bIsCombatAimActive = false;
	bool bIsInspecting = false;
	bool bIsReloading = false;
	bool bIsDead = false;

	// 五次多项式速度连续惯性混合器（无 AnimBlueprint NodeData 依赖）
	FZeroStrafePoseInertializer BaseInertializer;

	ELilyLocomotionState CurrentState = ELilyLocomotionState::Grounded;
	ELilyLocomotionState PrevEvaluatedState = ELilyLocomotionState::Grounded;
	float JumpStartTime = 0.f;
	float JumpLandTime = 0.f;
	float FallLoopTime = 0.f;
	float IdleTime = 0.f;
	float RollTime = 0.f;
	float DeathTime = 0.f;
	float FireActionTime = -1.f;
	float ReloadActionTime = -1.f;
	float HitReactActionTime = -1.f;

	// GASP 运行时重定向状态
	FIKRetargetProcessor RetargetProcessor;
	TArray<TPair<int32, int32>> CompactToTargetBoneIndexMap;
	TArray<FTransform> DriverPoseCS;
	const UIKRetargeter* RetargeterAsset = nullptr;
	const USkeletalMesh* DriverSourceMeshAsset = nullptr;
	TWeakObjectPtr<const USkeletalMesh> RetargetInitializedTargetMesh;
	TWeakObjectPtr<const UIKRetargeter> RetargetInitializedAsset;
	bool bDriverPoseValid = false;
	bool bGaspPoseActive = false;
	bool bPrevGaspPoseActive = false;
	FName ActiveGaspDbName = NAME_None;
	FName ActiveGaspAnimName = NAME_None;

	// 地面射线 Foot IK 快照
	float SmoothedFootOffsetZL = 0.f;
	float SmoothedFootOffsetZR = 0.f;
	FVector SmoothedFootNormalCSL = FVector::UpVector;
	FVector SmoothedFootNormalCSR = FVector::UpVector;
	bool bFootHitL = false;
	bool bFootHitR = false;

	// 动画资产快照（GameThread 同步）
	const UAnimSequence* SeqIdleADS = nullptr;
	const UAnimSequence* SeqJogFwd = nullptr;
	const UAnimSequence* SeqJogBwd = nullptr;
	const UAnimSequence* SeqJogLeft = nullptr;
	const UAnimSequence* SeqJogRight = nullptr;
	const UAnimSequence* SeqJogFwdLeft = nullptr;
	const UAnimSequence* SeqJogFwdRight = nullptr;
	const UAnimSequence* SeqJogBwdLeft = nullptr;
	const UAnimSequence* SeqJogBwdRight = nullptr;
	const UAnimSequence* SeqWalkFwd = nullptr;
	const UAnimSequence* SeqWalkBwd = nullptr;
	const UAnimSequence* SeqWalkLeft = nullptr;
	const UAnimSequence* SeqWalkRight = nullptr;
	const UAnimSequence* SeqJumpStart = nullptr;
	const UAnimSequence* SeqJumpFall = nullptr;
	const UAnimSequence* SeqJumpLand = nullptr;
	const UAnimSequence* SeqDash = nullptr;
	const UAnimSequence* SeqDeath = nullptr;
	const UAnimSequence* SeqFire = nullptr;
	const UAnimSequence* SeqReload = nullptr;
	const UAnimSequence* SeqHitReact = nullptr;

	// 缓存的程序化骨骼索引与 WeaponSocket 局部变换
	FCompactPoseBoneIndex IdxPelvis{INDEX_NONE};
	FCompactPoseBoneIndex IdxSpine0{INDEX_NONE};
	FCompactPoseBoneIndex IdxSpine1{INDEX_NONE};
	FCompactPoseBoneIndex IdxSpine2{INDEX_NONE};
	FCompactPoseBoneIndex IdxHead{INDEX_NONE};
	FQuat HeadRestCS = FQuat::Identity;
	FCompactPoseBoneIndex IdxClavicleR{INDEX_NONE};
	FCompactPoseBoneIndex IdxUpperArmR{INDEX_NONE};
	FCompactPoseBoneIndex IdxLowerArmR{INDEX_NONE};
	FCompactPoseBoneIndex IdxHandR{INDEX_NONE};
	FCompactPoseBoneIndex IdxUpperArmL{INDEX_NONE};
	FCompactPoseBoneIndex IdxLowerArmL{INDEX_NONE};
	FCompactPoseBoneIndex IdxHandL{INDEX_NONE};
	FCompactPoseBoneIndex IdxThighL{INDEX_NONE};
	FCompactPoseBoneIndex IdxCalfL{INDEX_NONE};
	FCompactPoseBoneIndex IdxFootL{INDEX_NONE};
	FCompactPoseBoneIndex IdxThighR{INDEX_NONE};
	FCompactPoseBoneIndex IdxCalfR{INDEX_NONE};
	FCompactPoseBoneIndex IdxFootR{INDEX_NONE};
	FTransform WeaponSocketRelTM = FTransform::Identity;
	bool bHasWeaponSocket = false;

	// 头发与裙摆 KawaiiPhysics 节点
	FAnimNode_KawaiiPhysics HairPhysicsNode;
	FAnimNode_KawaiiPhysics SkirtPhysicsNode;
	bool bHairPhysicsReady = false;
	bool bSkirtPhysicsReady = false;
	bool bPendingPhysicsReset = false;
	TWeakObjectPtr<const USkeleton> ConfiguredSkeleton;

	// 上半身掩码（上半身及其子孙）与躯干混合掩码（上半身/上半身2 保留部分 GASP 律动）
	TBitArray<> UpperBodyMask;
};

/**
 * 主角 Lily 原生动画实例：GASP Motion Matching 混合底座 + 原生 Inertialization + 动态持枪 + KawaiiPhysics。
 */
UCLASS(Blueprintable)
class ZEROSTRAFE_API UZeroStrafeLilyAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UZeroStrafeLilyAnimInstance();

	virtual void NativeInitializeAnimation() override;
	virtual void NativeUninitializeAnimation() override;

	float GetLocomotionPhase() const { return Proxy.GetLocomotionPhase(); }
	float GetMoveWeight() const { return Proxy.GetMoveWeight(); }
	float GetAimPitchDeg() const { return Proxy.GetAimPitchDeg(); }
	float GetLeftHandIKAlpha() const { return Proxy.GetLeftHandIKAlpha(); }
	float GetCombatAimAlpha() const { return Proxy.GetCombatAimAlpha(); }
	float GetAdsStanceAlpha() const { return Proxy.GetAdsStanceAlpha(); }
	float GetRecoilKickBackCm() const { return Proxy.GetRecoilKickBackCm(); }
	bool IsGaspMotionMatchingActive() const { return Proxy.IsGaspMotionMatchingActive(); }
	FName GetActiveGaspDatabaseName() const { return Proxy.GetActiveGaspDatabaseName(); }
	FName GetActiveGaspAnimName() const { return Proxy.GetActiveGaspAnimName(); }
	float GetFootIKOffsetZ(bool bLeft) const { return Proxy.GetFootIKOffsetZ(bLeft); }

	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<UIKRetargeter> RetargeterUEFNToLily;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|GASP")
	TObjectPtr<USkeletalMesh> DriverSourceMesh;

	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimIdleADS;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogFwd;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogBwd;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogLeft;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogRight;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogFwdLeft;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogFwdRight;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogBwdLeft;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJogBwdRight;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimWalkFwd;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimWalkBwd;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimWalkLeft;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimWalkRight;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJumpStart;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJumpFall;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimJumpLand;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimDash;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimDeath;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimFire;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimReload;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Anims")
	TObjectPtr<UAnimSequence> AnimHitReact;

#if WITH_EDITOR
	/**
	 * 根据参考持枪动画第 0 帧自动计算并写入 WeaponSocket（枪口 +X 对齐右手到左手方向，+Z 朝上）。
	 */
	UFUNCTION(BlueprintCallable, Category="ZeroStrafe|Editor")
	static bool EnsureWeaponSocketFromAnim(
		USkeleton* Skeleton,
		UAnimSequence* ReferenceAnim,
		FName SocketName = TEXT("WeaponSocket"),
		FName RightHandBone = TEXT("手首_R"),
		FName LeftHandBone = TEXT("手首_L"),
		FName PalmHintBone = TEXT("中指１_R"),
		float PalmOffsetCm = 5.0f);
#endif

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override;

private:
	void LoadDefaultAnimAssets();
	void BindOwnerEvents();
	void UnbindOwnerEvents();

	UFUNCTION()
	void HandleResetDynamics();
	UFUNCTION()
	void HandleShot(const FHitResult& Hit, FName MuzzleTag, bool bHitEnemy);
	UFUNCTION()
	void HandleReloadStarted();
	UFUNCTION()
	void HandleHitTaken(float AppliedDamage);
	UFUNCTION()
	void HandleRollStarted();

	FZeroStrafeLilyAnimInstanceProxy Proxy;
	TWeakObjectPtr<AZeroStrafeCharacter> BoundOwner;
};
