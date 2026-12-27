# Project: Zero-Strafe（代号：零急停）

基于 Unreal Engine 5.9 C++ 构建的第三人称风格化反差射击游戏（TPS）。项目从 100 m 波次竞技场 MVP 起步，当前正演进为“赛博立体城寨 + 外围 1 km × 1 km 荒漠公路”单一无缝开放地图。

仓库采用多代理协作流程：主代理 Antigravity 负责整体规划、审查、故障定位与文档维护，Codex 负责 C++ 核心实现与 Blender 原创建模，dsh 负责数据/资产门禁、合规巡检与素材/音效脚本（约束见 [AGENTS.md](AGENTS.md)）。

## 项目目标与核心定位

- **核心玩法与风格反差**：操控《鸣潮》角色“莉莉”，手持自研科幻能量步枪（达妮娅星盘与水晶龙 AKM），在写实赛博城寨与末世荒漠公路中探索、跑图并迎战 CS 职业哥梗军团（iM / NiKo / ZywOo）、城外公路 iM 丧尸群及《鸣潮》二创 Q 版 Boss（菲比啾比 / 弗糯糯）。
- **最终形态目标（V0.4 收口口径）**：
  1. **单一无缝开放地图**：取消多图割裂，以 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01` 作为唯一玩家主地图。中心为 `240 m × 240 m` 三层赛博立体城寨，敞开四向 16 m 扩展门直连外围 `1 km × 1 km` 起伏荒漠、四向主干公路、外环公路与 4–6 处路边废墟据点；原 `Lvl_MVPArena` 保留于仓库仅作后台自动化回归基准。
  2. **3A 级流畅动作体验**：基于 UE 5.9 原生 `PoseSearch`（Motion Matching）+ `AnimationWarping` + 五次多项式惯性混合 + 双脚射线 Foot IK 驱动下半身移动，配合非战斗自由朝向 ↔ 战斗越肩瞄准平滑切换、上半身持枪分层、射击枪口实时对准、左手护木 Two-Bone IK 与 `KawaiiPhysics` 头发裙摆物理。
  3. **轻松解压的层次化战斗循环**：城内保留 3 据点信标、单向捷径门、4 处语音补给终端、2 块互动空地及双路线 Boss 战；城外公路按玩家距离动态刷新“偏近战混编、低伤害”的 iM 丧尸群（75–80% 近战 + 20–25% 枪手），保持轻松上手节奏。
  4. **全流程自动化与合规可控**：核心玩法与测试全部 C++ 文本化，3D 建模、贴图拉取、数据表校验、UE 装配与离屏回归全部脚本化；第三方版权资产与大体积外部贴图严格经 `.gitignore` 隔离，仅向远端推送原创源码、文档、脚本与合规清单。

## 工程当前状态（2026-12-27）

### 1. 已稳定落地的核心系统（V0.1–V0.3 + V0.4 Round 1）

| 模块 | 当前状态 | 关键指标与资产落点 |
|---|---|---|
| **核心射击与战斗循环** | 已完成并稳定通过回归 | 移动、冲刺、翻滚无敌帧、右键越肩开镜（`FInterpTo`）、射击、换弹、`F` 键检视/场景交互、`G` 键无敌开关（HUD `[GOD]` 提示）；`DT_EnemyStats` / `DT_WeaponStats` / `DT_WaveConfig` 数据驱动；3 波次敌人（iM 跑打、NiKo 背后 >120° 马枪、ZywOo 1.2s 红激光与 1v1 残局强化）、双 Q 版无骨骼挤压回弹 Boss、8 个防重入连锁红漆爆炸油桶 |
| **主角步枪与弹道特效** | 已完成并接入 UE | 自研达妮娅星盘水晶龙 AKM（`RawAssets/Weapons/HeroRifle/SM_HeroRifle.fbx`，37,952 三角面、6 模块、4 材质槽、3 层 UV、`0.9018 m` 长、枪口 `+X`、挂接 `WeaponSocket`）；纯着色器 `Unlit + Additive` 冰蓝星尘弹道对象池（`ZeroStrafeStardustTracer` + `M_Stardust_Beam`/`M_Stardust_Star`，DX12 SM6 预编译，空闲自动停 Tick） |
| **莉莉角色与 3A 动作底座** | 直立已修复，`DBG-004` 待修持枪握姿 | `SK_Lily` 原生厘米制导入（`1.6535 m`、全量 `223,515` 面、17 Morphs、34 材质槽、1,032 骨、全骨缩放 `1.0`），内置 `KawaiiPhysics`（14 头发链 + 20 裙摆链 + 身体碰撞体）；已接入 UE 5.9 `PoseSearch`（16 个精选 GASP 数据库、182 资产 / `195.97 MB`）+ `RTG_UEFNToLily` + 五次多项式惯性混合 + Foot IK + 自由/战斗双朝向切换；`DBG-003` 趴地已修复关闭（6 态直立通过），审图检出次生问题 `DBG-004`（GASP 下持枪朝向/握姿错位）待后续修复 |
| **单一无缝主地图（`Lvl_CyberHub_S01`）** | 城寨+1 km 荒漠骨架已落地，待场景建模精修 | 已设为 `Config/DefaultEngine.ini` 默认启动与游戏地图（2,448 Actor、NavMesh 全联通）；中心 `240 m × 240 m` 三层赛博城寨（23 FBX / 57 UCX、CC0 PBR 干湿水洼、4 套扫描线看板、61 盏实体灯具、中心塔旋转、3 信标 / 2 单向门 / 4 补给终端 + 50 条 VO / 2 块空地整备台与限时挑战台 / 双路线 Boss）；外围扩展 `1 km × 1 km` 起伏荒漠 Landscape、四向+环形公路、4 处据点及 40 个公路巡逻点（每组 4 近战 + 1 枪手低伤害混编 iM 丧尸，当前为几何占位体，待 Codex 建模会话替换正式模型与荒漠场景道具） |
| **MVP 废墟竞技场（`Lvl_MVPArena`）** | 已闭环保留为回归基准 | 100×100 m 废墟换皮、黄昏暖光、Megascans 混凝土材质与 4 个 48 kHz 基础音效；已关闭 `DBG-001` / `DBG-002`，保留作后台自动化回归基准 |
| **自动化门禁与素材管线** | 全部门禁绿灯 | `build_and_check.ps1` 编译通过；`validate_data_tables.py --strict-badlands` 85/85 PASS；`check_v02_assets.py` 25/25 PASS；`check_cyber_kit.py -- --kit all` 310/310 PASS（23 FBX）；`check_badlands_assets.py -- --allow-missing` 就绪；`check_repo_hygiene.py` 10/10 PASS；UE NullRHI **7/7** 自动化回归全 Success；`check_ue_logs_and_perf.py` 项目运行期 0 Error / 0 Warning；`fetch_cc0_pbr.py` 已拉取 8 套 Poly Haven 2K CC0 PBR（24 文件）且 `synth_zombie_sfx.py` 已生成 3 个 48 kHz 丧尸 WAV |

### 2. 待推进重点（下一阶段：场景建模精修 + `DBG-004` 收口）

- **Round 2 验收与未完成项**：Codex 程序线（`C-ANIM-01`、`C-WORLD-01`）与 dsh 全量门禁/素材线（`D-DATA-01`、`D-TEST-02`、`D-ASSET-02`）已验收归档并推送 `main`；按分工 `C-MODEL-01`（原创双变体公路 iM 丧尸 + 5 件荒漠公路道具）留待 Codex 建模会话与下一阶段场景打磨一并推进。
- **审图暴露的核心待打磨点**：城寨建筑体块重复/中庭空旷/城门与荒漠过渡断层、荒漠地形塑料感与沿路叙事道具缺失、丧尸占位体替换，以及 `DBG-004`（GASP 持枪握姿与朝向错位、`OVERCHARGE` 镜像字样）。当前正与用户对齐场景打磨核心目标后再派工。

## 阶段路线图（V0.1 → V0.4）

| 阶段 | 核心目标 | 状态 |
|---|---|---|
| **V0.1** | 纯 C++ 玩法底座、DataTable、3 波次、8 油桶、基础 AI/Boss 与 `Lvl_MVPArena` 白模闭环 | 已完成 |
| **V0.2** | 自研水晶龙步枪、莉莉/双 Boss 导入、原生 `ZeroStrafeLilyAnimInstance` + `KawaiiPhysics`、废墟换皮、星尘弹道、`G` 键无敌与 `DBG-001/002` 关闭 | 已完成并同步 `main` |
| **V0.3** | 模块化赛博建筑套件（Kit A/B）、`Lvl_CyberHub_S01` 240 m 三层枢纽与 `ZeroStrafeHubManager` 轻大世界探索玩法（6/6 回归通过） | 已完成并同步 `main` |
| **V0.4 Round 1** | GASP Motion Matching 底座接入、城寨首轮 PBR/灯具/全息/装饰精修、Kit B 220 项门禁、日志体检与 Poly Haven CC0 管线 | 城寨/门禁/CC0 已验收归档；动作 `DBG-003` 转 Round 2 修复 |
| **V0.4 Round 2** | 修复 `DBG-003` + 历史缺陷、默认启动切换为 `1 km × 1 km` 城寨+荒漠单一主地图、公路低伤害丧尸机制、城内空地与能源核动效、全套门禁与 8 套 CC0 PBR/丧尸音效 | 程序与门禁/素材已验收归档推送 `main`；原创模型（`C-MODEL-01`）并入下一轮场景建模精修 |
| **V0.4 Round 3** | 3A 动作真机观感打磨（起停/急转/滑铲翻越评估）、可选 Mixamo 骨骼丧尸动作升级、荒漠据点与星尘弹道/打击感细节微调 | 待启动 |
| **V0.4 Round 4** | 全图 1080p 性能压测与 DrawCall/灯光/LOD 优化（目标平均 ≥60 FPS）、遗留缺陷收口、实机演示录屏与发布整理 | 待启动 |

## 目录结构

```text
Zero-Strafe/
├── ZeroStrafe.uproject              # UE 5.9 工程入口（UTF-8 无 BOM）
├── Config/                          # 引擎/渲染/输入/CoreRedirects 配置
├── Content/                         # 模板共享包 + Scene_UnfinishedBuilding(忽略) + ZeroStrafe/(地图/赛博/荒漠/特效等)
├── Source/ZeroStrafe/               # C++ 核心玩法、AI、波次、Hub探索、3A动画驱动、星尘弹道与自动化测试
├── Plugins/KawaiiPhysics/           # 二次元头发/裙摆物理插件 (v1.22.1)
├── Tools/blender_mmd_tools/         # Blender PMX 插件源码（.gitignore 忽略）
├── Scripts/
│   ├── assets/                      # Poly Haven CC0 PBR 贴图拉取脚本
│   ├── audio/                       # WAV 转码、50 条 TTS VO 与丧尸合成音效脚本
│   ├── blender/                     # 角色/步枪/赛博套件/荒漠道具/丧尸建模与预处理脚本
│   ├── tests/                       # 编译、数据表、FBX 门禁、UE 日志体检与仓库合规脚本
│   └── ue/                          # UE 导入、材质、GASP 配置、城寨/荒漠拼装与离线截图脚本
├── RawAssets/
│   ├── Data/                        # DT_*.csv、cyber_hub_s01.json、v02_*.json 与台词配置
│   ├── Weapons/HeroRifle/           # 自研星盘水晶龙步枪（可追踪）
│   ├── Environments/                # CyberHub(KitA/KitB/Dressing/预览图)、Badlands、Textures_CC0(原图忽略/清单追踪)
│   ├── OriginalModels/              # 100% 原创敌人模型（ImZombie，可追踪）
│   ├── Characters/ & Audio/         # 第三方模型与音效（.gitignore 隔离）
│   └── ATTRIBUTION.md               # 外部素材来源、许可与借物登记表
├── docs/
│   ├── SPEC.md                      # 工程总体规划、V0.2–V0.4 实施细则与验收标准
│   ├── RUNBOOK.md                   # 环境、构建、运行、脚本与回归测试命令手册
│   ├── PLAN.md                      # 当前各代理派单（每代理最近 3 条）
│   ├── REPORT.md                    # Antigravity / Codex / dsh 独立汇报区（每区最近 3 条）
│   ├── HANDOFF.md                   # 跨会话交接索引（每代理最近 3 条）
│   ├── DEBUG.md                     # 故障排查与根因定位档案（DBG-001 ~ DBG-003）
│   ├── REF_CHARACTER_RIGGING.md     # MMD→Manny 骨骼映射与 KawaiiPhysics 参考
│   ├── REF_ARENA_AND_TESTCASES.md   # MVP 战区布局、音效清单与测试用例
│   ├── REF_DEMO_AND_CREDITS.md      # 实机演示分镜与合规借物表
│   └── LOG.md                       # 所有历史工作的唯一归档日志
└── AGENTS.md                        # 多代理协作与工程硬约束
```

## 快速入口

- 构建、运行与全部自动化测试命令：[docs/RUNBOOK.md](docs/RUNBOOK.md)
- 总体规划、V0.4 详细实施方案与验收标准：[docs/SPEC.md](docs/SPEC.md)
- 当前派单：[docs/PLAN.md](docs/PLAN.md)
- 各代理执行报告：[docs/REPORT.md](docs/REPORT.md)
- 故障排查档案：[docs/DEBUG.md](docs/DEBUG.md)
- 历史施工归档：[docs/LOG.md](docs/LOG.md)
- 合规借物表与演示分镜：[RawAssets/ATTRIBUTION.md](RawAssets/ATTRIBUTION.md) · [docs/REF_DEMO_AND_CREDITS.md](docs/REF_DEMO_AND_CREDITS.md)
