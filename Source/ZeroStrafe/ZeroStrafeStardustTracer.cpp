/**
 *******************************************************************************
 * @file  ZeroStrafeStardustTracer.cpp
 * @brief 轻量对象池星尘弹道特效实现：纯着色器 Additive 光丝/四角星芒与稳定相机朝向。
 *******************************************************************************
 */
#include "ZeroStrafeStardustTracer.h"
#include "ZeroStrafe.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

namespace
{
	constexpr int32 TRACER_POOL_SIZE = 12;
	constexpr int32 STAR_POOL_SIZE = 36;

	const FLinearColor IceBlueBeamColor(0.32f, 0.86f, 1.00f, 1.0f);
	const FLinearColor HeadshotBeamColor(0.68f, 0.94f, 1.00f, 1.0f);
	const FLinearColor IceStarColor(0.45f, 0.90f, 1.00f, 1.0f);
	const FLinearColor GoldStarColor(1.00f, 0.86f, 0.52f, 1.0f);

	FQuat BuildRibbonRotation(const FVector& BeamDir, const FVector& BeamCenter, const FVector& CamPos, const FVector& CamUp)
	{
		// 当玩家沿相机正前方射击时，ToCam 几乎平行于 BeamDir；平滑混入 CamUp 防止侧向轴退化导致光丝缩成零宽
		FVector ToCam = (CamPos - BeamCenter).GetSafeNormal();
		const float Parallel = FMath::Abs(FVector::DotProduct(ToCam, BeamDir));
		if (ToCam.IsNearlyZero() || Parallel > 0.92f)
		{
			const FVector FallbackUp = (FMath::Abs(FVector::DotProduct(CamUp, BeamDir)) < 0.95f)
				? CamUp
				: (FMath::Abs(BeamDir.Z) < 0.95f ? FVector::UpVector : FVector::RightVector);
			const float Blend = FMath::Clamp((Parallel - 0.92f) / 0.07f, 0.f, 1.f);
			ToCam = FMath::Lerp(ToCam, FallbackUp, Blend).GetSafeNormal();
		}
		const FVector Side = FVector::CrossProduct(BeamDir, ToCam).GetSafeNormal();
		const FVector Normal = FVector::CrossProduct(Side, BeamDir).GetSafeNormal();
		// /Engine/BasicShapes/Plane：X 对应 UV.U（光丝宽度），Y 对应 UV.V（飞行方向），Z 朝向相机
		return FMatrix(Side, BeamDir, Normal, FVector::ZeroVector).ToQuat();
	}

	FQuat BuildBillboardRotation(const FVector& Pos, const FVector& CamPos, float RollRad)
	{
		FVector Normal = (CamPos - Pos).GetSafeNormal();
		if (Normal.IsNearlyZero())
		{
			Normal = FVector::UpVector;
		}
		const FVector RefUp = FMath::Abs(Normal.Z) < 0.96f ? FVector::UpVector : FVector::ForwardVector;
		const FVector Right0 = FVector::CrossProduct(RefUp, Normal).GetSafeNormal();
		const FVector Up0 = FVector::CrossProduct(Normal, Right0).GetSafeNormal();

		const float C = FMath::Cos(RollRad);
		const float S = FMath::Sin(RollRad);
		const FVector XAxis = Right0 * C + Up0 * S;
		const FVector YAxis = -Right0 * S + Up0 * C;
		return FMatrix(XAxis, YAxis, Normal, FVector::ZeroVector).ToQuat();
	}

	void ResolveCameraBasis(const UWorld* World, const AActor* Owner, FVector& OutCamPos, FVector& OutCamUp)
	{
		if (World)
		{
			if (const APlayerCameraManager* CamMgr = UGameplayStatics::GetPlayerCameraManager(World, 0))
			{
				OutCamPos = CamMgr->GetCameraLocation();
				OutCamUp = CamMgr->GetCameraRotation().Quaternion().GetUpVector();
				return;
			}
		}
		OutCamPos = Owner ? (Owner->GetActorLocation() + FVector(0.f, 0.f, 80.f)) : FVector::ZeroVector;
		OutCamUp = FVector::UpVector;
	}
}

/* ============================================================================
 *
 * 【第 1 层】生命周期与固定对象池初始化区
 *
 * ==========================================================================*/

UZeroStrafeStardustTracerComponent::UZeroStrafeStardustTracerComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UZeroStrafeStardustTracerComponent::BeginPlay()
{
	Super::BeginPlay();
	InitializePool();
}

void UZeroStrafeStardustTracerComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (UStaticMeshComponent* Comp : ManagedComponents)
	{
		if (Comp)
		{
			Comp->DestroyComponent();
		}
	}
	ManagedComponents.Reset();
	ManagedMIDs.Reset();
	TracerPool.Reset();
	StarPool.Reset();
	ActiveTracerCount = 0;
	ActiveStarCount = 0;
	bPoolInitialized = false;
	Super::EndPlay(EndPlayReason);
}

void UZeroStrafeStardustTracerComponent::InitializePool()
{
	if (bPoolInitialized)
	{
		return;
	}
	AActor* Owner = GetOwner();
	if (!Owner)
	{
		return;
	}

	PlaneMesh = Cast<UStaticMesh>(FSoftObjectPath(TEXT("/Engine/BasicShapes/Plane.Plane")).TryLoad());
	BeamMasterMaterial = Cast<UMaterialInterface>(
		FSoftObjectPath(TEXT("/Game/ZeroStrafe/Materials/VFX/M_Stardust_Beam.M_Stardust_Beam")).TryLoad());
	StarMasterMaterial = Cast<UMaterialInterface>(
		FSoftObjectPath(TEXT("/Game/ZeroStrafe/Materials/VFX/M_Stardust_Star.M_Stardust_Star")).TryLoad());

	UMaterialInterface* FallbackMat = Cast<UMaterialInterface>(
		FSoftObjectPath(TEXT("/Game/ZeroStrafe/Materials/Master/M_Anime_Unlit_Trans.M_Anime_Unlit_Trans")).TryLoad());
	if (!FallbackMat)
	{
		FallbackMat = Cast<UMaterialInterface>(
			FSoftObjectPath(TEXT("/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial")).TryLoad());
	}
	if (!BeamMasterMaterial) BeamMasterMaterial = FallbackMat;
	if (!StarMasterMaterial) StarMasterMaterial = FallbackMat;

	auto CreatePooledQuad = [&](const TCHAR* NamePrefix, int32 Index, UMaterialInterface* MasterMat, const FLinearColor& DefaultTint) -> TPair<UStaticMeshComponent*, UMaterialInstanceDynamic*>
	{
		const FName CompName(*FString::Printf(TEXT("%s_%02d"), NamePrefix, Index));
		UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Owner, CompName);
		if (!Comp)
		{
			return {nullptr, nullptr};
		}
		Owner->AddInstanceComponent(Comp);
		Comp->SetStaticMesh(PlaneMesh);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetCastShadow(false);
		Comp->bAffectDistanceFieldLighting = false;
		Comp->bReceivesDecals = false;
		Comp->SetCanEverAffectNavigation(false);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetAbsolute(true, true, true);
		Comp->SetHiddenInGame(true);
		Comp->SetVisibility(false, false);

		UMaterialInstanceDynamic* MID = nullptr;
		if (MasterMat)
		{
			MID = UMaterialInstanceDynamic::Create(MasterMat, Comp);
			if (MID)
			{
				MID->SetVectorParameterValue(TEXT("TintColor"), DefaultTint);
				MID->SetScalarParameterValue(TEXT("EmissiveBoost"), 7.5f);
				MID->SetScalarParameterValue(TEXT("OpacityMultiplier"), 0.0f);
				Comp->SetMaterial(0, MID);
				ManagedMIDs.Add(MID);
			}
		}

		Comp->RegisterComponent();
		ManagedComponents.Add(Comp);
		return {Comp, MID};
	};

	TracerPool.SetNum(TRACER_POOL_SIZE);
	for (int32 i = 0; i < TRACER_POOL_SIZE; ++i)
	{
		const auto Pair = CreatePooledQuad(TEXT("StardustBeam"), i, BeamMasterMaterial.Get(), IceBlueBeamColor);
		TracerPool[i].Mesh = Pair.Key;
		TracerPool[i].MID = Pair.Value;
	}

	StarPool.SetNum(STAR_POOL_SIZE);
	for (int32 i = 0; i < STAR_POOL_SIZE; ++i)
	{
		const auto Pair = CreatePooledQuad(TEXT("StardustGlint"), i, StarMasterMaterial.Get(), IceStarColor);
		StarPool[i].Mesh = Pair.Key;
		StarPool[i].MID = Pair.Value;
	}

	bPoolInitialized = true;
}

/* ============================================================================
 *
 * 【第 2 层】对外发射接口与逐帧池化更新区
 *
 * ==========================================================================*/

