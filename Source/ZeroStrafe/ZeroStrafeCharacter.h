#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ZeroStrafeCombat.h"
#include "ZeroStrafeDataTypes.h"
#include "ZeroStrafeCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UInputAction;
class UZeroStrafeStardustTracerComponent;
struct FInputActionValue;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FZeroStrafeShot, const FHitResult&, Hit, FName, MuzzleTag, bool, bHitEnemy);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FZeroStrafeCombatEvent);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FZeroStrafeHitTaken, float, AppliedDamage);

/**
 * 第三人称移动、越肩射击与受击状态。
 */
UCLASS(abstract)
class AZeroStrafeCharacter : public ACharacter
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	USpringArmComponent* CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	UCameraComponent* FollowCamera;

protected:
	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* JumpAction;

	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* MoveAction;

	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* LookAction;

	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* MouseLookAction;

public:
	AZeroStrafeCharacter();
	virtual void Tick(float DeltaSeconds) override;
	virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* InstigatorController, AActor* Causer) override;

	/** 每次实际出膛广播，供枪口火光、弹孔、震屏和命中提示使用。 */
	UPROPERTY(BlueprintAssignable, Category="Combat")
	FZeroStrafeShot OnShot;

	UPROPERTY(BlueprintAssignable, Category="Combat")
	FZeroStrafeCombatEvent OnRollStarted;
	UPROPERTY(BlueprintAssignable, Category="Combat")
	FZeroStrafeCombatEvent OnRollEnded;
	/** 动画蓝图在出生、翻滚起止时重置物理。 */
	UPROPERTY(BlueprintAssignable, Category="Combat")
	FZeroStrafeCombatEvent OnResetDynamicsRequested;
	UPROPERTY(BlueprintAssignable, Category="Combat")
	FZeroStrafeCombatEvent OnReloadStarted;
	UPROPERTY(BlueprintAssignable, Category="Combat")
	FZeroStrafeHitTaken OnHitTaken;

	UFUNCTION(BlueprintCallable, Category="Combat")
	void CancelInspection();
	UFUNCTION(BlueprintCallable, Exec, Category="Combat")
	void ToggleGodMode();
	UFUNCTION(BlueprintPure, Category="Combat")
	bool IsInvulnerable() const;
	UFUNCTION(BlueprintPure, Category="Combat")
	bool IsGodMode() const { return bGodMode; }

	const ZeroStrafe::FMagazine& GetMagazine() const { return Magazine; }
	float GetHealth() const { return Health; }
	bool IsInspecting() const { return InspectAge >= 0.f; }
	float GetLastHitTime() const { return LastHitTime; }
	bool IsFinished() const { return bFinished; }
	bool IsAiming() const { return bAiming; }
	bool IsFiring() const { return bFiring; }
	bool IsRolling() const { return bRolling; }
	bool IsSprinting() const { return bSprinting; }
	bool IsReloading() const { return Magazine.ReloadUntil > 0.0; }
	bool IsCombatAimActive() const;
	bool IsFreeOrientMode() const { return bFreeOrientActive; }
	float GetAimPitchDeg() const;
	FVector GetAimTargetWorld() const { return AimTargetWorld; }
	UZeroStrafeStardustTracerComponent* GetStardustTracer() const { return StardustTracer; }
	USkeletalMeshComponent* GetLocomotionDriverMesh() const { return LocomotionDriverMesh; }
	void FinishMatch();
	/** 终端补给，恢复生命和弹药并短时增加伤害。 */
	void Resupply();
	float GetBoostUntil() const { return BoostUntil; }

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	void Move(const FInputActionValue& Value);
	void Look(const FInputActionValue& Value);

public:
	/** 处理移动输入（Right 为左右，Forward 为前后） */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoMove(float Right, float Forward);

	/** 处理视角输入 */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoLook(float Yaw, float Pitch);

	/** 开始跳跃 */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoJumpStart();

	/** 结束跳跃 */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoJumpEnd();

	FORCEINLINE USpringArmComponent* GetCameraBoom() const { return CameraBoom; }
	FORCEINLINE UCameraComponent* GetFollowCamera() const { return FollowCamera; }

private:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Combat", meta=(AllowPrivateAccess="true"))
	TObjectPtr<class UStaticMeshComponent> Rifle;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Combat", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UZeroStrafeStardustTracerComponent> StardustTracer;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Animation", meta=(AllowPrivateAccess="true"))
	TObjectPtr<USkeletalMeshComponent> LocomotionDriverMesh;
	FVector RifleRestLocation = FVector(56, 28, 37);
	FZeroStrafeWeaponStatsRow Weapon;
	ZeroStrafe::FMagazine Magazine;
	float Health = 100.f;
	float BoostUntil = 0.f;
	float LastHitTime = -1.f;
	float LastFireTime = -10.f;
	float InspectAge = -1.f;
	float RollStart = -2.f;
	FVector RollDirection = FVector::ZeroVector;
	FVector AimTargetWorld = FVector::ZeroVector;
	FRotator Recoil = FRotator::ZeroRotator;
	bool bRolling = false;
	bool bSprinting = false;
	bool bAiming = false;
	bool bFiring = false;
	bool bFinished = false;
	bool bGodMode = false;
	bool bFreeOrientActive = true;
	void InitLocomotionDriver();
	void UpdateCharacterOrientation(float DeltaSeconds);
	void UpdateAimTargetWorld();
	void StartSprint();
	void StopSprint();
	void StartAim();
	void StopAim();
	void Roll();
	void EndRoll();
	void StartFire();
	void StopFire();
	void Fire();
	void Reload();
	void Inspect();
};
