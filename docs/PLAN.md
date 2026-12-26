# docs/PLAN.md — 当前任务派单（仅 Antigravity 维护，每代理最多最近 3 条）

> 更新时间：2026-12-27 | 当前路线：**MVP（含 `DBG-001` / `DBG-002` 修复）已同步至远端 `origin/main`**；当前两条并行主线：① Antigravity 执行 **`A-POLISH-01`**（人物移动手腿动作流畅化 + 星尘弹道特效 + 动态持枪优化）；② Codex 继续推进 **V0.3 赛博立体城寨建模**（暂不推送远端，完工后统一验收）。**注：dsh 暂时停用，其工作暂由 Antigravity 接管。**

---

## PLAN to Codex

### 1. `C-ENV-01`（Step 1）：Blender 程序化建模 — 赛博立体城寨通用套件 Kit A（8 个模块化 FBX）
- **目标**：构建不写死布局的标准化“乐高”赛博建筑底座，供后续无限拼接立体街区与外扩新区块；完成后跑通 `Scripts/tests/check_cyber_kit.py`（若未就绪则内置自检），并输出预览图。
- **脚本与输出路径**：
  - 生成脚本：`Scripts/blender/build_cyber_kit_a.py`（Blender 5.3 headless，`--background --factory-startup --offline-mode` 可复现）。
  - 导出目录：`RawAssets/Environments/CyberHub/KitA/`，产出 `cyber_kit_a.blend`、以下 **8 个独立 FBX**，以及一张 8 件排布+2 层试拼效果预览图 `preview_kit_a.png`（确认无穿模、有倒角和赛博工业结构层次）。
- **硬模数与坐标系规范（严禁把场景写死）**：
  - 水平模数 **`4m / 8m`**，标准层高 **`6.0m`**，单位米（Blender 1m = UE 100cm）。
  - **Z 轴对齐规则**：行走面类（`Floor`、`Catwalk`）的**顶面踏面严格落在 `Z=0.0`**（厚度向下延伸），其余立面与掩体资产的**底面严格落在 `Z=0.0`**，Pivot 统一在 `(0, 0, 0)`，确保 2 层（`Z=6.0m`）拼接零缝隙、零浮空。
  - **同源凸包碰撞体**：每个 FBX 必须包含由脚本同步生成的 `UCX_<AssetName>_01..N` 凸包网格；门洞/天桥/坡道必须分块构建凸包，**严禁用单个大盒子封死通行通道**。
  - **6 个全局共享材质槽白名单**（只允许使用下列精确槽名，便于 UE 统一换风格）：`M_Cyber_Concrete`、`M_Cyber_DarkMetal`、`M_Cyber_TrimPanel`、`M_Cyber_Glass`、`M_Cyber_EmissiveCyan`、`M_Cyber_EmissiveAmber`。
  - **质量与面数**：每件主网格 `300–8,000` 三角面（需有倒角、加强肋、管线/灯槽等硬表面工业细节，禁止裸方块），至少 1 套非空 UV，无反转法线；导出时不含灯光/相机/空物体。
- **8 个资产精确尺寸（公差 `<= 0.02 m`）**：
  1. `SM_Cyber_Floor_8x8.fbx`：`8.0(X) × 8.0(Y)`，顶面 `Z=0.0`，厚度 `Z ∈ [-0.40, 0.0]`（排水格栅 + 边界微弱灯槽）；1 块碰撞凸包。
  2. `SM_Cyber_Wall_8x6.fbx`：`8.0(X) × 0.50(Y) × 6.0(Z)`（`Z ∈ [0, 6.0]`，Y 居中），结构钢梁 + 斜切装甲板 + 细发光槽；1 块碰撞凸包。
  3. `SM_Cyber_WallArch_8x6.fbx`：`8.0(X) × 0.60(Y) × 6.0(Z)`（`Z ∈ [0, 6.0]`），中央净空门洞 **`4.0m 宽 × 4.5m 高`**；碰撞必须拆为左柱、右柱、顶部过梁 **3 块独立 `UCX_` 凸包**。
  4. `SM_Cyber_Pillar_1x6.fbx`：`1.2(X) × 1.2(Y) × 6.0(Z)`（`Z ∈ [0, 6.0]`），斜切承重柱 + 底座 + 纵向 `M_Cyber_EmissiveCyan` 灯槽；1 块碰撞凸包。
  5. `SM_Cyber_Catwalk_8x4.fbx`：`8.0(X) × 4.0(Y)`，踏面 `Z=0.0`，底桁架 `Z ∈ [-0.35, 0.0]`，`Y=±2.0` 两侧护栏高 `Z=+1.10m`，`X=±4.0` 两端贯通开放；碰撞拆为踏板 + 两侧护栏 **3 块 `UCX_` 凸包**。
  6. `SM_Cyber_Ramp_8x4x6.fbx`：`8.0(X) × 4.0(Y) × 6.0(Z)`，斜面从 `X=-4.0, Z=0.0` 平滑升至 `X=+4.0, Z=6.0`（坡度 `36.87°`，兼容 UE NavMesh），两侧带护栏；碰撞用**平滑斜面凸包**（禁止锯齿台阶碰撞）+ 两侧护栏。
  7. `SM_Cyber_Railing_4m.fbx`：`4.0(X) × 0.20(Y) × 1.15(Z)`（`Z ∈ [0, 1.15]`），金属立柱 + 暗色玻璃 + 顶部细灯条；1 块碰撞凸包。
  8. `SM_Cyber_Cover_Barrier_4m.fbx`：`4.0(X) × 0.60(Y) × 1.15(Z)`（`Z ∈ [0, 1.15]`），斜切战术半高掩体（适配越肩射击）+ 暖橙警示带；1 块碰撞凸包。