void UZeroStrafeStardustTracerComponent::SpawnShotTracer(
	const FVector& MuzzlePos,
	const FVector& ImpactPos,
	const FVector& ImpactNormal,
	bool bHitSomething,
	bool bHeadshot)
{
	if (!bPoolInitialized)
	{
		InitializePool();
	}
	if (TracerPool.IsEmpty())
	{
		return;
	}

	const FVector Delta = ImpactPos - MuzzlePos;
	const float RawDist = Delta.Size();
	if (RawDist < 20.f)
	{
		return;
	}
	const FVector Dir = Delta / RawDist;
	const float VisDist = FMath::Min(RawDist - 10.f, 12000.f);
	if (VisDist < 15.f)
	{
		return;
	}
	const FVector Start = MuzzlePos + Dir * 10.f;
	const FVector End = Start + Dir * VisDist;

	FVector CamPos, CamUp;
	ResolveCameraBasis(GetWorld(), GetOwner(), CamPos, CamUp);

	// 1) 激活冰蓝/浅青半透明曳光光丝：弹头 0.05–0.07s 飞抵落点，光丝沿整条弹道短暂驻留 0.14s 后收细渐隐
	FTracerSlot& Beam = TracerPool[NextTracerCursor];
	NextTracerCursor = (NextTracerCursor + 1) % TracerPool.Num();
	if (!Beam.bActive)
	{
		++ActiveTracerCount;
	}
	Beam.bActive = true;
	Beam.Start = Start;
	Beam.End = End;
	Beam.Dir = Dir;
	Beam.TotalDist = VisDist;
	Beam.WidthCm = bHeadshot ? 9.0f : 7.5f;
	Beam.Age = 0.f;
	Beam.FlightDuration = FMath::Clamp(VisDist / 38000.f, 0.045f, 0.070f);
	Beam.FadeDuration = 0.145f;
	Beam.BaseEmissive = bHeadshot ? 10.0f : 7.5f;

	if (Beam.Mesh)
	{
		const float InitLen = FMath::Clamp(VisDist * 0.35f, 40.f, VisDist);
		const FVector InitMid = Start + Dir * (InitLen * 0.5f);
		Beam.Mesh->SetWorldLocationAndRotation(InitMid, BuildRibbonRotation(Dir, InitMid, CamPos, CamUp));
		Beam.Mesh->SetWorldScale3D(FVector(Beam.WidthCm * 0.01f, InitLen * 0.01f, 1.f));
		Beam.Mesh->SetHiddenInGame(false);
		Beam.Mesh->SetVisibility(true, false);
	}
	if (Beam.MID)
	{
		Beam.MID->SetVectorParameterValue(TEXT("TintColor"), bHeadshot ? HeadshotBeamColor : IceBlueBeamColor);
		Beam.MID->SetScalarParameterValue(TEXT("EmissiveBoost"), Beam.BaseEmissive);
		Beam.MID->SetScalarParameterValue(TEXT("OpacityMultiplier"), 0.95f);
	}

	// 2) 沿弹道散布 4–5 颗克制微型星芒（跳过前 150 cm 避开准星，0.22–0.32s 迅速衰减）
	const int32 StarCount = FMath::Clamp(FMath::RoundToInt(VisDist / 420.f), 4, 5);
	const FVector RefUp = FMath::Abs(Dir.Z) < 0.95f ? FVector::UpVector : FVector::RightVector;
	const FVector OrthoRight = FVector::CrossProduct(RefUp, Dir).GetSafeNormal();
	const FVector OrthoUp = FVector::CrossProduct(Dir, OrthoRight).GetSafeNormal();
	const float MinT = FMath::Clamp(150.f / VisDist, 0.16f, 0.62f);
	const float MaxT = 0.88f;

	if (MaxT > MinT + 0.05f)
	{
		for (int32 i = 0; i < StarCount; ++i)
		{
			const float BaseFrac = (static_cast<float>(i) + 0.5f) / static_cast<float>(StarCount);
			const float T = FMath::Clamp(FMath::Lerp(MinT, MaxT, BaseFrac) + FMath::FRandRange(-0.06f, 0.06f), MinT, MaxT);
			const float RadialAngle = FMath::FRandRange(0.f, 2.f * PI);
			const float RadialOff = FMath::FRandRange(3.f, 10.f);
			const FVector RadialDir = OrthoRight * FMath::Cos(RadialAngle) + OrthoUp * FMath::Sin(RadialAngle);
			const FVector Pos = Start + Dir * (VisDist * T) + RadialDir * RadialOff;
			const FVector Vel = RadialDir * FMath::FRandRange(12.f, 28.f) + Dir * FMath::FRandRange(20.f, 50.f);
			const bool bGoldAccent = (i == StarCount / 2) || bHeadshot;
			SpawnStarInternal(
				Pos,
				Vel,
				FMath::FRandRange(0.22f, 0.32f),
				FMath::FRandRange(10.0f, 12.5f),
				FMath::FRandRange(13.5f, 16.5f),
				0.85f,
				bGoldAccent ? 8.0f : 7.0f,
				bGoldAccent);
		}
	}

	// 3) 命中点微星花反馈（普通命中冰蓝清脆，爆头略偏淡金且更醒目）
	if (bHitSomething)
	{
		const FVector N = ImpactNormal.IsNearlyZero() ? (-Dir) : ImpactNormal.GetSafeNormal();
		const FVector ImpactCenter = ImpactPos + N * 4.5f;
		SpawnStarInternal(
			ImpactCenter,
			N * 20.f,
			bHeadshot ? 0.28f : 0.22f,
			bHeadshot ? 16.0f : 13.0f,
			bHeadshot ? 28.0f : 22.0f,
			0.95f,
			bHeadshot ? 12.0f : 9.0f,
			bHeadshot);

		for (int32 k = 0; k < 2; ++k)
		{
			const FVector Scatter = (N + FMath::VRand() * 0.65f).GetSafeNormal();
			SpawnStarInternal(
				ImpactCenter + Scatter * 4.f,
				Scatter * FMath::FRandRange(55.f, 95.f),
				FMath::FRandRange(0.18f, 0.25f),
				8.5f,
				bHeadshot ? 15.0f : 12.0f,
				0.82f,
				bHeadshot ? 9.5f : 7.5f,
				bHeadshot || (k == 1));
		}
	}

	++TotalShotsSpawned;
	SetComponentTickEnabled(true);
}

