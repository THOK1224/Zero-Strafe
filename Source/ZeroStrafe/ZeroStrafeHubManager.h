// 仅在 Sector-01 放置，复用竞技场的战斗表、计分与敌人生成。
#pragma once

#include "CoreMinimal.h"
#include "ZeroStrafeWaveManager.h"
#include "ZeroStrafeHubManager.generated.h"

UCLASS()
class AZeroStrafeHubManager : public AZeroStrafeWaveManager
{
	GENERATED_BODY()

public:
	/** 消费附近交互点的 F 键。没有目标时保留武器检视。 */
	bool Interact();
	FString GetPrompt() const;
	int32 GetBeaconCount() const { return Captured.Num(); }
	bool IsFinale() const { return bFinale; }

	UPROPERTY(EditInstanceOnly, Category="Sector")
	TArray<TObjectPtr<class USoundBase>> Voices;

	/** 按关卡中屏障的第二个标签独立开关扩展口。 */
	UFUNCTION(BlueprintCallable, Category="Sector")
	void SetGateLocked(FName Gate, bool bLocked);

protected:
	virtual void BeginEncounters() override;
	virtual void UpdateEncounters(float DeltaSeconds) override;

private:
	class ATargetPoint* Nearby() const;
	void StartFight(FName Zone, bool bBosses);
	void UpdatePatrols();
	struct FPatrol
	{
		FTransform Center;
		TArray<TWeakObjectPtr<AZeroStrafeEnemyBase>> Members;
		float ReadyAt = 0;
	};
	TArray<FPatrol> Patrols;
	float NextPatrolCheck = 0;
	float TrialEnd = 0;
	TArray<TWeakObjectPtr<AZeroStrafeEnemyBase>> TrialEnemies;
	TArray<TWeakObjectPtr<class ATargetPoint>> Nodes;
	TMap<FName, FVector> Exits;
	TMap<FName, TArray<FTransform>> Spawns;
	TArray<FGroup> Pending;
	TSet<FName> Captured;
	FName ActiveZone;
	FVector Summit;
	float NextSupply = 0;
	bool bFinale = false;
	int32 VoiceIndex = 0;
};
