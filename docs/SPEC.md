# docs/SPEC.md — 工程总体规划、MVP 规格与 V0.4 详细实施方案

> 状态：**V0.4 四轮细节优化与 1 km 单图荒漠扩展详细规格已定案**（2026-12-27 经用户授权更新；未经用户明确要求，代理不得修改本文件）。

## 1. 目标与范围

- **类型**：第三人称风格化反差射击（TPS），由波次竞技场 MVP 演进为“赛博立体城寨 + 外围 1 km × 1 km 荒漠公路”单一无缝开放地图。
- **核心体验**：操控《鸣潮》角色“莉莉”，手持自研科幻能量步枪（达妮娅星盘与水晶龙 AKM），在写实赛博城寨与荒漠公路中探索、跑图并迎战 CS 职业哥梗军团、公路 iM 丧尸群与《鸣潮》二创 Q 版 Boss。

### In-Scope（MVP 基线必做，已完成）

1. 第三人称核心循环：移动、冲刺、翻滚（含无敌帧）、右键越肩瞄准（OTS）、射击、换弹、`F` 键武器检视/交互、`G` 键无敌开关。
2. 唯一自建核心武器资产：达妮娅星盘与水晶龙 AKM（`RawAssets/Weapons/HeroRifle/SM_HeroRifle.fbx`，37,952 面，3 层 UV；旧版归档于 `dania_v1/`、`dania_detail/`、`ak47_v2/`）。
3. 3 波次敌人：
   - 第 1 波：iM 跑打小队。
   - 第 2 波：iM + NiKo + ZywOo 混合精英。
   - 第 3 波：菲比啾比 / 弗糯糯 Q 版 Boss。
4. 100 m × 100 m 封闭末世战区 `Lvl_MVPArena`，含掩体、光影氛围与 8 个可引爆油桶（`B1–B8`）。
5. 基础 HUD（准星、弹药、波次、Boss 血条、探索提示）、枪声/梗语音、打击感包装（Camera Shake、星尘弹道、弹孔 Decal、Hitmarker）与演示录屏。

### Non-Goals（当前暂不做）

- 近战武器（刀）与空手格斗系统。
- 多关卡线性剧情流程、多人联机同步。
- 跨省/多公里级重型 World Partition 流式大世界（当前单图荒漠一期收敛在 `1 km × 1 km`，待性能与玩法稳定后再按需评估外扩）。

> 注：V0.3 赛博立体城寨与 V0.4 3A 动作升级、单图融合、荒漠公路与原创 iM 丧尸均已正式纳入规划，详细实施规格见第 5 节。

## 2. 技术路线与选型决策

- **底座**：UE 5.9 C++ Third Person 模板（裁剪 `Variant_Combat/Platforming/SideScrolling`），核心玩法、AI、波次、动画驱动、探索管理与自动化测试全部写在 `Source/ZeroStrafe/` C++ 中。
- **关键子系统与插件**：
  - 玩法与工具：`EnhancedInput`、`NavigationSystem`、`DataTable`、`KawaiiPhysics`（v1.22.1）、`PythonScriptPlugin`。
  - 3A 动作栈（V0.4 启用）：`IKRig`、`PoseSearch`、`AnimationWarping`、`AnimationLocomotionLibrary`、`Chooser`、`MotionWarping`、`BlendStack`、`AnimationCore`（及按需 `ControlRig`）。
- **渲染配置**：DX12 + SM6，开启 Lumen + Virtual Shadow Maps + Mesh Distance Fields。
- **版本管理**：单 `main` 分支，远程 `https://github.com/THOK1224/Zero-Strafe.git`；所有第三方版权模型/音频与大体积外部贴图通过 `.gitignore` 隔离，不推送至远端。

## 3. 工程总体规划（路线图）

