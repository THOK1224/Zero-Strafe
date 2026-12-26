/**
 *******************************************************************************
 * @file  ZeroStrafeLilyAnimInstance.h
 * @brief 主角 Lily 原生 C++ 动画实例：状态机驱动 + 上半身动作叠加 + KawaiiPhysics
 *        头发/裙摆动态物理，并提供编辑器下自动创建 WeaponSocket 的辅助接口。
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

private:
	void ConfigurePhysicsNodes(const FBoneContainer& InBoneContainer);
	void RebuildUpperBodyMask(const FBoneContainer& InBoneContainer);
	const UAnimSequence* SelectBaseSequence(bool& bOutLoop, float& OutTime) const;
	const UAnimSequence* SelectUpperBodyAction(float& OutTime, float& OutAlpha) const;

	// 游戏线程采样的角色状态快照
	float GroundSpeed = 0.f;
	float LocalForward = 0.f;
	float LocalRight = 0.f;
	bool bIsFalling = false;
	bool bIsRolling = false;
	bool bIsAiming = false;
	bool bIsDead = false;

	// 基础循环与单次动作时钟
	float BaseLoopTime = 0.f;
	float RollTime = 0.f;
	float DeathTime = 0.f;
	float FireActionTime = -1.f;
	float ReloadActionTime = -1.f;
	float HitReactActionTime = -1.f;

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
	const UAnimSequence* SeqJumpFall = nullptr;
	const UAnimSequence* SeqDash = nullptr;
	const UAnimSequence* SeqDeath = nullptr;
	const UAnimSequence* SeqFire = nullptr;
	const UAnimSequence* SeqReload = nullptr;
	const UAnimSequence* SeqHitReact = nullptr;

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
 * 主角 Lily 原生动画实例：无需手动连线 AnimGraph，自动加载重定向动作并驱动 KawaiiPhysics。
 */
UCLASS(Blueprintable)
class ZEROSTRAFE_API UZeroStrafeLilyAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UZeroStrafeLilyAnimInstance();

	virtual void NativeInitializeAnimation() override;
	virtual void NativeUninitializeAnimation() override;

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
	TObjectPtr<UAnimSequence> AnimJumpFall;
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
