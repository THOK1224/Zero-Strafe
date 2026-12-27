# Project: Zero-Strafe 施工日志

> 仅记录已实际实施且经验证（或用户拍板保留）的工程、代码与环境改动。

## 2026-12-21 — 初始化 UE 5.9 C++ 基础工程与协作文档（T0）

- 探测本机环境：UE 5.9.0、Blender 5.3.1、VS Community 2022 17.14（MSVC `14.44.35217.0` / WinSDK `10.0.26100.0`）、Git、Python 3.12。
- 技术选型：以 UE 5.9 原生 `TP_ThirdPerson` 为底座裁剪冗余 Variant，避免 `Lyra` 重蓝图与第三方 `ActionRoguelike` 的跨版本升级风险。
- 建立目录结构（`Config/`, `Content/ZeroStrafe/`, `Source/ZeroStrafe/`, `Plugins/`, `Tools/`, `Scripts/`, `RawAssets/`, `docs/`）。
- 拉取 `KawaiiPhysics`（`20261213-v1.22.1`）与 `blender_mmd_tools`（`v4.5.14`）。
- 编写 `AGENTS.md`、`README.md`、`docs/SPEC.md`、`docs/LOG.md`、`docs/PLAN.md`、`docs/REPORT.md`、`RawAssets/ATTRIBUTION.md`、`.gitignore`。
- 编译验证结果（首次）：未通过，因 UE 5.9 缺少 `UE5Rules.dll`。用户修复 UE 5.9 后重跑 `Build.bat ZeroStrafeEditor Win64 Development`，**结果 Succeeded（退出码 0，84/84 actions，210.70s）**，`ZeroStrafe` 与 `KawaiiPhysics` v1.22.1 全部编译通过。
- 已构建并安装 `mmd_tools`（`v4.5.14`）至 Blender 5.3 扩展目录。
- 已执行 `git init -b main` 并添加远程 `origin = https://github.com/THOK1224/Zero-Strafe.git`（MVP 前暂不 push）。

## 2026-12-21 — 协作文档规范升级与网页版 Gemini 数据验收

- 按用户约定重构文档体系：`AGENTS.md` 固化 `PLAN to <Agent>` / `REPORT from <Agent>` 与各文档单源职责；新建 `docs/RUNBOOK.md` 与 `docs/HANDOFF.md`；更新 `docs/SPEC.md`、`README.md`、`docs/PLAN.md`（写入 `PLAN to Codex` 的 T6 达妮娅 AKM 枪械规划）。
- 完成 `docs/REPORT.md` 中 `REPORT from Gemini (Web)` 全部 730 行验收，对照 `Plugins/KawaiiPhysics/Source/KawaiiPhysics/Public/` 实测检出 `OverrideTargetFramerate` 不存在，以及双表数值冲突、“丹尼亚/达妮娅”错字、未立项彩蛋与断桥 Z 基准 5 项问题，记录于 `REPORT from Antigravity`。
- 按用户授权完成取舍并合并：产出 `RawAssets/Data/{DT_EnemyStats,DT_WeaponStats,DT_WaveConfig}.csv`、`dialogues_and_hud.json`、`README.md`，以及 `docs/REF_CHARACTER_RIGGING.md`、`docs/REF_ARENA_AND_TESTCASES.md`；移除未立项抢烤串彩蛋与第 9 个油桶 `B3_Pair`；清除 `docs/REPORT.md` 中的网页版原始大段内容。

## 2026-12-22 — 素材核查与 T6 达妮娅 AKM 独立验收

- 核查莉莉 `.pmx`、GASP 独立工程（UE 5.9 插件齐且日志确认启动编译正常）、`Content/Scene_UnfinishedBuilding/`（3.13 GB 已完整导入，加入 `.gitignore`）、Mixamo 4 组 FBX、Pixabay 4 个 MP3。
- 通过 Blender 5.3 headless 独立回读 `SM_HeroRifle.fbx` 并目视审查预览图，T6 验收通过（39,340 面、6 对象、4 材质槽、`0.9018 m` 长、轴向/Pivot 正确；备注 `uvs=0` 后续需补）。
- 同步更新 `RawAssets/ATTRIBUTION.md`、`README.md`、`docs/PLAN.md`、`docs/REPORT.md`；发现 `.git/` 缺 `objects/` 与 `refs/` 及 `project_zero_strafe.md` 位于 `docs/` 下两项状态异常，待用户确认修复。

## 2026-12-22 — 修复 `.git`、清理初期草稿并发布 MVP 执行计划

- 执行 `git init -b main` 修复损坏的 `.git/` 目录，验证 `origin = https://github.com/THOK1224/Zero-Strafe.git`、`git status --short` 及全部 `.gitignore` 忽略项正常。
- 将 `project_zero_strafe.md` 遗留细则（`Layered Blend per Bone`、面部防阴影 `Unlit`/`Cast Shadow` 关闭/SDF、黄昏暖光或冷蓝光+雾效+PPV）补入 `docs/REF_CHARACTER_RIGGING.md` 与 `docs/SPEC.md`，随后删除 `docs/project_zero_strafe.md` 并清理 `AGENTS.md`/`README.md`/`docs/SPEC.md` 中的旧引用。
- 重写 `docs/PLAN.md` 为完整 MVP 执行计划（`M1–M5` 给 Codex、`S1–S2` 给 dsh、验收/V0.2 给 Antigravity、Boss/TTS/录屏给用户）。

## 2026-12-22 — 归档 Codex（T6 多版 + M1–M5）、dsh（S1–S2）与 V0.2 规划，升级文档协作规范

- **归档 Codex 成果（经 Antigravity 审核确认）**：
  - 达妮娅 AKM 步枪补齐 `Rifle_UV`（主版 39,340 面）并产出表面精修版（`dania_detail/`）与星盘水晶龙版（`dania_astral/`，37,952 面，3 层 UV），`check_rifle_fbx.py --require-uv` 均 9/9 通过（旧版 `build_ak47.py` / `ak47_v2/` 已停用保留）。
  - 落地 M1–M5 全部 C++ 核心文件（`Source/ZeroStrafe/`：DataTypes、Combat、Character、GameMode、WaveManager、ExplosiveBarrel、EnemyBase、BossBase、HUD、CombatTests、ArenaTests）及 `Scripts/ue/setup_mvp_arena.py`，生成 `Content/ZeroStrafe/Maps/Lvl_MVPArena.umap`（5 组 11 点、8 油桶）。编译与 PIE 自动化测试通过。
  - 审核检出 4 项待 Antigravity 后续修复项（未改代码）：`ZeroStrafeBossBase.cpp` 跃起胶囊受击盒错位、`Ring`/`Fuse` 伤害判定缺陷、`ZeroStrafeEnemyBase.cpp` ZywOo 断视线红线穿墙、`ZeroStrafeArenaTests.cpp` NiKo 119°/121° 弱断言。