| 阶段 | 目标 | 主要交付 | 状态 |
|---|---|---|---|
| **Phase 0：基线搭建** | 跑通工程与协作流程 | UE 5.9 工程、`KawaiiPhysics`/`mmd_tools`、文档体系、离线数据包 | 已完成 |
| **Phase 1：V0.1 白模可玩版** | 纯 C++ + 占位几何体跑通完整玩法循环 | 射击/翻滚/开镜/换弹/检视、DataTable、3 波次、8 油桶、iM/NiKo/ZywOo、双 Boss、`Lvl_MVPArena`、自动化校验与缺陷修复 | 已完成 |
| **Phase 2：主角科幻步枪** | 落地核心视觉焦点武器 | 达妮娅星盘水晶龙 AKM（`SM_HeroRifle.fbx`、`hero_rifle_dania_astral.blend`、`dania_stars.png`） | 已完成并接入 UE |
| **Phase 3：V0.2 资产替换与原生动画** | 接入角色、动画、物理与废墟环境 | 莉莉/双 Boss FBX、23 组重定向动画、原生 `UZeroStrafeLilyAnimInstance` + `KawaiiPhysics`、`WeaponSocket` 自动写入、`Lvl_MVPArena` 换皮与 4 音效 | 已完成 |
| **Phase 4：MVP 实机终验与打磨** | GPU 实机手感验收与缺陷收口 | `DBG-001/002` 关闭、`A-POLISH-01`（动作/星尘弹道/动态持枪/`G` 无敌）验收并已推送 `main` | 已完成 |
| **Phase 5：V0.3 开放赛博立体城寨** | 落地可扩展赛博大世界底座与轻探索循环 | Kit A（8 FBX）+ Kit B（8 FBX，含独立 `LockScreen`）、`Lvl_CyberHub_S01`（240×240 m 三层枢纽）、`ZeroStrafeHubManager` 与 6/6 自动化回归 | 已完成并推送 `main` |
| **Phase 6：V0.4 3A 动作、城寨精修与单图荒漠扩展** | 3A 动作升级、视觉精修、单图融合、1 km 荒漠公路与原创低伤害 iM 丧尸、全套门禁与性能收口 | Round 1（城寨精修/门禁/CC0 已归档，GASP 底座待修 `DBG-003`）→ Round 2（修 `DBG-003` + 原创丧尸/荒漠道具 + `1 km × 1 km` 单图落地）→ Round 3（动作体感/骨骼可选升级/据点与特效精调）→ Round 4（1080p 性能压测与录屏发布） | 进行中（Round 2 并行施工） |

## 4. V0.2 资产预处理决策（已定案）与实施规格

### 4.1 关键预处理决策
1. **莉莉目标身高与面数**：目标身高 **`1.65 m`（缩放系数 `0.085`，厘米制导出 `scale_length=0.01`）**；**保留全量 `223,515` 三角面**（RTX 3080 单主角可稳定承受，避免自动减面破坏二次元面部拓扑与蒙皮权重；若后续帧率吃紧再仅做服装 LOD1）。
2. **莉莉 207 个 Morphs**：精简保留 17 个核心形态键（Basis + 常用眨眼/嘴型），降低 SkeletalMesh 内存和导入耗时。
3. **双 Boss 导出形态**：导出为 Static Mesh（无骨骼），契合无骨骼 `Scale3D` 挤压回弹驱动，消除 95–99 根无用骨骼的蒙皮开销。
4. **菲比啾比来源**：统一从 `VRM/菲比啾比.vrm` 经 Blender 内置 glTF 导入器导出，绕开旧 FBX 断链贴图，与 `糯糯.vrm` 共用同一管线（并删除多余 `Icosphere`）。

### 4.2 V0.2 五步实施细则（V2-1 ~ V2-5，已完成归档）
- **V2-1（Blender 预处理）**：`Scripts/blender/prepare_lily_pmx.py` 以厘米制导出 `SK_Lily.fbx`（`1.6535 m`、脚底 `Z=0`、34 材质槽、4 套 UV、1,032 骨、根骨 `全ての親`、无刚体与叶骨、保留腿部 `D` 骨）；`Scripts/blender/prepare_boss_fbx.py` 导出 `SM_PhoebeChibi.fbx`、`SM_PhrolovaChibi.fbx` 无骨骼静态网格。
- **V2-2（动画与重定向）**：23 组内置步枪/冲刺/死亡动画经 `RTG_MannyToLily` 重定向至 `Lily_*`，非增量动画统一锁根，保留回退能力；V0.4 在此基础上叠接 GASP Motion Matching。
- **V2-3（`KawaiiPhysics`、面部材质与步枪挂接）**：原生 C++ `UZeroStrafeLilyAnimInstance` 内置双 `FAnimNode_KawaiiPhysics`（14 头发链 + 20 裙摆链，轴向 `Y_Negative`，配置头/颈/胸/腰/下身球体与双大腿胶囊碰撞体，翻滚/重生重置）；14 槽面部关闭自阴影；`SM_HeroRifle` 自动反算并挂接至 `手首_R/WeaponSocket`（对齐 `+X`）。
- **V2-4（废墟战区替换与光影）**：`Lvl_MVPArena` 绑定 Megascans 混凝土材质、视觉外围墙降至 `480 cm`、太阳仰角 `-30°`、解除 EV100 曝光钳制并配置黄昏暖光/雾效/PPV。
- **V2-5（音效与星尘弹道）**：4 个基础音效与 50 条梗语音统一转为 `48 kHz / 16-bit PCM .wav`；新增纯着色器冰蓝星尘弹道对象池 `ZeroStrafeStardustTracer` 与 `G` 键无敌开关。

