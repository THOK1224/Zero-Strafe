# docs/REF_CHARACTER_RIGGING.md — MMD → UE5 Manny 骨骼映射与 KawaiiPhysics 参考

> 供 V0.2 主角“莉莉”转模与动画重定向使用。已按本地 `Plugins/KawaiiPhysics/Source/KawaiiPhysics/Public/AnimNode_KawaiiPhysics.h` 实测校验字段名，移除不存在的 `OverrideTargetFramerate`。

## 1. Blender 预处理规则
- 用已安装的 `mmd_tools`（v4.5.14）导入 `.pmx`，删除 MMD 刚体/物理框（物理交给 UE5 `KawaiiPhysics`）。
- 切忌将 MMD 腿部 IK 骨（`左足ＩＫ` / `右足ＩＫ` / `左つま先ＩＫ` / `右つま先ＩＫ`）纳入 UE5 IK Retargeter 链。
- 导出 `.fbx` 前调整为与 Manny 一致的 A-Pose（手臂下垂约 45°），应用缩放（`Ctrl+A → Scale`），勾选仅选中网格与骨架，关闭 `Add Leaf Bones`。
- 上下半身动作分离：在 `AnimGraph` 使用 `Layered Blend per Bone`（自 `spine_01` 切分），下半身播移动，上半身播举枪/瞄准/换弹。
- 面部防“恐怖谷”阴影：写实 Lumen 光照会在二次元脸上投出鼻影；将面部材质 Shading Model 设为 `Unlit` 或自定义 `Toon Shading`，关闭 `Cast Shadow`（面部自阴影），并可接入脸部 SDF 阴影贴图保持暗光下通透。

## 2. 骨骼对照表

### 躯干与头部
| MMD 日文名 | MMD 英文名 | UE5 Manny | Retarget 链 | 备注 |
|---|---|---|---|---|
| `全ての親` | `mother` / `root` | `root` | *(除外)* | 原点 `(0,0,0)` |
| `センター` / `グルーブ` | `center` / `groove` | *(跳过)* | — | 不作为 `pelvis` |
| `下半身` | `lower body` | `pelvis` | **Retarget Root** | 设为 `Globally Scaled` |
| `上半身` | `upper body` | `spine_01` | `Spine` | 上下半身分离切分骨 |
| `上半身2` | `upper body2` | `spine_03` | `Spine` | 无 `上半身3` 时映射至 `spine_05` |
| `上半身3` | `upper body3` | `spine_05` | `Spine` | 可选 |
| `首` | `neck` | `neck_01` | `Head` | `neck_02` 自动插值 |
| `頭` | `head` | `head` | `Head` | 头发物理挂在其子骨下 |

### 手臂（左 `.L`/`_l`，右对称替换为 `右`/`.R`/`_r`）
| MMD 日文名 | MMD 英文名 | UE5 Manny | Retarget 链 | 备注 |
|---|---|---|---|---|
| `左肩` / `右肩` | `shoulder.L` / `.R` | `clavicle_l` / `_r` | `LeftClavicle` / `RightClavicle` | 独立短链 |
| `左腕` / `右腕` | `arm.L` / `.R` | `upperarm_l` / `_r` | `LeftArm` / `RightArm` | 旋转建议 `Interpolated` |
| `左腕捩` / `右腕捩` | `arm twist.L` / `.R` | `upperarm_twist_01_l` / `_r` | *(不入主链)* | 防扭曲 |
| `左ひじ` / `右ひじ` | `elbow.L` / `.R` | `lowerarm_l` / `_r` | `LeftArm` / `RightArm` | 保持微弯利 IK |
| `左手捩` / `右手捩` | `wrist twist.L` / `.R` | `lowerarm_twist_01_l` / `_r` | *(不入主链)* | 防前臂麻花扭 |
| `左手首` / `右手首` | `wrist.L` / `.R` | `hand_l` / `_r` | `LeftArm` / `RightArm` | `hand_r` 下建 `WeaponSocket` |

### 腿部
| MMD 日文名 | MMD 英文名 | UE5 Manny | Retarget 链 | 备注 |
|---|---|---|---|---|
| `左足` / `右足` | `leg.L` / `.R` | `thigh_l` / `_r` | `LeftLeg` / `RightLeg` | 裙摆胶囊体防穿模挂点 |
| `左ひざ` / `右ひざ` | `knee.L` / `.R` | `calf_l` / `_r` | `LeftLeg` / `RightLeg` | 严禁绑 `足ＩＫ` |
| `左足首` / `右足首` | `ankle.L` / `.R` | `foot_l` / `_r` | `LeftLeg` / `RightLeg` | Foot IK 贴地 |
| `左足先EX` / `右足先EX` | `toe.L` / `.R` | `ball_l` / `_r` | `LeftLeg` / `RightLeg` | 无脚尖骨时可挤出一节 |

