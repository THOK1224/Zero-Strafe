# docs/REPORT.md — 各 Harness 执行报告（每区仅保留最近 3 条）

> 规则：三大 harness（`Antigravity`、`Codex`、`dsh`）各自独占一块区域，不按时间混排；每区最多保留最近 3 条（最新在上）。历史已完成记录统一归档于 [docs/LOG.md](LOG.md)。其他代理仅可编辑自身所属区域。

---

# REPORT from Antigravity

### 1. MVP“点击就玩”全自动化收尾（原生动画/KawaiiPhysics + 自动 WeaponSocket）（2026-12-26）
- **改动文件**：
  - `ZeroStrafe.uproject`：修正文件编码为 UTF-8 无 BOM（原 UTF-16 LE BOM `0xFF 0xFE` 触发 UBT 解析报错）。
  - `Source/ZeroStrafe/ZeroStrafe.Build.cs`：新增 `"AnimGraphRuntime"` 与 `"KawaiiPhysics"` 公共模块依赖。
  - `Source/ZeroStrafe/ZeroStrafeCharacter.h`：新增 `IsAiming()`、`IsRolling()`、`IsSprinting()` 只读内联查询接口。
  - 新增 `Source/ZeroStrafe/ZeroStrafeLilyAnimInstance.h` / `.cpp`：实现原生 C++ 动画实例 `UZeroStrafeLilyAnimInstance`（8 向跑动 / 4 向瞄准行走 / 跳跃下落 / 翻滚冲刺 / 死亡状态切换 + `上半身` 骨骼掩码叠加开火/换弹/受击动作 + 内置双 `FAnimNode_KawaiiPhysics` 节点自动识别 14 条头发链 `Bone_Hair*` 与 20 条裙摆链 `スカート_*` 并绑定 `OnResetDynamicsRequested`）；提供 `#if WITH_EDITOR` 静态方法 `EnsureWeaponSocketFromAnim`，按 `Lily_MF_Rifle_Idle_ADS` 第 0 帧双腕向量自动计算 `WeaponSocket` 变换并写入 `SK_Lily_Skeleton`。
  - `Scripts/ue/finalize_mvp_setup.py`：新增 `ensure_weapon_socket()`，并将 `BP_ThirdPersonCharacter` 的 `AnimClass` 切换为 `/Script/ZeroStrafe.ZeroStrafeLilyAnimInstance` 后编译保存。
- **实测命令与结果**：
  - `Build.bat ZeroStrafeEditor Win64 Development ...` → 退出码 `0`（`Result: Succeeded`）。
  - `UnrealEditor-Cmd.exe ... -run=pythonscript -script=.../Scripts/ue/finalize_mvp_setup.py`（`Saved/Logs/MVPFinalizeSocketAndAnim.log`）→ 退出码 `0`；`WeaponSocket` 写入 `手首_R`（`Loc=(-0.06,-4.84,-1.25) Rot=(P=-44.77,Y=-57.93,R=77.01)`）并保存 `SK_Lily_Skeleton`/`SK_Lily`，`BP_ThirdPersonCharacter` 编译保存成功。
  - `UnrealEditor-Cmd.exe ... -ExecCmds="Automation RunTests ZeroStrafe."`（`Saved/Logs/MVPClickToPlayTest.log`）→ 退出码 `0`；`LilyAnimInstance configured KawaiiPhysics: hair_chains=14 skirt_chains=20`，`ZeroStrafe.Arena.Playthrough`（`Victory score=5300 t=35.894`、命中真实 `WeaponSocket` 断言、0 Warning）与 `ZeroStrafe.Combat.Rules` 均 `Result={Success}`，`LogZeroStrafe: Error` 0 条、`LogKawaiiPhysics` 告警 0 条。
  - `python Scripts/tests/validate_data_tables.py` → 退出码 `0`（`RESULT: PASS (54 checks passed, 0 failed, 0 warnings)`）。
- **未验证项**：上述回归在 `-NullRHI` 下执行，实际 GPU 画面中的握枪手部贴合微调、角色面部明暗、KawaiiPhysics 摆动幅度与双 Boss 实机朝向需用户在 UE 编辑器 PIE 中目视确认。

