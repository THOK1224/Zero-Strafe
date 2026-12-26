# docs/HANDOFF.md — 各代理跨会话交接（仅 Antigravity 维护，每代理最多最近 3 条）

> 规则：本文件仅由主代理 Antigravity 更新，每代理分区最多保留最近 3 条核心要点；完整历史见 [docs/LOG.md](LOG.md)。

---

## HANDOFF: Antigravity

1. **当前进度**：MVP（`Lvl_MVPArena`）已 100% 自动化装配就绪（原生 `UZeroStrafeLilyAnimInstance` + `WeaponSocket` + 14 头发/20 裙摆 `KawaiiPhysics` 链，NullRHI 全绿），待用户测试反馈；下一阶段 **V0.3（开放可扩展赛博立体城寨 `Sector-01` + 轻大世界探索）** 已写入 `docs/SPEC.md` 第 5 节并同步 `README.md`/`docs/RUNBOOK.md`。
2. **当前派单与分工变化**：dsh 暂时停用，其校验脚本工作（原 `S6`：`Scripts/tests/check_cyber_kit.py`）由 Antigravity 接管；Codex 当前派单 `C-ENV-01`（Step 1：Kit A 8 个 4m/6m 模数赛博建筑模块 + 分块 `UCX_` 碰撞 + 6 共享材质槽）。
3. **下一步**：获用户授权后编写 `Scripts/tests/check_cyber_kit.py`，待 Codex 交付 Kit A 后跑门禁、审预览图，并导进 UE5 建 6 套共享材质拼 2 层测试街区验收；通过后再派单 Step 2（Kit B 地标与四向扩展门）。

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