- **归档 dsh 成果（经 Antigravity 独立复测通过）**：
  - 交付 `Scripts/tests/build_and_check.ps1`、`check_rifle_fbx.py`、`validate_data_tables.py`。独立复测：在 `G:\Workspace\UE_5.9` 下构建通过（2.8s，过滤 1 条 Fab 警告）、数据表 54/54 通过、步枪 FBX 9/9 通过；仅默认 `-EngineRoot` 待同步为 `G:\Workspace\UE_5.9`。
- **归档并行 Antigravity 会话成果（已核实）**：
  - 完成莉莉 1.05 `.pmx`、双 Q 版 Boss（`PhoebeJobbi/`、`Fronuo/`，作者 `木子恶魔 / MZEM`）、Mixamo 与 `Scene_UnfinishedBuilding` 只读实测，产出 `docs/V02_PLAN.md` 并更新 `RawAssets/ATTRIBUTION.md` 与 `docs/REF_CHARACTER_RIGGING.md`。
- **环境与文档规范升级**：
  - 同步 UE 5.9 新路径 `G:\Workspace\UE_5.9`、GASP 新路径 `O:\VS Code Community\Documents\FabLibrary\GameAnimationSample`。
  - 在 `AGENTS.md` 固化：仅主代理 Antigravity 可改项目文档（其他代理仅改 `docs/REPORT.md` 自身区）；`PLAN`/`REPORT`/`HANDOFF` 每区仅保留最近 3 条、历史归档进 `docs/LOG.md`；`REPORT.md` 按三个 harness 分区；Codex 仅做 code review + 跑脚本 + 修简单问题，复杂测试/日志排查/复杂修复归 Antigravity。

## 2026-12-22 — 修复 Codex 移交及审查检出的全部 5+1 项问题

- `Source/ZeroStrafe/ZeroStrafeBossBase.h/.cpp`：菲比 `ESkill::Slam` 切 `MOVE_Flying` 同步驱动 Actor/胶囊体并锁预警圈于起跳地面 `SlamGroundZ`；`ESkill::Ring` 改为波前环带判定（避免空中躲避提前锁死 `bHit`）；`ESkill::Fuse` 改为 3D 球心距离判定（跳跃不可躲）。
- `Source/ZeroStrafe/ZeroStrafeEnemyBase.h/.cpp`：ZywOo 红激光锁定阶段 `!bVisible` 立即取消锁定并恢复找视线；增加 `GetPendingWhiffs`、`IsWhiffStunned`、`IsWhiffOnCooldown` 只读查询。
- `Source/ZeroStrafe/ZeroStrafeArenaTests.cpp`：升级 NiKo 状态机真实断言（119° 不触、121° 触发 3 发马枪、进入硬直、冷却期再打 121° 不重触）。
- `Scripts/tests/build_and_check.ps1:15`：默认 `-EngineRoot` 同步为 `G:\Workspace\UE_5.9`。
- `Config/DefaultEngine.ini:8`：补充 `+PackageRedirects=(OldName="/Script/TP_ThirdPerson",NewName="/Script/ZeroStrafe")`，彻底消除 `BP_ThirdPersonPlayerController` 缺失包警告。
- 验证通过：`build_and_check.ps1`（默认参数）退出码 `0`（`243.2s`，8/8 actions，过滤 1 条 Fab 警告）；UE NullRHI 自动化测试（`Saved/Logs/AntigravityFixTest.log`）退出码 `0`，`ZeroStrafe.Arena.Playthrough`（`Victory score=5300`）与 `ZeroStrafe.Combat.Rules` 均 `Success`，0 Error / 0 Warning。
- 待人工/专项补验：菲比跃起空中受击、`Ring` 途中落地再判、`Fuse` 跳起不可躲及 ZywOo 躲掩体断锁日志。

## 2026-12-22 — V2-1 莉莉与双 Q 版 Boss Blender 5.3 预处理导出

- 新增 `Scripts/blender/prepare_lily_pmx.py` 与 `Scripts/blender/prepare_boss_fbx.py`，输出至 `RawAssets/Characters/{Lily,Bosses}/Export/`（已确认被 `.gitignore` 忽略）。
- `SK_Lily.fbx`（`17.88 MB`）：`223,515` 三角面、4 套 UV、34 材质槽（重连 `mmd_base_tex → Principled BSDF`，`textures_ref=46, missing=0`）、`1,032` 骨（`leaf_end_bones=0`、无刚体/Joint）、身高 `1.6535 m`、脚底 `Z=0.0`、Morphs `207 → 17`；实测腿部 100% 权重在 `D` 骨（`mmd_tools` 导入后命名为 `足D.L/ひざD.L/足首D.L/足先EX.L` 等），已同步更新 `docs/REF_CHARACTER_RIGGING.md`。
- `SM_PhoebeChibi.fbx`（`3.92 MB`，`24,742` 面，6 槽，`1.0138 m`，12/12 packed）与 `SM_PhrolovaChibi.fbx`（`2.31 MB`，`32,407` 面，5 槽，`0.9737 m`，11/11 packed）：均从 VRM 1.0 导出为无骨骼 Static Mesh、移除各自多余 `Icosphere`、脚底 `Z=0.0`、保存 PNG 备份至 `Export/textures/` 并重连 `Principled BSDF` 内嵌贴图。
- 两个脚本 Blender 5.3.1 headless 实跑退出码均为 `0`，内置空场景独立回读均 `PASS`。

## 2026-12-22 — 步枪定版切换（水晶龙版）与 V0.2 方案定案并入 SPEC

