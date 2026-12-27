# docs/REPORT.md — 各 Harness 执行报告（每区仅保留最近 3 条）

> 规则：三大 harness（`Antigravity`、`Codex`、`dsh`）各自独占一块区域，不按时间混排；每区最多保留最近 3 条（最新在上）。历史已完成记录统一归档于 [docs/LOG.md](LOG.md)。其他代理仅可编辑自身所属区域。

---

# REPORT from Antigravity

### 1. `A-ANIM-01` Lily 3A 动作系统底座（GASP Motion Matching 混合路线）（2026-12-27）
- **改动文件**：
  - `ZeroStrafe.uproject`（保持 UTF-8 无 BOM，`7B 0D 0A`）：启用 `IKRig`、`PoseSearch`、`AnimationWarping`、`AnimationLocomotionLibrary`、`Chooser`、`MotionWarping`、`BlendStack` 原生插件。
  - `Source/ZeroStrafe/ZeroStrafe.Build.cs`：新增上述 7 个插件对应运行时模块依赖。
  - `.gitignore`：隔离 `Content/Characters/UEFN_Mannequin/`、`Content/ZeroStrafe/GASP/`、`Content/Misc/SandboxAnimCurveCompressionSettings.uasset`。
  - 新增 `Scripts/ue/setup_gasp_motion_matching.py`：分 `copy`（在 `GameAnimationSample.uproject` 仅抓取 16 个核心 PoseSearch 数据库 1-hop 直接依赖 + 基础骨骼/材质，跳过 `Normalization_Sets/` 与 `CHT_*`，精简至 **182 资产 / 195.97 MB**，较首轮 839 资产 / 994.25 MB 削减 80%）与 `configure`（无条件清空并重存 16 个数据库 `normalization_set` 清除残留 `PSN_*` 导入、清理悬空蓝图 Notify、生成 `IKRig_UEFN_ZeroStrafe` + `RTG_UEFNToLily` 并同步预构建 16/16 PoseSearch DDC 索引）。
  - 新增 `Source/ZeroStrafe/ZeroStrafeInertializer.h`：自研零过冲五次多项式惯性混合器 `FZeroStrafePoseInertializer`（采用 David Bollo / UE5 `Inertialization` 数学模型，零 `AnimBlueprint NodeData` 依赖）。
  - 新增 `Source/ZeroStrafe/ZeroStrafeGaspDriverAnimInstance.h` / `.cpp`：挂于隐藏 `SKM_UEFN_Mannequin` 的驱动实例，直接调用 UE 5.9 `UPoseSearchLibrary::MotionMatch`、`UE::PoseSearch::FPoseHistory`、`UPoseSearchTrajectoryLibrary::PoseSearchGenerateTransformTrajectory`、`FAnimationRuntime::MirrorPose` 与 Manual 模式 `FAnimNode_OrientationWarping` / `FAnimNode_StrideWarping`（传入有效 `FAnimationUpdateSharedContext`），输出无根漂移全身移动姿态；`LoadDefaultDatabases()` 在编辑器下以非阻塞 `ContinueRequest` 预热 DDC。
  - `Source/ZeroStrafe/ZeroStrafeCharacter.h` / `.cpp`：新增隐藏无碰撞 `LocomotionDriverMesh`（作为 `GetMesh()` 的 TickPrerequisite）；默认启用 `bOrientRotationToMovement = true` 自由朝向跑动，进入 `IsCombatAimActive()` 时以 `RInterpTo(20.f)` 平滑回正并在 `< 1.5°` 后锁定 `bUseControllerRotationYaw = true`，退出缓冲期后自动恢复自由朝向；新增 `IsFreeOrientMode()` / `GetLocomotionDriverMesh()`。
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h` / `.cpp`：接入 `FIKRetargetProcessor` 实时重定向 `UEFN_Mannequin -> SK_Lily`（严格保持全骨缩放 `1.0`），无驱动或资产缺失时无缝回退原 8 向/4 向序列；用 `FZeroStrafePoseInertializer` 替代旧线性 Crossfade；上半身持枪分层（`上半身` `0.72` / `上半身2` `0.85` / 其余上身与肩臂手 `1.0`）；新增左右脚（`足首D_L`/`足首D_R`）地面射线 Foot IK（`腰` 下沉 + 双腿 `SolveTwoBoneIK` + 坡面微倾限幅 `25°`）；完整保留 Additive 开火/受击、Aim Pitch、枪口对准、双臂 IK 与 `KawaiiPhysics`。
  - `Source/ZeroStrafe/ZeroStrafeArenaTests.cpp`：扩充 `ZeroStrafe.Polish.AnimAndTracer` 覆盖 GASP 激活/非空数据库与动画命中、自由朝向跑动偏转、急停左手 IK、战斗切越肩回正、向下目标对齐与缓冲后恢复自由朝向；在 `ZeroStrafe.Arena.Playthrough` `Step == 0` 增加等待 `DriverAnim->HasValidMatch()` 就绪保护（避免首次缓存加载撞上 0.2s 油桶连锁引信窗口）。
- **实测过程中修复的问题**：
  1. 首轮 `GaspCopy` 因递归穿过 `PSN_*`/`CHT_*` 膨胀至 839 资产 / 994.25 MB → 清理并改为 1-hop 直接依赖跳过 `Normalization_Sets` 与 `CHT_*`，降至 182 资产 / 195.97 MB。
  2. 原计划裸实例化 `FAnimNode_Inertialization` / `FAnimNode_MotionMatching` / `FAnimNode_PoseSearchHistoryCollector` 在无 `UAnimBlueprintGeneratedClass` 时触发 `Assertion failed: NodeData [AnimNodeBase.h:826]` → 改为零 `NodeData` 依赖的公开 PoseSearch C++ API 与五次多项式 `FZeroStrafePoseInertializer`。
  3. `FAnimNode_OrientationWarping::UpdateInternal` 缺 `SharedContext` 触发 `EnsureFailed` → 补成员 `FAnimationUpdateSharedContext`。
  4. `normalization_set` 残留 `ImportMap` 引用导致 16 条 `PSN_*` `LoadErrors` → 在 `configure` 阶段无条件 `modify() + set_editor_property("normalization_set", None) + save_loaded_asset(db, only_if_is_dirty=False)` 彻底清除；`BeginPlay` 内不可传 `WaitForCompletion`，改为非阻塞 `ContinueRequest`。
  5. `PitchDown`（`-25°`）实际 `DownMuzzleZ=-0.072`、`ExpZ=-0.094`（误差仅 `0.022` / 1.26°），原断言 `DownMuzzleZ < NeutralMuzzleZ - 0.25f` 未考虑真实准星命中点高度 → 改为 `DownMuzzleZ < NeutralMuzzleZ - 0.15f` 且 `|DownMuzzleZ - ExpDir.Z| <= 0.08f`。
- **实测命令与结果**：
  - `ZS_GASP_STAGE=copy`（`Saved/Logs/GaspCopySlim.log`）→ 退出码 `0`，`total_assets=182, total_mb=195.97`。
  - `ZS_GASP_STAGE=configure`（`Saved/Logs/GaspConfigureFinal.log`）→ 退出码 `0`，`Cleared & resaved normalization_set on 16/16`，`RTG_UEFNToLily saved (chains=8/8, ops=5)`，`PrebuildAllGaspDatabases built=16/16`（合计 12,338 姿态）。
  - `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"` → 退出码 `0`（`Result: Succeeded`，80.3s，0 错误 0 警告）。
  - `python Scripts/tests/validate_data_tables.py` → 退出码 `0`（`54 checks passed, 0 failed, 0 warnings`）。
  - `UnrealEditor-Cmd.exe ... -ExecCmds="Automation RunTests ZeroStrafe."`（`Saved/Logs/Anim01Final3.log`）→ 退出码 `0`；`python Scripts/tests/check_ue_logs_and_perf.py Saved/Logs/Anim01Final3.log` → 退出码 `0`，**`RESULT: PASS (6 completed tests, 6 Success, 0 non-Success; project errors=0, warnings=0)`**，`LogZeroStrafe`/`LogMaterial`/`LogKawaiiPhysics`/`LogRenderer` 报错与警告均为 0，`PSN_`/`EnsureFailed` 命中为 `0`。
  - 关键实测指标：`FreeOrient=1 GaspActive=1 Db=PSD_Dense_Stand_Idles FootIK=(-2.15,-2.15)`；Idle `LeftHandIKAlpha=1.00 GripDist=0.00 cm`；PitchUp `FreeOrient=0 AimPitch=29.8 CombatAim=1.00 UpMuzzleZ=0.511 (neutral=0.121)`；PitchDown `AimPitch=-24.7 DownMuzzleZ=-0.072 (ExpZ=-0.094)`；NormalRun `FreeOrient=1 FreeYawDiff=40.9 MoveW=1.00 CombatAim=0.03 IKAlpha=1.00 GripDist=0.00 StrideSpan=47.4 cm PhaseDelta=0.444 GaspDb=PSD_Extreme_Sparse_Stand_Sprint_Loops GaspAnim=M_Neutral_Transition_Run_to_Sprint_Rfoot`；StopCheck `StopSpeed=0.0 cm/s StopGripDist=0.00 cm`；Fire `FreeOrient=0 CombatYawDiff=0.00 CombatAim=0.99 AimDot=0.997 PeakRecoil=1.67 cm Shots=3 ActiveBeams=2 ActiveStars=19`；`Arena.Playthrough Victory score=5300 t=35.862`。
  - 隔离核查：`git check-ignore` 确认 `Content/Characters/UEFN_Mannequin/`、`Content/ZeroStrafe/GASP/`、`Content/Misc/SandboxAnimCurveCompressionSettings.uasset` 均被忽略；`git diff --exit-code -- Content/ZeroStrafe/Maps/Lvl_MVPArena.umap Config/DefaultEngine.ini` 退出码 `0`。
