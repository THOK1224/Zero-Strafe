# docs/SPEC.md — 工程总体规划、MVP 规格与验收标准

> 状态：**V0.3 规划已并入（MVP 已就绪）**（2026-12-27 经用户授权更新；未经用户明确要求，代理不得修改本文件）。

## 1. 目标与范围

- **类型**：第三人称风格化反差射击（TPS）/ 波次竞技场（Wave Arena）。
- **核心体验**：操控《鸣潮》角色“莉莉”，手持自研科幻能量步枪，在写实末世废墟竞技场迎战 CS 职业哥梗军团与《鸣潮》二创 Q 版 Boss。

### In-Scope（MVP 必做）

1. 第三人称核心循环：移动、冲刺、翻滚（含无敌帧）、右键越肩瞄准（OTS）、射击、换弹、`F` 键武器检视。
2. 唯一自建核心资产：科幻能量步枪——定版为**达妮娅星盘与水晶龙 AKM**（`RawAssets/Weapons/HeroRifle/SM_HeroRifle.fbx`，37,952 面，3 层 UV；旧版归档于 `dania_v1/`、`dania_detail/`、`ak47_v2/`）。
3. 3 波次敌人：
   - 第 1 波：iM 跑打小队。
   - 第 2 波：iM + NiKo + ZywOo 混合精英。
   - 第 3 波：菲比啾比 / 弗糯糯 Q 版 Boss。
4. 100m × 100m 封闭末世战区，含掩体、光影氛围与 8 个可引爆油桶（`B1–B8`）。
5. 基础 HUD（准星、弹药、波次、Boss 血条）、枪声/梗语音、打击感包装（Camera Shake、枪口火光、弹孔 Decal、Hitmarker）与演示录屏。

### Non-Goals（当前暂不做）

- 近战武器（刀）与空手格斗。
- 丧尸类普通敌人。
- 超大无缝流式开放世界（公里级）、多关卡线性剧情、多人联机。

> 注：**轻大世界 / 立体开放箱庭探索**已正式纳入 V0.3（Phase 5）演进范围，见第 5 节。

## 2. 技术路线与选型决策

- **底座**：UE 5.9 C++ Third Person 模板（裁剪掉 `Variant_Combat/Platforming/SideScrolling`），保留 `ThirdPerson` 与官方共享包。
- **关键子系统**：`EnhancedInput`、`StateTree` + `GameplayStateTree`、`EQS`、`DataTable`、`Niagara`、`KawaiiPhysics`（v1.22.1）、`PythonScriptPlugin`（编辑器自动化）；V0.2 重定向前需在编辑器确认 `IKRig` 插件已启用。
- **渲染配置**：DX12 + SM6，开启 Lumen + Virtual Shadow Maps + Mesh Distance Fields。
- **版本管理**：单 `main` 分支，远程 `https://github.com/THOK1224/Zero-Strafe.git`；MVP 完成前暂不 push。

## 3. 工程总体规划（路线图）

| 阶段 | 目标 | 主要交付 | 状态 |
|---|---|---|---|
| **Phase 0：基线搭建** | 跑通工程与协作流程 | UE 5.9 工程、`KawaiiPhysics`/`mmd_tools`、文档体系、离线数据包 | 已完成 |
| **Phase 1：V0.1 白模可玩版** | 纯 C++ + 占位几何体跑通完整玩法循环 | 射击/翻滚/开镜/换弹/检视、DataTable、3 波次、8 油桶、iM/NiKo/ZywOo、双 Boss、`Lvl_MVPArena`、自动化校验与缺陷修复 | 已完成 |
| **Phase 2：主角科幻步枪** | 落地核心视觉焦点武器 | 达妮娅星盘水晶龙 AKM（`RawAssets/Weapons/HeroRifle/SM_HeroRifle.fbx`、`hero_rifle_dania_astral.blend`、`dania_stars.png`） | 已完成并接入 UE |
| **Phase 3：V0.2 资产替换与原生动画** | 接入第三方模型、动画、物理与废墟环境 | 莉莉/双 Boss FBX、23 组重定向动画、原生 `UZeroStrafeLilyAnimInstance` + `KawaiiPhysics`（14 头发/20 裙摆链）、`WeaponSocket` 自动写入、`Lvl_MVPArena` 换皮与 4 音效 | 已完成（NullRHI 回归全绿） |
| **Phase 4：MVP 实机终验与录屏** | GPU 实机手感验收与缺陷收口 | 用户 PIE 实机测试、按反馈微调握枪/物理/光照、实机录屏与 `main` 首推 | 进行中（待用户测试反馈） |
| **Phase 5：V0.3 开放赛博立体城寨与箱庭探索** | 替换简陋废墟为可扩展赛博大世界底座并引入探索循环 | Step 1 通用建筑套件 Kit A → Step 2 地标与四向扩展门 Kit B → Step 3 独立关卡 `Lvl_CyberHub_S01` → Step 4 据点信标/单向捷径门/隐藏终端 VO/Boss 解锁 | 已启动（Step 1 进行中） |