- 步枪定版切换：将 `RawAssets/Weapons/HeroRifle/` 原初版文件归档至 `dania_v1/`，将用户选定的星盘水晶龙版（原 `dania_astral/`）迁至根目录并删除空目录；复跑 `Scripts/tests/check_rifle_fbx.py -- --require-uv` 退出码 `0`（`RESULT: PASS 9/9`，37,952 面，3 层 UV，`0.9018 × 0.1215 × 0.4155 m`）。
- V0.2 预处理拍板并入 `docs/SPEC.md` 第 4 节：莉莉目标身高 `1.65 m`（`scale=0.085`）保留全量 `223,515` 面、207 个 Morphs 精简保留常用眨眼/嘴型、双 Boss 统一由 `.vrm` 导无骨骼 Static Mesh（并删 `糯糯.vrm` 多余 `Icosphere`）；随后删除 `docs/V02_PLAN.md` 并同步 `AGENTS.md`、`README.md`、`docs/PLAN.md`、`docs/HANDOFF.md`、`docs/REPORT.md`、`RawAssets/ATTRIBUTION.md`。

## 2026-12-22 — 归档 V2-1、C-V02-1、S3/S4 审查通过结果，并清洗合并 GEMINI_V02_DUMP

- **归档 Antigravity `V2-1`（经独立复测 25/25 PASS）**：新增 `Scripts/blender/prepare_lily_pmx.py`、`prepare_boss_fbx.py`，导出 `RawAssets/Characters/Lily/Export/SK_Lily.fbx`（1.6535 m / 223,515 面 / 17 Morphs / 34 槽重连 `Principled BSDF` / 保留腿部 `D` 骨）、`RawAssets/Characters/Bosses/Export/SM_{PhoebeChibi,PhrolovaChibi}.fbx`（无骨骼 Static Mesh，去 `Icosphere`，内嵌+备份贴图）。
- **归档 Codex `C-V02-1`（经审查 + UE NullRHI 自动化回归通过）**：在 `Source/ZeroStrafe/` 实现 `WeaponSocket` 挂接与自动复位、`OnRollStarted/Ended`、`OnResetDynamicsRequested`、`OnReloadStarted`、`OnHitTaken` 委托、`ZeroStrafeGameMode` 正式 StaticMesh/音效软引用及静默回退；`build_and_check.ps1`（2.8s PASS）、`validate_data_tables.py`（54/54 PASS）与 `Saved/Logs/AntigravityCV021Test.log`（`ZeroStrafe.Arena.Playthrough`、`ZeroStrafe.Combat.Rules` 均 `Success`，`Victory score=5300`）全通过。
- **归档 dsh `S3` + `S4`（经独立复测通过）**：交付 `Scripts/tests/check_v02_assets.py`（25/25 PASS）与 `Scripts/audio/prepare_audio_wav.py`，4 个 Pixabay MP3 均已转为 `48kHz / 16-bit PCM .wav` 存于 `RawAssets/Audio/Export/`。
- **清洗合并并删除 `docs/GEMINI_V02_DUMP.md`**：对照磁盘 `Content/Scene_UnfinishedBuilding/` 实盘资产纠偏 9 个幻觉网格/贴花名与路径，修正 `Wall_X-1/X1/Y-1/Y1`、删 `B3_Pair`、统一 TTS `48000 Hz` 至 `RawAssets/Audio/VO/`、将 `M_Rifle_IceBlue` 改为安全 `Opaque+ClearCoat`、修复光照拼写；拆分落盘 `RawAssets/Data/v02_{tts_manifest,material_presets,arena_skinning}.json` 与 `docs/REF_DEMO_AND_CREDITS.md`，随后删除原转储文件。

## 2026-12-22 — 归档 V2-2 ~ V2-4 与 S5 审查结果，进入 MVP 最终冲刺

- **归档 Antigravity `V2-2 ~ V2-4`（核查通过）**：新增 `Scripts/ue/import_v02_assets.py` 与 `setup_v02_rig_and_arena.py`；`Content/ZeroStrafe/` 落地 147 文件（`SK_Lily` + 34 精确贴图材质实例、双 Boss、水晶龙步枪 4 材质、红漆油桶、4 音效、Mixamo 4 组动画、`IKRig/RTG` 与 `ABP_Lily` 空壳）；`/Game/ZeroStrafe/Maps/Lvl_MVPArena` 完成废墟换皮与黄昏暖光/体积雾/PPV；`Saved/Logs/V02ArenaRegression.log` 核验 `Playthrough`（`Victory score=5300`）与 `Rules` 均 `Success`，0 Error。
- **归档 dsh `S5`（独立复测 50/50 通过）**：新增 `Scripts/audio/generate_tts_vo.py`，在 `RawAssets/Audio/VO/` 产出 50 个 `48000 Hz / 16-bit PCM` 梗语音 WAV（独立 Python `wave` 校验 `BAD=0`）。
- **风险检出**：实测 `git check-ignore` 发现 `Content/ZeroStrafe/{Characters,Audio,Props}/`（含 39.5 MB 莉莉、双 Boss 版权资产及 136 MB Fab 油桶）尚未加入 `.gitignore`，已列为 MVP 提交前必改项；同时将 `docs/PLAN.md` 收口为最短 MVP 冲刺路径（跳过 GASP 迁移，优先编辑器 4 步接通 PIE 试玩与录屏）。

## 2026-12-22 — MVP 自动化收尾（.gitignore、23 组动画重定向、BP 装配与默认地图）

- 更新 `.gitignore` 忽略 `Content/ZeroStrafe/{Characters,Audio,Props}/`；`git check-ignore` 验证第三方模型、音效与 136 MB Fab 油桶全部隔离，待跟踪单文件最大 20 MB。
- 更新 `Config/DefaultEngine.ini`，将 `GameDefaultMap` 与 `EditorStartupMap` 设为 `/Game/ZeroStrafe/Maps/Lvl_MVPArena.Lvl_MVPArena`。
- 新增并实跑 `Scripts/ue/finalize_mvp_setup.py`（退出码 `0`）：通过 `IKRetargetBatchOperation.duplicate_and_retarget` 将 23 组内置步枪/冲刺/死亡动画重定向至 `/Game/ZeroStrafe/Characters/Lily/Anims/Lily_*`，并将 `BP_ThirdPersonCharacter` 自动配置为 `SK_Lily` + `ABP_Lily` + `SM_HeroRifle`（scale `(1,1,1)`）编译保存。
- 回归验证：`Saved/Logs/MVPRetargetRegression.log` 中 `ZeroStrafe.Arena.Playthrough`（`Victory score=5300 t=35.854`）与 `ZeroStrafe.Combat.Rules` 均 `Success`。