## 5. V0.3 赛博立体城寨与 V0.4 细节优化 / 单图荒漠扩展详细规格

### 5.1 V0.3 设计原则（防写死、防穿模、模块化复用）
1. **保留回归基线**：`/Game/ZeroStrafe/Maps/Lvl_MVPArena` 保持原样作为后台自动化回归基准；新地图围绕 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01` 持续演进。
2. **禁止整图焊死**：建筑严格拆分在 **`4 m / 8 m` 水平模数**与 **`6.0 m` 标准层高**上，Pivot 统一在 `(0, 0, 0)`；行走面（`Floor`/`Catwalk`）踏面位于 `Z=0.0`，立面与道具底面位于 `Z=0.0`。
3. **四向 16 m 开放接口与城内留白**：中心枢纽（`240 m × 240 m`，`-6 m / 0 m / +6 m / +12 m` 三层）东南西北及地下出口均设 `16 m` 标准扩展门框与独立开关屏障 `LockScreen`；内部预留 2 块开放空地块（`[-68, -52]`、`[68, 52]`）供交互设施扩展。
4. **同源分块 `UCX_` 与共享材质槽**：所有模块与装饰件由 Blender 脚本生成分块凸包碰撞（门洞、天桥、坡道必须拆块严禁封死通道），全套件共用 6+1 套共享材质槽（`M_Cyber_Concrete`、`M_Cyber_DarkMetal`、`M_Cyber_TrimPanel`、`M_Cyber_Glass`、`M_Cyber_EmissiveCyan`、`M_Cyber_EmissiveAmber` 及全息看板专用 `M_Cyber_HoloScreen`）。

### 5.2 V0.3 四步基线（已完成并归档）
- **Step 1 — Kit A（8 FBX）**：`Floor_8x8`、`Wall_8x6`、`WallArch_8x6`（4×4.5 m 净空）、`Pillar_1x6`、`Catwalk_8x4`、`Ramp_8x4x6`（36.87° 兼容 NavMesh）、`Railing_4m`、`Cover_Barrier_4m`。
- **Step 2 — Kit B（定案 8 FBX）**：`CoreTower`、`SkyBridge_16m`、`ExtensionGate`、`LockScreen`、`Skyline_A/B`（无碰撞）、`HoloBillboard`、`DataTerminal`。
- **Step 3 — 程序化拼装与 NavMesh**：`RawAssets/Data/cyber_hub_s01.json` + `Scripts/ue/build_cyber_hub.py` 构建 `Lvl_CyberKit_Test` 与 `Lvl_CyberHub_S01` 并重建 NavMesh。
- **Step 4 — 轻大世界探索玩法**：`ZeroStrafeHubManager` 驱动 3 据点信标、2 扇单向捷径门、4 处补给终端（回血/补弹/20 s +25% 伤害 + 50 条 VO 轮播）及三信标/直登停机坪双路线 Boss 战。

---

### 5.3 V0.4 细节优化、3A 动作与单图荒漠扩展实施细则（Phase 6）

#### 5.3.1 3A 动作系统技术规格与防回归护栏

- **目标**：彻底消除角色跑步/起停/转向僵硬感，达到 3A TPS 级别的脚步落地、转向惯性与自由/战斗无缝切换，同时零破坏既有持枪瞄准、左手 IK 与 `KawaiiPhysics`。
- **资产迁移规范（防膨胀、合规隔离）**：
  - 通过 `Scripts/ue/setup_gasp_motion_matching.py` 分两阶段运行：
    - `copy` 阶段：从本地 `O:\VS Code Community\Documents\FabLibrary\GameAnimationSample` 仅抓取 16 个核心 PoseSearch 数据库的 1-hop 直接依赖与 UEFN 基础骨架，严格跳过 `Normalization_Sets/` 与 `CHT_*`，总迁移量控制在 **182 资产 / `<= 200 MB`**。
    - `configure` 阶段：无条件清空并重存 16 个数据库 `normalization_set`（杜绝 `PSN_*` 悬空 `LoadErrors`）、清理悬空蓝图 Notify、生成 `IKRig_UEFN_ZeroStrafe` 与 `RTG_UEFNToLily`（8 链 / 5 Op），并预构建 16/16 PoseSearch DDC 索引（12,338 姿态）。
  - 所有迁移资产落于 `Content/Characters/UEFN_Mannequin/`、`Content/ZeroStrafe/GASP/`、`Content/Misc/SandboxAnimCurveCompressionSettings.uasset`，全部由 `.gitignore` 隔离。
- **运行时双实例零 `NodeData` 架构**：
  - `AZeroStrafeCharacter` 持有隐藏无碰撞 `LocomotionDriverMesh`（`SKM_UEFN_Mannequin`），设为 `GetMesh()` 的 `TickPrerequisite`。
  - `UZeroStrafeGaspDriverAnimInstance` 直接调用 UE 5.9 公开 C++ API（`UPoseSearchLibrary::MotionMatch`、`UE::PoseSearch::FPoseHistory`、`UPoseSearchTrajectoryLibrary::PoseSearchGenerateTransformTrajectory`、`FAnimationRuntime::MirrorPose`）与 Manual 模式 `FAnimNode_OrientationWarping` / `FAnimNode_StrideWarping`（传入有效 `FAnimationUpdateSharedContext`），避免裸实例化 `FAnimNode_MotionMatching`/`FAnimNode_Inertialization` 触发 `NodeData` 断言；编辑器内使用非阻塞 `ContinueRequest` 预热 DDC。
  - `UZeroStrafeLilyAnimInstance` 在 `EvaluateGaspRetargetedPose()` 中通过 `FIKRetargetProcessor` 将驱动骨架实时重定向至 `SK_Lily`；若驱动或 GASP 资产不可用则自动无缝回退原有 8 向/4 向序列，保证任何环境下不崩溃。
- **根骨 RefPose 硬护栏（`DBG-003` 根因固化）**：
  - 实测 `SK_Lily.fbx` 根骨 `[0] 全ての親` 的 RefPose 具有 `(90.56°, 0°, 0°)` X 轴局部旋转且全部子骨构建于该坐标系下。
  - **硬规则**：在 `ZeroStrafeLilyAnimInstance.cpp` 与 `ZeroStrafeGaspDriverAnimInstance.cpp` 中锁根时，**严禁将根骨旋转/平移强写为 `FQuat::Identity` / `FVector::ZeroVector`**；必须统一调用 `OutPose.Pose.GetBoneContainer().GetRefPoseTransform(FCompactPoseBoneIndex(0))` 保留 RefPose 变换，且全 1,032 骨缩放恒为 `(1, 1, 1)`。
- **朝向切换、惯性混合与 IK 细节**：
  - **双态朝向**：非战斗状态默认 `bOrientRotationToMovement = true` 自由跑动；开火或右键开镜触发 `IsCombatAimActive()` 时以 `RInterpTo(20.f)` 平滑回正并在夹角 `< 1.5°` 后锁 `bUseControllerRotationYaw = true`，停火 `0.75 s` 缓冲结束后自动恢复自由朝向。
  - **五次多项式惯性混合**：通过 `Source/ZeroStrafe/ZeroStrafeInertializer.h`（`FZeroStrafePoseInertializer`）实现零过冲位置/旋转惯性衰减，取代线性 Crossfade。
  - **上下半身分层与持枪**：下半身由 GASP 驱动，上半身按梯度权重融合持枪姿态（`上半身 0.72`、`上半身2 0.85`、肩臂手 `1.0`）；开火/瞄准由 `上半身2/上半身1` 承担约 74% 水平转正、`腕_R/手首_R` 对齐剩余偏角；左手护木 Two-Bone IK 瞄准 `WeaponSocket` 局部 `(25.0, -1.5, 1.5) cm`（96% 臂长限幅）。
  - **双脚射线 Foot IK**：每帧对 `足首D_L`/`足首D_R` 执行地面射线，驱动 `腰` 骨下沉与双腿 Two-Bone IK 贴地，坡面脚掌倾斜限幅 `25°`。
  - **自动化防回归断言**：`ZeroStrafe.Polish.AnimAndTracer` 必须在 Idle/Run/Stop/Fire 多态下强制断言组件空间直立高度（`頭.Z ∈ [130, 155] cm`、`腰.Z ∈ [80, 110] cm`、`足首D_L/R.Z ∈ [0, 30] cm`、`頭.Z - 足首D_L.Z >= 110 cm`）与全骨缩放 `1.0`，并保留离线角色实拍 `preview_lily_anim.png` 人工/审图复核。

#### 5.3.2 赛博城寨视觉精修与城内交互深化

- **免费 CC0 PBR 贴图管线（可复现 + 零版权风险）**：
  - `Scripts/assets/fetch_cc0_pbr.py` 经 Poly Haven 公开 API（CC0 1.0，遵循环境代理，支持 MD5/SHA-256 校验与幂等跳过）拉取 2K JPG（`Diffuse` + `nor_gl` + `arm`）至 `RawAssets/Environments/Textures_CC0/`：
    - Round 1 已落 5 套（15 文件 / `43.0 MB`）：`asphalt_03`、`blue_metal_plate`、`concrete_panels`、`red_sand`、`rock_face`。
    - Round 2 增补 3 套（总计 8 套 / 24 文件）：破损/风化公路沥青、干裂荒漠砾石土、锈蚀废旧金属。
  - 原始 2K JPG 由 `.gitignore` 忽略，仅追踪 `RawAssets/Environments/Textures_CC0/manifest_attribution.json`；UE 导入副本存 `Content/ZeroStrafe/Props/Textures_CC0/`（同样忽略），`cyber_surfaces.py` 在缺失贴图时保持程序化回退。
- **材质、光影与装饰件规格**：
  - `Scripts/ue/cyber_surfaces.py` 为城寨共享材质接入世界坐标投影、干湿水洼粗糙度与法线、磨损细节并压制自发光过曝；需彻底消除停机坪水洼过锐圆高光点与桥底无灯具来源的青色光池（2 处残余小瑕疵）。
  - 全息看板统一使用半透明扫描线材质 `M_Cyber_HoloScreen` 与 4 套实例 `MI_Cyber_Holo_1~4`（修正文字/图案镜像）。
  - 全部 61 盏主光源改挂至实体灯槽/街灯柱下（定向聚光），零浮空点光源；`Scripts/blender/build_cyber_dressing.py` 产出 7 件装饰件（`RawAssets/Environments/CyberHub/Dressing/`：灯槽、街灯、横梁、风管、空调天线、防撞墩线束、停机坪标线），补齐通道顶棚与屋顶层次。
- **城内动态细节与 2 块预留空地活化**：
  - 中心 `SM_Cyber_Hero_CoreTower` 核心晶体/环带增加柔和持续旋转动效。
  - 启用 `RawAssets/Data/cyber_hub_s01.json` 预留的 2 块空地块：
    - 西南空地 `[-68, -52]`：布置战术补给/过载整备台（交互回满状态并触发短时过载增益）。
    - 东北空地 `[68, 52]`：布置快速靶场/限时挑战终端（触发限时标靶/小波次得分挑战）。

#### 5.3.3 单一无缝主地图（`1 km × 1 km` 城寨 + 荒漠公路）架构

- **默认启动图与旧图处置**：
  - 修改 `Config/DefaultEngine.ini`，将 `EditorStartupMap` 与 `GameDefaultMap` 统一切换为 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01.Lvl_CyberHub_S01`。
  - `/Game/ZeroStrafe/Maps/Lvl_MVPArena.umap` 保留在仓库中且不破坏其现有坐标与玩法，仅由后台自动化测试 `ZeroStrafe.Arena.Playthrough` / `ZeroStrafe.Combat.Rules` 调用。