- **未验证项与 GPU 实机复测命令**：
  - 上述回归在 `-NullRHI` 下执行；GASP 姿态在 Lily 体型上的肉眼自然度、坡道 Foot IK 贴合、自由跑动转瞄准手感与 `KawaiiPhysics` 摆动待用户在 GPU 窗口复测：
    - `Lvl_MVPArena`：`& 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'O:\VS Code Community\project\Zero-Strafe\ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_MVPArena -game -windowed -ResX=1600 -ResY=900`
    - `Lvl_CyberHub_S01`：`& 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'O:\VS Code Community\project\Zero-Strafe\ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_CyberHub_S01 -game -windowed -ResX=1600 -ResY=900`
- **备注**：按用户指令本轮仅执行 `A-ANIM-01` 施工并写汇报，未做 `A-PLAN-01` 审核与归档（`docs/LOG.md`、`README.md`、`docs/PLAN.md`、`docs/HANDOFF.md`、`RawAssets/ATTRIBUTION.md` 均未改动）。

### 2. `A-POLISH-01` 动作流畅化、星尘弹道修复、射击枪口对准目标与无敌模式（2026-12-27）
- **改动文件**：
  - `Source/ZeroStrafe/ZeroStrafe.Build.cs`：新增 `"AnimationCore"` 私有依赖以支持 `AnimationCore::SolveTwoBoneIK`。
  - 新增 `Scripts/ue/setup_stardust_vfx_materials.py` 及 `/Game/ZeroStrafe/Materials/VFX/M_Stardust_Beam`、`M_Stardust_Star`：纯 UV 着色器 `Unlit + Additive` 双面材质（无需瞬态贴图，已在 DX12 SM6 完成编译并缓存至 DDC）。
  - 新增 `Source/ZeroStrafe/ZeroStrafeStardustTracer.h` / `.cpp`：固定对象池（12 条曳光光丝 + 36 颗四角微星芒，通过 `UPROPERTY` 与 `AddInstanceComponent` 强引用防 GC，空闲自动关闭 Tick）；修复此前 0.6 px 过细、60 ms 过短与正前方视角退化问题，改为 `7.5 cm` 冰蓝光丝（`0.045–0.07s` 到达落点 + `0.145s` 收细淡出，`EmissiveBoost=7.5`）、4–5 颗沿途四角微星芒与命中微星花（爆头偏淡金）。
  - `Source/ZeroStrafe/ZeroStrafeCharacter.h` / `.cpp`、`Source/ZeroStrafe/ZeroStrafeHUD.cpp`：新增 `G` 键 / `ToggleGodMode` 无敌模式与 HUD `[GOD]` 状态显示；每帧更新准星世界目标点 `AimTargetWorld`（限制 `>= 180 cm` 防贴墙折腕）及 `IsCombatAimActive()`（开火/瞄准 + `0.75s` 退出缓冲）。
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h` / `.cpp`：8 向 Jog / 4 向 ADS Walk 相邻双序列归一化相位混合、步频同步、`0–150 cm/s` `Idle ↔ Move` 渐入、`0.12–0.18s` 宏状态 Crossfade 与 Procedural Lean；移除强压低枪口的冲刺姿态，改为跑动时自然正常持枪（左手保持托护木），开火或右键瞄准时参考 Lyra/ALS 方案由 `上半身2/上半身1` 完成约 74% 水平转正、`腕_R/手首_R` 精对齐剩余夹角，配合右臂后坐回退与左手护木 Two-Bone IK（不改 `Rifle` 组件相对变换）。
  - `Source/ZeroStrafe/ZeroStrafeArenaTests.cpp`：新增 `ZeroStrafe.Polish.AnimAndTracer` 自动化测试（覆盖无敌开关、左手 IK 距离、俯仰联动、正常跑动步幅、射击枪口对准度 `AimDot`、峰值后坐与弹道池回收）。
- **实测命令与结果**：
  - `UnrealEditor-Cmd.exe ... setup_stardust_vfx_materials.py -AllowCommandletRendering`（`Saved/Logs/BuildStardustMats.log`）→ 退出码 `0`，两套材质在 `PCD3D_SM6` 编译保存成功且 0 报错。
  - `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"` → 退出码 `0`（`Result: Succeeded`，18.0s，0 警告）。
  - `UnrealEditor-Cmd.exe ... -ExecCmds="Automation RunTests ZeroStrafe.Polish.AnimAndTracer+ZeroStrafe.Arena.Playthrough+ZeroStrafe.Combat"`（`Saved/Logs/Polish04FullTest.log`）→ 退出码 `0`，3 项测试全部 `Result={Success}`，`LogZeroStrafe: Error/Warning`、`LogKawaiiPhysics`、`LogMaterial: Warning` 均为 0 条。
  - 实测关键指标：`LeftHandIKAlpha=1.00, GripDist=0.00 cm`；抬头 `+30°` 枪口 `Z: 0.042 → 0.523`，低头 `-25°` 枪口 `Z: 0.042 → -0.338`；正常跑动 `CombatAim=0.03, IKAlpha=1.00, 足首D_L StrideSpan=68.7 cm`；无敌模式 `G` 键切换与免疫 50 点伤害通过；射击时 `CombatAim=0.99, AimDot=1.000, PeakRecoil=2.06 cm, Shots=3, ActiveBeams=2, ActiveStars=17`，`0.65s` 后全部回收归零并自动停 Tick。
