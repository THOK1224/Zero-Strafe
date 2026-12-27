# docs/PLAN.md — 当前任务派单（仅 Antigravity 维护，每代理最多最近 3 条）

> 更新时间：2026-12-27 | 当前路线：**本轮仅向 Codex（程序 + 建模主力，3 项满配任务）与 dsh（轻量代码、门禁、素材与音效脚本，3 项并行任务）派工**。两者改动路径零重叠，可直接并行施工；汇报仅写入 [docs/REPORT.md](REPORT.md) 各自区域；构建与测试命令见 [docs/RUNBOOK.md](RUNBOOK.md)。

---

## PLAN to Codex

### 1. `C-ANIM-01`（P0 优先）：修复 `DBG-003`（主角趴地）+ 动作/Boss 缺陷收口 + 残余光斑修复
- **上下文指针**：[docs/DEBUG.md](DEBUG.md)（`DBG-003`）、[Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp](../Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp)（第 971–1039 行）、[Source/ZeroStrafe/ZeroStrafeGaspDriverAnimInstance.cpp](../Source/ZeroStrafe/ZeroStrafeGaspDriverAnimInstance.cpp)（第 610–622 行）、[Source/ZeroStrafe/ZeroStrafeBossBase.cpp](../Source/ZeroStrafe/ZeroStrafeBossBase.cpp)、[Source/ZeroStrafe/ZeroStrafeArenaTests.cpp](../Source/ZeroStrafe/ZeroStrafeArenaTests.cpp)。
- **核心任务**：
  1. **根除趴地故障（`DBG-003`）**：`SK_Lily.fbx` 根骨 `[0] 全ての親` 的 RefPose 旋转为 `(90.56°, 0°, 0°)`、`head=(0, 1.401, 0)`。修改 `EvaluateGaspRetargetedPose()`（及 `ZeroStrafeGaspDriverAnimInstance.cpp:614-618`），改为还原 `OutPose.Pose.GetBoneContainer().GetRefPoseTransform(FCompactPoseBoneIndex(0))` 锁根，保留根骨 RefPose 旋转与平移，严禁强写 `ZeroVector` / `FQuat::Identity`。
  2. **五态直立与动作质感复核**：在 PIE 实测读回 `SK_Lily` 在 GASP Idle / Run / Sprint / Stop / CombatAim 五态下的组件空间坐标（`頭`、`上半身1`、`腰`、`下半身`、`足首D_L/R`、`手首_L/R`），确认完全直立（`頭.Z ∈ [130, 155] cm`、`腰.Z ∈ [80, 110] cm`、`足首D_L/R.Z ∈ [0, 30] cm`、`頭.Z - 足首D_L.Z >= 110 cm`）、正面朝前、膝盖前弯不反折、`KawaiiPhysics` 自然垂落无穿模、全骨缩放恒为 `1.0`；若 `RTG_UEFNToLily`、上半身混合权重或 `ApplyFootIK` 仍有僵硬/偏转一并微调顺滑。
  3. **顺手收口 2 项历史战斗缺陷与 2 处场景小光斑**：
     - 修复 `ZeroStrafeBossBase.cpp` 菲比跃起时碰撞胶囊未随 `Body` 同步位移的历史缺口（使跃起受击盒与视觉模型一致）。
     - 补强 `ZeroStrafeArenaTests.cpp`：在 `ZeroStrafe.Polish.AnimAndTracer` 为 Idle/Run/Stop/Fire 增加直立高度与全骨缩放 `1.0` 断言；在 `ZeroStrafe.Combat.Rules` 补强 NiKo 119° 不触 / 121° 真实马枪+硬直+冷却断言。
     - 收口 `C-ENV-02` 残余 2 处小光斑：`preview_bridge.png` 停机坪 `H` 圆环右下方水洼过锐圆高光点、`preview_test.png` 连廊桥底无实体灯具对应的青色光池。
  4. **角色实拍验收**：离屏在 `Lvl_CyberHub_S01` 拍摄角色站立与跑动视角截图 `RawAssets/Environments/CyberHub/preview_lily_anim.png` 并目检确认直立自然。
- **完成标准**：`build_and_check.ps1` 编译 0 错；UE NullRHI 全量测试全部 `Success`；`check_ue_logs_and_perf.py` 退出码 0；角色预览图目视直立自然。

