#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ZeroStrafeGameMode.generated.h"

/**
 * 关卡启动时加载战斗表和可选资产，供玩家、刷怪器和场景共用。
 */
UCLASS(abstract)
class AZeroStrafeGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AZeroStrafeGameMode();
	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;

	UPROPERTY(Transient)
	TObjectPtr<class UDataTable> Weapons;
	UPROPERTY(Transient)
	TObjectPtr<UDataTable> Enemies;
	UPROPERTY(Transient)
	TObjectPtr<UDataTable> Waves;

	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Meshes")
	TSoftObjectPtr<class UStaticMesh> PhoebeMesh;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Meshes")
	TSoftObjectPtr<UStaticMesh> PhrolovaMesh;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Meshes")
	TSoftObjectPtr<UStaticMesh> BarrelMesh;
	TSoftObjectPtr<UStaticMesh> ZombieMeleeMesh, ZombieShooterMesh;
	TSoftObjectPtr<class UMaterialInterface> MeleeMarker, ShooterMarker;
	TSoftObjectPtr<class USoundBase> ZombieGrowl, ZombieHit, ZombieDeath;

	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Audio")
	TSoftObjectPtr<class USoundBase> RifleFireSound;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Audio")
	TSoftObjectPtr<USoundBase> HeadshotSound;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Audio")
	TSoftObjectPtr<USoundBase> SniperFireSound;
	UPROPERTY(EditDefaultsOnly, Category="ZeroStrafe|Audio")
	TSoftObjectPtr<USoundBase> BarrelExplosionSound;

private:
	// 软引用不阻止 GC，已加载的资产保留到本局结束。
	UPROPERTY(Transient)
	TArray<TObjectPtr<UObject>> LoadedAssets;
};
