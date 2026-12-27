# DEBUG.md — Project: Zero-Strafe 故障排查记录

本文件专门用于记录项目内的故障排查过程、实测证据、根因定位与修复建议，由主代理 Antigravity 统一维护。

## 记录约定

- 每条故障使用递增编号（`DBG-001`、`DBG-002`……），状态分为 `待确认修复`、`修复中`、`已验证关闭`。
- 所有根因结论均须附带实测命令、日志原文或资产属性数据，不记录未经验证的猜测。
- 修复落地并通过回归测试后，在本文件更新对应条目状态与验证结果，同时按 `AGENTS.md` 规范归档至 `docs/LOG.md`。

## 故障总览

| 编号 | 日期 | 地图 / 模块 | 摘要 | 严重度 | 状态 |
|---|---|---|---|---|---|
| DBG-001 | 2026-12-27 | `Lvl_MVPArena` / `SK_Lily` / `SM_HeroRifle` / `ZeroStrafeLilyAnimInstance` | PIE 严重穿模：静止时角色缩为 1.4 cm 隐身、移动时步枪放大 100 倍吞没相机、下半身浮空 4.5 m、受击/开火时上半身坍缩、角色材质全部退回棋盘格 | P0（阻断） | 已验证关闭 |
| DBG-002 | 2026-12-27 | `Lvl_MVPArena` / 光照与后处理 | PIE 阴影面积过大且暗部死黑：10 m 围墙配 14° 低太阳角遮蔽 ≥46% 地面（含出生点），曝光下限锁死 +0.65 EV100 导致阴影区欠曝压黑 | P0（阻断） | 已验证关闭 |
| DBG-003 | 2026-12-27 | `ZeroStrafeLilyAnimInstance` / GASP 运行时重定向 | GPU 实机 PIE 中主角 Lily 整具身体前倾约 90° 水平趴在地面：`EvaluateGaspRetargetedPose()` 将根骨 `[0] 全ての親` 的 `(90.56°, 0, 0)` RefPose 旋转覆写为 `FQuat::Identity` | P0（阻断） | 已验证关闭 |
| DBG-004 | 2026-12-27 | `ZeroStrafeLilyAnimInstance` / `WeaponSocket` / GASP 持枪 | GASP 恢复直立后，持枪握姿与枪械朝向异常：待机步枪横架胸前、跑动枪口旋转 90°–120° 指地、开火未抵肩且双手偏离握把/护木；另检出 `OVERCHARGE` 全息字样镜像反转与 GPU 离屏日志 2 条 VSM 非 Nanite 队列溢出警告 | P1（高优） | 待确认修复 |

---

## DBG-001：PIE 严重穿模与角色/武器缩放异常