- **未验证项**：已按用户指令归档至 `docs/LOG.md`；GPU 实机下星尘弹道的视觉观感与射击对准的肉眼自然度待用户复测反馈，后续若有微调再续记。

### 3. 排查并修复 `Lvl_MVPArena` PIE 严重穿模与暗部死黑（`DBG-001` / `DBG-002`）（2026-12-27）
- **改动文件**：
  - `docs/DEBUG.md`、`AGENTS.md`、`docs/LOG.md`、`README.md`、`docs/HANDOFF.md`：建立故障排查档案并归档关闭 `DBG-001` 与 `DBG-002`。
  - `Scripts/blender/prepare_lily_pmx.py`：厘米制导出 `SK_Lily.fbx`（`scale_length=0.01`、`FBX_SCALE_ALL`、骨架命名 `Armature`、单根骨 `全ての親`），根除 UE 5.9 Interchange 100× 根骨缩放分裂。
  - `Scripts/ue/import_v02_assets.py`：清理重导 `SK_Lily` / `SK_Lily_Skeleton`，补齐 `M_Anime_*`（`SkeletalMesh` + `MorphTargets`）与 `M_Barrel_HazardRed`（`Nanite`）Usage Flag，修正 `MI_boli1`/`MI_Alpha1` 混合模式。
  - `Scripts/ue/setup_v02_rig_and_arena.py`、`RawAssets/Data/v02_arena_skinning.json`、`Scripts/ue/finalize_mvp_setup.py`：`IKRig_Lily` 根骨改 `腰`、`RTG_MannyToLily` 清旧 Op 恢复 5 Op、重重定向 23 条动画并统一非增量动画锁根、重建 `WeaponSocket`；战区换上 Megascans 混凝土材质、视觉外围墙降至 `480 cm`、太阳仰角抬至 `-30°`、解除 `+0.65 EV100` 曝光钳制并补齐天光与大气参数。
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp`、`Source/ZeroStrafe/ZeroStrafeCharacter.cpp`：增量动作（`Fire`/`HitReact`）改走 `FAnimationRuntime::AccumulateAdditivePose`；`KawaiiPhysics` 改为 `Y_Negative` 并配置头/颈/胸/腰/下身球体与双大腿胶囊碰撞体；挂枪改用 `SetRelativeScale3D(FVector::OneVector)`。
- **实测结果**：`check_v02_assets.py` 25/25 `PASS`；`validate_data_tables.py` 54/54 `PASS`；`build_and_check.ps1` 编译通过（10.7s）；UE `ZeroStrafe.Arena.Playthrough` & `ZeroStrafe.Combat.Rules` 均 `Success`；PIE 四态回归探查 39/39 `PASS`（全骨与步枪缩放 `1.0`、墙影占比 `46.0% -> 10.2%`、零材质 Usage Flag 与 KawaiiPhysics 告警）；用户真机 GPU PIE 已确认问题解决。

---

# REPORT from Codex

### 1. C-ANIM-01 与 C-WORLD-01 程序和修复（2026-12-27）

- [站立](../RawAssets/Environments/CyberHub/preview_lily_anim.png) · [跑动](../RawAssets/Environments/CyberHub/preview_lily_run.png) · [开火](../RawAssets/Environments/CyberHub/preview_lily_fire.png) · [公路据点](../RawAssets/Environments/CyberHub/preview_badlands.png)
- `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp:1004,1039,1205,1304`、同名头文件及 `ZeroStrafeGaspDriverAnimInstance.cpp:611` 使用各自参考根变换，调整持枪前倾、视线、腿部 IK 与头发裙摆重力。修复前 `Saved/Logs/ZSRed.log` 记录跑步头高 6.66 cm，恢复根骨后仍有摆脚过高，二次校正后六态头高 135.31–138.35 cm，直立、膝盖前弯、全骨缩放通过。测试先等 GASP 就绪，避免冷启动采到回退姿势。
- `ZeroStrafeBossBase.cpp:95` 原本已有跃起位移，补齐空中胶囊高度和半径随模型放大、落地复位。`ZeroStrafeArenaTests.cpp:193,345` 校验跃起中心与高度、骨骼坐标，`ZeroStrafeCombatTests.cpp:19` 使用真实 NiKo 验证 119°/121°、三次交替 ±30° 空枪、2 秒硬直和 4 秒冷却后再次触发。
- `Config/DefaultEngine.ini:2–3` 默认启动 `Lvl_CyberHub_S01`。`Scripts/ue/build_cyber_hub.py:84,314,413`、`cyber_surfaces.py:106,140`、`import_cyber_kit.py:25` 重建两图、1 km Landscape、四向公路与环路、4 处据点、塔芯材质旋转。使用 Python 按地形散布现有碎石，未创建 PCG 图。去掉试跑区桥底灯池，降低停机坪水面高光。修复 HLSL 保留字 line、标线延伸到岩壁的问题，材质重编 `Saved/Logs/ZSRoad.log` 0 错 0 警告。
- `RawAssets/Data/DT_EnemyStats.csv:7–8`、`DT_WeaponStats.csv:8–9` 追加低伤害行。`ZeroStrafeHubManager.h/.cpp:105,158`、`ZeroStrafeWaveManager.h/.cpp:109`、`ZeroStrafeEnemyBase.h/.cpp:56,149,216`、`ZeroStrafeGameMode.h/.cpp:76` 接入 40 个巡逻点，54 m 激活、78 m 回收、35 秒冷却。每组 4 近战（7 点 / 1.5 秒）和 1 枪手（单发 4.5 点），独立于波次计数。F 使用整备台，限时台 20 秒清 3 人额外得 250 分。`ZeroStrafeHubTests.cpp:208` 首轮单队采样点在两组交界，移到 245 m 复验刷新、计分、冷却及重生。
- UE 5.9 `UnrealEditor-Cmd.exe -RenderOffscreen -dx12 -ExecutePythonScript=…/Scripts/ue/build_cyber_hub.py` 生成主图 2448 个 Actor、试跑图 53 个。`-run=ResavePackages -BuildNavigationData` 0 错，仍有 2 条 CrowdManager 初始化警告。`-ExecutePythonScript=…/Scripts/ue/preview_cyber_hub.py` 6 张场景图更新。`-game -RenderOffscreen -dx12 -ZSCapture -ResX=1600 -ResY=900 "-ExecCmds=Automation RunTests ZeroStrafe.Hub.Badlands"` 4 张实机图目检，未逐帧排除穿模。`python Scripts/tests/check_ue_logs_and_perf.py Saved/Logs/ZSShots.log` 1/1 Success，0 项目错误，2 条 `LogRenderer` 的 `[VSM] Non-Nanite Marking Job Queue overflow` 警告，待性能轮验证。`git diff --exit-code -- Content/ZeroStrafe/Maps/Lvl_MVPArena.umap` 退出 0。原两图和预览备份在 `Saved/Backups/BeforeWorld_20261227_213427/`。
- `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"` 修正 Tanh 拼写、Mesh 遮蔽和指针隐式转 bool 后通过。UE `-NullRHI "-ExecCmds=Automation RunTests ZeroStrafe." "-TestExit=Automation Test Queue Empty"` 及 `python Scripts/tests/check_ue_logs_and_perf.py Saved/Logs/ZSFinal.log` 7/7 Success，项目错误和警告均为 0，两路线各 72/72 导航通过。引擎初始化仍有 13 条 Condition failed 和 TextureGraph 警告，PoseSearch 预热跳过若干次搜索。
- `python Scripts/tests/validate_data_tables.py --strict-badlands` 85/85，`python Scripts/tests/check_repo_hygiene.py` 10/10，Blender `--background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_cyber_kit.py -- --kit all` 310/310。严格 `--python Scripts/tests/check_badlands_assets.py` 退出 1，缺 2 个丧尸及 5 个公路 FBX。按用户分工本会话不建模。当前近战为琥珀色、枪手为青色占位体。待建模会话导入约定路径后重建地图与导航，复验正式资产。3 条音效与 CC0 贴图已本地导入，Git 忽略，未验听。

