# docs/REPORT.md — 各 Harness 执行报告（每区仅保留最近 3 条）

> 规则：三大 harness（`Antigravity`、`Codex`、`dsh`）各自独占一块区域，不按时间混排；每区最多保留最近 3 条（最新在上）。历史已完成记录统一归档于 [docs/LOG.md](LOG.md)。其他代理仅可编辑自身所属区域。

---

# REPORT from Antigravity

### 1. `A-POLISH-01` 动作流畅化、星尘弹道修复、射击枪口对准目标与无敌模式（2026-12-27）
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

### 2. 排查并修复 `Lvl_MVPArena` PIE 严重穿模与暗部死黑（`DBG-001` / `DBG-002`）（2026-12-27）
- **改动文件**：
  - `docs/DEBUG.md`、`AGENTS.md`、`docs/LOG.md`、`README.md`、`docs/HANDOFF.md`：建立故障排查档案并归档关闭 `DBG-001` 与 `DBG-002`。
  - `Scripts/blender/prepare_lily_pmx.py`：厘米制导出 `SK_Lily.fbx`（`scale_length=0.01`、`FBX_SCALE_ALL`、骨架命名 `Armature`、单根骨 `全ての親`），根除 UE 5.9 Interchange 100× 根骨缩放分裂。
  - `Scripts/ue/import_v02_assets.py`：清理重导 `SK_Lily` / `SK_Lily_Skeleton`，补齐 `M_Anime_*`（`SkeletalMesh` + `MorphTargets`）与 `M_Barrel_HazardRed`（`Nanite`）Usage Flag，修正 `MI_boli1`/`MI_Alpha1` 混合模式。
  - `Scripts/ue/setup_v02_rig_and_arena.py`、`RawAssets/Data/v02_arena_skinning.json`、`Scripts/ue/finalize_mvp_setup.py`：`IKRig_Lily` 根骨改 `腰`、`RTG_MannyToLily` 清旧 Op 恢复 5 Op、重重定向 23 条动画并统一非增量动画锁根、重建 `WeaponSocket`；战区换上 Megascans 混凝土材质、视觉外围墙降至 `480 cm`、太阳仰角抬至 `-30°`、解除 `+0.65 EV100` 曝光钳制并补齐天光与大气参数。
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp`、`Source/ZeroStrafe/ZeroStrafeCharacter.cpp`：增量动作（`Fire`/`HitReact`）改走 `FAnimationRuntime::AccumulateAdditivePose`；`KawaiiPhysics` 改为 `Y_Negative` 并配置头/颈/胸/腰/下身球体与双大腿胶囊碰撞体；挂枪改用 `SetRelativeScale3D(FVector::OneVector)`。
- **实测结果**：`check_v02_assets.py` 25/25 `PASS`；`validate_data_tables.py` 54/54 `PASS`；`build_and_check.ps1` 编译通过（10.7s）；UE `ZeroStrafe.Arena.Playthrough` & `ZeroStrafe.Combat.Rules` 均 `Success`；PIE 四态回归探查 39/39 `PASS`（全骨与步枪缩放 `1.0`、墙影占比 `46.0% -> 10.2%`、零材质 Usage Flag 与 KawaiiPhysics 告警）；用户真机 GPU PIE 已确认问题解决。

### 3. MVP“点击就玩”全自动化收尾（原生动画/KawaiiPhysics + 自动 WeaponSocket）（2026-12-26）
- **改动文件**：
  - `ZeroStrafe.uproject`：修正文件编码为 UTF-8 无 BOM（原 UTF-16 LE BOM `0xFF 0xFE` 触发 UBT 解析报错）。
  - `Source/ZeroStrafe/ZeroStrafe.Build.cs`：新增 `"AnimGraphRuntime"` 与 `"KawaiiPhysics"` 公共模块依赖。
  - `Source/ZeroStrafe/ZeroStrafeCharacter.h`：新增 `IsAiming()`、`IsRolling()`、`IsSprinting()` 只读内联查询接口。
  - 新增 `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h` / `.cpp`：实现原生 C++ 动画实例 `UZeroStrafeLilyAnimInstance`（8 向跑动 / 4 向瞄准行走 / 跳跃下落 / 翻滚冲刺 / 死亡状态切换 + `上半身` 骨骼掩码叠加开火/换弹/受击动作 + 内置双 `FAnimNode_KawaiiPhysics` 节点自动识别 14 条头发链 `Bone_Hair*` 与 20 条裙摆链 `スカート_*` 并绑定 `OnResetDynamicsRequested`）；提供 `#if WITH_EDITOR` 静态方法 `EnsureWeaponSocketFromAnim`，按 `Lily_MF_Rifle_Idle_ADS` 第 0 帧双腕向量自动计算 `WeaponSocket` 变换并写入 `SK_Lily_Skeleton`。
  - `Scripts/ue/finalize_mvp_setup.py`：新增 `ensure_weapon_socket()`，并将 `BP_ThirdPersonCharacter` 的 `AnimClass` 切换为 `/Script/ZeroStrafe.ZeroStrafeLilyAnimInstance` 后编译保存。