- **空间规划与无缝过渡（`[-500 m, +500 m]`）**：
  - **核心区（`[-120 m, +120 m]`）**：维持 240 m 三层赛博城寨主体；东南西北 4 座 `16 m` 扩展门默认开启（`LockScreen` 默认解锁放行，保留 `SetGateLocked` 接口以备剧情/事件封锁）。
  - **外围荒漠与路网（半径 `120 m → 500 m`，环宽约 `380 m`）**：
    - 构建起伏荒漠地形（接入 `red_sand`、`rock_face` 及 Round 2 荒漠砾石 CC0 PBR 材质），衔接城寨外缘无高度落差断崖。
    - 沿四向扩展门修筑 4 条主干公路（接入风化沥青材质）与 1 条贯穿外圈的环形公路，公路两侧布置路障、警戒牌、信号塔与报废载具掩体。
    - 外边缘以天然峡谷岩壁与高沙丘形成自然边界，避免玩家直接撞上突兀透明空气墙。
  - **路边废墟据点（4–6 处）与资产复用**：
    - 组合复用本地 `Content/Scene_UnfinishedBuilding/` 既有废墟构件与 5 件 100% 原创荒漠公路道具（`Scripts/blender/build_badlands_kit.py` 输出至 `RawAssets/Environments/Badlands/Kit/`，UE 导入 `Content/ZeroStrafe/Badlands/Kit/`）：
      1. `SM_Badlands_RoadBlock_4m`（4 m 破损混凝土隔离墩）
      2. `SM_Badlands_SolarTower`（太阳能信号中继塔/路标）
      3. `SM_Badlands_RoadSign_Cyber`（赛博荒漠公路指示/警戒牌）
      4. `SM_Badlands_WreckFrame`（报废赛博载具骨架，可作掩体）
      5. `SM_Badlands_OutpostCanopy`（废墟检查站铁皮遮阳棚）
    - 每件道具满足 Pivot `(0,0,0)`、底面 `Z=0`、同源分块 `UCX_` 凸包、非空 UV/法线、`300–10,000` 三角面。
  - **全图导航与布局单源**：扩展 `NavMeshBoundsVolume` 覆盖城内外联通路线、四向与环形公路及据点区域；荒漠据点与刷怪点坐标统一落入 `RawAssets/Data/cyber_hub_s01.json` 扩展字段，禁止硬编码散落。