### 2. C-ENV-02 城寨视觉精修与复查（2026-12-27）

- [中庭](../RawAssets/Environments/CyberHub/preview_s01.png) · [看板与能源核](../RawAssets/Environments/CyberHub/preview_plaza.png) · [停机坪](../RawAssets/Environments/CyberHub/preview_bridge.png) · [扩展口](../RawAssets/Environments/CyberHub/preview_gate.png) · [地下通道](../RawAssets/Environments/CyberHub/preview_tunnel.png) · [试跑区](../RawAssets/Environments/CyberHub/preview_test.png)
- `Scripts/blender/build_cyber_kit_a.py` 仅对看板放行新材质槽，`build_cyber_kit_b.py` 保持 8 件接口，改为透光框架。`build_cyber_dressing.py` 新增灯槽、街灯、横梁、风管、空调天线、防撞墩线束和停机坪标线。源文件在 `RawAssets/Environments/CyberHub/{KitB,Dressing}`。标线无碰撞。
- `Scripts/ue/cyber_surfaces.py`、`import_cyber_kit.py` 在 `Content/ZeroStrafe/CyberHub/` 接入世界坐标投影、湿地反射、磨损、法线、降低自发光和 4 个全息图案。使用本地 Poly Haven 的 asphalt_03、blue_metal_plate、concrete_panels，9 张 2K 原图均与清单 SHA256 一致。UE 贴图保存在 Git 忽略的 `Content/ZeroStrafe/Props/Textures_CC0/`，换机需先备齐原图再重新导入。原图目录 `RawAssets/Environments/Textures_CC0/` 尚未追踪，交 Antigravity 处理忽略规则和借物表。
- `RawAssets/Data/cyber_hub_s01.json`、`Scripts/ue/build_cyber_hub.py` 重建 `Content/ZeroStrafe/Maps/{Lvl_CyberHub_S01,Lvl_CyberKit_Test}.umap` 及导航。修正坡顶护栏开口、桥底支撑、地下背光和雾层。把点光源改为挂在灯罩下的定向聚光灯。首轮发现风管、两盏灯侵入东墙或门框，已裁短管道、避让门框并调整末端布灯。去掉路灯重复金属环，修正看板左右镜像。
- 实测 Blender `--background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/blender/build_cyber_dressing.py` 7/7 回读通过，`--python Scripts/tests/check_cyber_kit.py -- --kit all` 220/220。另用 `--python-expr` 复验 Kit B 和新增模型，初检把封闭件相邻端面算作重面，按法线复核后无重复同向面。`python -` 按 UE 导入边界和实际拼装坐标检查主图 2075 个、试跑区 46 个包围盒，无体积相交，吸顶灯与上层坡顶护栏对齐。双层桥按桥面和侧边拆分，排除远景与门内屏障，未做全图逐三角形相交测试。
- UE 命令参数沿用下条 Step 3–4。实测 `UnrealEditor-Cmd.exe -run=pythonscript` 依次执行导入与拼图，均 0 错 0 警告，23 个模型、57 个 UCX、7 个主材质，主图 2273 个 Actor、试跑区 55 个。`-run=ResavePackages -BuildNavigationData` 两图重建并写盘，仍有 2 条 CrowdManager 找不到 RecastNavMesh 的警告。`-RenderOffscreen -dx12 -ExecutePythonScript=…/Scripts/ue/preview_cyber_hub.py` 重载断言主图 61 盏、试跑区 2 盏灯全部挂接，4 个看板实例齐全，6 张 1600 × 900 截图均更新并目检。
- `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"` 通过，过滤已知 Fab 警告 1 条。`python Scripts/tests/validate_data_tables.py` 54/54。`git diff --exit-code -- Content/ZeroStrafe/Maps/Lvl_MVPArena.umap Config/DefaultEngine.ini` 退出 0。
- `-NullRHI "-ExecCmds=Automation RunTests ZeroStrafe." "-TestExit=Automation Test Queue Empty"` 及 `python Scripts/tests/check_ue_logs_and_perf.py Saved/Logs/CyberRegression.log` 均退出 0。6/6 Success，信标和登顶各 23/23 条路径完整，KitWalk 三段落脚面 600 cm，竞技场 5300 分。LogZeroStrafe、LogMaterial、LogKawaiiPhysics、LogRenderer 运行期均无错误或警告。引擎初始化前另有 13 条 Condition failed、1 条 TextureGraph 警告。预览日志同样无项目报错和材质缺失警告。
- 无阻塞。待用户 GPU 实机复核湿地反光与灯光强度，未测帧率、打包或人工全程通关。本轮未更改默认图、角色代码及外部素材忽略规则，未提交推送。

