# docs/RUNBOOK.md — 构建、运行与测试说明

## 1. 环境前置（2026-12-22 实测同步）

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

## 3. 打开编辑器与快捷试玩 MVP

- **方式 A（日常试玩最推荐，免开编辑器界面直进游戏窗口）**：复用本地 DDC 缓存，跳过编辑器 UI 与内容浏览器加载：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' 'O:\VS Code Community\project\Zero-Strafe\ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_MVPArena -game -windowed -ResX=1600 -ResY=900
  ```
- **方式 B（完整编辑器 PIE）**：双击根目录 `ZeroStrafe.uproject`，编辑器默认加载 `/Game/ZeroStrafe/Maps/Lvl_MVPArena`，直接点击顶部 **Play（PIE）** 即可试玩（无需手动配置 `WeaponSocket` 或 `ABP_Lily`）。
- 键位：`WASD` 移动、`Shift` 冲刺、`Left Ctrl` 翻滚、右键越肩开镜、左键射击、`R` 换弹/结束后重开、`F` 武器检视、`G` 无敌模式开关（控制台亦支持 `ToggleGodMode`）、`Space` 跳跃。
- V0.3 新场景将在独立关卡 `/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01` 中构建，不影响 `Lvl_MVPArena`。

## 4. 自动化校验与测试命令

- **数据表与台词 JSON 校验**：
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
- **V0.3 赛博套件 Kit A 门禁校验（Blender headless）**：
  ```powershell
  & 'O:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --offline-mode --python-exit-code 1 --python Scripts/tests/check_cyber_kit.py
  ```
- **星尘弹道纯着色器材质重建与 DX12 SM6 预编译**：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' -run=pythonscript '-script=O:/VS Code Community/project/Zero-Strafe/Scripts/ue/setup_stardust_vfx_materials.py' -AllowCommandletRendering -unattended -nop4 -nosplash -nosound -NoLiveCoding -stdout -FullStdOutLogOutput '-abslog=O:/VS Code Community/project/Zero-Strafe/Saved/Logs/BuildStardustMats.log'
  ```
- **UE 自动化装配脚本（重定向动画、`WeaponSocket` 与 `BP_ThirdPersonCharacter`）**：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' -run=pythonscript '-script=O:/VS Code Community/project/Zero-Strafe/Scripts/ue/finalize_mvp_setup.py' -NullRHI -unattended -nop4 -nosplash -nosound -NoLiveCoding -stdout -FullStdOutLogOutput '-abslog=O:/VS Code Community/project/Zero-Strafe/Saved/Logs/MVPFinalizeSocketAndAnim.log'
  ```
- **UE 自动化测试（NullRHI 离屏 PIE，含 `Arena.Playthrough` / `Combat.Rules` / `Polish.AnimAndTracer`）**：
  ```powershell
  & 'G:\Workspace\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'O:/VS Code Community/project/Zero-Strafe/ZeroStrafe.uproject' /Game/ZeroStrafe/Maps/Lvl_MVPArena -NullRHI -unattended -nop4 -nosplash -nosound -NoLiveCoding -NoScreenMessages -stdout -FullStdOutLogOutput "-abslog=$pwd/Saved/Logs/AutoTest.log" '-ExecCmds=Automation RunTests ZeroStrafe.Polish.AnimAndTracer+ZeroStrafe.Arena.Playthrough+ZeroStrafe.Combat' '-TestExit=Automation Test Queue Empty' '-LogCmds=LogZeroStrafe Log'
  ```
- 完整用例清单见 [docs/REF_ARENA_AND_TESTCASES.md](REF_ARENA_AND_TESTCASES.md)。

## 5. Git 操作约定

- 单分支 `main`，远程 `origin = https://github.com/THOK1224/Zero-Strafe.git`，**用户确认前暂不 `git push`**。
- 提交前确认第三方资产与超大文件忽略规则生效：
  ```powershell
  git check-ignore Content/Scene_UnfinishedBuilding/ Content/ZeroStrafe/Characters/ Content/ZeroStrafe/Audio/ Content/ZeroStrafe/Props/ Tools/ Plugins/KawaiiPhysics/Binaries/ RawAssets/Characters/ RawAssets/Audio/ RawAssets/References/
  ```
