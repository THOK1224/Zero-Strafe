// 两种无骨骼 Boss 复用白模角色碰撞和波次回报。
#pragma once

#include "CoreMinimal.h"
#include "ZeroStrafeEnemyBase.h"
#include "ZeroStrafeBossBase.generated.h"

UCLASS()
class AZeroStrafeBossBase : public AZeroStrafeEnemyBase
{
	GENERATED_BODY()

public:
	AZeroStrafeBossBase();
	virtual void CombatTick(float DeltaSeconds, const FVector& ToPlayer) override;

private:
	virtual void BeginPlay() override;
	void UpdateBody(float Scale, float Stretch);
	float MeshScale = 1.f;
	float MeshBottom = -50.f;
	enum class ESkill { Pursuit, Slam, Ring, Charge, Fuse };
	ESkill Skill = ESkill::Pursuit;
	float Age = 0;
	float Cooldown = 0;
	float OrbTimer = 0;
	float Angle = 0;
	float SlamGroundZ = 0;
	float PrevRingFront = 0;
	int32 Fired = 0;
	bool bHit = false;
	FVector Direction = FVector::ZeroVector;
	struct FOrb
	{
		FVector Position;
		FVector Velocity;
		float Distance = 0;
	};
	TArray<FOrb> Orbs;
	void Barrage(float DeltaSeconds, const FVector& ToPlayer);
	void Charge(float DeltaSeconds);
};