### 3. C-ENV-01 与 V0.3 赛博城寨 Step 1–4（2026-12-27）

按用户授权完成四步。UE 打开 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01` 后 Play，靠近目标按 F。三座信标清场后传送到西侧停机坪，也可直接登顶挑战双 Boss。[中庭](../RawAssets/Environments/CyberHub/preview_s01.png) · [能源核](../RawAssets/Environments/CyberHub/preview_plaza.png) · [廊桥](../RawAssets/Environments/CyberHub/preview_bridge.png) · [扩展口](../RawAssets/Environments/CyberHub/preview_gate.png) · [地下](../RawAssets/Environments/CyberHub/preview_tunnel.png) · [试跑区](../RawAssets/Environments/CyberHub/preview_test.png)

#### Step 1–2 模块资产

- 新增 `Scripts/blender/build_cyber_kit_a.py`，在 `RawAssets/Environments/CyberHub/KitA/` 生成 8 个独立 FBX、`cyber_kit_a.blend` 和 [preview_kit_a.png](../RawAssets/Environments/CyberHub/KitA/preview_kit_a.png)。试拼使用链接副本，FBX 仅含单个主网格和各自的 UCX。

| FBX 主网格 | 三角面 | UCX |
|---|---:|---:|
| SM_Cyber_Floor_8x8 | 3512 | 1 |
| SM_Cyber_Wall_8x6 | 4736 | 1 |
| SM_Cyber_WallArch_8x6 | 4428 | 3 |
| SM_Cyber_Pillar_1x6 | 2300 | 1 |
| SM_Cyber_Catwalk_8x4 | 4260 | 3 |
| SM_Cyber_Ramp_8x4x6 | 3240 | 3 |
| SM_Cyber_Railing_4m | 868 | 1 |
| SM_Cyber_Cover_Barrier_4m | 1572 | 1 |
| SM_Cyber_Hero_CoreTower | 4208 | 11 |
| SM_Cyber_Hero_SkyBridge_16m | 3272 | 16 |
| SM_Cyber_Hero_ExtensionGate | 1004 | 3 |
| SM_Cyber_Hero_LockScreen | 452 | 1 |
| SM_Cyber_Hero_Skyline_A | 604 | 0 |
| SM_Cyber_Hero_Skyline_B | 604 | 0 |
| SM_Cyber_Prop_HoloBillboard | 460 | 1 |
| SM_Cyber_Prop_DataTerminal | 452 | 1 |

- 实测 `& 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/blender/build_cyber_kit_a.py` 退出 0，`RESULT: PASS (8 FBX)`，31 个试拼实例的包围盒无体积相交。首轮薄板倒角使顶点重合，缩小倒角并增加三角面及 UV 面积断言。坡道扶手改为沿长度拉伸倒角截面，消除端点高度偏差。
- 实测 `& 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_cyber_kit.py` 退出 0，`RESULT: PASS (112 checks passed, 0 failed)`。4 × 4.5 m 门洞、天桥两端和坡道均通畅。另用 Blender `--python-expr` 调用 `bpy.ops.wm.open_mainfile` 复查源文件，8 原件、14 凸包、31 可见实例，预览 2700 × 1700。
- 同一 Blender 命令改用 `--python Scripts/blender/build_cyber_kit_b.py`，退出 0，`RESULT: PASS (Kit B)`。SPEC 的 Step 2 标题写 6 件，按明细制作 7 个模型，另拆 1 个独立开关的屏障。输出 `RawAssets/Environments/CyberHub/KitB/cyber_kit_b.blend` 和 8 个 FBX。用 Blender `--python-expr` 回读两套 FBX 核对上表，BVH 射线检查通过 16 × 5 m 门洞、双层桥面和桥柱间视线。坡道踏面升高 6 m，含护栏总高 7.10 m。Blender 试拼柱基 Z = -0.40 m，UE 中柱基落在楼面，柱高按 5.6 / 6 缩放至楼板底部。

#### Step 3–4 关卡与玩法

- `Scripts/ue/import_cyber_kit.py` 导入到 `Content/ZeroStrafe/CyberHub/{KitA,KitB,Materials}` 和本地 `Content/ZeroStrafe/Audio/VO`。`Scripts/ue/build_cyber_hub.py` 按 `RawAssets/Data/cyber_hub_s01.json` 生成 `Content/ZeroStrafe/Maps/Lvl_CyberKit_Test.umap` 和 `Lvl_CyberHub_S01.umap`。主图 240 × 240 m，地下 -6 m、地面 0 m、廊桥及停机坪 6 / 12 m，5 个扩展口和 2 块预留地。
- `Source/ZeroStrafe/ZeroStrafeHubManager.{h,cpp}` 复用 `ZeroStrafeWaveManager.{h,cpp}` 的刷怪和计分，独立管理 3 处据点、2 扇单向门、4 个补给终端和双 Boss。`ZeroStrafeCharacter.{h,cpp}`、`ZeroStrafeHUD.cpp` 接入 F 交互、补给、20 秒伤害 +25% 和提示，远离交互点时 F 保留检视。`ZeroStrafe.Build.cs` 引入 NavigationSystem，`ZeroStrafeHubTests.cpp` 增加 3 项 PIE 测试。
- 实测 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"` 通过，末次 8.4 秒，过滤 1 条已知 Fab 警告。`python Scripts/tests/validate_data_tables.py` 通过 54/54。`git diff --exit-code -- Content/ZeroStrafe/Maps/Lvl_MVPArena.umap Config/DefaultEngine.ini` 退出 0，默认地图仍为 MVP。
- 以下为实测 UE 命令的主要参数。共用 `UnrealEditor-Cmd.exe ZeroStrafe.uproject -unattended -nop4 -nosplash -nosound -NoLiveCoding`，项目和脚本传绝对路径，日志在 `Saved/Logs/`。
  1. `-NullRHI -run=pythonscript -script=…/Scripts/ue/import_cyber_kit.py`，再用 `build_cyber_hub.py`。两个命令各 0 错误、0 警告。UE 5.9 Interchange 读取 UCX 需对非远景资产打开碰撞导入开关。`CyberImport.log` 核对 16 模型、47 凸包、6 材质、50 语音。`CyberMap.log` 记录试跑区 36、主图 2045 个 Actor。另用 `python -` 调用拼装函数检查坐标，门柱、过梁和屏障分开计算，排除远景后 1905 个包围盒无体积重叠，10 段坡道和各桥两端都有楼板承接。
  2. `-run=ResavePackages -BuildNavigationData -map=/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01+/Game/ZeroStrafe/Maps/Lvl_CyberKit_Test -ProjectOnly -MapsOnly -NullRHI -ini:Engine:[/Script/NavigationSystem.NavigationSystemV1]:bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=False`。首次异步加载锁使导航未构建，仅此命令关闭等待。`CyberNav.log` 有两次 RebuildAll 和两张地图写盘记录，退出 0，有 2 条 CrowdManager 找不到 RecastNavMesh 的警告。重载后实测寻路通过。
  3. `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01 -RenderOffscreen -dx12 -ExecutePythonScript=…/Scripts/ue/preview_cyber_hub.py`，`CyberPreview.log` 确认 6 张 1600 × 900 截图，已目检。
  4. `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01 -NullRHI "-ExecCmds=Automation RunTests ZeroStrafe." "-TestExit=Automation Test Queue Empty" "-LogCmds=LogZeroStrafe Log"`，`CyberRegression.log` 中 6/6 Success，退出 0。原 Arena 5300 分，Combat、Polish 通过。KitWalk 首次按固定胶囊中心高度误判，改测脚下碰撞面后，角色实际走过坡道和两段天桥，三处均为 600.00 cm。Beacons 和 Summit 各有 23/23 完整路径，覆盖 5 屏障开关、F 交互、射击后补弹、回血、增益、两扇捷径门和两条决战路线。两项均核对 50 条语音，Summit 另清空 PIE 语音副本验证静音补给。启动时另有 `LogAutomationTest: Error: Condition failed`，在项目测试启动前出现。