- **发现日期**：2026-12-27
- **状态**：已验证关闭（2026-12-27：NullRHI PIE 39/39 校验 + `ZeroStrafe.Arena.Playthrough` / `ZeroStrafe.Combat.Rules` 全通 + 用户真机 GPU PIE 实测确认已解决，已归档至 `docs/LOG.md`）
- **涉及文件与资产**：
  - `Scripts/blender/prepare_lily_pmx.py`
  - `Scripts/ue/import_v02_assets.py`
  - `Scripts/ue/setup_v02_rig_and_arena.py`
  - `Scripts/ue/finalize_mvp_setup.py`
  - `Source/ZeroStrafe/ZeroStrafeCharacter.cpp`
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp`
  - `/Game/ZeroStrafe/Characters/Lily/SK_Lily`、`/Game/ZeroStrafe/Characters/Rigs/IKRig_Lily`、`/Game/ZeroStrafe/Characters/Rigs/RTG_MannyToLily`、`/Game/ZeroStrafe/Characters/Lily/Anims/Lily_*`

### 1. 现象（对照用户 PIE 截图）

1. **截图 1（`DEFEAT`，`WAVE 1 ALIVE 8`，`9.7s`）**：主角 Lily 消失不见，左下方地面只剩一把半截插入地板的步枪 `SM_HeroRifle`。
2. **截图 2（`ALIVE`，`WAVE 1 ALIVE 4`，`2.3s`，`HP 100`，`32 / 256`）**：左上角约 70% 视口被一块高亮泛青白光的巨型斜向几何体遮挡，左下方出现深蓝色阶梯块状穿模，斜边正下方露出一条深色褶皱裙摆，地面呈深色棋盘格。

### 2. 根因定位（共 6 项，均已实测证实）

#### 根因 A1（主因 / P0）：`SK_Lily_Armature` 的 100× RefPose 缩放与 `ForceRootLock=REF_POSE` 冲突

- **源头**：`Scripts/blender/prepare_lily_pmx.py:163` 将 Blender 骨架命名为 `SK_Lily_Armature`（而非 UE5 FBX 导入器会自动剥离的 `Armature`）。UE5 导入 `SK_Lily.fbx` 时保留了 `[0] SK_Lily_Armature` 作为根骨，并在 `RefPose` 中赋予 `LocS=(100.0, 100.0, 100.0)`（米转厘米缩放），其下 1,032 根子骨的局部平移仍为米制数值（`~0.01×`）。
- **重定向分裂**：`Scripts/ue/finalize_mvp_setup.py:73` 调用 `IKRetargetBatchOperation.duplicate_and_retarget` 后，全部 `Lily_*` 动画轨道里的 `SK_Lily_Armature` 都被烘焙成了 `LocS=(1.0, 1.0, 1.0)`，但各动画分别继承了 Manny 源动画不同的 `EnableRootMotion` / `ForceRootLock` 标记：
  - **6 个未锁根动画（`ForceRootLock=False`）**：`Lily_MF_Rifle_Idle_ADS`、`Lily_MM_Dash`、`Lily_MM_Death_Front_01`、`Lily_MM_Rifle_Fire`、`Lily_MM_Rifle_Reload`、`Lily_MM_HitReact_Front_Med_01`。播放时 `SK_Lily_Armature` 使用轨道缩放 `CS_S=(1.0, 1.0, 1.0)`，由于蒙皮矩阵按绑定姿态 `100×` 逆变换求解，整个人体缩小为 `1/100`（头顶高仅 `1.42 cm`）贴在地面。
  - **13 个锁根动画（`EnableRootMotion=True`, `ForceRootLock=True`, `RootMotionRootLock=REF_POSE`）**：全部 8 向 `Lily_MF_Rifle_Jog_*`、4 向 `Lily_MF_Rifle_Walk_*` 及 `Lily_MM_Rifle_Jump_Fall_Loop`。一旦按下移动键或跳跃，引擎强制用 `RefPose` 覆盖根骨，`SK_Lily_Armature` 立刻跳回 `CS_S=(100.0, 100.0, 100.0)`。
- **步枪 100× 膨胀吞没相机**：`Source/ZeroStrafe/ZeroStrafeCharacter.cpp:59-67` 在 `BeginPlay()` 期间（此时播放 `Idle_ADS`，`WeaponSocket` 缩放为 `1.0`）将 `Rifle` 挂载到 `WeaponSocket` 并调用 `SetWorldScale3D(1)`，写定了 `Rifle->RelativeScale3D=(1, 1, 1)`。当玩家移动切换至 `Jog_*` 时：
  1. Lily 上半身与裙摆跳回正常身高（`頭 Z=143.32 cm`，`スカート_0_0 Z=111.60 cm`），对应截图 2 中下方可见的深色褶皱裙摆。
  2. `手首_R` 与 `WeaponSocket` 同步继承 `CS_S=(100, 100, 100)`，插槽局部偏移 `(-0.06, -4.84, -1.25)` 被放大 100 倍（飞离手部约 500 cm）。
  3. 原始尺寸 `90.18 × 12.15 × 41.55 cm` 的 `SM_HeroRifle` 被放大到 **`90.18 m × 12.15 m × 41.55 m`（包围球半径 `4542.6 cm`）**，相机直接落入步枪包围盒内部（实测 `Camera INSIDE Rifle AABB = True`）。截图 2 左上角的青白强自发光斜面即放大 100 倍的 `M_Rifle_IceBlue` + `M_Rifle_EmissiveCore`，左下角的深蓝阶梯块即放大 100 倍的 `M_Rifle_DarkMetal`。
  4. 玩家死亡（截图 1）切回 `Lily_MM_Death_Front_01`（`ForceRootLock=False`），`SK_Lily_Armature` 缩回 `1.0`，角色缩成 `1.26 cm` 消失，步枪恢复 `1.0` 尺寸跌落地面（`W_T Z=0.69 cm`，半截埋在地板下）。

#### 根因 A2（主因 / P0）：`IKRig_Lily` 重定向根骨错误且 `RTG_MannyToLily` 重复叠加双套 Op

- **骨骼层级错误**：实测 `SK_Lily.fbx` 与 UE5 骨骼树显示，`腰` 下有 4 个平级子骨 `['下半身', '上半身', '_dummy_腰キャンセル_L', '_dummy_腰キャンセル_R']`，即 **`下半身` 与 `上半身` 是兄弟关系，而非父子关系**。
- `Scripts/ue/setup_v02_rig_and_arena.py:224` 将 `IKRig_Lily` 的 `retarget_root` 设为 `下半身`。重定向时 `PelvisMotion` 仅驱动 `下半身` 及其腿部子骨，导致下半身脱离上半身。在 `Jog_Fwd` 正常身高下实测：`腰 Z=100.08 cm`、`上半身 Z=103.75 cm`、`頭 Z=143.32 cm`，而 `下半身 Z=452.49 cm`、`足D_L Z=444.33 cm`、`足首D_L Z=384.57 cm`，整条下半身浮空高出头顶 3 米以上，腰胯蒙皮严重撕裂。
- **Op 重复叠加**：`Scripts/ue/setup_v02_rig_and_arena.py:276` 重复运行 `add_default_ops()` 未清理既有 Op，导致 `RTG_MannyToLily` 残留 **9 个 Op**（`PelvisMotion`、`FKChains`、`RunIKRig`、`RootMotion` 各重复两份）。同时 `RootMotionOp`（`CopyFromSourceRoot`）把 Manny 的厘米级位移直接拷贝到未缩放根骨上。

#### 根因 A3（主因 / P0）：增量动画（Additive）被按绝对姿态线性插值，开火/受击时上半身与步枪坍缩

- 实测动画资产属性：
  - `Lily_MM_Rifle_Fire`：`AdditiveAnimType = AAT_ROTATION_OFFSET_MESH_SPACE`
  - `Lily_MM_HitReact_Front_Med_01`：`AdditiveAnimType = AAT_LOCAL_SPACE_BASE`
- 在 UE5 中，增量动画未变化骨骼的局部平移与缩放增量均为 `(0, 0, 0)`。但 `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp:412-431` 直接调用 `ActionSeq->GetAnimationPose(...)`，并对 `UpperBodyMask`（`上半身` 及其 957 根子骨）执行 `FMath::Lerp(Dst.Scale3D, Src.Scale3D, ActionAlpha)` 与平移插值。
- 结果：每当受击（`HitReact` 峰值权重 `0.75`）或开火（`Fire` 峰值权重 `0.85`），`上半身` 以下每层骨骼的局部缩放都会乘以 `(1 - ActionAlpha)` 并沿骨骼链指数连乘。实测 `Jog_Fwd + HitReact` 下：`腰 CS_S=100` → `上半身=25.0` → `スカート_0_0=6.25` → `頭=0.10` → `手首_R=0.00`、`Rifle Wld S=(0.00, 0.00, 0.00)`，上半身与步枪瞬间缩成零点；且开局 `iM` 敌人立刻命中玩家（`Saved/Logs/ZeroStrafe.log` 显示开局 8.5 秒内玩家阵亡）会频繁触发该坍缩。

#### 根因 A4（P1）：角色与油桶母材质缺少 Usage Flag，`MI_Alpha1` 误设为 Opaque

- `Scripts/ue/import_v02_assets.py:206-311` 在 `-NullRHI` 下创建 `M_Anime_ToonLit_2S`、`M_Anime_Unlit_Masked`、`M_Anime_Unlit_Master`、`M_Anime_Unlit_Trans` 时，均未设置 `bUsedWithSkeletalMesh=True` 与 `bUsedWithMorphTargets=True`。
- `Saved/Logs/ZeroStrafe.log:2909-3010`（及每次重启 PIE）对全部 34/34 个 `MI_Lily_*` 槽位输出：
  `LogMaterial: Warning: Material /Game/ZeroStrafe/Materials/Lily/MI_Lily_XX... missing usage flag SkeletalMesh! Default Material will be used in game.`
  导致 Lily 在 PIE 中全部退回引擎默认棋盘格材质 `WorldGridMaterial`。
- `MI_Lily_29_MI_Alpha1`（5,856 面，覆盖 `0.69×0.68×1.30 m`）与 `MI_Lily_28_MI_boli1` 未命中预设正则，回退为不透明材质 `M_Anime_ToonLit_2S`（`BLEND_OPAQUE`），透明贴片变成实心大面片；面部 14 槽也未在网格 Section 上关闭 `CastShadow`。
- `Scripts/ue/import_v02_assets.py:463` 创建的 `M_Barrel_HazardRed` 缺少 `bUsedWithNanite=True`，在 Nanite 网格 `SM_Ind_Fac_Container_Drum_Metal_Worn_02` 上触发 `Saved/Logs/ZeroStrafe.log:3012` 告警：
  `LogMaterial: Warning: Material /Game/ZeroStrafe/Materials/Props/M_Barrel_HazardRed.M_Barrel_HazardRed missing usage flag Nanite! Default Material will be used in game.`

#### 根因 A5（P1）：`WeaponSocket` 基于错误 1× 姿态反算、`KawaiiPhysics` 缺身体碰撞体且轴向不匹配

- `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp:657-743` 的 `EnsureWeaponSocketFromAnim` 基于 `1×` 缩放的 `Lily_MF_Rifle_Idle_ADS` 反算出 `RelativeLocation=(-0.06, -4.84, -1.25)`；修复 `SK_Lily` 100× 缩放与 `IKRig_Lily` 后必须重新生成该插槽。
- `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp:35-61` 配置的 `HairPhysicsNode`（14 链）与 `SkirtPhysicsNode`（20 链）未配置任何 `SphericalLimits`、`CapsuleLimits` 或 `PlanarLimits` 碰撞体，尺度恢复后裙摆与头发会直接穿插腿部与躯干；此外 `BoneForwardAxis` 使用默认值 `X_Positive`，而 `Scripts/blender/prepare_lily_pmx.py:203` 导出时为 `primary_bone_axis="Y"`。

#### 根因 A6（P1）：战区视觉静态网格缺失材质且存在极端非均匀缩放

- 实测 `Lvl_MVPArena` 场景静态网格：
  - `SM_Ind_Unf_FloorPlane_01`（100 块地面）与 `SM_Ind_Unf_FloorPlane_02`（`V02_OverpassDeck`、`V02_BossPlaza`）唯一材质为 `/Engine/EngineMaterials/WorldGridMaterial`（即截图 2 地面可见棋盘格）。
  - `SM_Ind_Unf_Pillar_01`（桥墩与加油站立柱）材质为 `NONE`。
  - `SM_Ind_Unf_Wall_01`（40 段围墙及 `V02_C_Mid_W`、`V02_C_North_L`）仍使用占位材质 `M_Basic`，未绑定 `/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/` 中已有的 20 个混凝土/碎石 `MI_*`。
- `Scripts/ue/setup_v02_rig_and_arena.py:352-475` 的 `_fit_visual_over_box` 将单体素材硬拉伸适配灰盒尺寸，造成多处极端非均匀缩放：`V02_GasCanopy` `(6.85, 52.97, 1.59)`、`V02_C_South_M` `(12.54, 6.09, 6.82)`、`V02_C_Mid_W` `(1.50, 12.00, 0.65)`、`V02_C_Mid_E` `(11.28, 7.61, 6.57)`。

### 3. 实测证据摘要

只读探查方式：使用 UE 5.9 `UnrealEditor-Cmd.exe -NullRHI` 执行只读脚本检查资产属性、动画轨道与 PIE 运行时骨骼/组件包围盒（开启内存态 `ALWAYS_TICK_POSE_AND_REFRESH_BONES`，未保存任何改动），并结合 Blender 5.3 无头检查 `SK_Lily.fbx` 与用户真机日志 `Saved/Logs/ZeroStrafe.log`。

| 运行态（PIE 实测） | `SK_Lily_Armature CS_S` | `頭 CS_T (cm)` | `下半身 CS_T (cm)` | `手首_R CS_S` | `Rifle Wld S` | `Rifle Bounds 半径 (cm)` | `Camera INSIDE Rifle AABB` |
|---|---|---|---|---|---|---|---|
| `Idle_ADS`（未受击） | `(1, 1, 1)` | `(-0.04, 0.07, 1.42)` | `(0.15, -0.12, 4.73)` | `(1, 1, 1)` | `(1, 1, 1)` | `45.4` | `False` |
| `Jog_Fwd`（未受击） | `(100, 100, 100)` | `(0.17, 12.83, 143.32)` | `(-8.08, -53.31, 452.49)` | `(100, 100, 100)` | `(100, 100, 100)` | `4542.6` | **`True`** |
| `Jog_Fwd + HitReact`（受击 5 伤害） | `(100, 100, 100)` | `(0.12, -0.90, 104.48)` | `(-4.28, -52.83, 444.44)` | `(0.09, 0.09, 0.09)`（峰值 `0.00`） | `(0.09, 0.09, 0.09)`（峰值 `0.00`） | `3.9`（峰值 `0.0`） | `False` |
| `DEFEAT`（`Death_Front_01`） | `(1, 1, 1)` | `(-0.13, -0.56, 1.26)` | `(-0.26, -2.41, 4.40)` | `(1, 1, 1)` | `(1, 1, 1)` | `45.4`（`W_T Z=0.69`） | `False` |

### 4. 修复建议（按优先级，待用户确认后施工）

1. **P0 — 根除 100× 根骨缩放并修复骨架层级（Blender 重新导出 + UE 重新导入）**：
   - 修改 `Scripts/blender/prepare_lily_pmx.py`：导出前在 Blender 中按厘米尺度应用骨架与网格缩放（或将骨架对象命名为 `Armature` 并使导出的 UE `RefPose` 全部骨骼缩放恒为 `(1.0, 1.0, 1.0)`、身高 ~165 cm）；同时清理冗余空根骨或确保 `腰` 作为统一骨盆根控制 `上半身` 与 `下半身`。
   - 重新导入 `/Game/ZeroStrafe/Characters/Lily/SK_Lily`。
2. **P0 — 修复 `IKRig_Lily` 与 `RTG_MannyToLily` 并重新批量重定向**：
   - 修改 `Scripts/ue/setup_v02_rig_and_arena.py`：将 `IKRig_Lily` 的 `retarget_root` 改为 `腰`（同时支配 `上半身` 与 `下半身`），并在配置 `RTG_MannyToLily` 前清空既有 Op 列表消除重复 Op；关闭非必要的根运动位移拷贝或统一所有移动动画的 `ForceRootLock` 策略。
   - 重新运行 `Scripts/ue/finalize_mvp_setup.py` 覆盖重建 23 条 `Lily_*` 动画与 `WeaponSocket`。
3. **P0 — 修复 `ZeroStrafeLilyAnimInstance.cpp` 上半身动作叠加**：
   - 区分处理 `Additive` 动画（`Lily_MM_Rifle_Fire`、`Lily_MM_HitReact_Front_Med_01`）与绝对姿态动画（`Lily_MM_Rifle_Reload`）：增量动画须走 `FAnimationRuntime::AccumulateLocalSpaceAdditivePose` / `AccumulateMeshSpaceRotationAdditiveToLocalPose`，或将局部缩放固定保持基础姿态的 `Dst.GetScale3D()` 而不向 `(0,0,0)` 插值。
4. **P1 — 修复母材质 Usage Flag、透明槽位与 `KawaiiPhysics` 碰撞体**：
   - 在 `Scripts/ue/import_v02_assets.py` 中为所有 `M_Anime_*` 开启 `bUsedWithSkeletalMesh=True`、`bUsedWithMorphTargets=True`，为 `M_Barrel_HazardRed` 开启 `bUsedWithNanite=True`；将 `MI_Alpha1` / `MI_boli1` 改配 `Masked` / `Translucent`；关闭面部 14 槽投影。
   - 在 `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp` 为 `SkirtPhysicsNode` 添加大腿/骨盆 `CapsuleLimits`、为 `HairPhysicsNode` 添加头/颈/胸 `SphericalLimits`，并将 `BoneForwardAxis` 校正为与骨架一致的轴向。
5. **P1 — 补齐场景缺失材质并收敛异常缩放**：
   - 为 `SM_Ind_Unf_FloorPlane_01/02`、`SM_Ind_Unf_Wall_01`、`SM_Ind_Unf_Pillar_01` 绑定 `Scene_UnfinishedBuilding` 包内 Megascans 混凝土材质实例，避免再回退 `WorldGridMaterial` 与 `NONE`；用多块拼装替代 `V02_GasCanopy` 等超比例拉伸。

---

## DBG-002：PIE 阴影面积过大且暗部死黑

- **发现日期**：2026-12-27
- **状态**：已验证关闭（2026-12-27：墙影覆盖率从 46.0% 降至 10.2%、`P_Spawn` 脱离墙影，用户真机 GPU PIE 实测确认已解决，已归档至 `docs/LOG.md`）
- **涉及文件与资产**：
  - `Config/DefaultEngine.ini`
  - `RawAssets/Data/v02_arena_skinning.json`
  - `Scripts/ue/setup_v02_rig_and_arena.py`
  - `/Game/ZeroStrafe/Maps/Lvl_MVPArena`

### 1. 现象（对照用户 PIE 截图）

两张 PIE 截图中，玩家出生区及中前景几乎全黑，只能看到远处的废墟堆、阶梯与油桶被低角度暖光擦亮；背景墙与地面之间存在一条斜穿战区的硬阴影边界，阴影内部几乎丢失全部材质与掩体轮廓细节。

### 2. 根因定位（共 4 项，均已实测证实）

#### 根因 B1（主因 / P0）：10 m 封闭高围墙叠加 14° 超低太阳仰角，遮蔽近半战区地面

- 实测 `Lvl_MVPArena` 场景数据：
  - 40 段外围墙 `V02_Wall_*` 紧贴 `X, Y = ±5010`，实测包围盒 `Z=[0.0, 1000.0]`（高度 `1000 cm = 10 m`），整圈完全封闭无破口。
  - `Sun`（`DirectionalLight`）旋转为 `Pitch=-14.00°, Yaw=-38.00°, Roll=0.00°`，光线前向向量 `(0.76, -0.60, -0.24)`。
- 几何遮挡计算：
  - 10 m 高墙在 14° 仰角下向战区内投射的阴影长度高达 $1000 / \tan(14^\circ) \approx \mathbf{4011\text{ cm}\ (40.1\text{ m})}$。
  - 对 `100 m × 100 m` 地面按 19×19 网格（361 个采样点）做精确射线-包围盒遮挡测试：**仅外围墙阴影就覆盖 166/361（46.0%）的战区地面**，玩家出生点 `P_Spawn (-3800, 0, 100)` 正处于 `V02_Wall_X-1` 的深影区（阴影沿 `+X` 一直延伸至 `X ≈ -1839`）。
  - 叠加场内高大建筑阴影（`V02_GasCanopy` 高 5.5 m → 22 m 影长、`V02_OverpassDeck` 高 4.2 m → 16.8 m 影长、`V02_CentralPlaza` 高 2.8 m → 11.2 m 影长），全图阴影覆盖率超过 55%。

#### 根因 B2（主因 / P0）：EV100 自动曝光下限锁死过高（`+0.65`）且 Filmic Toe 压暗暗部

- `Config/DefaultEngine.ini:19` 启用了 `r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=true`，在此模式下 `PostProcessVolume` 的 `AutoExposureMinBrightness` 与 `AutoExposureMaxBrightness` 单位是 **EV100 档位**（而非旧版线性亮度）。
- 实测 `V02_DuskPPV`（`Unbound=True, Priority=10`）参数：
  - `AutoExposureMethod = AEM_HISTOGRAM`
  - `AutoExposureMinBrightness = +0.65`（EV100）、`AutoExposureMaxBrightness = +1.35`（EV100）、`AutoExposureBias = +0.15`
  - `FilmSlope = 0.88`、`FilmToe = 0.55`、`FilmShoulder = 0.26`、`Vignette = 0.32`
- 而当前 `Sun` 强度仅 `6.5`（非物理低值）、`SkyLight`（`Fill`）强度仅 `0.95`，黄昏阴影区场景亮度大约处于 `-2` 至 `-3 EV100`。将自动曝光下限锁死在 `+0.65 EV100` 会阻止相机提亮阴影区，导致暗部直接欠曝约 3–4 档；再叠加较高的 `FilmToe = 0.55` 与 `Vignette = 0.32`，阴影区细节被直接压成纯黑。

#### 根因 B3（P1）：天光与间接光照配置遗漏，且 Lumen 软光追在 0 厚度棋盘格地面上几乎无反弹

- 对比 `RawAssets/Data/v02_arena_skinning.json:1180-1240` 与 `Scripts/ue/setup_v02_rig_and_arena.py:495-568` 及地图实测值，脚本遗漏了多项补光参数：
  - `Fill`（`SkyLight`）：`LowerHemisphereColor` 仍为纯黑 `(0.0, 0.0, 0.0)`（未写入 JSON 中的 `(0.06, 0.05, 0.05)`），且 `Intensity = 0.95` 偏弱。
  - `Sun`：`IndirectLightingIntensity` 仍为 `1.0`（JSON 设定为 `1.25`）。
  - `Sky`（`SkyAtmosphere`）：JSON 中的 `MultiScatteringFactor=1.15`、`GroundAlbedo`、`RayleighScatteringScale` 等参数完全未写入（实测 `MultiScat=1.0`, `RayleighScale=0.0331`）。
- `Config/DefaultEngine.ini:17` 配置了 `r.Lumen.TraceMeshSDFs=0`（软件 Lumen 仅依赖全局距离场），而 100 块 `V02_Floor_*` 使用的 `SM_Ind_Unf_FloorPlane_01` 厚度为 `0.00 cm` 且材质为暗灰 `WorldGridMaterial`，导致直射光无法有效经地面二次反弹照亮背阴面。
- 另外 30 个隐藏灰盒碰撞体（`Floor`、`Wall_*`、`C_*`、`LM_*`）虽然已设 `visible=False`、`hiddenInGame=True`、`castHiddenShadow=False`，但仍保留 `castShadow=True`、`affectDF=True`，建议显式关闭以避免距离场与阴影泄漏风险。

#### 根因 B4（关联项 / P1）：VSM 非 Nanite 队列溢出告警

- 用户真机日志 `Saved/Logs/ZeroStrafe.log:3069` 在 Wave 1 战斗期间报出：
  `LogRenderer: Warning: [VSM]非Nanite标记工作队列溢出。性能可能会受到影响。当许多非Nanite网格体覆盖阴影贴图的大面积时，就会发生这种情况。`
- 场内建筑与油桶均为 `Nanite=True`，主触发源是 DBG-001 根因 A1 中移动时膨胀至 `90 m` 且开启 `CastShadow=True` 的非 Nanite `SM_HeroRifle`。修复 DBG-001 后需在真机 PIE 日志中复查该告警是否消失。

### 3. 修复建议（按优先级，待用户确认后施工）

1. **P0 — 解除 EV100 曝光钳制并校正 Filmic Toe（`v02_arena_skinning.json` & `setup_v02_rig_and_arena.py`）**：
   - 在 `ExtendDefaultLuminanceRange=true` 下将 `V02_DuskPPV` 的 `AutoExposureMinBrightness` 下调至 `-2.0 ~ -1.5`（或改用固定合理曝光区间 + 物理光照强度），`AutoExposureBias` 调整至 `+0.5 ~ +0.8`，`FilmToe` 从 `0.55` 降至 `0.30 ~ 0.35`，`Vignette` 降至 `0.15 ~ 0.20`，恢复暗部层次。
2. **P0 — 调整太阳仰角与外围墙视觉高度/投影策略**：
   - 将 `Sun` 的 `Pitch` 从 `-14°` 抬升至 `-28° ~ -35°`（既保留黄昏斜射长影与暖色氛围，又把 10 m 墙影从 `40.1 m` 缩短到 `14 ~ 19 m`，让 `P_Spawn` 与南侧开局掩体脱离纯黑死影）。
   - 同时将外围 `V02_Wall_*` 视觉墙高度降至 `450 ~ 600 cm`（碰撞空气墙 `Wall_*` 保持 10 m 防越界且显式关闭 `CastShadow` / `AffectDistanceFieldLighting`），或按 `v02_arena_skinning.json` 原设计在南墙/北门留出破损低矮段与门洞透光。
3. **P1 — 补齐 `SkyLight` / `SkyAtmosphere` 补光与地面材质反照率**：
   - 在 `setup_v02_rig_and_arena.py` 中补齐 `SkyLight` 的 `Intensity`（提至 `1.8 ~ 2.5`）、`LowerHemisphereColor`（如 `(0.12, 0.10, 0.09)`）、`Sun.IndirectLightingIntensity`（`1.5 ~ 2.0`）以及 `SkyAtmosphere` 的 `MultiScatteringFactor` 与 `GroundAlbedo`。
   - 为地面 `SM_Ind_Unf_FloorPlane_01/02` 换上混凝土材质（见 DBG-001 A6），恢复正常表面反照率与 Lumen 间接反弹。

---

## 回归验证标准与实测结果（2026-12-27 施工完成）

### 1. 本轮实际改动清单

- [Scripts/blender/prepare_lily_pmx.py](../Scripts/blender/prepare_lily_pmx.py)：改用厘米制场景（`scale_length=0.01`、`scale=IMPORT_SCALE*100`）、`apply_scale_options="FBX_SCALE_ALL"`、骨架命名为 `Armature`，并将多余根骨 `操作中心` 挂到 `全ての親` 下，导出原生厘米单位 FBX（`UnitScaleFactor=1.0`，`ひざD.L` 偏移 `-40.89 cm`，全骨骼 `Lcl Scaling=(1,1,1)`）。
- [Scripts/ue/import_v02_assets.py](../Scripts/ue/import_v02_assets.py)：清理重建 `SK_Lily` / `SK_Lily_Skeleton`；为所有 `M_Anime_*` 开启 `used_with_skeletal_mesh=True` 与 `used_with_morph_targets=True`，为 `M_Barrel_HazardRed` 开启 `used_with_nanite=True`；将 `MI_Lily_28_MI_boli1` 改配 `Translucent`、`MI_Lily_29_MI_Alpha1` 改配 `Masked`。
- [Scripts/ue/setup_v02_rig_and_arena.py](../Scripts/ue/setup_v02_rig_and_arena.py)：`IKRig_Lily` 重定向根骨改为 `腰`；配置 `RTG_MannyToLily` 前清空旧 Op（恢复标准 5 个 Op）；为地面、高架桥面、立柱、围墙与雨棚绑定 Megascans 混凝土材质实例，消除 `WorldGridMaterial`、`NONE`、`M_Basic` 与 `53×` 雨棚拉伸；视觉外围墙降至 `480 cm` 并关闭 30 个隐藏灰盒碰撞体的阴影与距离场；补齐 `Sun`、`SkyLight`（含 `LowerHemisphereColor`）、`SkyAtmosphere`、`V02_DuskPPV` 光照配置。
- [RawAssets/Data/v02_arena_skinning.json](../RawAssets/Data/v02_arena_skinning.json)：`Sun` 仰角 `-14° -> -30°`、强度 `6.5 -> 8.5`、`IndirectLightingIntensity=1.6`；`SkyLight` 强度 `0.95 -> 2.0`、`LowerHemisphereColor=(0.14, 0.12, 0.11)`；`V02_DuskPPV` 的 `AutoExposureMinBrightness` `-1.5`、`MaxBrightness=2.0`、`Bias=0.45`、`FilmToe=0.32`、`Vignette=0.16`。
- [Scripts/ue/finalize_mvp_setup.py](../Scripts/ue/finalize_mvp_setup.py)：支持 `ZS_FORCE_RETARGET=1` 覆盖重建全部 23 条 `Lily_*` 动画，对非增量动画统一 `enable_root_motion=False` + `force_root_lock=True (REF_POSE)`，并在厘米尺度下重建 `WeaponSocket`。
- [Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp](../Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp)：增量动画（`Fire`/`HitReact`）改走 `FAnimationRuntime::AccumulateAdditivePose` 并锁定增量缩放为 0；非增量动作（`Reload`）保持基础骨骼缩放；`HairPhysicsNode`/`SkirtPhysicsNode` 轴向改为 `EBoneForwardAxis::Y_Negative`，新增头/颈/胸/腰/下身球体碰撞体与双大腿胶囊碰撞体。
- [Source/ZeroStrafe/ZeroStrafeCharacter.cpp](../Source/ZeroStrafe/ZeroStrafeCharacter.cpp)：`BeginPlay()` 挂载步枪后改用 `Rifle->SetRelativeScale3D(FVector::OneVector)`。

### 2. 修复前后核心指标对比（NullRHI 实测）

| 指标 | 修复前 | 修复后 | 结论 |
|---|---|---|---|
| `SK_Lily` 根骨与总骨数 | `[0] SK_Lily_Armature` (`RefPose S=100`) / 1033 骨 | `[0] 全ての親` (`RefPose S=1.0`) / 1032 骨，16 MorphTargets | 通过 |
| `Idle_ADS` 角色头高 / `Rifle Wld S` | `頭 Z=1.42 cm` / `S=(1,1,1)`（落于地面） | `頭 Z=140.51 cm` / `S=(1,1,1)`，`dHand=5.0 cm` | 通过 |
| `Jog_Fwd` 步枪缩放 / 相机穿入包围盒 | `S=(100,100,100)`, `r=4542.6 cm`, `insideCam=True` | `S=(1,1,1)`, `r=45.4 cm`, `insideCam=False` | 通过 |
| `Jog_Fwd` 下半身与上半身 Z 差值 | `452.49 vs 103.75 cm`（差 `348.74 cm`） | `93.68 vs 93.66 cm`（差 `0.01 cm`） | 通过 |
| `Jog_Fwd + HitReact` 上半身与步枪缩放 | 指数坍缩至 `0.00` | 全 1,032 骨与步枪恒为 `(1.00, 1.00, 1.00)` | 通过 |
| 角色/油桶材质缺失 Usage Flag | `34/34` Lily + `1` 油桶全部报错回退 | `0` 缺失，PIE 日志零 `missing usage flag` 告警 | 通过 |
| 战区视觉网格缺失材质（`V02_*`） | 地面/桥面 `WorldGridMaterial`、立柱 `NONE`、墙 `M_Basic` | `0` 个异常材质 | 通过 |
| 外围墙阴影占比 / `P_Spawn` 在墙影中 | `166/361 (46.0%)` / `True` | `37/361 (10.2%)` / `False` | 通过 |

### 3. 已执行自动化校验记录

- Blender 5.3 导出与规范校验（`prepare_lily_pmx.py` + `Scripts/tests/check_v02_assets.py`）：`RESULT: PASS (25 checks passed, 0 failed)`。
- 数据表校验（`python Scripts/tests/validate_data_tables.py`）：`RESULT: PASS (54 checks passed, 0 failed, 0 warnings)`。
- C++ 编译（`Scripts/tests/build_and_check.ps1`）：`PASS: ZeroStrafeEditor Win64 Development built in 10.7s`（`EXIT=0`）。
- UE 自动化测试（`Automation RunTests ZeroStrafe.Arena.Playthrough+ZeroStrafe.Combat`）：`ZeroStrafe.Arena.Playthrough` 与 `ZeroStrafe.Combat.Rules` 均为 `Result={Success}`（`EXIT=0`）。
- PIE 运行时回归探查（`Idle` / `Jog_Fwd` / `Jog_Fwd + HitReact` / `DEFEAT`）：`OVERALL REGRESSION RESULT: PASS (failures=0)`（39/39 项通过，日志无 `missing usage flag` 与 `KawaiiPhysics` 性能告警）。
- **真机复核结果**：用户已于 2026-12-27 在编辑器 GPU PIE 中确认穿模与阴影问题均已解决，两条故障正式关闭并归档至 [docs/LOG.md](LOG.md)。

---

## DBG-003：GASP 运行时重定向导致主角 Lily 水平趴地

- **发现日期**：2026-12-27
- **状态**：已验证关闭（2026-12-27：Codex `C-ANIM-01` 已修复根骨 RefPose 还原，6 态头高 `135.31–138.35 cm`、膝盖前弯、全骨缩放 `1.0`；`preview_lily_{anim,run,fire}.png` 审图确认角色站立/奔跑/开火均直立落地、头发裙摆垂坠自然；次生持枪朝向与握姿偏差已拆立为 `DBG-004`）
- **涉及文件与资产**：
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp`（第 971–1039 行）
  - `Source/ZeroStrafe/ZeroStrafeGaspDriverAnimInstance.cpp`（第 610–622 行）
  - `Source/ZeroStrafe/ZeroStrafeArenaTests.cpp`（`ZeroStrafe.Polish.AnimAndTracer` 缺直立高度断言）
  - `RawAssets/Characters/Lily/Export/SK_Lily.fbx`、`/Game/ZeroStrafe/GASP/RTG_UEFNToLily`

