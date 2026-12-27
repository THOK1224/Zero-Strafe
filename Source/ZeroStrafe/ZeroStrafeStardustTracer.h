/**
 *******************************************************************************
 * @file  ZeroStrafeStardustTracer.h
 * @brief 轻量对象池星尘弹道特效组件：纯着色器 Unlit Additive 冰蓝曳光光丝、
 *        沿途四角微星芒与命中星花（爆头偏淡金），UPROPERTY 强持有池对象防 GC。
 *******************************************************************************
 */
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "ZeroStrafeStardustTracer.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * 挂在主角上的对象池弹道与星尘命中反馈组件，空闲时自动关闭 Tick 以保持零开销。
 */
UCLASS(ClassGroup=(ZeroStrafe), meta=(BlueprintSpawnableComponent))
class ZEROSTRAFE_API UZeroStrafeStardustTracerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UZeroStrafeStardustTracerComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** 生成一发克制冰蓝星尘曳光、4–5 颗沿途微星芒以及命中微星花。 */
	void SpawnShotTracer(
		const FVector& MuzzlePos,
		const FVector& ImpactPos,
		const FVector& ImpactNormal,
		bool bHitSomething,
		bool bHeadshot);

	int32 GetActiveTracerCount() const { return ActiveTracerCount; }
	int32 GetActiveStarCount() const { return ActiveStarCount; }
	int32 GetTotalShotsSpawned() const { return TotalShotsSpawned; }
	int32 GetTracerPoolCapacity() const { return TracerPool.Num(); }
	int32 GetStarPoolCapacity() const { return StarPool.Num(); }

private:
	struct FTracerSlot
	{
		UStaticMeshComponent* Mesh = nullptr;
		UMaterialInstanceDynamic* MID = nullptr;
		FVector Start = FVector::ZeroVector;
		FVector End = FVector::ZeroVector;
		FVector Dir = FVector::ForwardVector;
		float TotalDist = 0.f;
		float WidthCm = 7.5f;
		float Age = 0.f;
		float FlightDuration = 0.055f;
		float FadeDuration = 0.145f;
		float BaseEmissive = 7.5f;
		bool bActive = false;
	};

	struct FStarSlot
	{
		UStaticMeshComponent* Mesh = nullptr;
		UMaterialInstanceDynamic* MID = nullptr;
		FVector Pos = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		float Age = 0.f;
		float Lifetime = 0.25f;
		float StartSizeCm = 11.0f;
		float PeakSizeCm = 15.0f;
		float BaseOpacity = 0.85f;
		float BaseEmissive = 7.5f;
		float RollRad = 0.f;
		float SpinRate = 1.8f;
		bool bActive = false;
	};

	void InitializePool();
	void SpawnStarInternal(
		const FVector& Pos,
		const FVector& Velocity,
		float Lifetime,
		float StartSizeCm,
		float PeakSizeCm,
		float BaseOpacity,
		float BaseEmissive,
		bool bGoldTint);
	void UpdateTracers(float DeltaTime, const FVector& CamPos, const FVector& CamUp);
	void UpdateStars(float DeltaTime, const FVector& CamPos);

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> PlaneMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> BeamMasterMaterial;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> StarMasterMaterial;

	// 使用 UPROPERTY 强引用全部池化组件与动态材质实例，防止 GC 回收导致弹道消失
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> ManagedComponents;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> ManagedMIDs;

	TArray<FTracerSlot> TracerPool;
	TArray<FStarSlot> StarPool;
	int32 NextTracerCursor = 0;
	int32 NextStarCursor = 0;
	int32 ActiveTracerCount = 0;
	int32 ActiveStarCount = 0;
	int32 TotalShotsSpawned = 0;
	bool bPoolInitialized = false;
};
