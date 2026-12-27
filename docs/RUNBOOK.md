# docs/RUNBOOK.md — 构建、运行与测试说明

## 1. 环境前置（2026-12-27 同步）

| 组件 | 版本 / 路径 |
|---|---|
| OS / Shell | Windows / PowerShell 5.1 |
| 硬件 | AMD Ryzen 5 7500F / 31.6 GB RAM / NVIDIA GeForce RTX 3080 |
| Unreal Engine | `5.9.0`（CL 61469031）— **`G:\Workspace\UE_5.9`**（注册表 `HKCU:\...\Builds\5.9` 已指向此路径） |
| Blender | `5.3.1` — `O:\SteamLibrary\steamapps\common\Blender\blender.exe`（已装扩展 `mmd_tools` v4.5.14） |
| Visual Studio | VS Community 2022 `17.14` — `O:\C C++\vs2022`（MSVC `14.44.35217.0`，WinSDK `10.0.26100.0`） |
| GASP 样本工程 | `O:\VS Code Community\Documents\FabLibrary\GameAnimationSample`（UE 5.9 独立工程） |
| Git / Python / dotnet | Git `2.53.0` / Python `3.12` / dotnet（UE 自带 SDK `10.0`） |

## 2. UE 5.9 编译

推荐使用校验脚本（自动计耗时并过滤已知无害 Fab 警告）：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Scripts/tests/build_and_check.ps1 -EngineRoot "G:\Workspace\UE_5.9"
```

或直接调用 `Build.bat`：

```powershell
& 'G:\Workspace\UE_5.9\Engine\Build\BatchFiles\Build.bat' ZeroStrafeEditor Win64 Development '-Project=O:\VS Code Community\project\Zero-Strafe\ZeroStrafe.uproject' -WaitMutex -FromMsBuild
```

成功标志：`Result: Succeeded`，退出码 `0`。

### 常见故障速查
- **`Precompiled rules assembly ... UE5Rules.dll does not exist`**：去 Epic Games Launcher 对 UE 5.9 执行 **验证（Verify）** 补全缺失文件。
- **`LNK1104` 无法写入 DLL**：先正常关闭正在运行的 Unreal Editor 再编译。
- **`JsonReaderException: '0xFF' is an invalid start of a value`**：`ZeroStrafe.uproject` 被写成了 UTF-16 BOM，需转存为 **UTF-8 无 BOM**。
- **`UnrealEditor-Cmd.exe -run=pythonscript -script=...` 报错路径异常**：路径中含 `\u`（如 `Scripts\ue\...`）会被 UE 命令行解析器误转义，需统一传正斜杠 `O:/.../Scripts/ue/...`。

## 3. 打开编辑器与快捷试玩

- **方式 A（日常试玩最推荐，免开编辑器 UI 直进游戏窗口）**：
  - 赛博立体城寨主图（Round 2 完成后将设为默认启动图）：
    ```powershell
    & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'O:\VS Code Community\project\Zero-Strafe\ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_CyberHub_S01 -game -windowed -ResX=1600 -ResY=900
    ```
  - MVP 废墟竞技场（保留作为后台自动化回归基准图）：
    ```powershell
    & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'O:\VS Code Community\project\Zero-Strafe\ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_MVPArena -game -windowed -ResX=1600 -ResY=900
    ```
- **方式 B（完整编辑器 PIE）**：双击根目录 `ZeroStrafe.uproject`，直接点击顶部 **Play（PIE）** 即可试玩。
- 键位：`WASD` 移动、`Shift` 冲刺、`Left Ctrl` 翻滚、右键越肩开镜、左键射击、`R` 换弹/结束后重开、`F` 场景交互（远离交互点时为武器检视）、`G` 无敌模式开关（控制台亦支持 `ToggleGodMode`）、`Space` 跳跃。

## 4. 外部 CC0 贴图、GASP 动作与自动化装配命令

- **Poly Haven 2K CC0 PBR 贴图幂等拉取（原图由 `.gitignore` 隔离，换机后先执行本脚本）**：
  ```powershell
  python Scripts/assets/fetch_cc0_pbr.py
  ```
- **GASP Motion Matching 精选迁移与 DDC 预构建（仅在首次换机或重建 GASP 资产时执行）**：
  ```powershell
  $env:ZS_GASP_STAGE = 'copy'
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/Documents/FabLibrary/GameAnimationSample/GameAnimationSample.uproject' -run=pythonscript '-script=O:/VS Code Community/project/Zero-Strafe/Scripts/ue/setup_gasp_motion_matching.py' -NullRHI -unattended -nop4 -nosplash -nosound -NoLiveCoding -stdout -FullStdOutLogOutput '-abslog=O:/VS Code Community/project/Zero-Strafe/Saved/Logs/GaspCopy.log'

  $env:ZS_GASP_STAGE = 'configure'
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' -run=pythonscript '-script=O:/VS Code Community/project/Zero-Strafe/Scripts/ue/setup_gasp_motion_matching.py' -NullRHI -unattended -nop4 -nosplash -nosound -NoLiveCoding -stdout -FullStdOutLogOutput '-abslog=O:/VS Code Community/project/Zero-Strafe/Saved/Logs/GaspConfigure.log'
  ```
- **星尘弹道纯着色器材质重建与 DX12 SM6 预编译**：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' -run=pythonscript '-script=O:/VS Code Community/project/Zero-Strafe/Scripts/ue/setup_stardust_vfx_materials.py' -AllowCommandletRendering -unattended -nop4 -nosplash -nosound -NoLiveCoding -stdout -FullStdOutLogOutput '-abslog=O:/VS Code Community/project/Zero-Strafe/Saved/Logs/BuildStardustMats.log'
  ```