- **实测命令与结果**：
  - `Build.bat ZeroStrafeEditor Win64 Development ...` → 退出码 `0`（`Result: Succeeded`）。
  - `UnrealEditor-Cmd.exe ... -run=pythonscript -script=.../Scripts/ue/finalize_mvp_setup.py`（`Saved/Logs/MVPFinalizeSocketAndAnim.log`）→ 退出码 `0`；`WeaponSocket` 写入 `手首_R`（`Loc=(-0.06,-4.84,-1.25) Rot=(P=-44.77,Y=-57.93,R=77.01)`）并保存 `SK_Lily_Skeleton`/`SK_Lily`，`BP_ThirdPersonCharacter` 编译保存成功。
  - `UnrealEditor-Cmd.exe ... -ExecCmds="Automation RunTests ZeroStrafe."`（`Saved/Logs/MVPClickToPlayTest.log`）→ 退出码 `0`；`LilyAnimInstance configured KawaiiPhysics: hair_chains=14 skirt_chains=20`，`ZeroStrafe.Arena.Playthrough`（`Victory score=5300 t=35.894`、命中真实 `WeaponSocket` 断言、0 Warning）与 `ZeroStrafe.Combat.Rules` 均 `Result={Success}`，`LogZeroStrafe: Error` 0 条、`LogKawaiiPhysics` 告警 0 条。
  - `python Scripts/tests/validate_data_tables.py` → 退出码 `0`（`RESULT: PASS (54 checks passed, 0 failed, 0 warnings)`）。
- **未验证项**：上述回归在 `-NullRHI` 下执行，实际 GPU 画面中的握枪手部贴合微调、角色面部明暗、KawaiiPhysics 摆动幅度与双 Boss 实机朝向需用户在 UE 编辑器 PIE 中目视确认。

---

# REPORT from Codex

### 1. C-ENV-01 与 V0.3 赛博城寨 Step 1–4（2026-12-27）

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

### 2. C-V02-1 资产挂接、蓝图事件与音效（2026-12-22）
- **源码**（均在 `Source/ZeroStrafe/`）。`ZeroStrafeCharacter.h/.cpp:55–70,194–205,288–337` 优先将 Rifle 对齐 WeaponSocket 局部 +X，缺插槽保留白模位置。检视中断回到挂接原点。复用 OnShot，新增 OnRollStarted、OnRollEnded、OnReloadStarted、OnHitTaken(AppliedDamage)。出生与翻滚起止广播 OnResetDynamicsRequested，供 ABP_Lily 绑定 ResetDynamics。
- **资产配置**。原生类由波次管理器生成，软引用统一在 `ZeroStrafeGameMode.h/.cpp:44–72` 的类默认值 ZeroStrafe → Meshes / Audio 配置。未指定模型目录，默认使用 `/Game/ZeroStrafe/Characters/Bosses/SM_PhoebeChibi`、同目录 `SM_PhrolovaChibi` 和 `/Game/ZeroStrafe/Props/SM_Ind_Fac_Container_Drum_Metal_Worn_02`。音效按 SPEC 4.2 使用 `/Game/ZeroStrafe/Audio/` 下 4 个同名资产。InitGame 只预加载已存在的包，未导入时保留几何体并静默跳过音效。
- **自查**。`ZeroStrafeBossBase.h/.cpp:25–51` 按模型底面对齐胶囊并保留挤压回弹。`ZeroStrafeExplosiveBarrel.h/.cpp:25–44,65` 保留圆柱碰撞，爆炸音效在防重入判定后播放。`ZeroStrafeEnemyBase.cpp:260` 仅狙击实际出膛时播放。玩家实际出膛和爆头分别播放空间音与 2D 提示。`ZeroStrafeArenaTests.cpp:127–151` 增加挂接、默认姿态和开火打断检视的断言。
- **实测**。`powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1` 退出 0，ZeroStrafeEditor Win64 Development 编译 12/12，994.9 秒，过滤 1 条已知 Fab 警告。`python Scripts/tests/validate_data_tables.py` 退出 0，54/54 通过，0 警告。无失败或阻塞。
- **移交 Antigravity**。`Get-ChildItem Content/ZeroStrafe -Name` 仅返回 Maps。正式步枪需指定给 Rifle，插槽、动画蓝图、红漆材质和音效需在资产导入后接入。若实际目录不同，请在 GameMode 类默认值改配。未运行 PIE、未验证画面和听感，交 V2-2 至 V2-5 复核。