- **交付与汇报**：完成后做代码自查 + 运行校验脚本，将实测结果、面数表与预览图路径写入 `docs/REPORT.md` 的 `REPORT from Codex` 区域。

---

## PLAN to Antigravity

### 1. `A-POLISH-01`（高优）：人物动作流畅化 + 克制星尘弹道 + 动态持枪优化
- **背景**：`DBG-001/002` 修复后，实机 PIE 暴露出三项核心手感问题：① 前后左右移动僵硬像平移（当前 `ZeroStrafeLilyAnimInstance.cpp:458-468` 每帧单序列 0ms 硬切、无状态淡入淡出、步频未随地速缩放）；② 开火无子弹弹道显示；③ 持枪动作固定死板（无俯仰瞄准联动、无冲刺/腰射/开镜姿态区分、无左手护木 IK）。
- **子项 A — 移动与手腿动作流畅化**（`Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h/.cpp`，必要时调优 `IKRig_Lily`/`RTG_MannyToLily`）：
  1. 将单序列硬切升级为 **8 向/4 向相邻双序列连续加权混合**，以归一化周期相位（`NormalizedPhase ∈ [0, 1)`）统一驱动相邻方向序列，消除跨 `±22.5°` 方向边界时的跳帧与腿部劈叉。
  2. 增加 **状态间平滑过渡（Pose Crossfade，`0.12–0.18s`）**，覆盖 `Idle ↔ Walk/Jog ↔ Jump ↔ Dash`。
  3. 按实际地速动态缩放步频（`PlayRate = Clamp(GroundSpeed / RefSpeed, 0.65, 1.55)`），在 `0–150 cm/s` 区间做 `Idle ↔ Move` 渐入混合，并叠加轻微加减速躯干前倾/侧倾（Procedural Lean）；核查 `IKRig_Lily` 腿部 `D` 骨（`足D/ひざD/足首D`）与手臂链的步幅和摆臂自然度，消除滑冰平移感。
- **子项 B — 轻量克制星尘弹道特效**（`Source/ZeroStrafe/ZeroStrafeCharacter.cpp` + 轻量曳光/星芒模块）：
  1. 在 `Fire()` / `OnShot` 出膛时从 `Muzzle` 到 `Hit.ImpactPoint` 生成高速细长**冰蓝/浅青半透明曳光光丝**（飞行约 `0.06–0.09s`、快速拖尾消散，呼应“达妮娅星盘水晶龙”步枪色调）。
  2. 沿弹道附带少量克制微型星点（`3–6` 颗淡金白/冰蓝小星芒，寿命 `0.15–0.25s` 迅速衰减，不挡准星、不拉爆全屏 Bloom），命中点闪现微型星花（爆头略偏淡金），采用对象池或轻量复用方案，保证 `-NullRHI` 测试零报错、零 GC 卡顿。
- **子项 C — 动态持枪姿态与左手护木贴合**（`Source/ZeroStrafeLilyAnimInstance.h/.cpp` + `ZeroStrafeCharacter.cpp`）：
  1. **俯仰瞄准联动（Aim Pitch）**：读取 `ControlRotation.Pitch`（限幅 `[-60°, +60°]`），按权重分配到 `上半身`、`上半身2`、`上半身1` 与 `頭`（或驱动重定向 AimOffset），抬头/低头时上半身与枪口自然随准星上下联动。
  2. **三态持枪区分与微动反馈**：区分 **Sprint（低枪口斜持 Low-Ready）**、**Hip（腰射呼吸起伏与移动微摆）**、**ADS（右键收紧肩肘、降低晃动）**；开火叠加短促可控的枪身/手腕后坐回弹（后退 `1.5–2.5 cm` + 轻上扬，`~0.1s` 平滑回位，检视与 `RifleRest` 断言保持兼容）。
  3. **左手护木 Two-Bone IK**：标定 `SM_HeroRifle` 护木握持点，在非换弹、非冲刺时对左臂（`腕_L → ひじ_L → 手首_L`）执行轻量 IK 贴合，消除左手悬空或穿枪。
- **验收标准**：`build_and_check.ps1` 编译通过；UE NullRHI `ZeroStrafe.Arena.Playthrough`（含 `WeaponSocket` 与 `RifleRest` 断言）与 `ZeroStrafe.Combat.Rules` 全 `Success`；汇报写至 `docs/REPORT.md` 的 `REPORT from Antigravity` 区域。

### 2. 审核 Codex 赛博场景建模并入库验收
- 待 Codex 完成当前赛博建模全部收尾并汇报后，统一复核 `check_cyber_kit.py`、预览图、UE 拼装效果与 `ZeroStrafeHubManager` 编译回归，验收通过后再同步推送至远端。

---

## PLAN to User

1. **派发或授权执行 `A-POLISH-01`**：让 Antigravity 按 `PLAN to Antigravity` 实施动作流畅化、星尘弹道与动态持枪优化；完成后在 GPU PIE 实机验收手感。
2. **等待 Codex 建模收尾**：Codex 建模完成后，通知 Antigravity 统一审核并同步至远端。

---

## PLAN to dsh

1. **暂停使用（待命）**：当前周期暂不启用 dsh，原定测试与校验脚本任务（含 `S6`）暂由 Antigravity 接管；后续如需重新启用再另行派单。
