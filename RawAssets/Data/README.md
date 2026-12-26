# RawAssets/Data 数据表说明（单源对齐版）

本目录 CSV 均为 UTF-8 无 BOM 编码，可直接导入 UE 5.9 `Content/ZeroStrafe/Data/`。已从 `REPORT from Gemini (Web)` 清洗并合并以下修正：

1. **单源拆分**：武器射速、散布、单发伤害、爆头倍率仅保留在 `DT_WeaponStats.csv`；`DT_EnemyStats.csv` 通过 `WeaponRowName` 关联，不重复存储。
2. **Boss 武器拆分**：原共用 `Enemy_Boss_Orb` 拆分为 `Enemy_Phoebe_Orb`（18 伤 / 4.0° / 90 RPM）与 `Enemy_Phrolova_Orb`（16 伤 / 5.0° / 120 RPM）。
3. **命名与范围修正**：“丹尼亚”统一修正为“**达妮娅**”；移除未立项的“抢烤串硬直”彩蛋。

## 文件清单与对应 C++ 结构体

- `DT_EnemyStats.csv` → `FZeroStrafeEnemyStatsRow`（首列 `Name` 映射为 DataTable RowName，不写入结构体；含 `DisplayName`/`RoleType`/`MaxHealth`/`MoveSpeed`/`PreferredRange`/`BurstCount`/`ScoreValue`/`JerseyPreset`/`WeaponRowName`/`SpecialMechanicParam1..3`/`Notes`）。
- `DT_WeaponStats.csv` → `FZeroStrafeWeaponStatsRow`（同上；含 `DisplayName`/`WeaponOwnerType`/`MagazineSize`/`MaxReserveAmmo`/`FireRateRPM`/`ReloadDurationSec`/`DefaultFOV`/`AimFOV`/`SpringArmLengthDefault`/`SpringArmLengthAim`/`BaseSpreadAngle`/`AimSpreadAngle`/`DamagePerShot`/`HeadshotMultiplier`/`RecoilPitchPerShot`/`RecoilYawRange`/`RecoilRecoveryRate`/`MaxRangeCm`/`MuzzleVFXTag`）。
- `DT_WaveConfig.csv` → `FZeroStrafeWaveConfigRow`（同上；含 `WaveIndex`/`SpawnGroup`/`EnemyRowName`/`Count`/`SpawnIntervalSec`/`DelayAfterWaveSec`/`BossFlag`/`Notes`）。
- `dialogues_and_hud.json`：角色台词与 HUD 提示文案（用于 UI、字幕与 TTS 语音生成）。
- `v02_tts_manifest.json`：50 条 `edge-tts` 批量语音合成清单（已校正为 `48000 Hz` 输出至 `RawAssets/Audio/VO/`）。
- `v02_material_presets.json`：莉莉 34 材质槽 + 星盘水晶龙步枪 4 材质槽 UE 5.9 参数预设（供 `V2-2 ~ V2-3` 批量导入脚本读取）。
- `v02_arena_skinning.json`：`Lvl_MVPArena` 灰盒替换、30 个纯装饰件与黄昏暖光/雾效/PPV 参数（已按磁盘 `Content/Scene_UnfinishedBuilding/` 实盘资产校验并写入精确 UE 包路径）。

## 波次总血量参考

- Wave 1：8 × `iM` = `960 HP`（预计 30–45s）
- Wave 2：5 × `iM` + 2 × `NiKo` + 1 × `ZywOo` = `1,640 HP`（预计 55–80s）
- Wave 3：1 × `PhoebeChibi` + 1 × `PhrolovaChibi` + 4 × `iM` + 1 × `NiKo` + 1 × `ZywOo` = `5,360 HP`（预计 110–160s）
- 合计：`24` 敌人 / `7,960 HP`；主角 `HeroRifle_DaniaAKM` 理论身体 DPS = `273`、爆头 DPS = `491.4`。