## 2026-12-22 — V2-2 ~ V2-4 UE 5.9 自动化导入、材质/IKRig 构建与废墟战区换皮

- 新增 `Scripts/ue/import_v02_assets.py`（支持 `ZS_SKIP_IMPORT=1` 及 `-NullRHI` 延迟材质编译保护）与 `Scripts/ue/setup_v02_rig_and_arena.py`（幂等换皮，支持 `ZS_ARENA_ONLY=1`）。
- 导入并构建 `Content/ZeroStrafe/` 下 **`146` 个 `.uasset` + `1` 个换皮 `Lvl_MVPArena.umap`**：
  - 导入 `SK_Lily`（17 Morphs）、`SM_PhoebeChibi`、`SM_PhrolovaChibi`、`SM_HeroRifle`（水晶龙版）+ `dania_stars`、4 个 48kHz WAV 音效、Mixamo 骨架与 4 组动画；复制红漆油桶至 `/Game/ZeroStrafe/Props/SM_Ind_Fac_Container_Drum_Metal_Worn_02`。
  - 构建 8 个二次元母材质、34/34 精确绑贴图的 `MI_Lily_*`（14/14 面部槽全 `Unlit`，`eye_hi2` 修正为 `Unlit Translucent`）、4 个水晶龙材质（`M_Rifle_*`）及 `M_Barrel_HazardRed`。
  - 确认 `IKRig` 默认已启用；搭建 `IKRig_Manny`、`IKRig_Lily`（`上半身→上半身1`、`足D_L→足先EX_L`）、`IKRig_Mixamo`、`RTG_MannyToLily`、`RTG_MixamoToManny`（均调 `add_default_ops()`）及 `ABP_Lily` 空壳。
  - `Lvl_MVPArena` 保留 30 个隐藏 `BlockAll` 灰盒碰撞体，铺设 100 块地面、四周围墙、断桥+双斜坡、地标/掩体、`30/30` 装饰与 5 个 `DecalActor` 及黄昏暖光/体积雾/PPV。
- 验证：NullRHI 自动化回归（`Saved/Logs/V02ArenaRegression.log`）退出码 `0`，`ZeroStrafe.Arena.Playthrough` & `ZeroStrafe.Combat.Rules` 均 `Success`（`Victory score=5300`），0 Error / 0 Warning。
- 待编辑器可视化收尾：`WeaponSocket`（`手首_R`）、`BP_ThirdPersonCharacter` 指定网格、`ABP_Lily` 图表连线、着色器编译后目视核验及按需从独立 GASP 工程 Migrate 少量动画。

## 2026-12-26 — MVP“点击就玩”全自动化收尾（原生 Lily 动画实例、KawaiiPhysics 与自动 WeaponSocket）

- 修复 `ZeroStrafe.uproject` 编码为 UTF-8 无 BOM（解决 UBT 解析 UTF-16 LE BOM `0xFF` 失败）。
- 更新 `Source/ZeroStrafe/ZeroStrafe.Build.cs` 引入 `AnimGraphRuntime` 与 `KawaiiPhysics` 模块；在 `Source/ZeroStrafe/ZeroStrafeCharacter.h` 补充 `IsAiming()`、`IsRolling()`、`IsSprinting()` 只读查询接口。
- 新增 `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h/.cpp`：
  - 原生 `FZeroStrafeLilyAnimInstanceProxy` 自动加载 23 组重定向 `Lily_*` 动画，驱动待机/8 向跑动/4 向瞄准行走/跳跃下落/翻滚冲刺/死亡状态切换，并以 `上半身` 骨骼掩码叠加开火、换弹、受击动作。
  - 内置双 `FAnimNode_KawaiiPhysics` 节点，按骨架层级自动识别 14 条头发链（`Bone_Hair*`）与 20 条裙摆链（`スカート_*`），并绑定 `AZeroStrafeCharacter::OnResetDynamicsRequested` 在出生与翻滚时重置物理。
  - 新增 `#if WITH_EDITOR` 静态方法 `EnsureWeaponSocketFromAnim`，按 `Lily_MF_Rifle_Idle_ADS` 第 0 帧双腕方向向量自动计算并写入 `WeaponSocket` 至 `SK_Lily_Skeleton`（`手首_R`，`Loc=(-0.06,-4.84,-1.25)`、`Rot=(P=-44.77,Y=-57.93,R=77.01)`）。
- 更新并实跑 `Scripts/ue/finalize_mvp_setup.py`（`Saved/Logs/MVPFinalizeSocketAndAnim.log`，退出码 `0`）：写入并保存 `WeaponSocket`，将 `BP_ThirdPersonCharacter` 的 `AnimClass` 切换为 `/Script/ZeroStrafe.ZeroStrafeLilyAnimInstance` 并编译保存。
- 验证：UBT 编译 `ZeroStrafeEditor Win64 Development` 成功；`python Scripts/tests/validate_data_tables.py` 54/54 `PASS`；UE NullRHI 自动化测试（`Saved/Logs/MVPClickToPlayTest.log`）确认 `hair_chains=14 skirt_chains=20`，`ZeroStrafe.Arena.Playthrough`（`Victory score=5300 t=35.894`，命中真实 `WeaponSocket` 分支）与 `ZeroStrafe.Combat.Rules` 均 `Success`，0 Error / 0 Warning。

## 2026-12-27 — 排查并修复 `Lvl_MVPArena` PIE 严重穿模与阴影死黑（`DBG-001` / `DBG-002`）

