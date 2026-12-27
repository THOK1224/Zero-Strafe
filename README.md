# Project: Zero-Strafe（代号：零急停）

第三人称风格化反差射击游戏（TPS）/ 波次竞技场 MVP。基于 UE 5.9 C++ Third Person 模板构建，由主代理 Antigravity 统一规划、审核与维护文档（约束见 [AGENTS.md](AGENTS.md)）。

## 当前状态（2026-12-27）

- **MVP（V0.1–V0.2）自动化装配就绪（双击工程即可点击 Play 试玩）**：
  - 核心玩法、波次竞技场 `Lvl_MVPArena`（已设为默认打开与启动地图）、废墟换皮与黄昏布光、水晶龙 `SM_HeroRifle`、双 Q 版 Boss、红漆爆炸油桶及 4 个 48 kHz 音效已全部就绪。
  - 原生 C++ 动画实例 `UZeroStrafeLilyAnimInstance` 已取代手点 AnimGraph：自动加载 23 组已重定向 `Lily_*` 步枪/冲刺/死亡动作，驱动 8 向/4 向双序列归一化相位混合、状态 Crossfade、步频同步与 Procedural Lean、跑动正常持枪 + 射击/开镜枪口实时对准准星目标、左手护木 Two-Bone IK 及 `KawaiiPhysics`（14 条头发链 + 20 条裙摆链，含头/胸/腰/大腿碰撞体与 `Y_Negative` 轴向，翻滚自动重置物理）；`SK_Lily` 已以原生厘米尺度（`UnitScaleFactor=1.0`，根骨 `全ての親`，全骨缩放 `1.0`）导入并完成 `WeaponSocket` 装配。
  - 已完成 `DBG-001` / `DBG-002`（角色/武器 100× 缩放穿模、重定向根骨错位、增量动作坍缩、材质 Usage Flag 缺失、战区 Megascans 混凝土材质与黄昏曝光/墙影压黑）全量修复，并经用户真机 GPU PIE 确认关闭（详见 [docs/DEBUG.md](docs/DEBUG.md)）。
  - 已完成 **`A-POLISH-01`** 手感与视觉打磨：新增纯着色器 `Unlit + Additive` 冰蓝星尘弹道对象池（`ZeroStrafeStardustTracer` + `M_Stardust_Beam`/`M_Stardust_Star`，DX12 SM6 预编译缓存）、`G` 键无敌模式开关与 HUD `[GOD]` 提示，以及跑动自然持枪 + 射击枪口对准目标优化。
  - 回归验证：UBT 编译 `Succeeded`，`check_v02_assets.py` 25/25 `PASS`，`check_cyber_kit.py` 112/112 `PASS`，`validate_data_tables.py` 54/54 `PASS`，UE NullRHI 自动化测试 `ZeroStrafe.Arena.Playthrough`、`ZeroStrafe.Combat.Rules` 与 `ZeroStrafe.Polish.AnimAndTracer` 全部 `Success`（0 Error / 0 Warning）。
  - `.gitignore` 已隔离 `Content/ZeroStrafe/{Characters,Audio,Props}/` 及 `RawAssets/{Characters,Audio,References}/`；50 条 48 kHz TTS 梗语音已生成于 `RawAssets/Audio/VO/`。