### 手指（左/右对称）
| MMD 日文名 | MMD 英文名 | UE5 Manny | Retarget 链 |
|---|---|---|---|
| `親指０/１/２` | `thumb0/1/2` | `thumb_01/02/03` | `LeftThumb` / `RightThumb` |
| `人指１/２/３` | `index1/2/3` | `index_01/02/03` | `LeftIndex` / `RightIndex` |
| `中指１/２/３` | `middle1/2/3` | `middle_01/02/03` | `LeftMiddle` / `RightMiddle` |
| `薬指１/２/３` | `ring1/2/3` | `ring_01/02/03` | `LeftRing` / `RightRing` |
| `小指１/２/３` | `pinky1/2/3` | `pinky_01/02/03` | `LeftPinky` / `RightPinky` |

## 3. `KawaiiPhysics v1.22.1` 初始参数草稿

放在 `ABP_Lili` 的 `ControlRig / FootIK / LayeredBlendPerBone` 之后、`Output Pose` 之前，每个部位可配一个 `LimitsDataAsset`。

| 部位 | `Damping` | `Stiffness` | `WorldDampingLocation` | `WorldDampingRotation` | `LimitAngle` (°) | `Radius` (cm) | `Gravity Z` | 碰撞体建议 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 前刘海 (`Hair_Bang`) | `0.25` | `0.22` | `0.85` | `0.85` | `18.0` | `2.0` | `-400.0` | `head` 上挂 Sphere Limit |
| 两侧鬓发 (`Hair_Side`) | `0.18` | `0.14` | `0.80` | `0.80` | `35.0` | `2.5` | `-650.0` | `head`/`neck_01`/`clavicle_l/r` Capsule Limit |
| 后长发 (`Hair_Back`) | `0.12` | `0.08` | `0.75` | `0.78` | `55.0` | `3.5` | `-850.0` | `spine_02`/`spine_03`/`upperarm_l/r` Capsule Limit |
| 头饰/飘带 (`Ribbon_Acc`) | `0.08` | `0.05` | `0.70` | `0.70` | `75.0` | `1.5` | `-500.0` | 搭配微弱风力 |
| 前裙摆 (`Skirt_Front`) | `0.20` | `0.15` | `0.85` | `0.85` | `40.0` | `3.5` | `-980.0` | `pelvis`/`thigh_l/r` Capsule Limit + Planar Limit |
| 侧/后裙摆 (`Skirt_SideBack`) | `0.16` | `0.12` | `0.82` | `0.82` | `50.0` | `4.0` | `-980.0` | `thigh_l/r`/`calf_l/r` Capsule Limit |

### 已核实存在的节点属性提示
- `DummyBoneLength`：发梢与裙尾建议 `5.0–8.0` cm，避免末端不动。
- `TeleportDistanceThreshold`：默认 `300.0`，建议调至 `150.0`，并在翻滚/重生时按需调用 `ResetDynamics` 防拉丝。
- `TargetFramerate`：默认 `60`（保持固定帧率解算，具体子步开关以 `KawaiiPhysicsDeveloperSettings` / 编辑器面板实测为准；**不存在** `OverrideTargetFramerate` 属性）。
- `LimitsDataAsset`：引用 `UKawaiiPhysicsLimitsDataAsset` 方便热调。

## 4. `鸣潮_莉莉1.05.pmx` 实测核查备注（2026-12-22）
- 网格规模：`147,115` 顶点 / `223,515` 三角面、`4` 套 UV（`UVMap`/`UV1`/`UV2`/`UV3`）、`207` 个 Morphs、`34` 个材质槽。
- 物理冗余：`782` 个刚体 + `1,268` 个 Joint（导出 UE5 前必须全部剥离）。
- 高度与姿势：PMX `scale=1.0` 时身高 `19.4526 m`（导出需缩放约 `0.08–0.085`）；`左腕→左ひじ` 与 `右腕→右ひじ` 实测 **`-36.93°`**（已接近标准 A-Pose）。
- 真实躯干链：**`上半身` → `上半身2` → `上半身1`**（无 `上半身3`），`IK Retargeter` 映射 `spine_01/03/05` 时需按真实链顺序绑定。
- 腿部 **`D` 骨实测结果（关键）**：`左足`/`左ひざ`/`左足首`/`左つま先`/`右足`/`右ひざ`/`右足首`/`右つま先` 权重全部为 `0`；**腿部 100% 蒙皮权重均在 `D` 骨与 `足先EX` 上**（如 `左足D` 996 顶点、`左ひざD` 1,158、`左足首D` 1,350、`左足先EX` 329，右对称）。`mmd_tools` 导入 Blender 后自动重命名为 `.L`/`.R`（即 `足D.L`/`ひざD.L`/`足首D.L`/`足先EX.L` 等），`V2-2` 搭建 `IKRig_Lily` 时必须绑定 `D` 骨。
- 物理候选根骨：`頭` 下含 `Bone_Hair*` 等长链（需剔除 `Facial_*` 表情骨）；`上半身` 下含 `スカート_0_0` ~ `スカート_0_19` 共 20 条裙摆根链。
- 面部相关材质槽：`face`、`eye`、`eye hi2`、`hi`、`teeth`、`舌头`、`眉口`、`睫毛`、`bai`、`bai2`、`Cheek`、`emo1`、`emo43`、`emo目`。