- 无施工阻塞。VO 由 Git 忽略，换机需保留本地素材或重新导入。战斗回归在交互点间传送并直接施加伤害，未人工全程跑图、试听语音或测帧率。待确认 Kit B 拆分和场景观感。

# REPORT from dsh

### 1. Round 2 `D-DATA-01` + `D-TEST-02` + `D-ASSET-02`：数据/资产门禁、荒漠贴图与丧尸音效（2026-12-27）
- **改动文件**：
  - `Scripts/tests/validate_data_tables.py`：新增可选丧尸行低伤害门禁（`iM_Zombie_Melee` 近战 `DamagePerShot<=10.0`、`iM_Zombie_Shooter` 单发 `<=6.0`、血量 `∈[50,150]`、移速 `∈[250,500]`、关联武器行必须存在）与 `--strict-badlands` 强制存在开关；新增 `cyber_hub_s01.json` 校验（20 个必需字段、`units=m`、`gates>=4`、`beacons=3`、`plots>=2`、`supplies` 非空、各键坐标维度、全部坐标 `∈[-550,550] m`，兼容 `badlands_*` 可选键）。可选丧尸行不强制要求台词条目，原有 5 类敌人规则不变。
  - `Scripts/tests/check_cyber_kit.py`：新增 `--kit dressing`，`--kit all` 覆盖 23 FBX；Dressing 7 件按实际导出规范校验（底部 Z=0、精确 UCX：Lamp 1/Mast 2/Beam 1/Duct 1/Plant 2/Conduit 3/Helipad 0、6 材质白名单）；Kit A/B 逻辑与计数不变。
  - 新增 `Scripts/tests/check_badlands_assets.py`（Blender 无头）：校验 5 件 `SM_Badlands_*.fbx`（Pivot/底面 Z=0/非空 UV/合法 `UCX_` 凸包 >=1/300–10,000 面/法线）与 2 件 `SM_Enemy_ImZombie_*.fbx`（Pivot/底面 Z=0/身高 1.55–1.95 m/1,000–12,000 面/非空 UV/法线）；`--allow-missing` 跳过缺失文件，默认严格；支持 `--kit-dir`/`--zombie-dir` 覆盖。
  - 新增 `Scripts/tests/check_repo_hygiene.py`（纯标准库）：扫描 `git ls-files -z --cached --others --exclude-standard` 的已追踪/待暂存文件，断言无 `.pmx/.vrm/.wav/.mp3`、无版权/忽略目录泄漏、`Textures_CC0` 仅允许 manifest、无单文件 `>25 MB`；校验 `manifest_attribution.json`（complete/errors、CC0 许可、三通道结构、24 文件 bytes/md5/sha256/JPG 头、无未登记本地文件）。
  - `Scripts/assets/fetch_cc0_pbr.py`：新增 3 套 Poly Haven 2K JPG 贴图 `road_damaged`（破损/风化公路沥青）、`dry_ground_01`（干裂荒漠地表）、`rusty_metal_03`（锈蚀废旧金属板），各含 `Diffuse`/`nor_gl`/`arm`；更新 `RawAssets/Environments/Textures_CC0/` 下 9 个新文件与 `manifest_attribution.json`（总计 8 套 / 24 文件）。
  - 新增 `Scripts/audio/synth_zombie_sfx.py`（纯标准库 `wave`/`math`/`struct`，确定性随机种子）：合成 `RawAssets/Audio/Export/` 下 `sfx_zombie_growl_01.wav`（低沉嘶吼 1.400 s）、`sfx_zombie_melee_hit.wav`（钝击扑击 0.550 s）、`sfx_zombie_death_01.wav`（倒地消散 1.600 s），输出 48 kHz / 16-bit PCM / 单声道，并用 `wave` 回读校验采样率、位深、格式、时长、峰值与 RMS。
  - 仅修改 `Scripts/`、贴图目录与 `RawAssets/Audio/Export/sfx_zombie_*.wav`，汇报仅写本区；未改 `.gitignore` 与 `RawAssets/ATTRIBUTION.md`。