void UZeroStrafeStardustTracerComponent::SpawnStarInternal(
	const FVector& Pos,
	const FVector& Velocity,
	float Lifetime,
	float StartSizeCm,
	float PeakSizeCm,
	float BaseOpacity,
	float BaseEmissive,
	bool bGoldTint)
{
	if (StarPool.IsEmpty())
	{
		return;
	}
	FStarSlot& Star = StarPool[NextStarCursor];
	NextStarCursor = (NextStarCursor + 1) % StarPool.Num();
	if (!Star.bActive)
	{
		++ActiveStarCount;
	}
	Star.bActive = true;
	Star.Pos = Pos;
	Star.Velocity = Velocity;
	Star.Age = 0.f;
	Star.Lifetime = FMath::Max(0.08f, Lifetime);
	Star.StartSizeCm = StartSizeCm;
	Star.PeakSizeCm = PeakSizeCm;
	Star.BaseOpacity = BaseOpacity;
	Star.BaseEmissive = BaseEmissive;
	Star.RollRad = FMath::FRandRange(0.f, 2.f * PI);
	Star.SpinRate = FMath::FRandRange(-3.0f, 3.0f);

	FVector CamPos, CamUp;
	ResolveCameraBasis(GetWorld(), GetOwner(), CamPos, CamUp);
	if (Star.MID)
	{
		Star.MID->SetVectorParameterValue(TEXT("TintColor"), bGoldTint ? GoldStarColor : IceStarColor);
		Star.MID->SetScalarParameterValue(TEXT("EmissiveBoost"), BaseEmissive);
		Star.MID->SetScalarParameterValue(TEXT("OpacityMultiplier"), BaseOpacity);
	}
	if (Star.Mesh)
	{
		Star.Mesh->SetWorldLocationAndRotation(Pos, BuildBillboardRotation(Pos, CamPos, Star.RollRad));
		Star.Mesh->SetWorldScale3D(FVector(StartSizeCm * 0.01f, StartSizeCm * 0.01f, 1.f));
		Star.Mesh->SetHiddenInGame(false);
		Star.Mesh->SetVisibility(true, false);
	}
}

