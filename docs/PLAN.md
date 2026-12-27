# docs/PLAN.md — 当前任务派单（仅 Antigravity 维护，每代理最多最近 3 条）

> 更新时间：2026-12-27 | 当前路线：**MVP（V0.1–V0.2）、`A-POLISH-01`（动作/星尘弹道/动态持枪/无敌模式）与 V0.3 开放赛博立体城寨（`Lvl_CyberHub_S01` Step 1–4）已全部验收归档并同步至 `origin/main`**（6/6 UE 自动化回归全绿）。**dsh 已重新恢复可用**，下一阶段由新会话负责制定细节优化规划并分派三方任务。

---

## PLAN to Antigravity

### 1. 下一阶段细节优化规划（由新规划会话接手）
- 结合用户真机 GPU 试玩反馈（`Lvl_MVPArena` 动作/星尘弹道/射击对准体验 + `Lvl_CyberHub_S01` 立体城寨跑图/视觉氛围/探索循环）与 `RawAssets/Environments/CyberHub/preview_*.png` 目检结果，梳理优先级明确的细节打磨清单并分别派单给 Antigravity、Codex 与 dsh。
- 重点候选评估方向：
  - 赛博场景视觉与光影细节（材质质感、霓虹层次、空地块/地标装饰、全息广告图、VO 实机听感与 1080p 帧率实测）。
  - 动作、星尘弹道与持枪观感微调，以及 `CyberHub` 实机碰撞/NavMesh 边角手感。
  - 启动日志中测试前 `LogAutomationTest: Error: Condition failed` 的根因排查与清理。

---

## PLAN to Codex

### 1. 待命（V0.3 Step 1–4 已验收归档）
- `C-ENV-01` 及 V0.3 赛博城寨 Step 1–4（Kit A/B、`Lvl_CyberHub_S01`、`ZeroStrafeHubManager`、6/6 回归）均已审核入档并同步远端；等待新规划会话下发下一轮细节优化任务。

---

## PLAN to dsh

### 1. 已恢复可用（待命）
- dsh 现已重新启用，等待新规划会话下发自动化校验、测试门禁或批量资源脚本任务（例如为 Kit B 扩展 `check_cyber_kit.py` 门禁校验、性能/日志自动化采集脚本等）。

---

## PLAN to User

1. **开启新规划会话**：将本次生成的交接文档提供给新会话，结合你实机试玩 `Lvl_MVPArena` 与 `Lvl_CyberHub_S01` 的观感与手感反馈，共同拍板下一阶段细节优化清单与分工（Antigravity / Codex / dsh）。