- **V0.3 开放赛博立体城寨（`Sector-01`）与全量远端同步完成（2026-12-27）**：
  - Codex 已完成 V0.3 Step 1–4 全部落地：Kit A（8 FBX，`check_cyber_kit.py` 112/112 PASS）+ Kit B（8 FBX，含中心能源核、16 m 双层廊桥、四向扩展门与独立开关屏障 `LockScreen`、远景剪影、全息广告牌、交互终端）、独立关卡 `Lvl_CyberKit_Test.umap` 与 `Lvl_CyberHub_S01.umap`（240×240 m 三层枢纽、2045 Actor、5 个扩展口、2 块预留地、已建 NavMesh + 6 张离线预览图）及轻大世界探索玩法（`ZeroStrafeHubManager`：3 据点信标、2 扇单向捷径门、4 处补给终端接入 50 条 VO 与 +25% 伤害、三信标/直登停机坪双路线 Boss 战）。保留 `Lvl_MVPArena` 为默认启动地图未变。
  - 全量回归验证：UE NullRHI 6/6 测试全部 `Success`（`ZeroStrafe.Arena.Playthrough`、`ZeroStrafe.Combat.Rules`、`ZeroStrafe.Hub.Beacons`、`ZeroStrafe.Hub.KitWalk`、`ZeroStrafe.Hub.Summit`、`ZeroStrafe.Polish.AnimAndTracer`，`LogZeroStrafe: Error` 0 条）。
  - 以上全部成果（MVP + `DBG-001/002` + `A-POLISH-01` + `S6` + V0.3 赛博城寨 Step 1–4）均已同步至 GitHub `main` 分支。**dsh 已重新恢复可用**，下一阶段进入细节优化规划，详见 [docs/PLAN.md](docs/PLAN.md)。

## 目录结构

```text
Zero-Strafe/
├── ZeroStrafe.uproject          # UE 5.9 工程入口
├── Config/                      # 引擎/渲染/输入/CoreRedirects 配置
├── Content/                     # 模板共享包 + ThirdPerson + Scene_UnfinishedBuilding + ZeroStrafe/Maps/Lvl_MVPArena
├── Source/ZeroStrafe/           # C++ 核心玩法、AI、波次、HUD 与自动化测试
├── Plugins/KawaiiPhysics/       # 二次元头发/裙摆物理插件 (v1.22.1)
├── Tools/blender_mmd_tools/     # Blender PMX 插件源码 (不入 Git)
├── Scripts/                     # blender/、audio/、ue/、tests/ 自动化脚本
├── RawAssets/                   # 原始外部素材、Export 导出物、Data 配置表与借物表 ATTRIBUTION.md
├── docs/
│   ├── SPEC.md                  # 工程规划、MVP 规格、V0.2 实施方案与验收标准
│   ├── RUNBOOK.md               # 构建、运行与测试说明
│   ├── PLAN.md                  # 当前任务派单（每代理最近 3 条）
│   ├── REPORT.md                # 三大 Harness 独立汇报区（每区最近 3 条）
│   ├── HANDOFF.md               # 跨会话交接索引（每代理最近 3 条）
│   ├── DEBUG.md                 # 故障排查与根因定位档案（按 DBG-XXX 编号维护）
│   ├── REF_CHARACTER_RIGGING.md # MMD→Manny 骨骼映射与 KawaiiPhysics 参考
│   ├── REF_ARENA_AND_TESTCASES.md # 战区布局、音效清单与测试用例
│   ├── REF_DEMO_AND_CREDITS.md  # MVP 实机演示分镜与合规借物表
│   └── LOG.md                   # 所有历史工作的唯一归档日志
└── AGENTS.md                    # 所有代理统一约束
```

## 快速入口

- 构建 / 运行 / 测试：[docs/RUNBOOK.md](docs/RUNBOOK.md)
- 总体规划、V0.2 方案与验收标准：[docs/SPEC.md](docs/SPEC.md)
- 当前派单：[docs/PLAN.md](docs/PLAN.md)
- 执行与审核报告：[docs/REPORT.md](docs/REPORT.md)
- 故障排查档案：[docs/DEBUG.md](docs/DEBUG.md)
- 演示分镜与合规借物表：[docs/REF_DEMO_AND_CREDITS.md](docs/REF_DEMO_AND_CREDITS.md)
- 历史施工归档：[docs/LOG.md](docs/LOG.md)
- 借物表：[RawAssets/ATTRIBUTION.md](RawAssets/ATTRIBUTION.md)