### 2. `C-MODEL-01`（Blender 原创建模 + 资产接入）：公路「iM 丧尸」正式 3D 模型（双变体）+ 荒漠公路道具套件（5 件）
- **合规边界**：全部为 Codex 100% 原创 Blender 程序化网格，严禁引用任何第三方版权模型；输出至独立目录（不放入 `.gitignore` 忽略的 `RawAssets/Characters/`），便于 Git 追踪。
- **核心任务**：
  1. **iM 丧尸双变体模型（`Scripts/blender/build_im_zombie.py`）**：
     - 输出至 `RawAssets/OriginalModels/ImZombie/`（`im_zombie.blend`、`SM_Enemy_ImZombie_Melee.fbx`、`SM_Enemy_ImZombie_Shooter.fbx`、`preview_im_zombie.png`），UE 导入至 `Content/ZeroStrafe/Badlands/Enemies/`。
     - 规格：身高 `1.72–1.80 m`、脚底对齐 `Z=0`、Pivot `(0, 0, 0)`、统一前向、每款 `2,000–8,000` 三角面、完整 UV 与法线、3–4 个共享材质槽（NAVI 风格黑黄破损战术服 + 荧光青/琥珀双目 + 风化护具/耳机）；`Melee` 做微佝偻前扑剪影，`Shooter` 做歪头端破损步枪剪影；头部几何高于躯干确保 `IsHeadHit` 爆头判定精准。
  2. **荒漠公路模块化道具套件（`Scripts/blender/build_badlands_kit.py`）**：
     - 输出至 `RawAssets/Environments/Badlands/Kit/`（`badlands_kit.blend`、`preview_badlands_kit.png` 与 5 个 FBX），UE 导入至 `Content/ZeroStrafe/Badlands/Kit/`：
       - `SM_Badlands_RoadBlock_4m`（4 m 破损混凝土公路隔离墩/路障）
       - `SM_Badlands_SolarTower`（荒漠太阳能信号中继塔/路标）
       - `SM_Badlands_RoadSign_Cyber`（赛博荒漠公路指示/警戒牌）
       - `SM_Badlands_WreckFrame`（路边报废赛博载具骨架，可作掩体）
       - `SM_Badlands_OutpostCanopy`（路边废墟检查站铁皮遮阳棚）
     - 规格：Pivot `(0, 0, 0)`、底面 `Z=0`、同源分块 `UCX_` 凸包碰撞、完整 UV 与法线、每件 `300–10,000` 三角面、复用共享/荒漠材质。
- **完成标准**：两个 Blender 脚本无头运行退出码 0 且回读自检通过；若 dsh 的 `Scripts/tests/check_badlands_assets.py` 已落盘则跑通该门禁；生成两张预览图并目检剪影与细节清晰。