- **实测命令与结果**：
  - `python Scripts/tests/validate_data_tables.py` → 退出码 `0`，`RESULT: PASS (85 checks passed, 0 failed, 0 warnings)`（54 项基线 + 23 项 hub + 8 项丧尸）；`--strict-badlands` → 退出码 `0`；测试时 Codex 已落盘 `iM_Zombie_Melee`(Damage 7, HP 90, Speed 390) 与 `iM_Zombie_Shooter`(Damage 4.5, HP 100, Speed 370) 全部通过。
  - 临时副本：新增合规丧尸行 + `--strict-badlands` → 退出码 `0`（`PASS (85 checks passed)`）；近战伤害改为 25 → 退出码 `1`（`DamagePerShot='25' must be > 0 and <= 10`）；缺字段/门少于 4/beacon≠3/plots<2/supplies 空/坐标 600/维度错误 → 均退出码 `1`；带 `badlands_*` 可选键 → 退出码 `0`。
  - `blender --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_cyber_kit.py -- --kit all` → 退出码 `0`，`RESULT: PASS (310 checks passed, 0 failed)`（Kit A 112 / Kit B 108 / Dressing 90）；Dressing 负向：删除 Lamp FBX → 退出码 `1`（缺文件）；移除 Lamp 的 UCX 重导 → 退出码 `1`（`[FAIL] UCX convex hulls (exact 1): count=0`）。
  - `blender ... --python Scripts/tests/check_badlands_assets.py -- --allow-missing` → 退出码 `0`，`RESULT: PASS (0 checks passed, 0 failed, 7/7 missing allowed)`；默认严格 → 退出码 `1`（7 个文件缺失）。临时合成合规 5+2 FBX → 退出码 `0`，`RESULT: PASS (75 checks passed, 0 failed)`；非法样本：道具缺 UCX → `count=0`、道具抬高 0.5 m → `min_z=0.5000`、丧尸过高 2.45 m → 身高越界、丧尸法线反转 → `inverted_shells=25`，均退出码 `1`。
  - `python Scripts/assets/fetch_cc0_pbr.py` → 退出码 `0`，`downloaded=9 skipped=15 errors=0`，`RESULT: PASS (24 files verified, 0 errors, 8 texture sets)`；重跑 → 退出码 `0`，`downloaded=0 skipped=24`。
  - `python Scripts/audio/synth_zombie_sfx.py` → 退出码 `0`，3/3 通过（growl peak=0.820 rms=0.198；melee_hit peak=0.860 rms=0.207；death peak=0.800 rms=0.158）；独立 `wave` 回读 3 个文件均为 48000 Hz / 16-bit / 1 ch / PCM NONE，帧数 67200 / 26400 / 76800。
  - `python Scripts/tests/check_repo_hygiene.py` → 退出码 `0`，`RESULT: PASS (10 checks passed, 0 failed)`（8 assets / 24 files bytes/md5/sha256/头一致）；临时 Git 仓库负向：追踪 `bad.wav`、强制追踪 `RawAssets/References/leak.txt`、追踪 26 MB 文件、贴图篡改、未登记本地贴图、manifest `complete=false` → 均退出码 `1` 且命中对应项。
- **未完成/阻塞项**：无。`RawAssets/Environments/Badlands/Kit` 与 `RawAssets/OriginalModels/ImZombie` 的真实 FBX 尚未产出，`check_badlands_assets.py` 在真实资产落盘后需以默认严格模式重跑。
- **需确认疑问**：无。

### 2. Round 1 `D-TEST-01` + `D-ASSET-01`：Kit B 门禁、UE 日志/性能体检与 CC0 PBR 贴图拉取（2026-12-27）
- **改动文件**：
  - `Scripts/tests/check_cyber_kit.py`：新增 `--kit a|b|all`（默认 `all`）与 `--kit-dir` 覆盖；Kit A 校验逻辑与 112 项计数不变；新增 Kit B 8 FBX 精确 UCX 数量校验（CoreTower 11 / SkyBridge 16 / ExtensionGate 3 / LockScreen 1 / Skyline A/B 0 / HoloBillboard 1 / DataTerminal 1）、ExtensionGate 16×5 m 门洞与三段 UCX 拆分、SkyBridge 两层桥面 Z=0/6 m 踏面及走廊/两端通行、材质白名单兼容 `M_Cyber_HoloScreen`（Kit A 仍 6 槽，Kit B 7 槽）。
  - 新增 `Scripts/tests/check_ue_logs_and_perf.py`（纯标准库）：支持指定日志路径或扫描 `--log-dir` 下最新 `.log`；输出自动化测试通过/失败明细、引擎初始化耗时、日志时间跨度、运行时段与测试窗口耗时、可选 FPS/帧耗时采样；将 `LogEngine: Initializing Engine...` 之前的引擎自检错误单独统计且不计入项目错误；项目运行期 `LogZeroStrafe`/`LogMaterial`/`LogKawaiiPhysics`/`LogRenderer` 按 Error/Warning 分组；项目错误 >0 或存在非 Success 测试时退出码 1。
  - 新增 `Scripts/assets/fetch_cc0_pbr.py`（纯标准库 `urllib.request`，自动遵循 `HTTPS_PROXY`/`HTTP_PROXY`）：经 Poly Haven 公开 API 拉取 5 套 2K JPG（Diffuse + nor_gl + ARM）到 `RawAssets/Environments/Textures_CC0/<asset_id>/`，分别为 `asphalt_03`、`blue_metal_plate`、`concrete_panels`、`red_sand`、`rock_face`；支持 `--output-dir`、`--res`、`--retries`；校验 JPG/PNG 文件头、非空大小与 API md5，已存在且匹配时幂等跳过；生成 `RawAssets/Environments/Textures_CC0/manifest_attribution.json`（资产名、URL、CC0 协议、md5 与 SHA-256）。