#### 5.3.4 城外公路「iM 丧尸」战斗机制、原创建模与音效规格

- **设计定位**：公路巡逻与遭遇战强调“轻松解压、近战追击为主、低单次伤害不秒人”，让玩家在荒漠公路跑图时可随时开火清怪与测试枪感。
- **数据表扩展（单源驱动 + 硬门禁）**：在 `RawAssets/Data/DT_EnemyStats.csv` 与 `DT_WeaponStats.csv` 追加 2 类数据行（原 5 类敌人与 6 把武器数值保持不动）：

| 敌人 ID | 混编占比 | 血量 | 移速 | 攻击方式与节奏 | 单次伤害目标 | 门禁上限 |
|---|---|---|---|---|---|---|
| `iM_Zombie_Melee` | `75–80%` | `80–100` | `360–420 cm/s` | 持续追击扑击，攻击间隔 `1.4–1.6 s`，近身带轻微前倾/挤压反馈 | `6–8` | `<= 10.0` |
| `iM_Zombie_Shooter` | `20–25%` | `90–110` | `320–380 cm/s` | 保持中距离大散布低频跑打点射 | `4–5` | `<= 6.0` |

- **刷新与性能控制**：在四向公路与外环公路节点布置动态刷怪点，按玩家距离触发激活与清场冷却重生，设定城外同时存活上限（例如 `<= 16–20` 只）并在玩家远离后休眠/回收，防止全图无上限堆怪拖垮帧率。
- **100% 原创 3D 模型规格（可入 Git 追踪）**：
  - `Scripts/blender/build_im_zombie.py` 程序化生成双变体静态网格至 `RawAssets/OriginalModels/ImZombie/`（`im_zombie.blend`、`SM_Enemy_ImZombie_Melee.fbx`、`SM_Enemy_ImZombie_Shooter.fbx`、`preview_im_zombie.png`），UE 导入至 `Content/ZeroStrafe/Badlands/Enemies/`。
  - 几何与材质要求：身高 `1.72–1.80 m`、脚底 `Z=0`、Pivot `(0,0,0)`、统一前向、每款 `2,000–8,000` 三角面、完整 UV 与正确朝外法线、3–4 套共享材质槽（NAVI 风格黑黄破损战术服 + 荧光青/琥珀双目 + 风化护具/耳机）；`Melee` 做微佝偻前扑剪影，`Shooter` 做歪头端破损步枪剪影；头部几何清晰高于躯干以保证 `IsHeadHit` 爆头判定精准。
  - **可选骨骼动画演进（Round 3+）**：若用户后续从 Mixamo 下载免费丧尸动作（`Zombie Walk`/`Running`/`Attack`/`Dying` 放入 `RawAssets/Characters/Mixamo/Zombie/`），可平滑升级为骨骼版并保持现有数值与刷怪逻辑不变。
