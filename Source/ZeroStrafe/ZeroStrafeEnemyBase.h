// 白模敌人共用角色移动、伤害和战斗表。Boss 复用生命与死亡回报。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ZeroStrafeDataTypes.h"
#include "ZeroStrafeCombat.h"
#include "ZeroStrafeEnemyBase.generated.h"

class AZeroStrafeCharacter;
class AZeroStrafeWaveManager;

UCLASS()
class AZeroStrafeEnemyBase : public ACharacter
{
	GENERATED_BODY()

public:
	AZeroStrafeEnemyBase();
	/** 在 FinishSpawning 前绑定表行和当前关卡的目标。 */
	void InitializeEnemy(FName Id, const FZeroStrafeEnemyStatsRow& Row, const FZeroStrafeWeaponStatsRow& Gun,
		AZeroStrafeWaveManager* WaveManager, AZeroStrafeCharacter* Target);
	virtual void Tick(float DeltaSeconds) override;
	virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* InstigatorController, AActor* Causer) override;
	bool IsHeadHit(const FHitResult& Hit) const;
	bool IsClutch() const { return bClutch; }
	int32 GetPendingWhiffs() const { return Whiffs; }
	bool IsWhiffStunned(float Now) const { return Now < StunnedUntil; }
	bool IsWhiffOnCooldown(float Now) const { return Now < WhiffReady; }
#if WITH_DEV_AUTOMATION_TESTS
	FVector LastMissDirection = FVector::ZeroVector;
#endif
	float GetHealth() const { return Health; }
	bool IsPatrol() const { return bMelee || bShooter; }
	float GetAttackDamage() const { return Weapon.DamagePerShot; }
	const FZeroStrafeEnemyStatsRow& GetStats() const { return Stats; }

protected:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<class UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Head;
	TWeakObjectPtr<AZeroStrafeCharacter> Player;
	FName EnemyId;
	FZeroStrafeEnemyStatsRow Stats;
	FZeroStrafeWeaponStatsRow Weapon;
	virtual void CombatTick(float DeltaSeconds, const FVector& ToPlayer);
	void Advance(const FVector& Desired);

private:
	TWeakObjectPtr<AZeroStrafeWaveManager> Manager;
	ZeroStrafe::FMagazine Ammo;
	float Health = 0;
	float StrafeTime = 0;
	float Side = 1;
	float NextBurst = 0;
	int32 BurstShots = 0;
	int32 Whiffs = 0;
	float StunnedUntil = 0;
	float WhiffReady = 0;
	float LockStart = -1;
	FVector LockedDirection = FVector::ZeroVector;
	bool bClutch = false;
	bool bMelee = false, bShooter = false;
	FVector PatrolOrigin, RestScale;
	float Lunge = 0.f;
	void AliveChanged(int32 Count);
	void Sniper(float Now, const FVector& Aim, bool bVisible);
	void Shoot(FVector Direction, bool bMiss);
};