- **实测命令与结果**：
  - `& 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_cyber_kit.py -- --kit all` → 退出码 `0`，`RESULT: PASS (220 checks passed, 0 failed)`（Kit A 112/112，Kit B 108/108）。
  - 负向用例：临时复制 Kit B 并删除 `SM_Cyber_Prop_HoloBillboard.fbx` → 退出码 `1`，`RESULT: FAIL (95 checks passed, 1 failed)`；用 Blender 删除 `SM_Cyber_Prop_DataTerminal.fbx` 的 UCX 后重导 → 退出码 `1`，`[FAIL] UCX convex hulls (exact 1): count=0`，`RESULT: FAIL (106 checks passed, 1 failed)`。
  - `python Scripts/tests/check_ue_logs_and_perf.py Saved/Logs/CyberRegression.log` → 退出码 `0`，6/6 自动化测试 Success；项目运行期四类日志 Error/Warning 均为 0；启动前隔离 `LogAutomationTest: Error x13`（首个 line 1793）与 `LogTextureGraph: Warning x1`（line 1792）；引擎初始化 9.31 s、日志跨度 88.913 s、运行时段 82.893 s、测试窗口 73.386 s；日志内无 FPS 记录并明确标注 `none found`。
  - 合成日志验证：运行期 `LogZeroStrafe: Error` 加 1 个 Fail 测试 → 退出码 `1`（project errors=1、warnings=1、Fail=1）；仅启动前错误且运行期干净 → 退出码 `0`；`--log-dir` 扫描选中较新的 `new.log`；`AvgFPS=61.2` 示例被正确提取。
  - `python Scripts/assets/fetch_cc0_pbr.py` → 退出码 `0`，下载 15/15 文件、共 43,043,880 bytes，`RESULT: PASS (15 files verified, 0 errors, 5 texture sets)`；第二次运行 15 个文件全部 `[skip]`（md5 匹配），`downloaded=0 skipped=15`，退出码 `0`；独立回读 manifest 中 15 个文件的 SHA-256、字节数与 JPG 文件头全部一致。
  - 代理失败路径：`HTTPS_PROXY=http://127.0.0.1:9`、`--retries 1` → 退出码 `1`，5 条 `[FAIL] ... GET https://api.polyhaven.com/files/<id> failed ... WinError 10061`，未绕过代理或鉴权，manifest 记录 `complete: false`。
- **未完成/阻塞项**：无。`RUNBOOK.md` 与 `.gitignore` 按权限归 Antigravity 维护，未改动；`RawAssets/Environments/Textures_CC0/` 目前尚未被 `.gitignore` 忽略，需在 `A-PLAN-01` 中补隔离规则后再提交。
- **需确认疑问**：Poly Haven 目录没有原生“湿润沥青”贴图，当前选用深色城市沥青 `asphalt_03`，湿润高光交由材质 Roughness/ARM 调节；若必须使用自带水洼的贴图，需要更换素材来源。

### 3. S5 50 条 TTS 梗语音批量生成脚本（2026-12-22）
- 新增 `Scripts/audio/generate_tts_vo.py`：只读 `RawAssets/Data/v02_tts_manifest.json`，校验清单（50 条、`total_count`、`sample_rate_hz=48000`、`id`/`file_name` 唯一、`rate`/`pitch` 格式）；调用 `edge-tts` 将每条合成 MP3 到临时目录，再由 `ffmpeg` 转为 48 kHz / 16-bit PCM WAV，写临时 WAV 并用 Python `wave` 校验后原子替换到 `RawAssets/Audio/VO/`。支持 `--manifest`、`--output-dir`、`--edge-tts`、`--ffmpeg`、`--retries`。缺 `edge-tts` 或 `ffmpeg` 时退出 `2` 并给出安装命令；单条失败重试后继续其余条目，最终退出 `1`。
- 实测：`python Scripts/audio/generate_tts_vo.py`（edge-tts 7.4.2 装到临时目录 `%TEMP%\zero_strafe_edge_tts` 并以 `PYTHONPATH` 提供；ffmpeg 8.0.1）→ 退出码 `0`，`RESULT: PASS (50/50 WAV files at 48000 Hz, 16-bit PCM in O:\VS Code Community\project\Zero-Strafe\RawAssets\Audio\VO)`。
- 独立复核：`RawAssets/Audio/VO/` 的 50 个 WAV 与清单 `file_name` 一一对应（缺失 0 / 多余 0 / 非 WAV 残留 0）；`wave` 全部读回 `48000 Hz / 16-bit / PCM / 1 ch` 且数据长度与帧数一致、非静音（最小峰值 10175）；`ffprobe` 50/50 均为 `pcm_s16le,48000,1,16`；时长 3.336–7.488 s，合计 262.968 s，总大小 25,248,828 bytes。清单 mtime 保持 `17:06:52` 未变。
- 失败路径：PATH 仅 `C:\Windows\System32`（无 edge-tts/ffmpeg）→ 退出码 `2`，同时报两者缺失并打印 pip / winget 安装命令。首轮发现 edge-tts 会把负值 `--rate`/`--pitch` 误判为选项（清单含 21 条负值）；改为 `--voice=... / --rate=... / --pitch=... / --text=... / --write-media=...` 传参后，用 VO_09/VO_16 子集验证通过（退出码 `0`），再全量重跑通过。
- 备注：未改 `RawAssets/Data/v02_tts_manifest.json`、`Content/` 与原 MP3；edge-tts 仅装到临时目录，未改全局 Python 环境。无 edge-tts 时后续运行会按设计退出 `2` 并提示 `python -m pip install --user --upgrade edge-tts`。
