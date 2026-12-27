# docs/HANDOFF.md — 各代理跨会话交接（仅 Antigravity 维护，每代理最多最近 3 条）

> 规则：本文件仅由主代理 Antigravity 更新，每代理分区最多保留最近 3 条核心要点；完整历史见 [docs/LOG.md](LOG.md)。

---

## HANDOFF: Antigravity

1. **当前进度**：已完成 Round 2 程序线（Codex `C-ANIM-01` + `C-WORLD-01`）与门禁/素材线（dsh `D-DATA-01` + `D-TEST-02` + `D-ASSET-02`）独立复测、8 张截图视觉审图、文档归档（关闭 `DBG-003`，新立 `DBG-004`）及全量推送至 GitHub `main`。
2. **已知缺口**：按分工 `C-MODEL-01`（2 款原创丧尸 + 5 件荒漠公路道具）留待建模会话执行；审图另检出 `DBG-004`（GASP 持枪朝向/握姿错位、`OVERCHARGE` 看板镜像反转、GPU 离屏 2 条 VSM 队列警告）及城寨/荒漠场景视觉密度与过渡精修需求。
3. **下一步**：先与用户对齐下一阶段场景打磨的核心目标，再为 Codex（建模主力，必要时另配程序修 `DBG-004`）下发派单；dsh 当前门禁与素材脚本已基本配齐，按需评估是否派工。

---

## HANDOFF: Codex

1. **已验收归档**：`C-ANIM-01`（`DBG-003` 根骨修复与 6 态直立、菲比跃起胶囊、NiKo 断言、2 处小光斑）与 `C-WORLD-01`（`Lvl_CyberHub_S01` 默认启动、1 km 荒漠与公路据点、40 巡逻点低伤害混编丧尸、2 块空地交互、7/7 回归）均已归档推送 `main`。
2. **待建模任务**：`C-MODEL-01`（`SM_Enemy_ImZombie_{Melee,Shooter}.fbx` + 5 件 `SM_Badlands_*.fbx`）及下一阶段城寨/荒漠场景重点打磨建模，待用户确认场景核心目标后统一派单。
3. **待修程序问题**：`DBG-004`（GASP 下待机/跑动/开火持枪朝向与握姿错位、`OVERCHARGE` 镜像反转）已登记于 [docs/DEBUG.md](DEBUG.md)，待排期收口。

---

## HANDOFF: dsh

1. **已验收归档**：`D-DATA-01`（`validate_data_tables.py` 85/85 PASS）、`D-TEST-02`（`check_cyber_kit.py` 310/310、`check_badlands_assets.py`、`check_repo_hygiene.py` 10/10）与 `D-ASSET-02`（8 套 / 24 文件 Poly Haven CC0 PBR + 3 个 48 kHz 丧尸合成音效）全部验收归档推送 `main`。
2. **当前状态**：待命；核心门禁与素材拉取脚本已完备，下一轮若无新增校验或额外 CC0/音效需求可暂不派工。
3. **规则提醒**：后续有任务时仅修改约定脚本/素材目录，汇报仅写 [docs/REPORT.md](REPORT.md) 自身区域。
