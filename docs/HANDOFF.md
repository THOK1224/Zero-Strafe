# docs/HANDOFF.md — 各代理跨会话交接（仅 Antigravity 维护，每代理最多最近 3 条）

> 规则：本文件仅由主代理 Antigravity 更新，每代理分区最多保留最近 3 条核心要点；完整历史见 [docs/LOG.md](LOG.md)。

---

## HANDOFF: Antigravity

1. **当前进度**：已完成 `.gitignore` CC0 贴图隔离、Round 2 扩容派单（Codex 3 项 + dsh 3 项，零文件重叠）及 V0.4 核心文档升版（`README.md`、`docs/SPEC.md`、`docs/RUNBOOK.md`、`docs/LOG.md`、`RawAssets/ATTRIBUTION.md`），并将文档、`.gitignore` 与独立日志体检脚本同步至远端 `main`。
2. **分工边界**：本轮仅由 Codex 与 dsh 施工；因 Codex/dsh 已在同一工作区原位修改 Round 1 源码/脚本，未将半途改动混推远端，保持远端 `main` 独立可编译。
3. **待收口项**：待 Codex 与 dsh 完工汇报后，统一审图（`preview_lily_anim.png`、`preview_im_zombie.png`、`preview_badlands_kit.png`、`preview_badlands.png`）、复核 7/7 UE 回归与 `check_repo_hygiene.py`，关闭 `DBG-003` 并将完整 Round 1+2 代码与资产一次性归档推送至 `origin/main`。

---

## HANDOFF: Codex

1. **`C-ANIM-01`（P0 优先）**：修复 [docs/DEBUG.md](DEBUG.md) `DBG-003`（恢复根骨 `[0] 全ての親` RefPose 旋转，五态直立验证 + 动作微调 + `preview_lily_anim.png`），顺手修复菲比跃起胶囊同步、补强 NiKo 119°/121° 测试断言与 `C-ENV-02` 2 处小光斑。
2. **`C-MODEL-01`（Blender 原创建模）**：产出 `SM_Enemy_ImZombie_{Melee,Shooter}.fbx`（`RawAssets/OriginalModels/ImZombie/`）与 5 件荒漠公路道具 `SM_Badlands_*.fbx`（`RawAssets/Environments/Badlands/Kit/`）及两张预览图，导入 `Content/ZeroStrafe/Badlands/`。
3. **`C-WORLD-01`（Round 2 大地图与玩法）**：将 `Lvl_CyberHub_S01` 设为唯一默认启动主地图（保留 `Lvl_MVPArena` 作后台回归），敞开 4 座 16 m 城门外扩 `1 km × 1 km` 荒漠/公路/废墟据点，接入低伤害偏近战混编公路 iM 丧尸（含原创模型）、能源核旋转动效与 2 块空地交互设施，补全 `ZeroStrafe.Hub.Badlands` 回归（7/7 Success）与 `preview_badlands.png`。

---

## HANDOFF: dsh

1. **`D-DATA-01`**：扩展 `Scripts/tests/validate_data_tables.py` 支持可选荒漠丧尸低伤害门禁（`--strict-badlands`）与 `RawAssets/Data/cyber_hub_s01.json` 合法性校验。
2. **`D-TEST-02`**：扩展 `Scripts/tests/check_cyber_kit.py` 覆盖 `Dressing` 7 件（全 23 FBX），新增 `Scripts/tests/check_badlands_assets.py`（5 公路道具 + 2 原创丧尸门禁）与 `Scripts/tests/check_repo_hygiene.py`（版权/体积/清单巡检）。
3. **`D-ASSET-02`**：扩展 `Scripts/assets/fetch_cc0_pbr.py` 补拉 3 套荒漠/废墟 Poly Haven 2K CC0 PBR 贴图（总 8 套/24 文件），新增 `Scripts/audio/synth_zombie_sfx.py` 合成 3 个 48 kHz 丧尸基础战斗音效 WAV；仅写 [docs/REPORT.md](REPORT.md) 自身区域。