### 2. MVP 自动化冲刺收尾（.gitignore、23 组动画重定向、BP 装配与回归）（2026-12-22）
- **改动文件**：
  - `.gitignore`：新增忽略 `Content/ZeroStrafe/Characters/`、`Content/ZeroStrafe/Audio/`、`Content/ZeroStrafe/Props/`；`git check-ignore` 验证全部第三方模型、音效与 136 MB Fab 油桶均已隔离，未跟踪文件中最大单个文件仅 `20 MB`（引擎自带 `T_Manny_02_BN`）。
  - `Config/DefaultEngine.ini`：将 `GameDefaultMap` 与 `EditorStartupMap` 切换为 `/Game/ZeroStrafe/Maps/Lvl_MVPArena.Lvl_MVPArena`。
  - 新增 `Scripts/ue/finalize_mvp_setup.py`：批量重定向 23 组核心步枪/冲刺/死亡动画至 `/Game/ZeroStrafe/Characters/Lily/Anims/Lily_*`（`IKRetargetBatchOperation.duplicate_and_retarget`），并将 `BP_ThirdPersonCharacter` 的 `Mesh`/`AnimClass`/`Rifle` 自动配置为 `SK_Lily`/`ABP_Lily`/`SM_HeroRifle`（scale `(1,1,1)`）后编译保存。
- **实测结果（均退出码 `0`）**：
  - `UnrealEditor-Cmd.exe ... finalize_mvp_setup.py` → `retarget complete: created=23, total=23`、`BP_ThirdPersonCharacter compiled & saved=True`。
  - `UnrealEditor-Cmd.exe ... -ExecCmds="Automation RunTests ZeroStrafe."`（`Saved/Logs/MVPRetargetRegression.log`）→ `ZeroStrafe.Arena.Playthrough`（`Victory score=5300 t=35.854`、`State_Whiff`、`Clutch=1`）与 `ZeroStrafe.Combat.Rules` 均 `Result={Success}`。

### 3. V2-2 ~ V2-4 与 S5 审查归档 + 最短 MVP 收尾规划（2026-12-22）
- 审查通过 Antigravity `V2-2 ~ V2-4`（147 资产 + 废墟换皮 + NullRHI 回归 `Success`）与 dsh `S5`（50/50 48 kHz TTS WAV），检出 `Content/ZeroStrafe/{Characters,Audio,Props}/` 忽略规则缺口并已于上轮修复，详情见 `docs/LOG.md`。

---

# REPORT from Codex

### 1. C-V02-1 资产挂接、蓝图事件与音效（2026-12-22）
- **源码**（均在 `Source/ZeroStrafe/`）。`ZeroStrafeCharacter.h/.cpp:55–70,194–205,288–337` 优先将 Rifle 对齐 WeaponSocket 局部 +X，缺插槽保留白模位置。检视中断回到挂接原点。复用 OnShot，新增 OnRollStarted、OnRollEnded、OnReloadStarted、OnHitTaken(AppliedDamage)。出生与翻滚起止广播 OnResetDynamicsRequested，供 ABP_Lily 绑定 ResetDynamics。
- **资产配置**。原生类由波次管理器生成，软引用统一在 `ZeroStrafeGameMode.h/.cpp:44–72` 的类默认值 ZeroStrafe → Meshes / Audio 配置。未指定模型目录，默认使用 `/Game/ZeroStrafe/Characters/Bosses/SM_PhoebeChibi`、同目录 `SM_PhrolovaChibi` 和 `/Game/ZeroStrafe/Props/SM_Ind_Fac_Container_Drum_Metal_Worn_02`。音效按 SPEC 4.2 使用 `/Game/ZeroStrafe/Audio/` 下 4 个同名资产。InitGame 只预加载已存在的包，未导入时保留几何体并静默跳过音效。
- **自查**。`ZeroStrafeBossBase.h/.cpp:25–51` 按模型底面对齐胶囊并保留挤压回弹。`ZeroStrafeExplosiveBarrel.h/.cpp:25–44,65` 保留圆柱碰撞，爆炸音效在防重入判定后播放。`ZeroStrafeEnemyBase.cpp:260` 仅狙击实际出膛时播放。玩家实际出膛和爆头分别播放空间音与 2D 提示。`ZeroStrafeArenaTests.cpp:127–151` 增加挂接、默认姿态和开火打断检视的断言。
- **实测**。`powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1` 退出 0，ZeroStrafeEditor Win64 Development 编译 12/12，994.9 秒，过滤 1 条已知 Fab 警告。`python Scripts/tests/validate_data_tables.py` 退出 0，54/54 通过，0 警告。无失败或阻塞。
- **移交 Antigravity**。`Get-ChildItem Content/ZeroStrafe -Name` 仅返回 Maps。正式步枪需指定给 Rifle，插槽、动画蓝图、红漆材质和音效需在资产导入后接入。若实际目录不同，请在 GameMode 类默认值改配。未运行 PIE、未验证画面和听感，交 V2-2 至 V2-5 复核。