### 3. M1–M5 收尾复核与移交（2026-12-22）
- 仅更新汇报，玩法与地图沿用 M1–M5 版本。
- `build_and_check.ps1 -EngineRoot 'G:\Workspace\UE_5.9'` 退出 0（4.1s，0 编译步，过滤 1 条 Fab 警告）；`validate_data_tables.py` 退出 0（54/54 通过）。
- **自查并移交 Antigravity 的缺口**：
  1. **M3 受击范围**：`ZeroStrafeBossBase.cpp:16,54,91–92`、`ZeroStrafeEnemyBase.cpp:28–29`，跃起时仅移缩无碰撞 `Body`，胶囊留在原地。
  2. **M3 自动化覆盖**：`ZeroStrafeArenaTests.cpp:157–165,203`，NiKo 119°/121° 断言仅证明执行过，无法拦截 119° 误触或 121°/硬直/冷却回归。
  3. 人工实战通关、双 Boss 血条、画面与旧模板 `BP_ThirdPersonPlayerController` 导入警告待复核。

---

# REPORT from dsh

### 1. S5 50 条 TTS 梗语音批量生成脚本（2026-12-22）
- 新增 `Scripts/audio/generate_tts_vo.py`：只读 `RawAssets/Data/v02_tts_manifest.json`，校验清单（50 条、`total_count`、`sample_rate_hz=48000`、`id`/`file_name` 唯一、`rate`/`pitch` 格式）；调用 `edge-tts` 将每条合成 MP3 到临时目录，再由 `ffmpeg` 转为 48 kHz / 16-bit PCM WAV，写临时 WAV 并用 Python `wave` 校验后原子替换到 `RawAssets/Audio/VO/`。支持 `--manifest`、`--output-dir`、`--edge-tts`、`--ffmpeg`、`--retries`。缺 `edge-tts` 或 `ffmpeg` 时退出 `2` 并给出安装命令；单条失败重试后继续其余条目，最终退出 `1`。
- 实测：`python Scripts/audio/generate_tts_vo.py`（edge-tts 7.4.2 装到临时目录 `%TEMP%\zero_strafe_edge_tts` 并以 `PYTHONPATH` 提供；ffmpeg 8.0.1）→ 退出码 `0`，`RESULT: PASS (50/50 WAV files at 48000 Hz, 16-bit PCM in O:\VS Code Community\project\Zero-Strafe\RawAssets\Audio\VO)`。
- 独立复核：`RawAssets/Audio/VO/` 的 50 个 WAV 与清单 `file_name` 一一对应（缺失 0 / 多余 0 / 非 WAV 残留 0）；`wave` 全部读回 `48000 Hz / 16-bit / PCM / 1 ch` 且数据长度与帧数一致、非静音（最小峰值 10175）；`ffprobe` 50/50 均为 `pcm_s16le,48000,1,16`；时长 3.336–7.488 s，合计 262.968 s，总大小 25,248,828 bytes。清单 mtime 保持 `17:06:52` 未变。
- 失败路径：PATH 仅 `C:\Windows\System32`（无 edge-tts/ffmpeg）→ 退出码 `2`，同时报两者缺失并打印 pip / winget 安装命令。首轮发现 edge-tts 会把负值 `--rate`/`--pitch` 误判为选项（清单含 21 条负值）；改为 `--voice=... / --rate=... / --pitch=... / --text=... / --write-media=...` 传参后，用 VO_09/VO_16 子集验证通过（退出码 `0`），再全量重跑通过。
- 备注：未改 `RawAssets/Data/v02_tts_manifest.json`、`Content/` 与原 MP3；edge-tts 仅装到临时目录，未改全局 Python 环境。无 edge-tts 时后续运行会按设计退出 `2` 并提示 `python -m pip install --user --upgrade edge-tts`。