- **UE 自动化装配脚本（重定向动画、`WeaponSocket` 与 `BP_ThirdPersonCharacter`）**：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' -run=pythonscript '-script=O:/VS Code Community/project/Zero-Strafe/Scripts/ue/finalize_mvp_setup.py' -NullRHI -unattended -nop4 -nosplash -nosound -NoLiveCoding -stdout -FullStdOutLogOutput '-abslog=O:/VS Code Community/project/Zero-Strafe/Saved/Logs/MVPFinalizeSocketAndAnim.log'
  ```

## 5. 自动化校验与回归测试命令

- **数据表与城寨/台词 JSON 校验**：
  ```powershell
  python Scripts/tests/validate_data_tables.py
  ```
- **步枪 FBX 规范校验（Blender headless）**：
  ```powershell
  & 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_rifle_fbx.py -- --require-uv
  ```
- **V0.2 角色与 Boss FBX 校验（Blender headless）**：
  ```powershell
  & 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_v02_assets.py
  ```
- **V0.3–V0.4 赛博套件门禁校验（Blender headless，支持 `--kit a|b|all`，Round 2 起含 `dressing`）**：
  ```powershell
  & 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_cyber_kit.py -- --kit all
  ```
- **UE 全量自动化测试（NullRHI 离屏 PIE，运行全部 `ZeroStrafe.*` 用例）**：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_CyberHub_S01 -NullRHI -unattended -nop4 -nosplash -nosound -NoLiveCoding -NoScreenMessages -stdout -FullStdOutLogOutput "-abslog=$pwd/Saved/Logs/AutoTest.log" '-ExecCmds=Automation RunTests ZeroStrafe.' '-TestExit=Automation Test Queue Empty' '-LogCmds=LogZeroStrafe Log'
  ```
- **UE 日志与耗时体检（隔离引擎启动前自检错误，校验项目运行期 0 Error / 0 Warning）**：
  ```powershell
  python Scripts/tests/check_ue_logs_and_perf.py Saved/Logs/AutoTest.log
  ```
- 完整用例清单见 [docs/REF_ARENA_AND_TESTCASES.md](REF_ARENA_AND_TESTCASES.md)。

## 6. Git 操作与合规核验约定

- 单分支 `main`，远程 `origin = https://github.com/THOK1224/Zero-Strafe.git`，**推送前须确认工作区无未验收的半成品代码且第三方版权资产均被隔离**。
- 提交前确认第三方资产、GASP 迁移目录与 CC0 原始大图忽略规则生效（`RawAssets/Environments/Textures_CC0/manifest_attribution.json` 例外追踪）：
  ```powershell
  git check-ignore Content/Scene_UnfinishedBuilding/ Content/ZeroStrafe/Characters/ Content/ZeroStrafe/Audio/ Content/ZeroStrafe/Props/ Content/Characters/UEFN_Mannequin/ Content/ZeroStrafe/GASP/ Tools/ Plugins/KawaiiPhysics/Binaries/ RawAssets/Characters/ RawAssets/Audio/ RawAssets/References/ RawAssets/Environments/Textures_CC0/asphalt_03/
  ```