### 1. 现象（对照用户 GPU 实机截图）

在 `Lvl_CyberHub_S01` 实机运行（`51.7s`、`GOD MODE ON`）中，主角 Lily 整具身体绕水平轴向前放倒约 90°，脸朝下平趴/贴地悬浮在地面上（头朝前、腿朝后、步枪横向位于头顶前方、裙摆与头发向两侧平展）。

### 2. 根因定位（已实测证实）

1. **主因（P0）**：Blender 5.3 headless 实测回读 `RawAssets/Characters/Lily/Export/SK_Lily.fbx` 骨架：
   - `[0] 全ての親`：`parent=None, local_rot_deg=(90.56, -0.0, 0.0), head=(0.0, 1.401, 0.0)`
   - `[2] センター` 等全部子骨均建立在 `全ての親` 的 90.56° X 轴局部坐标系之上。
   - 而在 `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.cpp:1011-1015` 的 `EvaluateGaspRetargetedPose()` 中，代码强行执行了：
     ```cpp
     FTransform& RootTM = OutPose.Pose[FCompactPoseBoneIndex(0)];
     RootTM.SetTranslation(FVector::ZeroVector);
     RootTM.SetRotation(FQuat::Identity);
     ```
     将根骨 `[0] 全ての親` 的 `90.56°` RefPose 旋转清零为 `Identity`，直接把整具骨架向前放倒约 90° 平趴在地面。