- 建立故障排查专用文档 `docs/DEBUG.md` 并在 `AGENTS.md` 中登记其维护权限与流程；完整排查记录与前后对照数据见 `docs/DEBUG.md`。
- **修复角色/武器穿模与材质回退（`DBG-001`）**：
  - `Scripts/blender/prepare_lily_pmx.py`：改为厘米制场景（`scale_length=0.01`、`scale=IMPORT_SCALE*100`）并启用 `apply_scale_options="FBX_SCALE_ALL"`，骨架命名为 `Armature`，将多余平级根骨 `操作中心` 挂到 `全ての親` 下，导出原生厘米单位 `SK_Lily.fbx`（`UnitScaleFactor=1.0`，`ひざD.L` 偏移 `-40.89 cm`，全骨缩放 `(1,1,1)`），彻底消除 UE 5.9 Interchange 注入 `100×` 根骨缩放导致静止缩成 `1.4 cm`、移动时步枪放大 `100×`（`90 m`）吞没相机及 VSM 队列溢出的问题。
  - `Scripts/ue/import_v02_assets.py`：清理并重导厘米单位 `SK_Lily` / `SK_Lily_Skeleton`；为所有 `M_Anime_*` 开启 `used_with_skeletal_mesh=True` 与 `used_with_morph_targets=True`，为 `M_Barrel_HazardRed` 开启 `used_with_nanite=True`；将 `MI_Lily_28_MI_boli1` 改配 `Translucent`、`MI_Lily_29_MI_Alpha1` 改配 `Masked`。
  - `Scripts/ue/setup_v02_rig_and_arena.py` & `Scripts/ue/finalize_mvp_setup.py`：将 `IKRig_Lily` 重定向根骨由 `下半身`（与 `上半身` 平级导致下半身浮空 `4.5 m`）改为 `腰`；配置 `RTG_MannyToLily` 前清空旧 Op（恢复标准 5 个 Op）；重重定向 23 条 `Lily_*` 动画并对非增量动画统一 `enable_root_motion=False` + `force_root_lock=True (REF_POSE)`，在厘米尺度下重建 `WeaponSocket` 并更新 `BP_ThirdPersonCharacter`。
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp` & `ZeroStrafeCharacter.cpp`：增量动画（`Fire`/`HitReact`）改用 `FAnimationRuntime::AccumulateAdditivePose` 并锁定增量缩放为 0（消除受击/开火时上半身指数坍缩）；`KawaiiPhysics` 头发与裙摆改为 `EBoneForwardAxis::Y_Negative` 并配置头/颈/胸/腰/下身球体碰撞体与双大腿胶囊碰撞体；`BeginPlay()` 挂枪改用 `SetRelativeScale3D(FVector::OneVector)`。
- **修复场景阴影面积过大与暗部死黑（`DBG-002`）**：
  - `RawAssets/Data/v02_arena_skinning.json` & `Scripts/ue/setup_v02_rig_and_arena.py`：视觉外围墙降至 `480 cm`（隐藏 `BlockAll` 碰撞墙保持 10 m 并显式关闭阴影与距离场）；`Sun` 仰角由 `-14°` 抬至 `-30°`、强度 `8.5`、`IndirectLightingIntensity=1.6`；`SkyLight` 强度提至 `2.0` 并补写 `LowerHemisphereColor=(0.14, 0.12, 0.11)`；补写 `SkyAtmosphere` 参数；`V02_DuskPPV` 将 `AutoExposureMinBrightness` 由 `+0.65` 调至 `-1.5`、`Max=2.0`、`Bias=0.45`、`FilmToe=0.32`、`Vignette=0.16`；为地面、桥面、立柱、围墙与雨棚绑定 Megascans 混凝土材质，消除 `WorldGridMaterial`、`NONE`、`M_Basic` 与 `53×` 雨棚拉伸。
- **验证与关闭**：Blender `check_v02_assets.py` 25/25 `PASS`；`validate_data_tables.py` 54/54 `PASS`；`build_and_check.ps1` 编译通过（10.7s）；UE NullRHI `ZeroStrafe.Arena.Playthrough` 与 `ZeroStrafe.Combat.Rules` 均 `Success`；PIE 回归探查 39/39 `PASS`（全 1,032 骨与步枪缩放恒为 `1.0`、`下半身`/`上半身` Z 差 `0.01 cm`、墙影占比 `46.0% -> 10.2%`、`P_Spawn` 脱离墙影、零材质 Usage Flag 告警）；用户真机 GPU PIE 确认问题解决，两项故障关闭。

## 2026-12-27 — MVP 同步远端与 `A-POLISH-01` 手感/弹道/持枪规划

- **远端同步（分两次提交，严格隔离第三方版权资产与 Codex 在建建模文件）**：
  - 首次推送 MVP 基线至 `origin/main`（commit `db6911a`，551 文件，经 `.gitignore` 与暂存区核查确认 0 第三方版权模型/音频与 0 超大文件）。
  - 复核确认另一 Antigravity 会话的 `DBG-001` / `DBG-002` 工作报告与实测证据后，将相关脚本、材质、地图、C++ 动画/挂枪修复与文档同步推送至 `origin/main`（保留 Codex 正在推进的赛博建模与 `ZeroStrafeHubManager` 相关改动在本地工作区，保证远端 `main` 独立可编译）。
- **新增下一阶段高优派单 `A-POLISH-01`（派给 Antigravity，写入 `docs/PLAN.md` 与 `docs/HANDOFF.md`）**：
  - 移动手腿动作流畅化（双序列归一化相位混合、状态 Crossfade、地速步频同步、躯干加减速微倾与 `IKRig_Lily` 腿/臂幅度核查）。
  - 轻量克制星尘弹道（冰蓝/浅青细曳光束 + 3–6 颗短寿微星点 + 命中微星花，兼容 `-NullRHI`）。
  - 动态持枪优化（`ControlRotation.Pitch` 上半身俯仰联动、Sprint/Hip/ADS 三态姿态与开火后坐回弹、左手护木 Two-Bone IK）。

## 2026-12-27 — 接管 `S6` 赛博套件门禁脚本与完成 `A-POLISH-01`（动作流畅化 / 星尘弹道 / 射击对准 / 无敌模式）

- **接管原 `S6` 赛博套件门禁校验脚本**：
  - 新增 `Scripts/tests/check_cyber_kit.py`（Blender 5.3 headless，支持 `--kit-dir`）：按四层结构校验 8 个 Kit A FBX 存在性、干净场景、主网格命名与 `(0,0,0)` 变换、水平尺寸与 Z 轴对齐、分块 `UCX_` 闭合凸包合法性及三项专项净空（`WallArch` 门洞 `(0,0,2.0)` 与 `4.0×4.5 m` 通畅、`Catwalk` 踏面与两端贯通、`Ramp` `36.87°` 平滑斜面法线）、6 材质槽白名单、非空 UV、法线完整性与 `300–8,000` 三角面数。
  - 验证：对 Codex 产出的 `RawAssets/Environments/CyberHub/KitA/` 实跑 `112/112 PASS`（退出码 `0`）；临时目录注入 19 项缺陷（残留灯光、Z 错位、非白名单材质、全零 UV、面数不足、缺 `UCX_`、反转法线、单盒封门洞、凹形 L 型 `UCX_`、锯齿坡道、缺失文件）负向测试 `19/19 FAIL` 全部命中（退出码 `1`）。
- **完成 `A-POLISH-01` 动作、星尘弹道、动态持枪与无敌模式**：
  - `Source/ZeroStrafe/ZeroStrafe.Build.cs`：新增 `"AnimationCore"` 私有依赖以调用 `AnimationCore::SolveTwoBoneIK`。
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h/.cpp`：
    - 移动动作流畅化：升级为 8 向 Jog / 4 向 ADS Walk 相邻双序列 SmoothStep 连续混合，以归一化步态相位 `LocomotionPhase ∈ [0, 1)` 与地速同步步频 `PlayRate = Clamp(GroundSpeed / RefSpeed, 0.65, 1.55)` 消除不同方向序列长度差异引发的跳帧；补充 `0–150 cm/s` 的 `Idle ↔ Move` 渐入、`Grounded / JumpStart / JumpFall / JumpLand / Dash / Dead` 姿态快照 Crossfade（`0.12–0.18s`）及局部加减速 Procedural Lean。
    - 跑动正常持枪 + 射击/开镜实时对准：移除冲刺压低枪口扭转，跑动保持自然正常持枪并维持左手托护木；开火或右键瞄准时进入 `CombatAim`（停火后 `0.75s` 缓冲平滑退回），参考 UE5 Lyra/ALS 方案按相机准星世界目标点 `AimTargetWorld`（`>= 180 cm` 防贴墙折腕）求解真实枪管偏角，由 `上半身2`/`上半身1` 承担约 74% 水平转正、`腕_R`/`手首_R` 精对齐剩余夹角，同步叠加右臂后坐回退 Two-Bone IK 与左手护木 Two-Bone IK（`WeaponSocket` 局部 `(25.0, -1.5, 1.5) cm`，96% 臂长限幅），全程不改动 `Rifle` 组件相对变换。
  - 新增 `Scripts/ue/setup_stardust_vfx_materials.py` 及 `/Game/ZeroStrafe/Materials/VFX/M_Stardust_Beam`、`M_Stardust_Star`（纯 UV 着色器 `Unlit + Additive` 双面材质，经 `-AllowCommandletRendering` 在 `PCD3D_SM6` 预编译并缓存至 DDC，修复首轮瞬态贴图叠加超细 0.6 px / 60 ms 过短与正前方视角退化导致的不可见问题）。
  - 新增 `Source/ZeroStrafe/ZeroStrafeStardustTracer.h/.cpp`：固定对象池（12 条 `7.5 cm` 冰蓝光丝 + 36 颗四角微星芒，通过 `UPROPERTY` 与 `AddInstanceComponent` 强引用防 GC，空闲自动关闭 Tick），弹头 `0.045–0.07s` 抵靶并保留 `0.145s` 收细淡出尾迹，沿途散布 4–5 颗微星芒与命中微星花（爆头偏淡金）。
  - `Source/ZeroStrafe/ZeroStrafeCharacter.h/.cpp` & `ZeroStrafeHUD.cpp`：新增 `G` 键 / `ToggleGodMode` 无敌模式开关（默认关闭，开启回满 100 血并免疫全部伤害）及 HUD `[GOD]` 状态与键位提示；每帧更新 `AimTargetWorld` 并按 `SM_HeroRifle` 枪管轴心 `Z=+4.9 cm` 发射星尘弹道。
  - `Source/ZeroStrafe/ZeroStrafeArenaTests.cpp`：新增 `ZeroStrafe.Polish.AnimAndTracer` 自动化测试。