### 2. M1–M5 收尾复核与移交（2026-12-22）
- 仅更新汇报，玩法与地图沿用 M1–M5 版本。
- `build_and_check.ps1 -EngineRoot 'G:\Workspace\UE_5.9'` 退出 0（4.1s，0 编译步，过滤 1 条 Fab 警告）；`validate_data_tables.py` 退出 0（54/54 通过）。
- **自查并移交 Antigravity 的缺口**：
  1. **M3 受击范围**：`ZeroStrafeBossBase.cpp:16,54,91–92`、`ZeroStrafeEnemyBase.cpp:28–29`，跃起时仅移缩无碰撞 `Body`，胶囊留在原地。
  2. **M3 自动化覆盖**：`ZeroStrafeArenaTests.cpp:157–165,203`，NiKo 119°/121° 断言仅证明执行过，无法拦截 119° 误触或 121°/硬直/冷却回归。
  3. 人工实战通关、双 Boss 血条、画面与旧模板 `BP_ThirdPersonPlayerController` 导入警告待复核。

### 3. M1–M5 白模与 PIE（2026-12-22）
- 落地 `Source/ZeroStrafe/` 全部核心玩法（DataTypes、GameMode、Character、Combat、WaveManager、ExplosiveBarrel、EnemyBase、BossBase、HUD）及自动化测试 `ZeroStrafeCombatTests.cpp`、`ZeroStrafeArenaTests.cpp`；优先读 `/Game/ZeroStrafe/Data/`，当前回退读 `RawAssets/Data/*.csv`。
- `Scripts/ue/setup_mvp_arena.py` 已生成 `Content/ZeroStrafe/Maps/Lvl_MVPArena.umap`（5 组 11 点、8 桶）；`Scripts/blender/build_hero_rifle.py:425` 为主版 `SM_HeroRifle.fbx` 补齐 `Rifle_UV`（39,340 面，6 模块各 1 层 UV，重叠 0）。
- 实测（`G:\Workspace\UE_5.9`）：UBT 编译 Succeeded，建图退出 0，数据 54/54、FBX 9/9 通过；`Saved/Logs/CodexPIE.log` 中 `ZeroStrafe.Arena.Playthrough` 与 `ZeroStrafe.Combat.Rules` 均 Success（翻滚 0.192s 免伤 / 0.417s 扣血、油桶间隔 0.208s、狙击 1.201/0.200s、冲撞在 X=-4889 反弹、重开后 24 敌 3 波 5300 分胜利）。

---

# REPORT from dsh

### 1. S5 50 条 TTS 梗语音批量生成脚本（2026-12-22）
- 新增 `Scripts/audio/generate_tts_vo.py`：只读 `RawAssets/Data/v02_tts_manifest.json`，校验清单（50 条、`total_count`、`sample_rate_hz=48000`、`id`/`file_name` 唯一、`rate`/`pitch` 格式）；调用 `edge-tts` 将每条合成 MP3 到临时目录，再由 `ffmpeg` 转为 48 kHz / 16-bit PCM WAV，写临时 WAV 并用 Python `wave` 校验后原子替换到 `RawAssets/Audio/VO/`。支持 `--manifest`、`--output-dir`、`--edge-tts`、`--ffmpeg`、`--retries`。缺 `edge-tts` 或 `ffmpeg` 时退出 `2` 并给出安装命令；单条失败重试后继续其余条目，最终退出 `1`。
- 实测：`python Scripts/audio/generate_tts_vo.py`（edge-tts 7.4.2 装到临时目录 `%TEMP%\zero_strafe_edge_tts` 并以 `PYTHONPATH` 提供；ffmpeg 8.0.1）→ 退出码 `0`，`RESULT: PASS (50/50 WAV files at 48000 Hz, 16-bit PCM in O:\VS Code Community\project\Zero-Strafe\RawAssets\Audio\VO)`。
- 独立复核：`RawAssets/Audio/VO/` 的 50 个 WAV 与清单 `file_name` 一一对应（缺失 0 / 多余 0 / 非 WAV 残留 0）；`wave` 全部读回 `48000 Hz / 16-bit / PCM / 1 ch` 且数据长度与帧数一致、非静音（最小峰值 10175）；`ffprobe` 50/50 均为 `pcm_s16le,48000,1,16`；时长 3.336–7.488 s，合计 262.968 s，总大小 25,248,828 bytes。清单 mtime 保持 `17:06:52` 未变。
- 失败路径：PATH 仅 `C:\Windows\System32`（无 edge-tts/ffmpeg）→ 退出码 `2`，同时报两者缺失并打印 pip / winget 安装命令。首轮发现 edge-tts 会把负值 `--rate`/`--pitch` 误判为选项（清单含 21 条负值）；改为 `--voice=... / --rate=... / --pitch=... / --text=... / --write-media=...` 传参后，用 VO_09/VO_16 子集验证通过（退出码 `0`），再全量重跑通过。
- 备注：未改 `RawAssets/Data/v02_tts_manifest.json`、`Content/` 与原 MP3；edge-tts 仅装到临时目录，未改全局 Python 环境。无 edge-tts 时后续运行会按设计退出 `2` 并提示 `python -m pip install --user --upgrade edge-tts`。

