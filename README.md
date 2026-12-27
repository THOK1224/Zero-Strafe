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
| **莉莉角色与 3A 动作底座** | 底座已接入，`DBG-003` 修复中 | `SK_Lily` 原生厘米制导入（`1.6535 m`、全量 `223,515` 面、17 Morphs、34 材质槽、1,032 骨、全骨缩放 `1.0`），内置 `KawaiiPhysics`（14 头发链 + 20 裙摆链 + 头/胸/腰/双大腿碰撞体与翻滚重置）；V0.4 Round 1 已接入 UE 5.9 `PoseSearch`（16 个精选 GASP 数据库、182 资产 / `195.97 MB`、12,338 姿态）+ `RTG_UEFNToLily` 运行时重定向 + `FZeroStrafePoseInertializer` + 双脚 Foot IK + 自由/战斗双朝向切换；实机暴露 `DBG-003`（根骨 `[0] 全ての親` RefPose `90.56°` 旋转被覆写为 `Identity` 导致趴地），根因已定位并正由 Codex 修复 |
| **赛博立体城寨（`Lvl_CyberHub_S01`）** | V0.3 落地 + `C-ENV-02` 首轮精修完成 | `240 m × 240 m` 三层立体枢纽（`-6 m / 0 m / +6 m / +12 m`、2,273 Actor、NavMesh 全联通）；Kit A（8 FBX）+ Kit B（8 FBX，含中心能源核、16 m 双层廊桥、四向扩展门与独立开关 `LockScreen`、远景剪影楼、全息看板、终端）+ Dressing（7 FBX，灯槽/街灯/横梁/风管/空调天线/防撞墩/停机坪标线），共 23 FBX / 57 UCX；已接入 3 套 Poly Haven 2K CC0 PBR（世界坐标干湿水洼粗糙度与法线）、4 套半透明扫描线看板（`M_Cyber_HoloScreen` + `MI_Cyber_Holo_1~4`）、61 盏实体灯具与高度雾；`ZeroStrafeHubManager` 驱动 3 信标、2 单向捷径门、4 补给终端（接入 50 条 48 kHz 梗语音 VO 与 +25% 伤害增益）与双路线 Boss 战 |
| **MVP 废墟竞技场（`Lvl_MVPArena`）** | 已闭环保留为回归基准 | 100×100 m 废墟换皮、黄昏暖光、Megascans 混凝土材质与 4 个 48 kHz 基础音效；已关闭 `DBG-001`（100× 缩放穿模/增量坍缩/Usage Flag 缺失）与 `DBG-002`（墙影过重与曝光死黑）；继续保留作后台自动化回归基准 |
| **自动化门禁与素材管线** | 持续扩展中 | `build_and_check.ps1` 编译通过；`validate_data_tables.py` 54/54 PASS；`check_v02_assets.py` 25/25 PASS；`check_cyber_kit.py -- --kit all` 220/220 PASS；UE NullRHI 6/6 自动化回归全 Success；`check_ue_logs_and_perf.py` 项目运行期 0 Error / 0 Warning；`fetch_cc0_pbr.py` 已幂等拉取 5 套 Poly Haven 2K CC0 PBR（15 文件 / `43.0 MB`），原图经 `.gitignore` 隔离，清单 `manifest_attribution.json` 入库追踪 |

### 2. 当前并行施工进展（V0.4 Round 2，进行中）

当前由 Codex 与 dsh 并行执行 6 项零文件冲突任务（详细要求见 [docs/PLAN.md](docs/PLAN.md)）：

- **Codex（程序 + 建模主力）**：
  1. `C-ANIM-01`（P0）：修复 `DBG-003` 主角趴地（锁根还原 `GetRefPoseTransform(0)`）、五态组件坐标直立核查与动作微调、补强直立断言与角色预览图 `preview_lily_anim.png`，顺手修复菲比跃起胶囊同步、补强 NiKo 119°/121° 断言并收口 `C-ENV-02` 残余 2 处小光斑。
  2. `C-MODEL-01`（Blender 原创建模）：生成 100% 原创公路 iM 丧尸双变体模型（`SM_Enemy_ImZombie_Melee.fbx`、`SM_Enemy_ImZombie_Shooter.fbx`）及 5 件荒漠公路道具（隔离墩、太阳能信号塔、公路警戒牌、废车骨架、废墟遮阳棚）。
  3. `C-WORLD-01`（大地图与玩法）：将 `Lvl_CyberHub_S01` 切换为默认启动主地图，敞开四向 16 m 城门外扩 `1 km × 1 km` 荒漠、公路网与 4–6 处废墟据点，接入低伤害偏近战混编公路 iM 丧尸（含原创模型）、中心能源核旋转动效与城内 2 块预留空地交互，新增 `ZeroStrafe.Hub.Badlands` 回归（目标 7/7 Success）与 `preview_badlands.png`。
- **dsh（门禁 / 数据 / 素材 / 音效脚本）**：
  1. `D-DATA-01`：扩展 `validate_data_tables.py`，增加荒漠丧尸低伤害门禁（`--strict-badlands`）与 `cyber_hub_s01.json` 坐标结构校验。
  2. `D-TEST-02`：扩展 `check_cyber_kit.py` 覆全 `Dressing` 7 件（全部 23 FBX），新增 `check_badlands_assets.py`（5 公路道具 + 2 丧尸门禁）与 `check_repo_hygiene.py`（版权/体积/清单巡检）。
  3. `D-ASSET-02`：扩展 `fetch_cc0_pbr.py` 补拉 3 套荒漠/锈蚀 Poly Haven 2K CC0 PBR（总计 8 套 / 24 文件），新增 `Scripts/audio/synth_zombie_sfx.py` 合成 3 个 48 kHz 丧尸基础战斗音效 WAV。

## 阶段路线图（V0.1 → V0.4）

| 阶段 | 核心目标 | 状态 |
|---|---|---|
| **V0.1** | 纯 C++ 玩法底座、DataTable、3 波次、8 油桶、基础 AI/Boss 与 `Lvl_MVPArena` 白模闭环 | 已完成 |
| **V0.2** | 自研水晶龙步枪、莉莉/双 Boss 导入、原生 `ZeroStrafeLilyAnimInstance` + `KawaiiPhysics`、废墟换皮、星尘弹道、`G` 键无敌与 `DBG-001/002` 关闭 | 已完成并同步 `main` |
| **V0.3** | 模块化赛博建筑套件（Kit A/B）、`Lvl_CyberHub_S01` 240 m 三层枢纽与 `ZeroStrafeHubManager` 轻大世界探索玩法（6/6 回归通过） | 已完成并同步 `main` |
| **V0.4 Round 1** | GASP Motion Matching 底座接入、城寨首轮 PBR/灯具/全息/装饰精修、Kit B 220 项门禁、日志体检与 Poly Haven CC0 管线 | 城寨/门禁/CC0 已验收归档；动作 `DBG-003` 转 Round 2 修复 |
| **V0.4 Round 2** | 修复 `DBG-003`、默认启动切换为 `1 km × 1 km` 城寨+荒漠单一主地图、原创双变体公路 iM 丧尸与 5 件荒漠道具、城内空地与能源核动效、全套资产与合规门禁 | 施工中（Codex 3 项 + dsh 3 项） |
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
