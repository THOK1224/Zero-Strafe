# AGENTS.md — Project: Zero-Strafe 代理协作与工程约束

本文件是仓库内所有代理（Antigravity、Codex、dsh 等）共用的单源约束。开始任务前先读本文件和对应指针文档。

## 1. 文档职责与权限（单源约束）

**权限硬规定**：除 `docs/REPORT.md` 内的个人汇报区外，**仓库内所有项目与协作文档仅由主代理 Antigravity 编写和维护**；其他代理（Codex、dsh 等）**只能修改 `docs/REPORT.md` 中属于自己的区域**，不得改写 `PLAN`、`HANDOFF`、`README`、`LOG`、`RUNBOOK`、`SPEC`、`DEBUG`、`ATTRIBUTION` 等文档。

| 文档 | 职责 | 滚动规则 | 维护权限 |
|---|---|---|---|
| [docs/SPEC.md](docs/SPEC.md) | 整个工程的规划、MVP 边界、技术路线与验收标准 | 基准文档 | 用户主导 / Antigravity 维护，受保护 |
| [README.md](README.md) | 项目简介、目录索引与**工程当前状态** | 实时现状 | 仅 Antigravity |
| [docs/RUNBOOK.md](docs/RUNBOOK.md) | 环境前置、构建、运行、Blender 与测试说明 | 按环境同步 | 仅 Antigravity |
| [docs/PLAN.md](docs/PLAN.md) | 给各代理的当前派单，分节标题 `PLAN to <Agent>` | **实时更新，每代理最多最近 3 条** | 仅 Antigravity |
| [docs/REPORT.md](docs/REPORT.md) | 三个 harness 各自独占一块汇报区（`Antigravity` / `Codex` / `dsh`） | **实时更新，每区最多最近 3 条** | 各代理仅写自身区；Antigravity 负责整理归档 |
| [docs/HANDOFF.md](docs/HANDOFF.md) | 每个代理内部跨会话交接索引（按代理分节） | **实时更新，每代理最多最近 3 条要点** | 仅 Antigravity |
| [docs/DEBUG.md](docs/DEBUG.md) | **故障排查专用档案**（现象、实测证据、根因定位、修复建议与回归状态） | 按问题编号（`DBG-XXX`）持续追加并更新状态 | 仅 Antigravity |
| [docs/LOG.md](docs/LOG.md) | **所有历史工作的唯一归档记录**（由 Antigravity 审核确认后补入） | 长期归档（按需检索） | 仅 Antigravity |
| [RawAssets/ATTRIBUTION.md](RawAssets/ATTRIBUTION.md) | 外部素材下载清单与借物表规范 | 持续同步 | 仅 Antigravity |

## 2. 协作与测试排障分工

1. **派单（`docs/PLAN.md`）**：由主代理 Antigravity 按 `PLAN to Codex`、`PLAN to dsh`、`PLAN to Antigravity`、`PLAN to User` 写入当前任务，每区仅保留最近 3 条。
2. **汇报（`docs/REPORT.md`）**：三大 harness（`REPORT from Antigravity`、`REPORT from Codex`、`REPORT from dsh`）各自独占独立区域，不按时间混排，每区只保留最近 3 条。执行代理汇报须包含：改动文件路径、实测命令与输出摘要、失败处理、未完成/阻塞项、需确认疑问。
3. **故障排查（`docs/DEBUG.md`）**：复杂问题与异常现象的排查记录（复现条件、实测数据、日志原文、根因分析与分优先级修复建议）统一写入 `docs/DEBUG.md`；确认修复并验证关闭后更新对应条目状态，同时将最终施工结果归档至 `docs/LOG.md`。
4. **归档（`docs/LOG.md`）**：所有代理的工作成果由主代理 Antigravity 统一审核并确认后补入 `docs/LOG.md`。后续查“做过什么”一律查 `docs/LOG.md`，不依赖 `PLAN`/`REPORT`。
5. **Codex 与 Antigravity 的测试及排障边界**：
   - **Codex**：负责核心源码编写、建模、**code review + 运行测试脚本 + 根据测试脚本结果定位并修复简单问题**。
   - **Antigravity（主代理）**：负责整体规划、建模设计、统一审核、文档维护，以及**复杂测试、日志查看、复杂问题排查与复杂问题修复**（简单代码也可交给氦）。
   - **dsh**：负责简易脚本与自动化测试/校验脚本。
6. **事实红线**：涉及编译、测试、导出或文件状态的陈述必须附实测命令与输出；未运行过的检查直接标注“未验证”。

## 3. 工程与代码规范

- **逻辑位置**：核心玩法、波次、AI、数值结构优先写在 `Source/ZeroStrafe/` C++ 中，避免把可代码化的逻辑藏进二进制 `.uasset` 蓝图，以便文本代理 diff、review 与自动编译。
- **命名约定**：
  - UE5 C++ 遵循 Unreal 命名规范（`A`/`U`/`F`/`E` 前缀、PascalCase、UHT 宏规则）。
  - 修改已有文件时，命名与风格跟随原有文件。
  - 新增脚本（`.py`、`.ps1`）及非 UE 文件使用小写下划线 `snake_case`。
  - 内部工具函数加 `static`（C++ 匿名命名空间或 `private`）；只在重复调用、逻辑过长或显著提升可读性时拆分。
- **注释约定**：文件开头简述用途；对外接口加简明说明；保留暂时不用的注释代码与未调用函数。
- **建模与资产导出硬规范**：
  - 主角步枪枪口严格朝 `+X`、枪身朝上 `+Z`、原点（Pivot）位于右手握把扣扳机处 `(0, 0, 0)`。
  - 原始下载文件与 `.blend` 源文件放入 `RawAssets/`，不要直接放进 `Content/`。
- **构建与运行命令**：统一见 [docs/RUNBOOK.md](docs/RUNBOOK.md)。

## 4. 硬约束

- **先确认再动手**：除当前会话用户明确授权的任务外，改动代码、配置或环境前需征得用户确认。
- **受保护文档**：未经用户明确要求，禁止修改 `AGENTS.md`、`docs/SPEC.md`。
- **合规红线**：仅用于个人学习、技术验证与演示视频；禁止商用或将第三方版权模型提交至公开仓库（`RawAssets/Characters/`、`RawAssets/Audio/`、`RawAssets/References/`、`Content/Scene_UnfinishedBuilding/` 已在 `.gitignore` 中忽略）。禁止绕过网站登录、验证码或访问控制。
- **文档同步**：所有代理工作成果经主代理审核并确认保留后，由 Antigravity 统一归档进 `docs/LOG.md` 并更新 `README.md`。
