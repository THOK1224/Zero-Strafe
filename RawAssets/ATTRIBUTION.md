# RawAssets 借物表与素材获取清单

> **合规红线**：本项目仅用于个人学习、技术验证与实机演示视频制作，**严禁商用及公开分发含第三方版权模型的打包客户端**。本目录下 `Characters/`、`Audio/`、`References/` 以及 `Content/Scene_UnfinishedBuilding/` 已在 `.gitignore` 中忽略，请勿强行提交至公开仓库。

## 一、已自动获取的开源依赖

| 名称 | 版本 / Tag | 存放路径 | 来源 | 协议 / 备注 |
|---|---|---|---|---|
| `KawaiiPhysics` | `20261213-v1.22.1` | `Plugins/KawaiiPhysics/` | https://github.com/pafuhana1213/KawaiiPhysics | MIT；UE 5.9 支持 |
| `blender_mmd_tools` | `v4.5.14` | `Tools/blender_mmd_tools/` | https://github.com/MMD-Blender/blender_mmd_tools | GPL-3.0；已安装至 Blender 5.3 |

## 二、素材状态与存放路径决策（2026-12-27 同步）

| 序号 | 类别 | 来源 | 本地最终存放路径 | 状态 | 核查与决策 |
|---|---|---|---|---|---|
| 1 | 主角“莉莉” `.pmx` | [模之屋 - 鸣潮模型](https://www.aplaybox.com/u/811099367/model) | `RawAssets/Characters/Lily/` | 已完成并接入 UE | `鸣潮_莉莉1.05.pmx`（20.77 MB）已厘米制导出 `Export/SK_Lily.fbx`（1.6535 m / 17 Morphs / 34 槽）并导入 `Content/ZeroStrafe/Characters/Lily/`（均已 `.gitignore` 隔离） |
| 2 | Q 版 Boss（菲比啾比 / 弗糯糯） | 模之屋（作者：`木子恶魔 / MZEM`） | `RawAssets/Characters/Bosses/` | 已完成并接入 UE | 均已由 VRM 1.0 清理 `Icosphere` 导出无骨骼 Static Mesh 至 `Export/SM_{PhoebeChibi,PhrolovaChibi}.fbx` 并接入 UE（已隔离） |
| 3 | 3A 动作库（GASP） | Fab - `Game Animation Sample` | `O:\VS Code Community\Documents\FabLibrary\GameAnimationSample` | 已完成（精选迁移已启用） | `EngineAssociation=5.9`；V0.4 通过 `setup_gasp_motion_matching.py` 仅迁移 16 个 PoseSearch 数据库 1-hop 依赖（182 资产 / 195.97 MB）至已忽略目录 `Content/ZeroStrafe/GASP/` 与 `Content/Characters/UEFN_Mannequin/` |
| 4 | 废墟场景（Unfinished Building） | Fab - `Scene_UnfinishedBuilding` | `Content/Scene_UnfinishedBuilding/` | 已导入并复用 | 382 文件（3.13 GB），含 56 个 `SM_*`、42 材质与 152 贴图；已用于 `Lvl_MVPArena` 及 V0.4 荒漠据点复用，已加入 `.gitignore` |
| 5 | Mixamo 动作 | [Mixamo](https://www.mixamo.com/) | `RawAssets/Characters/Mixamo/` | 已完成 | `Death.fbx`、`Hit Reaction.fbx`、`Reload.fbx`、`Rifle Idle.fbx`（1.87–2.19 MB）；已隔离 |
| 6 | 音效（4 个 MP3） | Pixabay | `RawAssets/Audio/` | 已完成并转 WAV 导入 | 枪声、爆头、狙击、爆炸 4 个 MP3 已转 `48 kHz / 16-bit PCM` WAV（另生成 50 条 TTS 梗语音），均已隔离 |
| 7 | 步枪参考图 | ArtStation | — | 无需处理 | 用户确认跳过 |
| — | 主角科幻步枪（达妮娅星盘水晶龙 AKM） | Codex 原创 `bpy` 生成 | `RawAssets/Weapons/HeroRifle/` | 已定版并接入 UE | `SM_HeroRifle.fbx`（37,952 面，6 模块，4 材质槽，3 层 UV，`0.9018×0.1215×0.4155 m`）+ `hero_rifle_dania_astral.blend` + `dania_stars.png`，已完成 4 材质与 `WeaponSocket` 挂接；旧初版归档于 `dania_v1/` |

## 三、第三方素材借物登记表

| 资产名称 | 作者 / 版权方 | 原链接 / 来源 | 许可 / 借物要求 | 本地文件 |
|---|---|---|---|---|
| 鸣潮_莉莉 1.05（readme 标 0.5） | 制作：`1010浣`；版权：广州库洛科技有限公司 | 模之屋 | 二创专用；禁二配、商用、R18、跨角色改造移植 | `RawAssets/Characters/Lily/鸣潮_莉莉1.05.pmx` |
| Game Animation Sample | Epic Games | Fab | 遵循 Epic / Fab 许可 | `O:\VS Code Community\Documents\FabLibrary\GameAnimationSample` |
| Scene_UnfinishedBuilding | Fab / Quixel Megascans | Fab | 遵循 Fab 许可 | `Content/Scene_UnfinishedBuilding/` |
| Mixamo 4 组动作 | Adobe Mixamo | https://www.mixamo.com/ | 遵循 Mixamo 条款（禁二次分发原始文件） | `RawAssets/Characters/Mixamo/*.fbx` |
| 枪声 / 爆头 / 狙击 / 爆炸音效 | `dragon-studio` / `freesound_community` / `soundreality`（经 Pixabay） | Pixabay | 遵循 Pixabay Content License（请保留原下载页链接备查） | `dragon-studio-gunshot-372470.mp3`、`freesound_community-086230_headshotwav-40654.mp3`、`freesound_community-sniper-rifle-5989.mp3`、`soundreality-explosion-fx-343683.mp3` |
| 菲比啾比（二创 3D） | 制作：`木子恶魔 / MZEM`；原作版权：库洛游戏 | 模之屋（VRM 1.0 meta 实测） | 仅个人非商业使用；**禁二配、禁商用、必须署名**（`modification: prohibited`） | `RawAssets/Characters/Bosses/PhoebeJobbi/{FBX,VRM,texture}/` |
| 弗糯糯（二创 VRM） | 制作：`木子恶魔 / MZEM`；原二创形象：画师「赤鬼2号」；原作版权：库洛游戏 | 模之屋 | 仅个人非商业使用；**禁二配、禁商用、禁拆素材、必须署名**（「模型：弗糯糯二创VRM by 木子恶魔/MZEM」） | `RawAssets/Characters/Bosses/Fronuo/糯糯.vrm` |
| Poly Haven 2K CC0 PBR 贴图（8 套：`asphalt_03` / `blue_metal_plate` / `concrete_panels` / `red_sand` / `rock_face` / `road_damaged` / `dry_ground_01` / `rusty_metal_03`） | Poly Haven 贡献者 | https://polyhaven.com/a/asphalt_03 等（完整 24 文件链接、MD5 与 SHA-256 见 `manifest_attribution.json`） | CC0 1.0 Universal（公有领域，免费可复用；本地原始大图由 `.gitignore` 隔离，通过 `Scripts/assets/fetch_cc0_pbr.py` 幂等拉取） | `RawAssets/Environments/Textures_CC0/` |
| 公路丧尸基础战斗音效（3 个 WAV） | 本项目 `Scripts/audio/synth_zombie_sfx.py` 纯标准库程序化合成 | 原创脚本生成 | 48 kHz / 16-bit PCM 单声道；本地 WAV 由 `.gitignore` 隔离，脚本可复现 | `RawAssets/Audio/Export/sfx_zombie_*.wav` |
