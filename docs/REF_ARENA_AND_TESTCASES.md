# docs/REF_ARENA_AND_TESTCASES.md — 战区布局、音效清单与测试用例

> 已按单源原则从 `REPORT from Gemini (Web)` 清洗合并：统一地面原点基准（`Z=0` 为底面，断桥桥面 `Z=420` 落地桥墩），油桶锁定 **8 个**（`B1–B8` 严格对齐 `SPEC.md` `5–8 个`），移除未立项的“抢烤串硬直”用例。

---

## 1. 100m × 100m 废土竞技场布局

- 坐标系（UE5 左手系，cm）：`+X` 北、`-X` 南、`+Y` 东、`-Y` 西、`+Z` 上；边界 `X, Y ∈ [-5000, +5000]`。
- **统一放置基准**：静态掩体与建筑默认底面贴地（`Z=0`）；油桶 `B1–B8` 高 `120cm`，若原点在几何中心则放 `Z=60`；断桥 `LM_BrokenOverpass` 桥面顶面在 `Z=420`，桥墩延伸落地至 `Z=0`。

```text
                       Y = -5000 (西)          Y = 0          Y = +5000 (东)
         +X = +5000 (北) +--------------------------------------------------+
                         |############ [SG_NorthGate] 军用路障大门 #########|
                         |#  [B7]         (4200, 0)                  [B8]  #|
                         |#      +----------------------------------+      #|
                         |#      |   [LM_BossPlaza] 北侧穹顶广场     |      #|
                         |#      |   [SG_BossPlaza] (2800, 0)       |      #|
                         |#      +----------------------------------+      #|
                         |#  [Ramp_N]     [C_North_L]    [C_North_R]       #|
                         |#    /  \         [B5]            [B6]           #|
                         |# +--------+                           +--------+#|
                         |# |高架断桥|      +------------+       | 废弃   |#|
                         |# |顶面Z420|      | [LM_Center]| [B3]  | 加油站 |#|
  Y = -5000 (西)         |# | ZywOo  | [B2] | (0, 0, 0)  |       |(0,3400)|#|  Y = +5000 (东)
                         |# +--------+      +------------+       | [B4]   |#|
                         |#    \  /                              +--------+#|
                         |#  [Ramp_W]    [C_Mid_W]      [C_Mid_E]          #|
                         |# [SG_WestOverpass]                   [SG_East   #|
                         |#  (-2200, -3400)                     GasStation]#|
                         |#      [B1]      [C_South_M]      [C_South_E]    #|
                         |#                   |P_Spawn (-3800,0)|          #|
                         |####################+-----------------+##########|
         -X = -5000 (南) +--------------------------------------------------+
```

