#include "ZeroStrafeGameMode.h"
#include "ZeroStrafe.h"
#include "ZeroStrafeDataTypes.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

namespace
{
	// 已导入时优先使用 UE 资产，白模阶段允许直接从 CSV 启动。
	UDataTable* LoadCombatTable(UObject* Outer, const FString& Name, UScriptStruct* Schema)
	{
		const FString Package = TEXT("/Game/ZeroStrafe/Data/") + Name;
		if (FPackageName::DoesPackageExist(Package))
		{
			UDataTable* Table = LoadObject<UDataTable>(nullptr, *(Package + TEXT(".") + Name));
			if (Table && Table->GetRowStruct() == Schema) return Table;
			UE_LOG(LogZeroStrafe, Error, TEXT("Invalid row type: %s"), *Package);
			return nullptr;
		}

		FString CSV;
		const FString Path = FPaths::ProjectDir() / TEXT("RawAssets/Data") / (Name + TEXT(".csv"));
		if (!FFileHelper::LoadFileToString(CSV, *Path))
		{
			UE_LOG(LogZeroStrafe, Error, TEXT("Missing table: %s"), *Path);
			return nullptr;
		}
		UDataTable* Table = NewObject<UDataTable>(Outer);
		Table->RowStruct = Schema;
		const TArray<FString> Problems = Table->CreateTableFromCSVString(CSV);
		for (const FString& Problem : Problems)
		{
			UE_LOG(LogZeroStrafe, Error, TEXT("%s: %s"), *Name, *Problem);
		}
		return Problems.IsEmpty() ? Table : nullptr;
	}
}

AZeroStrafeGameMode::AZeroStrafeGameMode()
{
	PhoebeMesh = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Characters/Bosses/SM_PhoebeChibi.SM_PhoebeChibi"));
	PhrolovaMesh = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Characters/Bosses/SM_PhrolovaChibi.SM_PhrolovaChibi"));
	BarrelMesh = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Props/SM_Ind_Fac_Container_Drum_Metal_Worn_02.SM_Ind_Fac_Container_Drum_Metal_Worn_02"));
	RifleFireSound = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_wpn_dania_fire_01.sfx_wpn_dania_fire_01"));
	HeadshotSound = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_hit_headshot_ding.sfx_hit_headshot_ding"));
	SniperFireSound = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_enemy_awp_fire.sfx_enemy_awp_fire"));
	BarrelExplosionSound = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_env_barrel_explode.sfx_env_barrel_explode"));
}

void AZeroStrafeGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	Weapons = LoadCombatTable(this, TEXT("DT_WeaponStats"), FZeroStrafeWeaponStatsRow::StaticStruct());
	Enemies = LoadCombatTable(this, TEXT("DT_EnemyStats"), FZeroStrafeEnemyStatsRow::StaticStruct());
	Waves = LoadCombatTable(this, TEXT("DT_WaveConfig"), FZeroStrafeWaveConfigRow::StaticStruct());

	// 白模工程缺少正式包时不要触发加载，也不要在射击时同步读盘。
	auto Preload = [this](const auto& Asset)
	{
		if (Asset.IsNull() || !FPackageName::DoesPackageExist(Asset.ToSoftObjectPath().GetLongPackageName())) return;
		if (auto* Loaded = Asset.LoadSynchronous()) LoadedAssets.Add(Loaded);
	};
	Preload(PhoebeMesh);
	Preload(PhrolovaMesh);
	Preload(BarrelMesh);
	Preload(RifleFireSound);
	Preload(HeadshotSound);
	Preload(SniperFireSound);
	Preload(BarrelExplosionSound);
	if (MapName.Contains(TEXT("Lvl_CyberHub_S01")))
	{
		ZombieMeleeMesh = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Badlands/Enemies/SM_Enemy_ImZombie_Melee.SM_Enemy_ImZombie_Melee"));
		ZombieShooterMesh = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Badlands/Enemies/SM_Enemy_ImZombie_Shooter.SM_Enemy_ImZombie_Shooter"));
		ZombieGrowl = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_zombie_growl_01.sfx_zombie_growl_01"));
		ZombieHit = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_zombie_melee_hit.sfx_zombie_melee_hit"));
		ZombieDeath = FSoftObjectPath(TEXT("/Game/ZeroStrafe/Audio/sfx_zombie_death_01.sfx_zombie_death_01"));
		Preload(ZombieMeleeMesh);
		Preload(ZombieShooterMesh);
		MeleeMarker = FSoftObjectPath(TEXT("/Game/ZeroStrafe/CyberHub/Materials/M_Cyber_EmissiveAmber.M_Cyber_EmissiveAmber"));
		ShooterMarker = FSoftObjectPath(TEXT("/Game/ZeroStrafe/CyberHub/Materials/M_Cyber_EmissiveCyan.M_Cyber_EmissiveCyan"));
		if (!ZombieMeleeMesh.IsValid()) Preload(MeleeMarker);
		if (!ZombieShooterMesh.IsValid()) Preload(ShooterMarker);
		Preload(ZombieGrowl);
		Preload(ZombieHit);
		Preload(ZombieDeath);
	}
}