### 2. S3 V0.2 角色与 Boss FBX 自动校验脚本（2026-12-22）
- 新增 `Scripts/tests/check_v02_assets.py`（Blender 5.3 headless，纯标准库 + `bpy`；默认校验 `RawAssets/Characters/`，`--assets-root` 可覆盖）。校验项与实测结果：
  - `RawAssets/Characters/Lily/Export/SK_Lily.fbx`：1 Mesh + 1 Armature（无其他对象）；无刚体/Joint（`rigidbody_world=None`、0 个 rigid_body 对象、0 个约束、0 个其他对象）；34 材质槽（无空槽）；4 套 UV（`UVMap/UV1/UV2/UV3`）；17 个 shape-key blocks（含 Basis，≤30）；1,032 骨、0 个 `*_end` 叶骨；身高 `1.6535 m`（1.60–1.70）、脚底 `min Z=0.0000`（容差 0.01 m）；223,515 三角面。
  - `RawAssets/Characters/Bosses/Export/SM_PhoebeChibi.fbx`：单 Mesh、无 Armature/其他对象、无骨骼与 Armature 修改器、Icosphere 引用 0；身高 `1.0138 m`（0.90–1.10）、脚底 `min Z=0.0000`；24,742 面、6 材质槽、1 套 UV。
  - `RawAssets/Characters/Bosses/Export/SM_PhrolovaChibi.fbx`：单 Mesh、无骨骼与 Armature 修改器、Icosphere 引用 0；身高 `0.9737 m`、脚底 `min Z=0.0000`；32,407 面、5 材质槽、1 套 UV。
- 实测命令：`& 'o:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_v02_assets.py` → 退出码 `0`，`RESULT: PASS (25 checks passed, 0 failed)`。
- 负向验证：临时根目录缺 Lily/Phrolova 文件，并放入改名 `IcosphereLeak`、脚底 `+0.5 Z`、Z 轴缩放 `0.7` 的 Phoebe FBX → 退出码 `1`，`RESULT: FAIL (4 checks passed, 5 failed)`，命中缺失文件、Icosphere、身高 `0.7096 m`、脚底 `0.5000 m`。
- 注：S3 依赖的 V2-1 三个 FBX 已由 Antigravity 产出（最终回读 `SK_Lily.fbx` mtime `16:41:13`）；本轮仅新增校验脚本，未改动 Antigravity 的导出文件。

### 3. S4 Pixabay 4 音效转 48 kHz / 16-bit PCM WAV（2026-12-22）
- 新增 `Scripts/audio/prepare_audio_wav.py`（仅标准库 + 本机解码器检测：`--ffmpeg` → `FFMPEG_PATH` → `PATH` → 可选 `imageio_ffmpeg`）。只读 `RawAssets/Audio/` 原 MP3，输出至 `RawAssets/Audio/Export/`；先写临时 WAV 并用 `wave` 验证 48 kHz / 16-bit / 非空后原子替换；无解码器退出 `2` 并输出安装提示，转换失败退出 `1`。支持 `--ffmpeg`、`--source-dir`、`--output-dir`。
- 实测 `python Scripts/audio/prepare_audio_wav.py` → 退出码 `0`，`RESULT: PASS (4/4 WAV files at 48000 Hz, 16-bit PCM ...)`；映射与输出：
  - `dragon-studio-gunshot-372470.mp3` → `sfx_wpn_dania_fire_01.wav`：48000 Hz / 16-bit PCM / 2 ch / 3.082 s（578.0 KiB）
  - `freesound_community-086230_headshotwav-40654.mp3` → `sfx_hit_headshot_ding.wav`：48000 Hz / 16-bit PCM / 1 ch / 1.008 s（94.6 KiB）
  - `freesound_community-sniper-rifle-5989.mp3` → `sfx_enemy_awp_fire.wav`：48000 Hz / 16-bit PCM / 2 ch / 2.616 s（490.6 KiB）
  - `soundreality-explosion-fx-343683.mp3` → `sfx_env_barrel_explode.wav`：48000 Hz / 16-bit PCM / 2 ch / 5.496 s（1030.6 KiB）
- 独立回读：`ffprobe` 对 4 个 WAV 均返回 `pcm_s16le`、`48000 Hz`、`16 bit`（声道数同源 2/1/2/2）；原始 4 个 MP3 转换前后 SHA-256 一致（未改动）。重复执行脚本退出码 `0`（覆盖同路径输出）。
- 失败路径：PATH 仅 `C:\Windows\System32`（无 ffmpeg）时退出码 `2`，报 `ERROR: no usable ffmpeg decoder found` 并打印 winget/choco/下载提示；用 4 个伪造 MP3 的临时源目录测试退出码 `1`、`RESULT: FAIL (0/4 converted, 4 failed)`，未留下临时或输出 WAV。