| ID | 类别 | 坐标 `(X, Y, Z)` cm | 尺寸 `(长×宽×高)` cm | Yaw (°) | 说明 |
|---|---|---|---|---:|---|
| `P_Spawn` | 出生点 | `(-3800, 0, 100)` | `100×100×200` | `0` | 面向北侧中央环岛 |
| `SG_NorthGate` | 刷怪组 | `(4200, 0, 100)` | `Y: -800/0/+800` | `180` | Wave 1/2 `iM` 主入口 |
| `SG_EastGasStation` | 刷怪组 | `(-1400, 3600, 100)` | `X: -2000/-1400/-800` | `-90` | 侧翼 `iM` |
| `SG_WestOverpass` | 刷怪组 | `(-2200, -3400, 100)` | `Y: -3800/-3000` | `45` | `NiKo` 刷新点 |
| `SG_HighBridge` | 刷怪组 | `(0, -3200, 520)` | `200×200×200` | `90` | `ZywOo` 高台（站立桥面 `Z=420`） |
| `SG_BossPlaza` | 刷怪组 | `(2800, 0, 180)` | `Y: -450/+450` | `180` | 双 Boss 登场区 |
| `LM_BrokenOverpass` | 地标 | `(0, -3200, 0)` | `3600×1200×420` | `0` | 顶面 `Z=420`，桥墩落地 `Z=0` |
| `Ramp_N` | 斜坡 | `(2100, -3200, 0)` | `900×600×420` | `180` | 约 25° 坡，连至桥面 `Z=420` |
| `Ramp_W` | 斜坡 | `(-2100, -3200, 0)` | `900×600×420` | `0` | 高台双通动线 |
| `LM_GasStation` | 地标 | `(0, 3400, 0)` | `2400×1600×550` | `-90` | 废弃加油站 |
| `LM_CentralPlaza` | 地标 | `(0, 0, 0)` | `1400×1200×280` | `30` | 中央掩体，可挡 `ZywOo` 激光 |
| `LM_BossPlaza` | 地标 | `(2800, 0, 0)` | `2000×3200×50` | `0` | Boss 广场 |
| `C_South_M` | 低掩体 | `(-2500, -200, 0)` | `500×120×135` | `10` | 南侧路障 |
| `C_South_E` | 半高掩体 | `(-2400, 1800, 0)` | `480×210×175` | `-35` | 废旧皮卡 |
| `C_Mid_W` | 高掩体 | `(-1200, -1600, 0)` | `600×240×260` | `20` | 货运集装箱 |
| `C_Mid_E` | 低掩体 | `(-1100, 1700, 0)` | `450×150×130` | `-15` | 沙袋防撞墩 |
| `C_North_L` | 高掩体 | `(1500, -1400, 0)` | `400×180×240` | `-25` | 断裂广告牌基座 |
| `C_North_R` | 低掩体 | `(1500, 1400, 0)` | `460×195×155` | `40` | 报废警车 |
| `B1`–`B8` | 油桶（共 8 个） | `(-2600,-1900,60)`、`B2(0,-1100,60)`、`B3(100,1250,60)`、`B4(-350,3100,60)`、`B5(1750,-1000,60)`、`B6(1750,1000,60)`、`B7(3850,-900,60)`、`B8(3850,900,60)` | `半径40×高120` | `0` | 中心 `Z=60`（底面贴地 `Z=0`）；连锁引爆测试在自动化测试图临时放双桶验证 |

---

## 2. 音效与语音检索清单

| 分类 | 文件名 (`snake_case`) | 用途 | 检索关键词（中 / 英） | TTS |
|---|---|---|---|---|
| 玩家武器 | `sfx_wpn_dania_fire_01` | 达妮娅步枪单发枪声（3 变体） | 科幻步枪枪声 / `sci fi rifle shot punchy` | 否 |
| 玩家武器 | `sfx_wpn_dania_fire_tail` | 废墟空旷尾音 | 枪声回声 / `gunshot outdoor tail echo` | 否 |
| 玩家武器 | `sfx_wpn_dania_reload_out` / `in` | 退弹匣 / 插匣拉栓 | `rifle magazine out click` / `magazine in bolt rack` | 否 |
| 玩家武器 | `sfx_wpn_dania_dry_fire` / `inspect` | 空仓咔哒 / 检视嗡鸣 | `gun dry fire click` / `weapon handling sci fi hum` | 否 |
| 玩家动作 | `sfx_ply_footstep_concrete` / `dodge_whoosh` / `aim_in` | 脚步 / 翻滚破风 / 开镜提示 | `footstep concrete rubble` / `dodge roll cloth whoosh` / `ads scope subtle tech click` | 否 |
| 命中反馈 | `sfx_hit_body_marker` / `headshot_ding` / `kill_confirm` | 命中 / 爆头 / 击杀 | `hitmarker crisp tick` / `headshot dink helmet ping` / `kill confirm punch chime` | 否 |
| 玩家受击 | `sfx_ply_hurt_impact` | 中弹闷响 | `bullet impact vest thud` | 否 |
| 敌人武器 | `sfx_enemy_ak_fire` / `deagle_fire` / `awp_charge` / `awp_flash` / `awp_fire` | iM AK / NiKo 沙鹰 / ZywOo 蓄能+白闪+开枪 | `ak47 assault rifle shot` / `desert eagle heavy pistol shot` / `sniper laser lock charge hum` / `target lock beep high pitch` / `awp heavy sniper shot bolt` | 否 |
| 梗音效 | `sfx_meme_niko_desk_slam` / `zywoo_clutch_aura` | 拍桌 / 残局觉醒 | `angry desk slam bang` / `powerup golden aura surge` | 否 |
| Boss | `sfx_boss_chibi_bounce` / `phoebe_slam` / `phoebe_laser_orb` / `phrolova_charge` / `phrolova_boom` | 蹦跳 / 砸地 / 弹幕 / 冲撞反弹 / 音符爆炸 | `cartoon boing rubber bounce` / `heavy ground slam shockwave` / `holy magic orb shoot` / `dash charge pinball bounce impact` / `musical resonance explosion` | 否 |
| 环境/UI | `sfx_env_barrel_explode` / `crate_break` / `amb_wasteland_wind` / `ui_wave_start` / `ui_boss_warning` / `ui_victory_fanfare` | 油桶 / 木箱 / 风声 / 开波 / Boss 警报 / 胜利 | `fuel barrel explosion debris` / `wood crate smash shatter` / `post apocalyptic wind loop` / `tactical radio horn wave start` / `boss incoming siren alarm` / `victory fanfare synth` | 否 |
| 语音 | `vo_im_lines` / `vo_niko_lines` / `vo_zywoo_lines` / `vo_phoebe_chibi` / `vo_phrolova_chibi` | 各角色台词（见 `RawAssets/Data/dialogues_and_hud.json`） | 按台本生成 | **是** |

