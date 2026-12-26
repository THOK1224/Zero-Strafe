// 对应 RawAssets/Data 三张表，Name 由 UDataTable 管理。
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "ZeroStrafeDataTypes.generated.h"

UENUM(BlueprintType)
enum class EZeroStrafeRole : uint8 { Grunt, Elite, Boss };

UENUM(BlueprintType)
enum class EZeroStrafeWeaponOwner : uint8 { Player, Enemy };

USTRUCT(BlueprintType)
struct FZeroStrafeEnemyStatsRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	EZeroStrafeRole RoleType = EZeroStrafeRole::Grunt;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float MaxHealth = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float MoveSpeed = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float PreferredRange = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	int32 BurstCount = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	int32 ScoreValue = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FName JerseyPreset;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FName WeaponRowName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float SpecialMechanicParam1 = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float SpecialMechanicParam2 = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float SpecialMechanicParam3 = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FString Notes;
};

USTRUCT(BlueprintType)
struct FZeroStrafeWeaponStatsRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	EZeroStrafeWeaponOwner WeaponOwnerType = EZeroStrafeWeaponOwner::Player;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	int32 MagazineSize = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	int32 MaxReserveAmmo = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float FireRateRPM = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float ReloadDurationSec = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float DefaultFOV = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float AimFOV = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float SpringArmLengthDefault = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float SpringArmLengthAim = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float BaseSpreadAngle = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float AimSpreadAngle = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float DamagePerShot = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float HeadshotMultiplier = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float RecoilPitchPerShot = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float RecoilYawRange = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float RecoilRecoveryRate = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float MaxRangeCm = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FName MuzzleVFXTag;
};

USTRUCT(BlueprintType)
struct FZeroStrafeWaveConfigRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	int32 WaveIndex = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FName SpawnGroup;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FName EnemyRowName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	int32 Count = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float SpawnIntervalSec = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	float DelayAfterWaveSec = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	bool BossFlag = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Stats")
	FString Notes;
};
