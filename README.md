# Project: Zero-Strafe（代号：零急停）

第三人称风格化反差射击游戏（TPS）/ 波次竞技场 MVP。基于 UE 5.9 C++ Third Person 模板构建，由主代理 Antigravity 统一规划、审核与维护文档（约束见 [AGENTS.md](AGENTS.md)）。

## 当前状态（2026-12-27）

- **MVP（V0.1–V0.2）自动化装配就绪（双击工程即可点击 Play 试玩）**：
  - 核心玩法、波次竞技场 `Lvl_MVPArena`（已设为默认打开与启动地图）、废墟换皮与黄昏布光、水晶龙 `SM_HeroRifle`、双 Q 版 Boss、红漆爆炸油桶及 4 个 48 kHz 音效已全部就绪。
  - 原生 C++ 动画实例 `UZeroStrafeLilyAnimInstance` 已取代手点 AnimGraph：自动加载 23 组已重定向 `Lily_*` 步枪/冲刺/死亡动作，驱动 8 向移动、上半身开火/换弹/受击叠层及 `KawaiiPhysics`（14 条头发链 + 20 条裙摆链，翻滚自动重置物理）；`SK_Lily_Skeleton` 的 `WeaponSocket`（`手首_R`）已自动计算写入并绑定至 `BP_ThirdPersonCharacter`。
  - 回归验证：UBT 编译 `Succeeded`，`validate_data_tables.py` 54/54 `PASS`，UE NullRHI 自动化测试 `ZeroStrafe.Arena.Playthrough`（`Victory score=5300`，覆盖真实 `WeaponSocket` 挂接）与 `ZeroStrafe.Combat.Rules` 均 `Success`（0 Error / 0 Warning）。
  - `.gitignore` 已隔离 `Content/ZeroStrafe/{Characters,Audio,Props}/` 及 `RawAssets/{Characters,Audio,References}/`；50 条 48 kHz TTS 梗语音已生成于 `RawAssets/Audio/VO/`。
- **下一阶段 V0.3 已启动（开放可扩展赛博立体城寨 `Sector-01` + 轻大世界探索）**：
  - 总体规划与 4 步路线图（Kit A 通用模块 → Kit B 地标与四向扩展门 → 独立关卡 `Lvl_CyberHub_S01` → 据点信标/单向捷径门/隐藏终端 VO）已写入 [docs/SPEC.md](docs/SPEC.md) 第 5 节；保留原 `Lvl_MVPArena` 不动。
  - Step 1（`C-ENV-01` Kit A 8 模块）已派单 Codex；dsh 暂休，其校验脚本工作（原 `S6`）暂由 Antigravity 承担，详见 [docs/PLAN.md](docs/PLAN.md)。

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
- 演示分镜与合规借物表：[docs/REF_DEMO_AND_CREDITS.md](docs/REF_DEMO_AND_CREDITS.md)
- 历史施工归档：[docs/LOG.md](docs/LOG.md)
- 借物表：[RawAssets/ATTRIBUTION.md](RawAssets/ATTRIBUTION.md)
