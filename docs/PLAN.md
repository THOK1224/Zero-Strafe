# docs/PLAN.md — 当前任务派单（仅 Antigravity 维护，每代理最多最近 3 条）

> 更新时间：2026-12-27 | 当前路线：**MVP 已达“点击就玩”可测试状态**（保留 `Lvl_MVPArena` 不动）；新阶段 **V0.3（开放可扩展赛博立体城寨 `Sector-01` + 轻大世界探索）** 已定案写入 [docs/SPEC.md](SPEC.md)，当前推进 Step 1。**注：dsh 暂时停用，其测试/校验脚本工作暂由 Antigravity 统一接管。**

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

1. **接管原 `S6`：编写赛博套件门禁校验脚本（`Scripts/tests/check_cyber_kit.py`）**：待用户授权动手后编写 Blender 5.3 headless 校验脚本（检查 8 个 FBX 存在性、主网格 + 分块 `UCX_` 碰撞体及 `WallArch` 门洞 `(0,0,2.0)` 净空通畅、尺寸与 Z 对齐、6 材质槽白名单、UV 与 `300–8,000` 面数，并做正/负向验证）。
2. **审核 `C-ENV-01` 并执行 Step 1 入库验图**：待 Codex 完工汇报后运行 `check_cyber_kit.py` 并目视审查 `preview_kit_a.png`，随后编写 UE Python 导入与 6 套共享赛博材质脚本，拼出最小 2 层测试街区供用户实机跑跳验收；通过后再派单 Step 2（Kit B）。
3. **跟进用户当前 MVP 测试反馈**：按用户实机测试发现的握枪、物理、光照或场景问题修复细节；确认满意后按指令执行 `main` 分支提交与推送。

---

## PLAN to User

1. **继续测试当前 MVP**：双击 `ZeroStrafe.uproject` → Play（PIE）体验现有版本，记录遇到的画面、握枪、物理或场景 bug 发给 Antigravity。
2. **启动 Codex 并等待 Step 1 验收**：让 Codex 按 `PLAN to Codex` 执行 `C-ENV-01`；完成后由 Antigravity 跑门禁校验、导入 UE5 拼 2 层测试街区供你目视验收，确认满意后再启动 Step 2（地标与四向扩展门 Kit B）。

---

## PLAN to dsh

1. **暂停使用（待命）**：当前周期暂不启用 dsh，原定测试与校验脚本任务（含 `S6`）暂由 Antigravity 接管；后续如需重新启用再另行派单。