2. **自动化测试漏检原因**：`ZeroStrafe.Polish.AnimAndTracer` 仅校验了相对右手的左手握把距离（`GripDist`）、被 `ApplyProceduralAimAndStance` 强拉对准的 `AimDot` 及沿 `Y` 轴的步幅跨度（`StrideSpan`），未断言 `頭.Z`、`腰.Z`、`足首D_L/R.Z` 的直立高度与上下顺序。

### 3. 修复方向（已交 Codex 执行 `C-ANIM-01`）

1. 在 `EvaluateGaspRetargetedPose()`（及 `ZeroStrafeGaspDriverAnimInstance.cpp:614-618`）中将根骨归位改为还原 `OutPose.Pose.GetBoneContainer().GetRefPoseTransform(FCompactPoseBoneIndex(0))`，保留根骨自身 RefPose 旋转与平移，禁止强写 `Identity`。
2. 实测读回 GASP Idle / Run / Sprint / Stop / CombatAim 五态下 `頭`、`上半身1`、`腰`、`下半身`、`足首D_L/R`、`手首_L/R` 组件空间坐标与前向朝向，排查 `RTG_UEFNToLily` 与 `ApplyFootIK` 是否存在次生偏转，确认完全直立、脸朝前、膝盖前弯不反折。
3. 在 `ZeroStrafe.Polish.AnimAndTracer` 补全直立高度断言（`頭.Z ∈ [130, 155]`、`腰.Z ∈ [80, 110]`、`頭.Z - 足首D_L.Z >= 110`）与全骨缩放 `1.0` 断言，并离屏输出角色站立/跑动/开火截图目视验收。