- **验证结果**：
  - `setup_stardust_vfx_materials.py -AllowCommandletRendering`（`Saved/Logs/BuildStardustMats.log`）退出码 `0`，两套材质在 `PCD3D_SM6` 编译通过且 0 报错。
  - `build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"` 退出码 `0`（18.0s，0 警告）；`validate_data_tables.py` 54/54 `PASS`。
  - UE NullRHI 自动化测试（`Saved/Logs/Polish04FullTest.log`）退出码 `0`：`ZeroStrafe.Arena.Playthrough`、`ZeroStrafe.Combat.Rules` 与 `ZeroStrafe.Polish.AnimAndTracer` 全部 `Success`（0 Error / 0 Warning），实测 `LeftHandIKAlpha=1.00 / GripDist=0.00 cm`、抬头 `+30°` 枪口 `Z: 0.042 → 0.523`、低头 `-25°` `Z: 0.042 → -0.338`、正常跑动 `CombatAim=0.03 / 足首D_L StrideSpan=68.7 cm`、`G` 键无敌开关免疫 50 伤害、射击 `CombatAim=0.99 / AimDot=1.000 / PeakRecoil=2.06 cm / ActiveBeams=2 / ActiveStars=17` 且停火后自动回收停 Tick。

## 2026-12-27 — 审核归档 V0.3 赛博立体城寨（Step 1–4）并同步全量成果至远端

