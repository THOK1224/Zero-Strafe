# docs/HANDOFF.md — 各代理跨会话交接（仅 Antigravity 维护，每代理最多最近 3 条）

> 规则：本文件仅由主代理 Antigravity 更新，每代理分区最多保留最近 3 条核心要点；完整历史见 [docs/LOG.md](LOG.md)。

---

## HANDOFF: Antigravity

1. **当前进度**：MVP（`Lvl_MVPArena`）及 `DBG-001` / `DBG-002` 全量修复（厘米导出 `SK_Lily`、`IKRig_Lily` 根骨 `腰`、Additive 姿态叠加、材质 Usage Flag、战区混凝土与黄昏曝光）已复核确认并同步至远端 `origin/main`（Codex 正在进行的赛博建模与 Hub 代码保留在本地未推）。
2. **下一步主任务（`A-POLISH-01`）**：详见 `docs/PLAN.md`，重点解决三项实机手感痛点：① 移动动作去僵硬/去平移（8 向双序列归一化相位混合 + 状态 Crossfade + 步频同步 + Procedural Lean）；② 克制冰蓝星尘弹道曳光与微星芒命中反馈；③ 动态持枪（`ControlRotation.Pitch` 上半身俯仰联动 + Sprint/Hip/ADS 三态姿态与开火后坐 + 左手护木 Two-Bone IK）。
3. **并行协作提醒**：工作区中存在 Codex 正在构建的赛博城寨文件（`RawAssets/Environments/`、`Content/ZeroStrafe/CyberHub/`、`Lvl_CyberHub_S01`、`ZeroStrafeHubManager.*` 等），在 Codex 完工审核前请勿改动或误推其建模文件；dsh 当前暂停使用。

---

## HANDOFF: Codex

1. **当前派单（`C-ENV-01`）**：编写 `Scripts/blender/build_cyber_kit_a.py` 生成 Kit A 8 个模块化赛博建筑 FBX（`RawAssets/Environments/CyberHub/KitA/`），严格遵守 `4m/8m` 水平模数、`6.0m` 层高、`Floor/Catwalk` 顶面 `Z=0`、其余底面 `Z=0`、同源分块 `UCX_` 碰撞体（禁止封死门洞/锯齿坡道）与 6 个标准材质槽白名单。
2. **质量门禁**：产出一张含单件展示与 2 层试拼的预览图 `preview_kit_a.png`，运行 `Scripts/tests/check_cyber_kit.py`（若已就绪）及内置自检，汇报写入 `docs/REPORT.md` 的 `REPORT from Codex` 区域。
3. **协作红线**：不把场景布局写死、不改动现有 `Lvl_MVPArena` 或核心玩法代码；仅编辑 `docs/REPORT.md` 自身区域。

---

## HANDOFF: dsh

1. **当前状态（暂停使用）**：经用户确认，当前阶段暂不启用 dsh，原定测试/校验脚本任务（含 `S6`）暂由 Antigravity 接管。
2. **历史状态**：`S1`–`S5` 已全部归档；`edge-tts` 未装入全局 Python，重跑 `generate_tts_vo.py` 需指定 `--edge-tts`。
3. **协作红线**：如后续重启使用，仅可编辑 `docs/REPORT.md` 的 `REPORT from dsh` 区域。