void UZeroStrafeStardustTracerComponent::UpdateTracers(float DeltaTime, const FVector& CamPos, const FVector& CamUp)
{
	for (FTracerSlot& Beam : TracerPool)
	{
		if (!Beam.bActive)
		{
			continue;
		}
		Beam.Age += DeltaTime;
		const float TotalLife = Beam.FlightDuration + Beam.FadeDuration;
		if (Beam.Age >= TotalLife)
		{
			Beam.bActive = false;
			ActiveTracerCount = FMath::Max(0, ActiveTracerCount - 1);
			if (Beam.Mesh)
			{
				Beam.Mesh->SetHiddenInGame(true);
				Beam.Mesh->SetVisibility(false, false);
			}
			continue;
		}

		// 弹头快速延伸至命中点，拖尾从枪口平滑追赶收拢并淡出，保证白天光照下清晰可见且不拖泥带水
		const float HeadAlpha = FMath::Clamp(Beam.Age / FMath::Max(KINDA_SMALL_NUMBER, Beam.FlightDuration), 0.f, 1.f);
		const float TailAlpha = FMath::Clamp((Beam.Age - Beam.FlightDuration * 0.45f) / FMath::Max(KINDA_SMALL_NUMBER, Beam.FadeDuration), 0.f, 1.f);
		const float HeadDist = HeadAlpha * Beam.TotalDist;
		const float TailDist = FMath::Min(HeadDist - 12.f, FMath::Pow(TailAlpha, 1.35f) * Beam.TotalDist);
		const float ClampedTail = FMath::Max(0.f, TailDist);
		const float CurLen = FMath::Max(12.f, HeadDist - ClampedTail);
		const FVector MidPos = Beam.Start + Beam.Dir * (0.5f * (HeadDist + ClampedTail));

		const float FadeAlpha = (Beam.Age <= Beam.FlightDuration)
			? 1.f
			: FMath::Pow(FMath::Clamp(1.f - (Beam.Age - Beam.FlightDuration) / FMath::Max(KINDA_SMALL_NUMBER, Beam.FadeDuration), 0.f, 1.f), 1.35f);

		if (Beam.Mesh)
		{
			const float CurWidth = Beam.WidthCm * FMath::Lerp(0.35f, 1.0f, FadeAlpha);
			Beam.Mesh->SetWorldLocationAndRotation(MidPos, BuildRibbonRotation(Beam.Dir, MidPos, CamPos, CamUp));
			Beam.Mesh->SetWorldScale3D(FVector(CurWidth * 0.01f, CurLen * 0.01f, 1.f));
		}
		if (Beam.MID)
		{
			Beam.MID->SetScalarParameterValue(TEXT("OpacityMultiplier"), 0.95f * FadeAlpha);
			Beam.MID->SetScalarParameterValue(TEXT("EmissiveBoost"), Beam.BaseEmissive * FMath::Lerp(0.35f, 1.0f, FadeAlpha));
		}
	}
}

void UZeroStrafeStardustTracerComponent::UpdateStars(float DeltaTime, const FVector& CamPos)
{
	for (FStarSlot& Star : StarPool)
	{
		if (!Star.bActive)
		{
			continue;
		}
		Star.Age += DeltaTime;
		if (Star.Age >= Star.Lifetime)
		{
			Star.bActive = false;
			ActiveStarCount = FMath::Max(0, ActiveStarCount - 1);
			if (Star.Mesh)
			{
				Star.Mesh->SetHiddenInGame(true);
				Star.Mesh->SetVisibility(false, false);
			}
			continue;
		}

		const float LifeAlpha = FMath::Clamp(Star.Age / Star.Lifetime, 0.f, 1.f);
		Star.Pos += Star.Velocity * DeltaTime;
		Star.Velocity *= FMath::Clamp(1.f - DeltaTime * 5.0f, 0.f, 1.f);
		Star.RollRad += Star.SpinRate * DeltaTime;

		const float SizeCurve = (LifeAlpha < 0.22f)
			? FMath::Lerp(Star.StartSizeCm, Star.PeakSizeCm, LifeAlpha / 0.22f)
			: FMath::Lerp(Star.PeakSizeCm, Star.StartSizeCm * 0.28f, (LifeAlpha - 0.22f) / 0.78f);
		const float OpacityCurve = FMath::Pow(1.f - LifeAlpha, 1.4f) * Star.BaseOpacity;

		if (Star.Mesh)
		{
			Star.Mesh->SetWorldLocationAndRotation(Star.Pos, BuildBillboardRotation(Star.Pos, CamPos, Star.RollRad));
			Star.Mesh->SetWorldScale3D(FVector(SizeCurve * 0.01f, SizeCurve * 0.01f, 1.f));
		}
		if (Star.MID)
		{
			Star.MID->SetScalarParameterValue(TEXT("OpacityMultiplier"), OpacityCurve);
			Star.MID->SetScalarParameterValue(TEXT("EmissiveBoost"), Star.BaseEmissive * FMath::Lerp(0.30f, 1.0f, 1.f - LifeAlpha));
		}
	}
}

void UZeroStrafeStardustTracerComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const float ClampedDt = FMath::Clamp(DeltaTime, 0.f, 0.1f);
	FVector CamPos, CamUp;
	ResolveCameraBasis(GetWorld(), GetOwner(), CamPos, CamUp);
	UpdateTracers(ClampedDt, CamPos, CamUp);
	UpdateStars(ClampedDt, CamPos);

	if (ActiveTracerCount == 0 && ActiveStarCount == 0)
	{
		SetComponentTickEnabled(false);
	}
}