- **审核归档 Codex `C-ENV-01` & V0.3 赛博立体城寨 Step 1–4**：
  - **Step 1–2 模块资产**：新增 `Scripts/blender/build_cyber_kit_a.py` 与 `build_cyber_kit_b.py`，产出 `RawAssets/Environments/CyberHub/KitA/`（8 个 FBX、`cyber_kit_a.blend`、`preview_kit_a.png`，过 `check_cyber_kit.py` 112/112 PASS）与 `KitB/`（8 个 FBX：`CoreTower`、`SkyBridge_16m`、`ExtensionGate`、独立可开关 `LockScreen`、`Skyline_A/B`、`HoloBillboard`、`DataTerminal` 及 `cyber_kit_b.blend`）。
  - **Step 3 关卡与预览**：新增 `Scripts/ue/import_cyber_kit.py`、`build_cyber_hub.py`、`preview_cyber_hub.py` 与 `RawAssets/Data/cyber_hub_s01.json`；在 `Content/ZeroStrafe/CyberHub/` 导入 16 模型、47 凸包与 6 套共享赛博材质（另导入本地被忽略的 50 条 VO），生成 `Content/ZeroStrafe/Maps/Lvl_CyberKit_Test.umap`（36 Actor）与 `Lvl_CyberHub_S01.umap`（240×240 m 三层枢纽、2045 Actor、5 个扩展口、2 块预留地、已构建 NavMesh）及 6 张 `1600×900` 离线预览图（`RawAssets/Environments/CyberHub/preview_*.png`）；保留原 `Lvl_MVPArena.umap` 与 `DefaultEngine.ini` 未变。
  - **Step 4 轻大世界探索玩法**：新增 `Source/ZeroStrafe/ZeroStrafeHubManager.{h,cpp}` 与 `ZeroStrafeHubTests.cpp`，扩展 `ZeroStrafeWaveManager.{h,cpp}`、`ZeroStrafeCharacter.{h,cpp}`、`ZeroStrafeHUD.cpp` 与 `ZeroStrafe.Build.cs`（`NavigationSystem`），实现 3 据点信标、2 扇单向捷径门、4 处补给终端（回血/补弹/20s +25% 伤害 + 50 条 VO 播放）及三信标/直登停机坪双路线 Boss 战。
  - **复核验证**：`build_and_check.ps1` 编译通过（8.4s）；`validate_data_tables.py` 54/54 `PASS`；核查 `Saved/Logs/CyberRegression.log` 确认全部 **6/6** UE 自动化测试 `Result={Success}`（`ZeroStrafe.Arena.Playthrough`、`ZeroStrafe.Combat.Rules`、`ZeroStrafe.Hub.Beacons`、`ZeroStrafe.Hub.KitWalk`、`ZeroStrafe.Hub.Summit`、`ZeroStrafe.Polish.AnimAndTracer`），`LogZeroStrafe: Error` 为 0。
- **远端同步与分工恢复**：经合规审计确认无第三方版权资产泄漏后，将 `A-POLISH-01`、`S6` 及 V0.3 赛博城寨 Step 1–4 全量同步推送至 `origin/main`；同步恢复 **dsh 为可用待命状态**，准备由新会话接手开展细节优化规划。

## 2026-12-27 — V0.4 规划升版与 Round 1 部分成果验收归档（`C-ENV-02`、`D-TEST-01`、`D-ASSET-01`）

- **V0.4 路线确立**：经用户确认，升版 `docs/SPEC.md`（第 5.3 节），确立四轮滚动路线（GASP 底座 3A 动作升级 + 城寨视觉精修 + `1 km × 1 km` 单一无缝城寨/荒漠主地图 + 低伤害偏近战混编公路 iM 丧尸）；定案 Kit B 沿用 8 FBX 拆分。
- **验收归档 dsh `D-TEST-01` & `D-ASSET-01`**：
  - 扩展 `Scripts/tests/check_cyber_kit.py` 支持 `--kit a|b|all`，全量覆盖 Kit A（112 项）与 Kit B（8 FBX / 108 项），Blender headless 实测 `220/220 PASS` 且负向校验通过。
  - 新增 `Scripts/tests/check_ue_logs_and_perf.py`，结构化区分 UE 启动前引擎内置自检与项目运行期日志，在 `Saved/Logs/CyberRegression.log` 上实测通过。
  - 新增 `Scripts/assets/fetch_cc0_pbr.py`，通过 Poly Haven 公开 API 拉取 5 套 2K CC0 PBR 贴图（`asphalt_03`、`blue_metal_plate`、`concrete_panels`、`red_sand`、`rock_face`，15 文件 / 43.0 MB）至 `RawAssets/Environments/Textures_CC0/` 并生成 `manifest_attribution.json`，支持 MD5 校验与幂等跳过；已登记至 `RawAssets/ATTRIBUTION.md`。
- **验收归档 Codex `C-ENV-02`（赛博城寨视觉首轮精修）**：
  - 新增 `Scripts/blender/build_cyber_dressing.py`（灯槽、街灯、横梁、风管、空调天线、防撞墩线束、停机坪标线 7 件装饰模型，输出 `RawAssets/Environments/CyberHub/Dressing/`）与 `Scripts/ue/cyber_surfaces.py`；更新 `import_cyber_kit.py`、`build_cyber_hub.py`、`cyber_hub_s01.json` 与 `preview_cyber_hub.py`。
  - 接入 Poly Haven 3 套城寨 CC0 PBR 贴图并加入世界坐标干湿水洼粗糙度与法线、压制自发光过曝、拆分 4 套半透明扫描线全息看板（`M_Cyber_HoloScreen` + `MI_Cyber_Holo_1~4`）、将 61 盏主图光源挂靠至实体灯具、修补坡顶护栏/桥底支撑/通道远端门与高度雾效。
  - 实测验证：`build_cyber_dressing.py` 7/7、`check_cyber_kit.py -- --kit all` 220/220、`build_and_check.ps1`、`validate_data_tables.py` 54/54、UE NullRHI 6/6 与 `check_ue_logs_and_perf.py` 全部 PASS；6 张离线预览图经独立目检验收通过（残余 2 处轻微高光/桥底光池交下一轮顺带收口）。
- **未归档阻塞项**：Antigravity `A-ANIM-01` 在 GPU 实机中触发 `DBG-003`（`EvaluateGaspRetargetedPose()` 将根骨 `[0] 全ての親` 的 `90.56°` RefPose 旋转覆写为 `Identity`，导致主角水平趴地），已登记于 `docs/DEBUG.md` 并转派 Codex（`C-ANIM-01`）修复后再归档。

## 2026-12-27 — 补齐 CC0 贴图忽略规则、下发 Round 2 并行派单并升版 V0.4 核心文档