### 2. S3 V0.2 角色与 Boss FBX 自动校验脚本（2026-12-22）
- 新增 `Scripts/tests/check_v02_assets.py`（Blender 5.3 headless，纯标准库 + `bpy`；默认校验 `RawAssets/Characters/`，`--assets-root` 可覆盖）。校验项与实测结果：
  - `RawAssets/Characters/Lily/Export/SK_Lily.fbx`：1 Mesh + 1 Armature（无其他对象）；无刚体/Joint（`rigidbody_world=None`、0 个 rigid_body 对象、0 个约束、0 个其他对象）；34 材质槽（无空槽）；4 套 UV（`UVMap/UV1/UV2/UV3`）；17 个 shape-key blocks（含 Basis，≤30）；1,032 骨、0 个 `*_end` 叶骨；身高 `1.6535 m`（1.60–1.70）、脚底 `min Z=0.0000`（容差 0.01 m）；223,515 三角面。
  - `RawAssets/Characters/Bosses/Export/SM_PhoebeChibi.fbx`：单 Mesh、无 Armature/其他对象、无骨骼与 Armature 修改器、Icosphere 引用 0；身高 `1.0138 m`（0.90–1.10）、脚底 `min Z=0.0000`；24,742 面、6 材质槽、1 套 UV。
  - `RawAssets/Characters/Bosses/Export/SM_PhrolovaChibi.fbx`：单 Mesh、无骨骼与 Armature 修改器、Icosphere 引用 0；身高 `0.9737 m`、脚底 `min Z=0.0000`；32,407 面、5 材质槽、1 套 UV。
- 实测命令：`& 'o:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_v02_assets.py` → 退出码 `0`，`RESULT: PASS (25 checks passed, 0 failed)`。
- 负向验证：临时根目录缺 Lily/Phrolova 文件，并放入改名 `IcosphereLeak`、脚底 `+0.5 Z`、Z 轴缩放 `0.7` 的 Phoebe FBX → 退出码 `1`，`RESULT: FAIL (4 checks passed, 5 failed)`，命中缺失文件、Icosphere、身高 `0.7096 m`、脚底 `0.5000 m`。
- 注：S3 依赖的 V2-1 三个 FBX 已由 Antigravity 产出（最终回读 `SK_Lily.fbx` mtime `16:41:13`）；本轮仅新增校验脚本，未改动 Antigravity 的导出文件。

### 3. S4 Pixabay 4 音效转 48 kHz / 16-bit PCM WAV（2026-12-22）
- 新增 `Scripts/audio/prepare_audio_wav.py`（仅标准库 + 本机解码器检测：`--ffmpeg` → `FFMPEG_PATH` → `PATH` → 可选 `imageio_ffmpeg`）。只读 `RawAssets/Audio/` 原 MP3，输出至 `RawAssets/Audio/Export/`；先写临时 WAV 并用 `wave` 验证 48 kHz / 16-bit / 非空后原子替换；无解码器退出 `2` 并输出安装提示，转换失败退出 `1`。支持 `--ffmpeg`、`--source-dir`、`--output-dir`。
- 实测 `python Scripts/audio/prepare_audio_wav.py` → 退出码 `0`，`RESULT: PASS (4/4 WAV files at 48000 Hz, 16-bit PCM ...)`；映射与输出：
  - `dragon-studio-gunshot-372470.mp3` → `sfx_wpn_dania_fire_01.wav`：48000 Hz / 16-bit PCM / 2 ch / 3.082 s（578.0 KiB）
  - `freesound_community-086230_headshotwav-40654.mp3` → `sfx_hit_headshot_ding.wav`：48000 Hz / 16-bit PCM / 1 ch / 1.008 s（94.6 KiB）
  - `freesound_community-sniper-rifle-5989.mp3` → `sfx_enemy_awp_fire.wav`：48000 Hz / 16-bit PCM / 2 ch / 2.616 s（490.6 KiB）
  - `soundreality-explosion-fx-343683.mp3` → `sfx_env_barrel_explode.wav`：48000 Hz / 16-bit PCM / 2 ch / 5.496 s（1030.6 KiB）
- 独立回读：`ffprobe` 对 4 个 WAV 均返回 `pcm_s16le`、`48000 Hz`、`16 bit`（声道数同源 2/1/2/2）；原始 4 个 MP3 转换前后 SHA-256 一致（未改动）。重复执行脚本退出码 `0`（覆盖同路径输出）。
- 失败路径：PATH 仅 `C:\Windows\System32`（无 ffmpeg）时退出码 `2`，报 `ERROR: no usable ffmpeg decoder found` 并打印 winget/choco/下载提示；用 4 个伪造 MP3 的临时源目录测试退出码 `1`、`RESULT: FAIL (0/4 converted, 4 failed)`，未留下临时或输出 WAV。