### 3. `C-WORLD-01`（V0.4 Round 2 核心程序与大地图）：`1 km × 1 km` 单一无缝主地图（城寨 + 荒漠公路）+ 公路 iM 丧尸混编 + 城寨空地交互深化
- **上下文指针**：[docs/SPEC.md](SPEC.md) 第 5.3 节、[Scripts/ue/build_cyber_hub.py](../Scripts/ue/build_cyber_hub.py)、[Scripts/ue/cyber_surfaces.py](../Scripts/ue/cyber_surfaces.py)、[Source/ZeroStrafe/ZeroStrafeHubManager.h](../Source/ZeroStrafe/ZeroStrafeHubManager.h) / `.cpp`、[Source/ZeroStrafe/ZeroStrafeEnemyBase.h](../Source/ZeroStrafe/ZeroStrafeEnemyBase.h) / `.cpp`、[RawAssets/Data/DT_EnemyStats.csv](../RawAssets/Data/DT_EnemyStats.csv)、[RawAssets/Data/DT_WeaponStats.csv](../RawAssets/Data/DT_WeaponStats.csv)、`RawAssets/Environments/Textures_CC0/`（`red_sand`/`rock_face` 及 dsh 新增贴图）、`Content/Scene_UnfinishedBuilding/`。
- **核心任务**：
  1. **单图融合与默认启动切换**：以 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01` 为唯一玩家主地图，修改 `Config/DefaultEngine.ini` 将 `EditorStartupMap` 与 `GameDefaultMap` 切换至该图；保持 `/Game/ZeroStrafe/Maps/Lvl_MVPArena.umap` 原样仅作后台自动化回归测试。
  2. **外扩 `1 km × 1 km` 荒漠、公路网与路边废墟据点**：默认敞开城寨东南西北 4 座 16 m 扩展门（保留 `SetGateLocked` 接口），在 `[-500 m, +500 m]` 外圈构建起伏荒漠地面（接入 `red_sand`/`rock_face` PBR）、四向延伸公路 + 外圈环形公路、边界天然岩壁/沙丘；组合复用 `Content/Scene_UnfinishedBuilding/` 与 `C-MODEL-01` 的 5 件荒漠道具布置 4–6 处路边废墟据点与补给点；扩展 `NavMeshBoundsVolume` 覆盖城内外可通行与公路刷怪区域。
  3. **低伤害偏近战混编公路「iM 丧尸」接入**：
     - 在 `DT_EnemyStats.csv` 与 `DT_WeaponStats.csv` 追加 2 类数据行（原 5 类敌人与 6 把武器不变）：
       - `iM_Zombie_Melee`（占比 75–80%）：血量 `80–100`、移速 `360–420 cm/s`、**低伤害（近战单次 `6–8` 点，攻击间隔 `1.4–1.6 s`）**，近身扑击带轻微前倾/挤压反馈。
       - `iM_Zombie_Shooter`（占比 20–25%）：血量 `90–110`、大散布低频跑打点射、**低伤害（单发 `4–5` 点）**。
     - 将 `C-MODEL-01` 的 2 款正式丧尸模型接入 `AZeroStrafeEnemyBase` / `ZeroStrafeGameMode`（若 dsh 已合成 `RawAssets/Audio/Export/sfx_zombie_*.wav` 可顺手导入接入音效）；在城外公路实现按玩家距离动态激活的巡逻刷新群与冷却重生机制。
  4. **城寨内部交互与动态细节深化**：
     - 为中心 `SM_Cyber_Hero_CoreTower` 核心晶体/环带添加柔和持续旋转动效。
     - 启用 `cyber_hub_s01.json` 预留的 2 块空地块（`[-68, -52]`、`[68, 52]`）：布置 1 处战术补给/过载整备台与 1 处快速靶场/限时挑战终端，丰富城内可玩点。
  5. **自动化回归与全图预览**：在 `ZeroStrafeHubTests.cpp` 新增 `ZeroStrafe.Hub.Badlands` 测试（验证 4 门敞开出城、荒漠公路 NavMesh、混编两类丧尸刷新、低伤害上限 `Melee<=10`/`Shooter<=6`、击杀计分及 2 块空地交互正常）；离屏生成 `RawAssets/Environments/CyberHub/preview_badlands.png`（含公路、据点与丧尸）并自检。
- **完成标准**：`build_and_check.ps1` 编译 0 错；`validate_data_tables.py`、`check_cyber_kit.py -- --kit all`（及 `check_badlands_assets.py` 若就绪）全 PASS；UE NullRHI 全量 **7/7** 自动化回归全部 `Success`；`check_ue_logs_and_perf.py` 退出码 0。

---

## PLAN to dsh

> 说明：以下 3 项任务均仅改动 `Scripts/`、`RawAssets/Environments/Textures_CC0/` 与 `RawAssets/Audio/Export/sfx_zombie_*.wav`，与 Codex 零文件冲突，直接并行执行。

### 1. `D-DATA-01`：扩展 `validate_data_tables.py`（丧尸低伤害门禁 + `cyber_hub_s01.json` 全量合法性校验）
- **上下文指针**：[Scripts/tests/validate_data_tables.py](../Scripts/tests/validate_data_tables.py)、[RawAssets/Data/DT_EnemyStats.csv](../RawAssets/Data/DT_EnemyStats.csv)、[RawAssets/Data/DT_WeaponStats.csv](../RawAssets/Data/DT_WeaponStats.csv)、[RawAssets/Data/cyber_hub_s01.json](../RawAssets/Data/cyber_hub_s01.json)。
- **核心任务**：
  1. 保留原有 54 项基线校验不退化；新增对荒漠丧尸可选数据行（`iM_Zombie_Melee`、`iM_Zombie_Shooter` 及其引用武器行）的 Schema 与低伤害阈值门禁：一旦存在即断言近战单次伤害 `<= 10.0`、枪手单发伤害 `<= 6.0`、血量 `∈ [50, 150]`、移速 `∈ [250, 500]`、关联武器行存在；支持 `--strict-badlands` 开关（开启时强制要求上述两行存在）。
  2. 新增对 `RawAssets/Data/cyber_hub_s01.json` 的结构与坐标校验（必需字段、`gates` ≥ 4 向、`beacons` 3 座、`plots` ≥ 2、`supplies` 非空、坐标维度合法且在 `[-550, 550] m` 合理边界内，兼容后续新增 `badlands_*` 可选字段）。
- **完成标准**：当前仓库运行 `python Scripts/tests/validate_data_tables.py` 退出码 0；用临时副本实测“新增合规低伤害丧尸行 + `--strict-badlands` 通过”与“近战伤害改为 25 时失败退出码 1”。

### 2. `D-TEST-02`：全套 3D 资产门禁升级（`Dressing` 7 件 + 荒漠/丧尸校验）与仓库合规体检脚本
- **上下文指针**：[Scripts/tests/check_cyber_kit.py](../Scripts/tests/check_cyber_kit.py)、[Scripts/blender/build_cyber_dressing.py](../Scripts/blender/build_cyber_dressing.py)、[.gitignore](../.gitignore)。
- **核心任务**：
  1. 扩展 `Scripts/tests/check_cyber_kit.py` 支持 `--kit a|b|dressing|all`（默认 `all`），补齐 `RawAssets/Environments/CyberHub/Dressing/` 7 个装饰 FBX（灯槽、街灯、横梁、风管、空调天线、防撞墩线束、停机坪标线）校验（全部 23 FBX 覆全，停机坪标线 UCX=0，其余按实际导出规范校验）。
  2. 新增 Blender 无头校验脚本 `Scripts/tests/check_badlands_assets.py`（支持 `--allow-missing`，默认严格）：分别校验 `RawAssets/Environments/Badlands/Kit/SM_Badlands_*.fbx`（5 件公路道具：Pivot、底面 `Z=0`、非空 UV、合法 `UCX_` 凸包、`300–10,000` 面）与 `RawAssets/OriginalModels/ImZombie/SM_Enemy_ImZombie_*.fbx`（2 款原创丧尸：身高 `1.55–1.95 m`、脚底 `Z=0`、`1,000–12,000` 面、非空 UV、无法线反转）。
  3. 新增 `Scripts/tests/check_repo_hygiene.py`（纯标准库）：扫描 Git 已追踪/待暂存文件，断言无 `.pmx`/`.vrm`/`.wav`/`.mp3` 与版权目录泄漏、无单文件 `> 25 MB` 误入追踪，并核对 `RawAssets/Environments/Textures_CC0/manifest_attribution.json` 与本地文件完整性。
- **完成标准**：`check_cyber_kit.py -- --kit all` 在现有 23 FBX 上退出码 0（附 1 组 Dressing 负向测试）；`check_badlands_assets.py -- --allow-missing` 及临时合成合法/非法 FBX 负向测试通过；`check_repo_hygiene.py` 在当前仓库退出码 0。

### 3. `D-ASSET-02`：扩展 `fetch_cc0_pbr.py` 补拉 3 套荒漠/废墟 CC0 贴图 + 合成丧尸基础战斗音效
- **上下文指针**：[Scripts/assets/fetch_cc0_pbr.py](../Scripts/assets/fetch_cc0_pbr.py)、[RawAssets/Environments/Textures_CC0/manifest_attribution.json](../RawAssets/Environments/Textures_CC0/manifest_attribution.json)。
- **核心任务**：
  1. 查询 Poly Haven 公开 API（CC0、零登录，遵循环境代理），新增 3 套 2K PBR 贴图（破损/风化公路沥青、干裂荒漠砾石土、锈蚀废旧金属，均含 `Diffuse` + `nor_gl` + `arm`），补入 `fetch_cc0_pbr.py` 拉取并更新 `manifest_attribution.json`（总计 8 套 / 24 文件）。
  2. 新增 `Scripts/audio/synth_zombie_sfx.py`（纯标准库 `wave`/`math`/`struct`，无第三方依赖）：程序化合成 3 个 `48 kHz / 16-bit PCM` WAV 丧尸基础音效（`sfx_zombie_growl_01.wav` 低沉嘶吼、`sfx_zombie_melee_hit.wav` 钝击扑击、`sfx_zombie_death_01.wav` 倒地消散）输出至 `RawAssets/Audio/Export/`，并自动用 `wave` 回读校验采样率/位深/时长与非静音峰值。
- **完成标准**：`python Scripts/assets/fetch_cc0_pbr.py` 退出码 0（24/24 校验通过且重跑全部 `[skip]`）；`python Scripts/audio/synth_zombie_sfx.py` 退出码 0（3/3 WAV 校验通过）；不改动 `.gitignore` 与 `ATTRIBUTION.md`。

---

## PLAN to Antigravity

### 1. 统筹审核与归档（不领编码施工任务）
- 待 Codex（`C-ANIM-01`、`C-MODEL-01`、`C-WORLD-01`）与 dsh（`D-DATA-01`、`D-TEST-02`、`D-ASSET-02`）汇报完成后，统一审图、复核 7/7 回归与仓库合规报告，归档至 `docs/LOG.md`、`docs/DEBUG.md`、`RawAssets/ATTRIBUTION.md` 与 `README.md`。

---

## PLAN to User

1. **派发施工**：直接通知 Codex 与 dsh 读取本文件并行执行（两方各 3 项高密度任务，无文件冲突）。
2. **可选素材（非本轮阻塞，留作 Round 3 骨骼动作升级）**：若后续希望把公路 iM 丧尸升级为骨骼动画，可抽空从 [Mixamo](https://www.mixamo.com/) 下载 `Zombie Walk`/`Zombie Running`/`Zombie Attack`/`Zombie Dying`（FBX）放入 `RawAssets/Characters/Mixamo/Zombie/`。
