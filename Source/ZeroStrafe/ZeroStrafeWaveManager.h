// 每个白模关卡放置一个，按带标签的 TargetPoint 调度出场。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ZeroStrafeDataTypes.h"
#include "ZeroStrafeWaveManager.generated.h"

DECLARE_MULTICAST_DELEGATE_OneParam(FZeroStrafeAliveChanged, int32);

UCLASS()
class AZeroStrafeWaveManager : public AActor
{
	GENERATED_BODY()

public:
	AZeroStrafeWaveManager();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** 每名敌人死亡时仅回报一次。 */
	void EnemyKilled(int32 Points);
	FZeroStrafeAliveChanged OnAliveChanged;
	int32 WaveIndex = 0;
	int32 AliveEnemies = 0;
	int32 Score = 0;
	float Elapsed = 0;
	float Countdown = -1;
	bool bVictory = false;
	bool bSetupFailed = false;

protected:
	virtual void BeginEncounters();
	virtual void UpdateEncounters(float DeltaSeconds);
	struct FGroup
	{
		FZeroStrafeWaveConfigRow Row;
		FZeroStrafeEnemyStatsRow Enemy;
		FZeroStrafeWeaponStatsRow Weapon;
		TArray<FTransform> Points;
		int32 Spawned = 0;
		float Due = 0;
	};
	TWeakObjectPtr<class AZeroStrafeCharacter> Player;
	class AZeroStrafeEnemyBase* SpawnEnemy(FGroup& Group);

private:
	TArray<FGroup> Groups;
	int32 FinalWave = 0;
	float ClearDelay = 0;
	bool LoadGroups();
	void StartWave();
};
