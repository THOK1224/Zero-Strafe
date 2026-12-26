// 以角色中心距离计算衰减，避免不同尺寸的胶囊改变伤害曲线。
#include "ZeroStrafeExplosiveBarrel.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeGameMode.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AZeroStrafeExplosiveBarrel::AZeroStrafeExplosiveBarrel()
{
	auto* Drum = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Drum"));
	SetRootComponent(Drum);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Drum->SetStaticMesh(Cylinder.Object);
	Drum->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Drum->SetRelativeScale3D(FVector(.8, .8, 1.2));
}

void AZeroStrafeExplosiveBarrel::BeginPlay()
{
	Super::BeginPlay();
	const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>();
	UStaticMesh* Model = Mode ? Mode->BarrelMesh.Get() : nullptr;
	if (!Model) return;
	const FBox Bounds = Model->GetBoundingBox();
	if (Bounds.GetSize().GetMin() <= UE_SMALL_NUMBER) return;

	// 继续用原圆柱承接受击，避免美术网格缺少简单碰撞时射线穿透。
	auto* Visual = NewObject<UStaticMeshComponent>(this);
	Visual->SetupAttachment(RootComponent);
	Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Visual->SetStaticMesh(Model);
	const FVector Scale = FVector(100) / Bounds.GetSize();
	Visual->SetRelativeScale3D(Scale);
	Visual->SetRelativeLocation(-Bounds.GetCenter() * Scale);
	Visual->RegisterComponent();
	RootComponent->SetVisibility(false, false);
}

float AZeroStrafeExplosiveBarrel::TakeDamage(float Damage, const FDamageEvent& Event, AController* InstigatorController, AActor* Causer)
{
	if (bHasExploded || Damage <= 0 || GetWorldTimerManager().IsTimerActive(Fuse)) return 0;
	if (Cast<AZeroStrafeExplosiveBarrel>(Causer))
	{
		GetWorldTimerManager().SetTimer(Fuse, this, &AZeroStrafeExplosiveBarrel::Explode, ZeroStrafe::ChainDelay);
	}
	else Explode();
	return Damage;
}

void AZeroStrafeExplosiveBarrel::Explode()
{
	if (bHasExploded) return;
	bHasExploded = true;
	SetActorEnableCollision(false);
	const FVector Center = GetActorLocation();
	if (const auto* Mode = GetWorld()->GetAuthGameMode<AZeroStrafeGameMode>())
	{
		if (auto* Sound = Mode->BarrelExplosionSound.Get()) UGameplayStatics::PlaySoundAtLocation(this, Sound, Center);
	}
	UE_LOG(LogZeroStrafe, Log, TEXT("Explode %s t=%.3f"), *GetName(), GetWorld()->GetTimeSeconds());
	DrawDebugSphere(GetWorld(), Center, ZeroStrafe::BlastRadius, 20, FColor::Orange, false, .25f, 0, 6.f);
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		const FVector Delta = It->GetActorLocation() - Center;
		const float Alpha = ZeroStrafe::BlastFraction(Delta.Size());
		if (!Alpha) continue;
		const float Applied = UGameplayStatics::ApplyDamage(*It, 180.f * Alpha, nullptr, this, nullptr);
		if (Applied > 0 && IsValid(*It))
		{
			It->LaunchCharacter((Delta.GetSafeNormal2D() * 1200 + FVector::UpVector * 550) * Alpha, true, true);
		}
		UE_LOG(LogZeroStrafe, Verbose, TEXT("Blast distance=%.1f damage=%.1f"), Delta.Size(), Applied);
	}
	for (TActorIterator<AZeroStrafeExplosiveBarrel> It(GetWorld()); It; ++It)
	{
		if (*It != this && GetDistanceTo(*It) < ZeroStrafe::BlastRadius)
		{
			UGameplayStatics::ApplyDamage(*It, 1.f, nullptr, this, nullptr);
		}
	}
	Destroy();
}
