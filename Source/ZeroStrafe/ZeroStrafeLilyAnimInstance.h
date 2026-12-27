/**
 *******************************************************************************
 * @file  ZeroStrafeLilyAnimInstance.h
 * @brief 主角 Lily 原生 C++ 动画实例：8 向双序列归一化相位混合、状态淡入淡出、
 *        步频同步与 Procedural Lean、Aim Pitch 俯仰联动、三态持枪/后坐反馈、
 *        左手护木 Two-Bone IK 与 KawaiiPhysics 头发/裙摆动态物理。
 *******************************************************************************
 */
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AnimNode_KawaiiPhysics.h"
#include "ZeroStrafeLilyAnimInstance.generated.h"

class AZeroStrafeCharacter;
class UAnimSequence;
class USkeleton;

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
	float GetStateBlendAlpha() const { return StateBlendDuration > KINDA_SMALL_NUMBER ? FMath::Clamp(StateBlendElapsed / StateBlendDuration, 0.f, 1.f) : 1.f; }

private:
	void ConfigurePhysicsNodes(const FBoneContainer& InBoneContainer);
	void CacheProceduralBones(const FBoneContainer& InBoneContainer);
	void RebuildUpperBodyMask(const FBoneContainer& InBoneContainer);
	void EvaluateDirectionalRing(
		const UAnimSequence* const* Ring,
		int32 RingCount,
		float AngleDeg360,
		float Phase,
		FPoseContext& OutPose) const;
	void EvaluateGroundedPose(FPoseContext& OutPose) const;
	void EvaluateBaseStatePose(ELilyLocomotionState State, FPoseContext& OutPose) const;
	const UAnimSequence* SelectUpperBodyAction(float& OutTime, float& OutAlpha) const;
	void ApplyUpperBodyOverlay(FPoseContext& Output) const;
	void ApplyProceduralAimAndStance(FPoseContext& Output) const;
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

	// 宏状态机与 Crossfade 计时
	ELilyLocomotionState CurrentState = ELilyLocomotionState::Grounded;
	ELilyLocomotionState PrevEvaluatedState = ELilyLocomotionState::Grounded;
	float StateBlendElapsed = 1.f;
	float StateBlendDuration = 0.15f;
	float JumpStartTime = 0.f;
	float JumpLandTime = 0.f;
	float FallLoopTime = 0.f;
	float IdleTime = 0.f;
	float RollTime = 0.f;
	float DeathTime = 0.f;
	float FireActionTime = -1.f;
	float ReloadActionTime = -1.f;
	float HitReactActionTime = -1.f;

	// 仅在 Evaluate 线程读写的姿态快照，用于状态间平滑 Crossfade
	TArray<FTransform> LastEvaluatedBasePose;
	TArray<FTransform> CrossfadeFromPose;

	// 动画资产快照（GameThread 从 UZeroStrafeLilyAnimInstance 同步，避免工作线程触碰 UObject 加载）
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
	FCompactPoseBoneIndex IdxSpine0{INDEX_NONE};
	FCompactPoseBoneIndex IdxSpine1{INDEX_NONE};
	FCompactPoseBoneIndex IdxSpine2{INDEX_NONE};
	FCompactPoseBoneIndex IdxHead{INDEX_NONE};
	FCompactPoseBoneIndex IdxClavicleR{INDEX_NONE};
	FCompactPoseBoneIndex IdxUpperArmR{INDEX_NONE};
	FCompactPoseBoneIndex IdxLowerArmR{INDEX_NONE};
	FCompactPoseBoneIndex IdxHandR{INDEX_NONE};
	FCompactPoseBoneIndex IdxUpperArmL{INDEX_NONE};
	FCompactPoseBoneIndex IdxLowerArmL{INDEX_NONE};
	FCompactPoseBoneIndex IdxHandL{INDEX_NONE};
	FTransform WeaponSocketRelTM = FTransform::Identity;
	bool bHasWeaponSocket = false;

	// 头发与裙摆 KawaiiPhysics 节点
	FAnimNode_KawaiiPhysics HairPhysicsNode;
	FAnimNode_KawaiiPhysics SkirtPhysicsNode;
	bool bHairPhysicsReady = false;
	bool bSkirtPhysicsReady = false;
	bool bPendingPhysicsReset = false;
	TWeakObjectPtr<const USkeleton> ConfiguredSkeleton;

	// 当前 LOD 下的上半身骨骼掩码（上半身及其子孙）
	TBitArray<> UpperBodyMask;
};

/**
 * 主角 Lily 原生动画实例：无需手动连线 AnimGraph，自动加载重定向动作并驱动流畅移动、动态持枪与 KawaiiPhysics。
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