---

## 3. 功能与边界验收测试用例表

| CaseID | 模块 | 前置条件 | 操作步骤 | 预期结果 | 自动化 |
|---|---|---|---|---|---|
| `TC-MOV-01` | 移动冲刺 | 玩家静止在 `P_Spawn` | `W/A/S/D` 移动 2s，再按住 `Shift` 冲刺 2s 后松开 | 速度匹配配置，退出冲刺无瞬移 | 是 |
| `TC-MOV-02` | 移动冲刺 | 正在冲刺 | 按住右键进入越肩开镜 | 自动退出冲刺并降至开镜移速 | 是 |
| `TC-MOV-03` | 移动冲刺 | 位于 `Ramp_N` 底部 | 冲刺登顶断桥至 `Z=420` | 无卡脚抖动或穿模 | 否 |
| `TC-DOD-01` | 翻滚无敌 | 满血静止 | 子弹命中前 1 帧未翻滚 | 正常扣血并触发受击反馈 | 是 |
| `TC-DOD-02` | 翻滚无敌 | 无敌窗 `0.05s–0.35s` | 翻滚 `t=0.20s` 承受 65 伤 | 保持满血无硬直 | 是 |
| `TC-DOD-03` | 翻滚无敌 | 翻滚总时长 `0.55s` | 翻滚 `t=0.40s` 承受伤害 | 正常扣血（窗口严格关闭） | 是 |
| `TC-DOD-04` | 翻滚物理 | 莉莉启用 `KawaiiPhysics` | 连续翻滚 5 次并快转身 | 无拉丝炸毛，0.5s 内回垂 | 否 |
| `TC-AIM-01` | 越肩开镜 | 默认 `FOV=90 / Arm=320` | 右键按住 1s 后松开 | 平滑插值至 `62 / 155`，松开平滑恢复 | 是 |
| `TC-AIM-02` | 越肩开镜 | 同上 | 1s 内连点右键 8 次 | 不卡死开镜态，不穿头 | 是 |
| `TC-AIM-03` | 开镜散布 | 距靶墙 30m | 腰射/开镜各连射 20 发 | 开镜包络显著小于腰射（`0.45°` vs `2.4°`） | 是 |
| `TC-WPN-01` | 射击换弹 | 弹匣 `32/256` | 按住左键打空 | 约 `10.5 发/s`，自动换弹 `1.85s` → `32/224` | 是 |
| `TC-WPN-02` | 换弹锁枪 | 弹匣 `15/256` | 按 `R` 后 `0.8s` 时猛点左键 | 换弹期严格锁枪，满 `1.85s` 才可射击 | 是 |
| `TC-WPN-03` | 备弹耗尽 | 强制 `1/0` | 打空后连点左键和 `R` | 空仓咔哒+备弹耗尽提示，不死循环换弹 | 是 |
| `TC-WPN-04` | 爆头判定 | 静止 `iM` (120 HP) | 射躯干/头部各 1 枪 | 躯干 `26.0`，头部 `46.8`（1.8x） | 是 |
| `TC-WPN-05` | 武器检视 | 非射击态 | 按 `F` 检视，中途按左键/右键/翻滚 | 平滑旋转展示，输入可瞬间打断不卡歪 | 否 |
| `TC-AI-IM-01` | iM 跑打 | 锁定玩家进入 1400cm | 观察 10s | 持续横移约 `540cm/s`，开火不停步 | 是 |
| `TC-AI-IM-02` | iM 散布 | 静止立于 1400cm | 让 `iM` 连射 30 发 | 大散布压迫（`7.5°`），不激光锁头 | 是 |
| `TC-AI-NK-01` | NiKo 边界 | 玩家在 `NiKo` 前偏侧 `119°`（`Dot≈-0.4848`） | 命中 1 枪 | 不触发马枪，正常高精度（`0.8°`）反击 | 是 |
| `TC-AI-NK-02` | NiKo 边界 | 玩家在 `NiKo` 后偏侧 `121°`（`Dot≈-0.5150`） | 命中 1 枪 | 触发马枪：连空 3 枪 `±30°` + 拍桌 + `2.0s` 硬直 | 是 |
| `TC-AI-NK-03` | NiKo 恢复 | 处于 `2.0s` 硬直 | 等待硬直结束 | 正常恢复反击，彩蛋进入冷却防无限循环 | 是 |
| `TC-AI-ZY-01` | ZywOo 时序 | 视线直达 | 记录红线/白闪/开枪时间戳 | 红线 `1.20s` → 白闪 `0.20s`（误差 ≤0.05s）→ 65 伤 | 是 |
| `TC-AI-ZY-02` | ZywOo 躲避 | 同上 | 白闪 `0.20s` 内横向翻滚 | 零伤躲避 | 是 |
| `TC-AI-ZY-03` | ZywOo 残局 | 存活 `iM` + `ZywOo` | 击杀 `iM`（存活 2→1） | 移速 `400→600`、冷却减半、启用金边描边 | 是 |
| `TC-AI-ZY-04` | ZywOo 反向 | 同上 | 先杀 `ZywOo` 留 `iM` | 不触发残局横幅，存活数正常减为 1 | 是 |
| `TC-WAV-01` | 波次推进 | Wave 1 | 击杀全部 8 名 `iM` | 倒计时 `5s` 后刷新 Wave 2 全部 3 组 | 是 |
| `TC-WAV-02` | 全清胜利 | Wave 3 | 清空全部 8 目标 | 延迟 `8s` 弹出胜利结算与总分/耗时 | 是 |
| `TC-WAV-03` | 失败重开 | 任意波次 | 血量归零后按 `R` | 冻结输入→按 `R` 彻底重置无残留 | 是 |
| `TC-ENV-01` | 油桶衰减 | 敌人距油桶 `100/350/700cm`（半径 `500cm`） | 打爆油桶 | 近满伤 / 衰减伤 / `0` 伤 | 是 |
| `TC-ENV-02` | 连锁引爆 | 测试图放两桶距 `220cm` | 仅射爆一桶 | `0.15–0.25s` 后引爆另一桶，`bHasExploded` 防重入 | 是 |
| `TC-ENV-03` | Chaos 木箱 | 面对可破坏木箱 | 连射 5 发 | 破碎解体，5s 后淡出不留碰撞 | 否 |
| `TC-BOS-01` | 菲比砸地 | 玩家距 `400cm` | 分别测试静止与踩点翻滚 | 红圈预警 `650cm`；静止扣 45 伤，翻滚免疫 | 是 |
| `TC-BOS-02` | 弗糯糯冲撞 | 发动 `1100cm/s` 冲撞 | 翻滚躲避让其撞墙 | 弹性反弹 + Q 弹缩放，不穿外墙 | 是 |
| `TC-BOS-04` | Boss 血条 | 双 Boss 同场 | 击杀其中之一 | 对应血条清零隐藏，另一 Boss 正常作战 | 是 |
| `TC-PRF-01` | 稳帧检查 | Wave 3 满编 1080p | 激战 60s 采样 | 平均 ≥60 FPS、1% Low ≥45 FPS | 是 |
| `TC-PRF-02` | 打包完整性 | V0.1 完成 | 执行 `Windows Development` 打包并跑 3 波 | 0 Error，插件与 DataTable 正常加载 | 是 |
| `TC-PRF-03` | 合规红线 | 发布演示前 | 核查 `.gitignore`/打包/借物表 | 第三方模型不入库、不公开分发 `.exe`、借物表完整 | 否 |