- **补齐 `.gitignore` 外部贴图隔离**：经用户授权在 `.gitignore` 追加 `RawAssets/Environments/Textures_CC0/*` 与 `!RawAssets/Environments/Textures_CC0/manifest_attribution.json`；实测 `git check-ignore -v` 与 `git status -uall --short RawAssets/Environments/Textures_CC0/` 确认全部 2K JPG 原图均被隔离、仅合规清单可追踪。
- **扩容并下发 Round 2 并行派单（仅派 Codex 与 dsh，零文件重叠）**：更新 `docs/PLAN.md` 与 `docs/HANDOFF.md`，分配 Codex 执行 `C-ANIM-01`（P0 修复 `DBG-003` + 菲比跃起胶囊同步 + NiKo 断言 + 2 处小光斑）、`C-MODEL-01`（原创公路 iM 丧尸双变体模型 + 5 件荒漠公路道具）与 `C-WORLD-01`（默认启动图切换至 `Lvl_CyberHub_S01`、`1 km × 1 km` 城寨+荒漠单图、低伤害偏近战混编丧尸、能源核旋转与 2 块空地交互）；分配 dsh 执行 `D-DATA-01`、`D-TEST-02` 与 `D-ASSET-02`。
- **重点升版项目核心文档**：
  - `README.md`：按模块补全当前工程现状、Round 2 并行施工清单、终态目标、V0.1–V0.4 阶段路线与最新目录结构。
  - `docs/SPEC.md`：按用户授权大幅细化第 5.3 节与第 6 节，明确 3A 动作栈与 `DBG-003` 根骨 RefPose 硬护栏、CC0 PBR 贴图与城寨空地交互、`1 km × 1 km` 单图荒漠架构、低伤害偏近战 iM 丧尸数值红线与原创建模/音效规格、全套自动化门禁矩阵及 Round 1–4 退出标准。
  - `docs/RUNBOOK.md` & `RawAssets/ATTRIBUTION.md`：补充 `Lvl_CyberHub_S01` 启动、CC0 拉取、GASP 迁移、`check_cyber_kit --kit all` 与 `check_ue_logs_and_perf.py` 命令及最新 `.gitignore` 校验项，同步借物表内资产状态。

## 2026-12-27 — 审核归档 Round 2 程序与脚本成果（Codex `C-ANIM-01`/`C-WORLD-01` + dsh `D-DATA-01`/`D-TEST-02`/`D-ASSET-02`）

- **审核归档 Codex `C-ANIM-01` & `C-WORLD-01`（程序与大地图，建模按分工留待建模会话）**：
  - **修复 `DBG-003` 与历史战斗缺陷**：`ZeroStrafeLilyAnimInstance.cpp` 与 `ZeroStrafeGaspDriverAnimInstance.cpp` 改用各自参考根变换，6 态头高恢复 `135.31–138.35 cm`、膝盖前弯、全骨缩放 `1.0`；`ZeroStrafeBossBase.cpp` 补齐菲比跃起胶囊随模型同步缩放/复位；`ZeroStrafeCombatTests.cpp` 与 `ZeroStrafeArenaTests.cpp` 补齐真实 NiKo 119°/121° 马枪+硬直+冷却断言及角色骨骼直立断言。
  - **单图融合与 1 km 荒漠公路**：`Config/DefaultEngine.ini` 将 `GameDefaultMap` 与 `EditorStartupMap` 切换至 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01`（`git diff --exit-code -- Content/ZeroStrafe/Maps/Lvl_MVPArena.umap` 验证旧图未改动）；`build_cyber_hub.py` / `cyber_surfaces.py` / `import_cyber_kit.py` 重建 2,448 Actor 主图（1 km Landscape、四向+环形公路、4 处据点、中心塔旋转材质、消除停机坪水洼圆高光与试跑区桥底青色光池，本地导入 8 套 CC0 贴图与 3 条丧尸音效）。
  - **低伤害偏近战公路 iM 丧尸与空地交互**：`DT_EnemyStats.csv` / `DT_WeaponStats.csv` 新增 `iM_Zombie_Melee`（HP 90 / 伤害 7 / 1.5 s）与 `iM_Zombie_Shooter`（HP 100 / 伤害 4.5）；`ZeroStrafeHubManager` / `WaveManager` / `EnemyBase` / `GameMode` 接入 40 个公路巡逻点（54 m 激活、78 m 回收、35 s 冷却，每组 4 近战 + 1 枪手，当前为几何占位体待建模替换），并启用城内 2 块空地的整备台与限时挑战终端；`ZeroStrafeHubTests.cpp` 新增 `ZeroStrafe.Hub.Badlands`。
- **审核归档 dsh `D-DATA-01` + `D-TEST-02` + `D-ASSET-02`**：
  - `Scripts/tests/validate_data_tables.py` 扩展荒漠丧尸低伤害门禁（`--strict-badlands`）与 `cyber_hub_s01.json` 坐标结构校验。
  - `Scripts/tests/check_cyber_kit.py` 新增 `--kit dressing` 覆盖全部 23 FBX；新增 `Scripts/tests/check_badlands_assets.py`（5 荒漠道具 + 2 原创丧尸门禁，支持 `--allow-missing`）与 `Scripts/tests/check_repo_hygiene.py`（版权/体积/CC0 清单巡检）。
  - `Scripts/assets/fetch_cc0_pbr.py` 增补 3 套 Poly Haven 2K CC0 PBR（`road_damaged`、`dry_ground_01`、`rusty_metal_03`，总计 8 套 / 24 文件并更新 `manifest_attribution.json`）；新增 `Scripts/audio/synth_zombie_sfx.py` 合成 3 个 `48 kHz / 16-bit PCM` 丧尸 WAV 至 `RawAssets/Audio/Export/`。
- **Antigravity 独立复测与审图结论**：
  - `validate_data_tables.py --strict-badlands`：`85/85 PASS`；`check_cyber_kit.py -- --kit all`：`310/310 PASS`；`check_badlands_assets.py -- --allow-missing`：`PASS`；`check_repo_hygiene.py`：`10/10 PASS`；`check_ue_logs_and_perf.py Saved/Logs/ZSFinal.log`：**`7/7 Success`**（项目运行期 0 Error / 0 Warning）；3 个丧尸 WAV 独立 `wave` 校验均为 `48000 Hz / 16-bit / 1ch PCM`。
  - 独立审图子代理核查 8 张新截图：`DBG-003` 直立与 2 处 `C-ENV-02` 光斑修复均 PASS，正式关闭 `DBG-003`；同时检出次生问题并登记为 `DBG-004`（GASP 下待机/跑动/开火持枪朝向与握姿错位、`OVERCHARGE` 看板字样镜像反转、GPU 离屏日志 2 条 VSM 非 Nanite 队列溢出警告），以及城寨/荒漠场景的体块重复、过渡缝隙与道具密度待建模轮次精修。