## 4. V0.2 资产预处理决策（已定案）与实施规格

### 4.1 关键预处理决策
1. **莉莉目标身高与面数**：目标身高 **`1.65 m`（缩放系数 `0.085`）**；**MVP 保留全量 `223,515` 三角面**（RTX 3080 单主角可稳定承受，避免自动减面破坏二次元面部拓扑与蒙皮权重；若后续帧率吃紧再仅做服装 LOD1）。
2. **莉莉 207 个 Morphs**：**精简保留**——仅保留常用眨眼与基础嘴型（约 10–20 个核心形态键），剔除其余情绪/饰品形态键以降低 SkeletalMesh 内存和导入耗时。
3. **双 Boss 导出形态**：**导出为 Static Mesh（无骨骼）**——严格契合无骨骼 `Scale3D` 挤压回弹驱动设计，消除 95–99 根无用骨骼的蒙皮开销。
4. **菲比啾比来源**：**统一从 `VRM/菲比啾比.vrm` 经 Blender 内置 glTF 导入器导出**，彻底绕开 `FBX/菲比啾比.fbx` 的 `F:\zuo ping\...` 断链贴图，与弗糯糯 `糯糯.vrm` 共用同一管线（同步删除 `糯糯.vrm` 中多余的 `Icosphere`）。

### 4.2 V0.2 五步实施细则（V2-1 ~ V2-5）
- **V2-1（Blender 预处理）**：
  - 莉莉（`Scripts/blender/prepare_lily_pmx.py`）：`mmd_tools` 导入 `鸣潮_莉莉1.05.pmx`，缩放 `0.085` 至 `1.65 m`，删除 `782` 刚体与 `1,268` Joint，精简 Morphs，核实腿部 `D` 骨权重去留，关闭 `Add Leaf Bones`，导出 `RawAssets/Characters/Lily/Export/SK_Lily.fbx` 并独立回读（脚底 `Z=0`、34 材质槽与 4 套 UV 完整）。
  - 双 Boss（`Scripts/blender/prepare_boss_fbx.py`）：glTF 导入 `菲比啾比.vrm` 与 `糯糯.vrm`，删 `Icosphere`，脚底对齐 `Z=0`、统一前向，导出 Static Mesh 至 `RawAssets/Characters/Bosses/Export/SM_PhoebeChibi.fbx`、`SM_PhrolovaChibi.fbx`（含贴图）。
- **V2-2（动画与 `IK Retargeter`）**：
  - 复用 `Content/Characters/Mannequins/Anims/Rifle/` 与 `Death/`；Mixamo 4 组仅导动画（`Import Mesh = False`）经 `RTG_MixamoToManny` 重定向；GASP（`O:\VS Code Community\Documents\FabLibrary\GameAnimationSample`）**禁止整包 Migrate**，仅按需迁移 10–20 个 `Sprint`/`Slide`/`AimOffset` 资产。
  - `IKRig_Lily` → `RTG_MannyToLily` 按实测链绑定（`pelvis ← 下半身`，`spine_01/03/05 ← 上半身/上半身2/上半身1`，跳过 `足ＩＫ`/`つま先ＩＫ`）；`ABP_Lily` 用 `Layered Blend per Bone`（`上半身` / `spine_01`）分离上下半身。
- **V2-3（`KawaiiPhysics`、面部材质与步枪挂接）**：
  - `ABP_Lily` 在 `LayeredBlendPerBone` 后挂 4–6 组 `KawaiiPhysics`（头发 `Bone_Hair*` 剔除 `Facial_*`，裙摆 `スカート_0_*` 分组共享 `LimitsDataAsset`），`TeleportDistanceThreshold = 150.0` 且翻滚/重生调用 `ResetDynamics`。
  - 面部材质槽（`face`/`eye`/`Cheek` 等 14 槽）用 `Unlit` 或自定义 `Toon` 并关自阴影，服装金属保持 `Default Lit`。
  - 导入 `RawAssets/Weapons/HeroRifle/SM_HeroRifle.fbx`（星盘水晶龙版，37,952 面，3 层 UV）与 `dania_stars.png`，配置 4 个材质实例（含星图、自发光与晶体效果），挂接至莉莉右手 `WeaponSocket` 对齐 `+X`。