---

## DBG-004：GASP 直立修复后持枪朝向错位与开火未抵肩

- **发现日期**：2026-12-27
- **状态**：待确认修复
- **涉及文件与资产**：
  - `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h` / `.cpp`
  - `Content/ZeroStrafe/GASP/RTG_UEFNToLily`、`SK_Lily_Skeleton`（`WeaponSocket`）
  - 实拍证据：`RawAssets/Environments/CyberHub/preview_lily_anim.png`、`preview_lily_run.png`、`preview_lily_fire.png`、`Saved/Logs/ZSShots.log`

### 1. 现象（审图子代理 2026-12-27 复核确认）

1. **待机（`preview_lily_anim.png`）**：步枪横架在胸前且枪口指向角色左侧，枪托与握把悬空在画面左侧，右手未握握把。
2. **跑动（`preview_lily_run.png`）**：步枪发生约 90°–120° 偏转，枪托斜指前上方天空、枪管斜指向下后方贴近腿部。
3. **开火（`preview_lily_fire.png`）**：步枪未抵肩，双手偏离握把/护木位置，头部与躯干未顺枪管瞄准，双脚并拢偏直。
4. **顺带检出**：背景建筑全息字样 `OVERCHARGE` 渲染为左右镜像（`EGRAHCREVO`）；`Saved/Logs/ZSShots.log` 存在 2 条 `LogRenderer: [VSM] Non-Nanite Marking Job Queue overflow` 警告（后续性能轮收口）。

### 2. 高可能根因与排查方向

1. `WeaponSocket` 是按旧 `RTG_MannyToLily` 的 `Lily_MF_Rifle_Idle_ADS` 反算的，切到 GASP `RTG_UEFNToLily` 后 `腕_R`/`手首_R` 的局部轴向与持枪上半身混合权重发生变化，导致非开火态（甚至开火态）手腕旋转偏移。
2. 上半身持枪分层与 GASP 下半身/臂部姿态混合时，可能未完全锁定右臂与双手至步枪持握基准姿态，导致跑动摆臂直接带动步枪大幅翻转。
3. 建议下一轮程序修复时：在 `ZeroStrafeLilyAnimInstance.cpp` 中核对 GASP 激活时上半身 `上半身/肩/腕/ひじ/手首` 的权重覆写与 `ApplyProceduralAimAndStance()` 的手腕对齐参考系，并在 3 态实拍图中目视闭环验收。