- **基础战斗音效（纯脚本合成）**：
  - `Scripts/audio/synth_zombie_sfx.py` 仅用 Python 标准库生成 3 个 `48 kHz / 16-bit PCM` WAV 至 `RawAssets/Audio/Export/`（`sfx_zombie_growl_01.wav`、`sfx_zombie_melee_hit.wav`、`sfx_zombie_death_01.wav`），自动通过 `wave` 校验采样率、位深、时长与非静音峰值，供 UE 导入 `Content/ZeroStrafe/Audio/` 接入（均由 `.gitignore` 隔离）。

#### 5.3.5 自动化门禁与历史缺陷收口

- **历史战斗缺陷收口（随 Round 2 `C-ANIM-01` 完成）**：
  - 修复 `ZeroStrafeBossBase.cpp` 菲比跃起时碰撞胶囊未随 `Body` 同步位移的历史缺陷，使空中受击盒与模型一致。
  - 在 `ZeroStrafeArenaTests.cpp` 补强 `ZeroStrafe.Combat.Rules` 的 NiKo `119°` 不触 / `121°` 真实马枪 + 硬直 + 冷却断言。
- **全套自动化门禁矩阵**：
  1. **数据与配置门禁**：`Scripts/tests/validate_data_tables.py`（54 项基线 + `--strict-badlands` 丧尸低伤害门禁 + `cyber_hub_s01.json` 坐标/结构合法性校验）。
  2. **赛博城寨资产门禁**：`Scripts/tests/check_cyber_kit.py -- --kit a|b|dressing|all`（覆全 Kit A 8 件 + Kit B 8 件 + Dressing 7 件 = 23 FBX）。
  3. **荒漠与丧尸资产门禁**：`Scripts/tests/check_badlands_assets.py`（支持 `--allow-missing`，覆全 5 件 `SM_Badlands_*` 道具 + 2 款 `SM_Enemy_ImZombie_*` 丧尸模型）。
  4. **UE 自动化回归与日志体检**：7 项 NullRHI 测试全绿（新增 `ZeroStrafe.Hub.Badlands` 验证四门敞开出城、荒漠 NavMesh、双变体混编刷新、低伤害上限、击杀计分及 2 块空地交互）+ `Scripts/tests/check_ue_logs_and_perf.py`（隔离启动前引擎自检，项目运行期四类日志 0 Error / 0 Warning）。
  5. **仓库合规体检**：`Scripts/tests/check_repo_hygiene.py`（扫描 Git 已追踪/待暂存文件，确保 0 版权文件 `.pmx/.vrm/.wav/.mp3`、0 单文件 `> 25 MB` 误入追踪、CC0 清单与本地文件一致）。

