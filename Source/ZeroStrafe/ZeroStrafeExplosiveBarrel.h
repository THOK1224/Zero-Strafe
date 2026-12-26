// 白模油桶。收到其他油桶的伤害后延迟爆炸。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TimerManager.h"
#include "ZeroStrafeExplosiveBarrel.generated.h"

UCLASS()
class AZeroStrafeExplosiveBarrel : public AActor
{
	GENERATED_BODY()

public:
	AZeroStrafeExplosiveBarrel();
	virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* InstigatorController, AActor* Causer) override;

private:
	virtual void BeginPlay() override;
	bool bHasExploded = false;
	FTimerHandle Fuse;
	void Explode();
};