- **V2-4（废墟战区替换与光影）**：
  - 基于 `Lvl_MVPArena` 灰盒坐标（[docs/REF_ARENA_AND_TESTCASES.md](REF_ARENA_AND_TESTCASES.md)），用 `Content/Scene_UnfinishedBuilding/` 替换地面/围墙/柱/断桥（顶面锁 `Z=420`）/斜坡/碎石掩体，油桶 `B1–B8` 换 `SM_Ind_Fac_Container_Drum_Metal_Worn_02` 叠红漆；确保 `X, Y ∈ [-5000, +5000]` 严密围合。
  - 低角度黄昏暖光（仰角 `14°–18°`，`3800–4500K`）+ `SkyAtmosphere` + `ExponentialHeightFog` + `PostProcessVolume`（锁定曝光与轻度 Bloom）。
- **V2-5（音效接入与终验录屏）**：
  - 将 `RawAssets/Audio/` 4 个 Pixabay MP3 转为 `48kHz / 16-bit PCM .wav` 并按 `sfx_wpn_dania_fire_01`、`sfx_hit_headshot_ding`、`sfx_enemy_awp_fire`、`sfx_env_barrel_explode` 导入 `Content/ZeroStrafe/Audio/`；其余音效/TTS 按需补充。
  - 完成手动用例（`TC-MOV-03`/`TC-DOD-04`/`TC-WPN-05`）、性能与打包（`TC-PRF-01~03`）及 MVP 实机录屏。

## 5. V0.3 开放赛博立体城寨与轻大世界探索规格（Phase 5）