#### 5.3.6 V0.4 四轮滚动实施计划与退出标准

| 轮次 | 核心目标 | 责任分工 | 退出标准（Exit Criteria） |
|---|---|---|---|
| **Round 1** | 3A 动作底座、城寨视觉首轮精修、Kit B 门禁、日志体检与 CC0 贴图管线 | Codex（`C-ENV-02`）、dsh（`D-TEST-01`/`D-ASSET-01`）、Antigravity（`A-ANIM-01`） | 城寨 6 图目检通过、Kit A+B 220/220、CC0 5 套落盘、日志脚本可用（已归档）；动作 `DBG-003` 转入 Round 2 P0 修复 |
| **Round 2（当前）** | 修复 `DBG-003` + 历史缺陷；原创双变体丧尸与 5 件荒漠道具；`1 km × 1 km` 单图融合与默认启动切换；城内空地与能源核动效；全套资产/数据/合规门禁与丧尸音效 | Codex（`C-ANIM-01`/`C-MODEL-01`/`C-WORLD-01`）、dsh（`D-DATA-01`/`D-TEST-02`/`D-ASSET-02`）、Antigravity（审核/归档/文档） | 角色 5 态直立且 `preview_lily_anim.png` 通过；23 件城寨 + 7 件荒漠/丧尸门禁全 PASS；`validate_data_tables.py --strict-badlands` 与 `check_repo_hygiene.py` 全 PASS；UE NullRHI **7/7** 全 Success 且 `check_ue_logs_and_perf.py` 0 错 0 警；用户 GPU 实机复核通过后全量同步 `main` |
| **Round 3** | 3A 动作体感精调（起停惯性/急转折返/滑铲或翻越候选评估）；可选 Mixamo 骨骼丧尸动画升级；荒漠废墟据点视觉与氛围深化（路灯、沙尘雾、远景轮廓）；星尘弹道与打击感细节微调 | Codex（核心 C++ / 场景动画）、dsh（测试与素材脚本）、Antigravity（设计/审图/排查） | 真机连续跑图+战斗无明显滑步/穿模/卡地形；荒漠公路与城寨过渡自然；全量回归与门禁维持 100% PASS |
| **Round 4** | 全图 1080p 性能压测与渲染优化（DrawCall、Lumen/VSM 开销、远距剔除/LOD、同时存活丧尸与粒子预算）、剩余缺陷清零、实机演示录屏与发布文档收口 | Codex（性能优化/修复）、dsh（帧率采样与打包校验脚本）、Antigravity（压测复核/归档） | 1080p 城寨+荒漠实机战斗平均 `>= 60 FPS`、无 VSM 队列溢出与卡顿尖峰、全量回归 0 错 0 警、完成演示视频交付 |

## 6. 核心模块与验收标准

| 模块 | 关键要求 | 可核验完成标准 |
|---|---|---|
| 玩家控制 | 移动、冲刺、翻滚无敌帧、右键越肩开镜（`FInterpTo`）、射击、换弹、`F` 键检视/交互、`G` 键无敌开关 | PIE/测试中全部动作可触发；翻滚无敌帧按窗口生效；换弹期锁枪；冲刺时开镜退出冲刺；`G` 键免疫伤害 |
| 数据驱动 | `DT_EnemyStats`、`DT_WeaponStats`、`DT_WaveConfig`、`cyber_hub_s01.json` 单源驱动 | `validate_data_tables.py`（含 `--strict-badlands`）全 PASS；武器基础值仅读 `DT_WeaponStats`，角色覆盖放 `DT_EnemyStats` |
| 波次管理 | `WaveManager` 控制 3 波刷怪与存活数广播 | 第 1/2/3 波按序触发，全清胜利，死亡按 `R` 重开无残留 |
| iM（量产怪） | 战斗状态不停步，绕玩家横移并大散布连发 | 实测持续移动不站桩，散布显著大于 NiKo/ZywOo |
| NiKo（精英 A） | 正面高精准点射；背后 >120°（`Dot < -0.5`）触发 `State_Whiff` | `ZeroStrafe.Combat.Rules` 实测 119° 不触，121° 触发 ±30° 连空 3 枪 + 2 秒硬直 + 冷却期内不重触 |
| ZywOo（精英 B） | 红激光预警 1.2 s（断视线立即取消）→ 白闪 0.2 s → 瞬发高伤；存活==1 时移速 ×1.5/冷却减半/金边 | 时序误差 ≤0.05 s；剩 ZywOo 时立即切残局，反向击杀不触 |
| Q 版 Boss | Static Mesh 无骨骼 `Scale3D` 挤压回弹；菲比（跃起同步胶囊 + 波前环带冲击波 + 弹幕），弗糯糯（反弹冲撞 + 3D 球形延时爆炸） | 技能周期触发，菲比跃起胶囊与模型同步、冲击波可跳/翻滚规避，弗糯糯不穿边界且 3D 爆炸不可仅靠起跳免伤 |
| 科幻步枪（星盘水晶龙） | 6 模块、4 材质槽、3 层 UV、`+X` 枪口、`+Z` 上方、Pivot `(0,0,0)`、`0.85–0.95 m` | `check_rifle_fbx.py --require-uv` 9/9 PASS，UE 挂接与 4 材质视觉验收通过 |
| 莉莉与 3A 动作（V0.4） | 1.65 m、厘米制单根骨 `全ての親`（锁根保留 RefPose）、GASP Motion Matching + `AnimationWarping` + `FZeroStrafePoseInertializer` + Foot IK + 双朝向切换 + 上半身持枪/左手 IK + `KawaiiPhysics` | `ZeroStrafe.Polish.AnimAndTracer` 实测五态直立（`頭.Z ∈ [130,155]`、`腰.Z ∈ [80,110]`、`頭.Z - 足首D_L.Z >= 110`）、全骨缩放 `1.0`、`GripDist=0.00 cm`、`AimDot >= 0.99`，且 `preview_lily_anim.png` 与真机 GPU 目检直立自然 |
| 赛博城寨与装饰（V0.3–V0.4） | `4 m/8 m` 模数、`6 m` 层高、6+1 共享材质槽 + CC0 PBR 干湿水洼、61 盏实体挂接灯具、7 件 `Dressing`、能源核旋转、2 块空地交互 | `check_cyber_kit.py -- --kit all` 覆全 23 FBX PASS；6 张预览图无穿模/无浮空光源/无异常光池；信标、捷径门、终端 VO 与 2 块空地交互全通 |
| `1 km × 1 km` 单图荒漠与 iM 丧尸（V0.4） | `Lvl_CyberHub_S01` 设默认启动图、四向 16 m 门默认敞开、外围荒漠地形+四向/环形公路+4–6 废墟据点、5 件原创道具 + 2 款原创丧尸模型、75–80% 近战低伤害混编 | `check_badlands_assets.py` 7/7 资产 PASS；`validate_data_tables.py --strict-badlands` 校验 `Melee <= 10` / `Shooter <= 6` PASS；`ZeroStrafe.Hub.Badlands` 通过（总计 7/7 UE 测试 Success）且 `Lvl_MVPArena` 后台回归不退化 |
| 日志体检与仓库合规 | 运行期四类核心日志零报错零警告；版权资产与超大文件零误追踪 | `check_ue_logs_and_perf.py` 退出码 0；`check_repo_hygiene.py` 退出码 0；1080p 目标平均 `>= 60 FPS` |

## 7. 合规红线

- 仅限个人学习、技术验证与实机演示视频制作；**严禁商用及公开分发含第三方版权模型的打包客户端或模型文件（`.pmx`/`.vrm`/`.fbx`/`.blend`）**。
- **双 Boss（VRM 1.0 元数据实测）**：标注 `commercialUsage: personalNonProfit`、`allowRedistribution: false`、`creditNotation: required`、`modification: prohibited`；公开视频必须清晰署名 **`木子恶魔 / MZEM`**（弗糯糯同时标注原二创形象画师「赤鬼2号」及《鸣潮》库洛游戏）。
- **莉莉 `.pmx`**：禁二配、商用及跨角色改造移植，公开视频署名 **`1010浣`** 及广州库洛科技有限公司。
- **免费外部素材**：Poly Haven 2K PBR 属 CC0 1.0，本地原图仍由 `.gitignore` 隔离防仓库膨胀，通过 `Scripts/assets/fetch_cc0_pbr.py` 按 `manifest_attribution.json` 复现。
- 全部登记见 [RawAssets/ATTRIBUTION.md](../RawAssets/ATTRIBUTION.md)。