### 5.1 设计原则（防写死、防穿模、分步交付）
1. **保留 MVP 基线**：原 `/Game/ZeroStrafe/Maps/Lvl_MVPArena` 保持原样作为回归基准；新赛博城寨构建在独立关卡 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01`。
2. **禁止整图焊死**：严禁产出单一巨型整图 FBX。所有建筑拆分在 **`4m / 8m` 水平网格模数**与 **`6.0m` 标准层高**上（保证越肩视角不顶天花板），Pivot 统一在 `(0, 0, 0)`；行走面资产（`Floor`/`Catwalk`）顶面踏面落在 `Z=0.0`，立面与道具底面落在 `Z=0.0`。
3. **四向开放接口与内部留白**：枢纽区（`Sector-01`，目标约 `240m × 240m` 三层立体结构）东南西北及地下出口均保留 **`16m` 宽标准扩展门框**，现阶段以可开关的全息封锁屏障限位、外圈放极低面数远景剪影楼营造城市延伸感；内部预留 2–3 块开放空地块与标准化交互基座，供后续扩建新街区、商店、NPC 或新玩法。
4. **同源碰撞与共享材质**：每个模块 FBX 由同一份 Blender 脚本生成分块 `UCX_` 凸包碰撞（门洞、天桥、坡道必须拆块，严禁封死通道或做锯齿台阶碰撞），彻底取消隐形灰盒套壳；全套件严格共用 6 个材质槽名（`M_Cyber_Concrete`、`M_Cyber_DarkMetal`、`M_Cyber_TrimPanel`、`M_Cyber_Glass`、`M_Cyber_EmissiveCyan`、`M_Cyber_EmissiveAmber`），便于在 UE 中统一切换雨夜/雾都/黄昏风格。

### 5.2 四步分阶段路线
- **Step 1 — 通用建筑套件 Kit A（8 个模块）**：`SM_Cyber_Floor_8x8`、`SM_Cyber_Wall_8x6`、`SM_Cyber_WallArch_8x6`（净空 `4m×4.5m`）、`SM_Cyber_Pillar_1x6`、`SM_Cyber_Catwalk_8x4`、`SM_Cyber_Ramp_8x4x6`（坡度 `36.87°` 兼容 NavMesh）、`SM_Cyber_Railing_4m`、`SM_Cyber_Cover_Barrier_4m`（高 `1.15m`）；产出 `Scripts/blender/build_cyber_kit_a.py` 与 `RawAssets/Environments/CyberHub/KitA/`，通过 `Scripts/tests/check_cyber_kit.py` 门禁并在 UE 拼 2 层测试街区目视验收入库。
- **Step 2 — 地标与扩展套件 Kit B（6 个资产）**：中心悬空能源核（`SM_Cyber_Hero_CoreTower`）、16m 双层廊桥（`SM_Cyber_Hero_SkyBridge_16m`）、16m 四向扩展门与全息封锁屏（`SM_Cyber_Hero_ExtensionGate`）、2 款远景巨构剪影楼（`SM_Cyber_Hero_Skyline_A/B`，无碰撞）、全息广告牌（`SM_Cyber_Prop_HoloBillboard`）与交互终端/信标基座（`SM_Cyber_Prop_DataTerminal`）。
- **Step 3 — 程序化拼装 `Lvl_CyberHub_S01` 与 Lumen 光影**：按坐标 JSON 清单通过 UE Python 拼出三层立体枢纽（地下通道 / 地面中庭 / 空中廊桥与顶层停机坪），配置 Lumen 冷暖霓虹光影、湿润地面反射、体积雾与全联通 NavMesh。
- **Step 4 — 轻大世界探索玩法接入**：自由探索跑图 + 3 座分区据点信标（靠近/按 `F` 触发局部遭遇战）+ 高处/地下单向捷径能量门 + 隐藏交互终端（播报已有 50 条 TTS 梗语音并给予补弹/回血/短时增益）+ 激活 3 信标或登顶触发双 Boss 决战。

## 6. 核心模块与验收标准

| 模块 | 关键要求 | 可核验完成标准 |
|---|---|---|
| 玩家控制 | 移动、冲刺、翻滚无敌帧、右键越肩开镜（`FInterpTo`）、射击、换弹、`F` 键检视 | PIE/测试中全部动作可触发；翻滚无敌帧按窗口生效；换弹期锁枪；冲刺时开镜退出冲刺 |
| 数据驱动 | `DT_EnemyStats`、`DT_WeaponStats`、`DT_WaveConfig` 单源驱动 | 武器基础值仅读 `DT_WeaponStats`，角色覆盖/专属参数放 `DT_EnemyStats` |
| 波次管理 | `WaveManager` 控制 3 波刷怪与存活数广播 | 第 1/2/3 波按序触发，全清胜利，死亡按 `R` 重开无残留 |
| iM（量产怪） | 战斗状态不停步，绕玩家横移并大散布连发 | 实测持续移动不站桩，散布显著大于 NiKo/ZywOo |
| NiKo（精英 A） | 正面高精准点射；背后 >120°（`Dot < -0.5`）触发 `State_Whiff` | 119° 不触，121° 触发 ±30° 连空 3 枪 + 2 秒硬直 + 冷却 |
| ZywOo（精英 B） | 红激光预警 1.2s（断视线立即取消）→ 白闪 0.2s → 瞬发高伤；存活==1 时移速 ×1.5/冷却减半/金边 | 时序误差 ≤0.05s；剩 ZywOo 时立即切残局，反向击杀不触 |
| Q 版 Boss | Static Mesh 无骨骼 `Scale3D` 挤压回弹；菲比（跃起同步胶囊 + 波前环带冲击波 + 弹幕），弗糯糯（反弹冲撞 + 3D 球形延时爆炸） | 技能周期触发，菲比冲击波可跳/翻滚规避，弗糯糯撞墙不穿边界且 3D 爆炸不可仅靠起跳免伤 |
| 科幻步枪（星盘水晶龙） | 6 模块、4 材质槽、3 层 UV、`+X` 枪口、`+Z` 上方、Pivot `(0,0,0)`、`0.85–0.95 m` | `check_rifle_fbx.py --require-uv` 9/9 PASS，UE 挂接与 4 材质视觉验收通过 |
| 莉莉主角 | 1.65 m、全量面数、精简 Morphs、无刚体/叶骨、上下半身 `spine_01` 分离、`KawaiiPhysics` + 面部防阴影 | 跑动/举枪分离正常，头发裙摆无拉丝，暗光面部无明显黑斑 |
| 战区与油桶（MVP） | 100m × 100m 封闭场景、8 油桶（连锁防重入）、低角度黄昏暖光 + 雾效 + PPV | 油桶按距离衰减伤害与连锁引爆正常，1080p Wave 3 平均 ≥60 FPS |
| 赛博套件与箱庭（V0.3） | `4m/8m` 模数、`6m` 层高、6 共享材质槽、分块 `UCX_` 碰撞、4 向扩展门与探索交互 | `check_cyber_kit.py` 全 PASS；2 层测试街区与 `Lvl_CyberHub_S01` 0 穿模/0 缝隙、NavMesh 全联通；信标/捷径门/终端 VO 均可正常触发 |

## 7. 合规红线

- 仅限个人学习、技术验证与实机演示视频制作；**严禁商用及公开分发含第三方版权模型的打包客户端或模型文件（`.pmx`/`.vrm`/`.fbx`/`.blend`）**。
- **双 Boss（VRM 1.0 元数据实测）**：标注 `commercialUsage: personalNonProfit`、`allowRedistribution: false`、`creditNotation: required`、`modification: prohibited`；公开视频必须清晰署名 **`木子恶魔 / MZEM`**（弗糯糯同时标注原二创形象画师「赤鬼2号」及《鸣潮》库洛游戏）。
- **莉莉 `.pmx`**：禁二配、商用及跨角色改造移植，公开视频署名 **`1010浣`** 及广州库洛科技有限公司。
- 全部登记见 [RawAssets/ATTRIBUTION.md](../RawAssets/ATTRIBUTION.md)。
