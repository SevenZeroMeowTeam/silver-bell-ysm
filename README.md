# 银铃 · Yes Steve Model 模型包

银铃（silver_bell）的 YSM（Yes Steve Model 2.6.x）玩家模型移植。源模型是末日铃兰
（Apocalypse Zombies）模组里的 GeckoLib 骨骼模型。**独立分发，不写入模组、不进 jar**。

## 安装

1. 把 `art/ysm/silver_bell/` 整个文件夹拷到
   `.minecraft/config/yes_steve_model/custom/silver_bell/`；或把
   `art/ysm/silver_bell.zip` 直接放进 `custom/`（或交给 YSM 的「导入模型」）。
2. 进游戏后执行 `/ysm model reload`，在 YSM 衣柜选择「银铃」皮肤，或用命令应用：
   文件夹安装用 `/ysm model set <玩家名> silver_bell -`（模型 ID 即目录名）；
   zip 直接放进 `custom/` 时模型 ID 是 `silver_bell.zip`（YSM 2.6.5 实测，需带 `.zip`）。
3. 改过文件后 `/ysm model reload`。

## 动画行为

- **待机 = 戴上眼罩就地睡觉**：站立不动（没在挥动、没放轮盘动作、手里没枪）时，
  `player.post_swing` 控制器进入 `sleep_intro`，播放 `sleep_intro_anim`（戴眼罩、
  躺下入睡，5.6s），随后切到 `sleeping` 状态循环 `sleep_breath_loop`（熟睡呼吸，
  4.8s）。移动、挥动、打开轮盘或切到枪械任意一个都会立刻回到默认状态。
- **走路 / 奔跑 / 跳跃 / 飞行**：走路 `walk`；奔跑 `run`；跳跃/空中 `jump`、飞行
  `fly`（手写循环动作，腿部只做小幅弯曲，全程留在钟形裙摆内 —— 覆盖 YSM 内置默认
  `jump`/`fly` 的大幅抬腿）。`run` 的腿部摆幅缩放到 0.7 倍（`RUN_LEG_SCALE`）。
  生成器对 `walk/run/jump/fly` 逐帧做裙摆净空射线检查（当前最小余量
  `walk 0.46u`、`run 0.45u`、`jump 0.55u`、`fly 0.55u`，下限 0.1u）。
- **裙摆更蓬松、随风飘动**：16 片 `裙摆随动_00..15` 面板静止外张 10°
  （`SKIRT_FLARE_DEG`，引擎有效角度），面板横向加宽 1.12 倍让裙脚重新搭接；
  `walk/run/jump/fly` 里叠加循环风摆（幅度 4.5° / 5.5° / 6.5° / 6.5°，各面板按索引
  错开相位），风摆只向外张开，整体形成飘动波浪而不显得僵硬。
- **手持物正常显示、不穿裙**：原版物品和模组物品的手持模型全部显示（没有白名单）。
  钟形裙很宽，手臂自然下垂时手正贴在裙腰上，任何手持物都会从裙摆侧面穿出来——
  主模型在左右上臂各加一层外张空骨（`LeftArmRest` / `RightArmRest`），第三人称手臂
  总共外张 30°（`ARM_REST_TOTAL_DEG`），手离开裙腰：
  - 走路/奔跑/手写挥动（`mine`、`chop`、`gather`、`jump`、`fly`）保持外张——手里是
    方块这类没有持有姿态的物品时也不会蹭到裙摆；
  - 入睡、轮盘等 bbmodel 原动作把外张回收到原作者的 11°，保持原姿态；
  - YSM 内置 `arm`/`tac` 模板里动了上臂的片段（持剑/持枪/进食等）把外张回收成 YSM
    默认模型的 18°（模板按它设计，双手持枪等姿态原样成立），没动的手臂保持外张。
  回收通道只写在这两个空骨上，第一人称手臂模型没有它们，第一人称不受影响。
  只外张、不前抬：前抬会让模板姿态整体歪掉（左手离开护木）。
  手部方块挂在 `Left/RightHand`（第一人称手臂挪到 `Left/RightForeArm`）。
- **双手持枪时只隐藏副手物品**：副手物品的挂点是
  `LeftHand → LeftItemAnchor → LeftHandLocator`。TaCZ / Superb Warfare 的步枪、
  火箭筒、转管机枪、M2HB 以及 `tac:melee:*` 条目把 `LeftItemAnchor` 缩放到 0
  （模板动作不会去动这个空骨，副手持有动作覆盖不回来）；单手的
  `tac:hold/aim:pistol`、投掷物等条目不动它，副手物品照常显示。
- **末日铃兰枪械持枪姿态**：主手拿末日铃兰枪械时，`player.post_swing` 控制器进入
  `az_hold` 状态循环播放 `az_gun_hold`（复制 YSM 内置 `tac:hold:rifle`）；持枪奔跑
  切到 `az_run` 循环 `az_gun_run`（复制 `tac:run:rifle`，枪收在胸前，不再甩过裙子）。
  两者都与 TaCZ 的姿态/手臂位置齐平，并隐藏副手物品；放下枪后平滑回到默认状态。
- **四类独立挥动动作**（`player.post_swing` 控制器 + YSM 内置条件动画）：
  - **挥剑**：主手剑由 `arm.animation.json` 的 YSM 内置 `swing:sword` 播放横斩/上挑连段
    （不占用控制器；钉头锤 `swing$minecraft:mace`、副手剑 `swing_offhand:sword` 同理）；
  - **挖矿**：主手镐（原版 `#minecraft:pickaxes`、YSM `:pickaxe` 分类或
    `apocalypse_zombies:copper_pickaxe`）触发一次 `mine`（手写一次性举镐下挖动作，0.95s，
    首尾归零，不再使用 bbmodel 里头部/尾部不归零且依赖已拆出「银镐」骨的旧采矿片段）；
  - **砍树**：主手斧（`:axe`）触发一次 `chop`（举斧过肩下劈，0.85s，手写关键帧）；
  - **收集**：其余主手挥动（空手、铲、锄、其他模组物品）触发一次 `gather`
    （俯身探手拾取再收手，0.9s，手写关键帧），并显式排除已被 YSM 内置 `swing:*`
    接管的剑 / 长矛 / 骑枪 / 钓竿 / 投掷药水 / 钉头锤。
  三类控制器动作都是一次性片段，播完由 `q.all_animations_finished` 回到自动状态；
  原先的 `hammer`（敲打 · 工锤）不再用于通用攻击。
- **睡觉不缩放裙摆**：原 bbmodel 睡姿是仰躺、腿伸直并给裙摆叠 0.5 倍压扁，小腿会从
  裙摆开口伸出去。现在 `sleep_in` / `sleep_breath` / `idle_nap` 里去掉裙摆缩放，
  改为身体躺平时叠加屈膝 98°、脚背前伸 30°（引擎有效角度）把小腿收回裙内，熟睡循环
  全程保持屈膝。按引擎旋转约定离线推算：整个呼吸循环里腿离裙摆外壳 ≥1.7u，
  脚离地 ≥2.7u。
- **轮盘动作（仅手动）**：`water`（浇水）、`sleep_in`（戴眼罩入睡）、
  `sleep_breath`（熟睡呼吸）、`idle_snack`（尾巴掏零食）、`idle_nap`（眼罩小憩）、
  `idle_book`（手持 Z 字书）、`idle_whale`（尾巴放收迷你蓝鲸）、`dance`（舞蹈）共 8 段，
  只通过 YSM 的 Z 轮盘选择；`ysm.json` 的 `extra_animation` 使用规范键
  `extra0..extra7` 映射到动画名，并由 `lang/zh_cn.json` / `lang/en_us.json` 提供
  `properties.extra_animation.extraN` 显示名；不会在平时无故自动播放。按住移动键时
  YSM 会自动中止轮盘动作，回到走/跑等状态动画（Alt+L 可锁定轮盘动作以便第三人称查看）。
- **迷你蓝鲸**：图集 tex1 中的鲸鱼贴花区域（106×104）单独用 Lanczos 平滑放大，
  鲸体 4180 片像素面片单独用 0.01u 纸片厚度烘焙（其余网格 0.1u），在 `idle_whale`
  31× / `dance` 45× 缩放后仍是清晰像素小人；其余脸部/服装区域保持 2× 最近邻像素风。
- **手持 / 左手持物（`arm`）**：移植 YSM 内置默认模型（CC0）的 57 段条件动作：
  主手/副手 × 空手、剑、镐、斧、铲、锄、弓、弩、装填弩、盾、钓竿、长矛/骑枪、
  投掷药水、进食、饮用、望远镜，以及 `$minecraft:mace` 等精确物品；原版与大多数
  模组物品都会按类别自动匹配，含左手（副手）持物品的 `hold_offhand:*` /
  `use_offhand:*` / `swing_offhand:*`。
- **枪械（`tac`）**：移植同一来源的 64 段 TaCZ / Superb Warfare 第三人称枪械动作
  （`tac:hold/aim/reload/run/climb/melee`、`tac:mainhand/offhand:grenade`、
  `$tacz:minigun`、`$superbwarfare:minigun`、`superbwarfare:lunge_mine_*` 等），
  YSM 2.6.5 检测到这两个模组后自动驱动；其中 45 段双手持枪条目隐藏副手物品。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `art/silver_bell/silver_bell.bbmodel` | 真相源（Blockbench 5.0 导出，勿手改产物） |
| `art/ysm/silver_bell/` | YSM 模型包：清单 + 主模型/手臂模型 + 动画 + 控制器 + 图集 |
| `art/ysm/silver_bell.zip` | 确定性打包，可直接导入 YSM |
| `art/ysm/README.md` | 模型包技术说明（烘焙方式、动画拆分、已知坑） |
| `art/silver_bell/README.md` | 源模型美术台账 |
| `tools/silver_bell_ysm.py` | bbmodel → YSM 包生成器（支持 `--check`） |
| `tools/silver_bell_build.py` | 与模组仓库共用的转换核心（辅助函数） |
| `tools/ysm_default/` | 移植模板：YSM 2.6.5 内置默认模型（CC0）的 `arm.animation.json` / `tac.animation.json` |
| `tools/ysm_actions.json` | 手写关键帧：挖矿 `mine`、砍树 `chop`、收集 `gather`、跳跃 `jump`、飞行 `fly`（bbmodel 坐标） |

## 生成 / 校验

```bash
pip install -r requirements.txt
py tools/silver_bell_ysm.py            # 从源 bbmodel 重生成（自动 .bak）
py tools/silver_bell_ysm.py --check    # 只校验与盘上产物是否一致，不写
```

Windows 控制台若中文乱码，先 `set PYTHONIOENCODING=utf-8`（乱码只影响显示，不影响文件）。

## 已知限制

- YSM 只渲染 Bedrock `cubes`：bbmodel 的 103 个 mesh 元素已逐面烘焙成薄方块
  （839 个角色原方块 + 8784 个烘焙块；原「银镐」骨拆出角色主模型），三角面补成
  半片平行四边形，误差 ≤0.1025 单位。
- 13 片细长三角的顶点 UV 偏移最大 78.8px（图集 512 宽，≈15%），预期在正常视距下
  为纯色过渡；鲸鱼本体网格 UV 偏差 ≤1.5px。
- 主模型按 YSM 默认骨架改名并补了 8 个零方块传力空骨、1 个副手物品空骨
  `LeftItemAnchor` 和 2 个手臂外张空骨（130 骨），`arm`/`tac` 模板中银铃不存在的默认
  脸骨/头发/内置枪模通道会被 YSM 忽略；第一人称手臂模型保持 6 骨。
- 手臂外张偏移在走路/奔跑时也保留，所以手里没有持有姿态（方块、空手）走跑时手臂
  比原模型更向外张开；约 6u 大小的方块在走路摆臂的极点仍可能有一个角贴进裙子上沿。
- 数据层验证已覆盖结构自检、12 个产物（含 `lang/` 两份与 zip）的字节级 `--check`、
  鲸鱼 UV/厚度/缩放上限、模板骨骼白名单与手写动作首尾归零、全部关键帧时间非负、
  全部自动状态 `walk/run/jump/fly` 逐帧裙摆净空（射线检查腿部顶点不穿出裙摆外壳）。
- Forge 1.20.1 / YSM 2.6.5 实机（2026-12-20）已验证：迷你蓝鲸像素清晰，主手剑/弓、
  副手盾/剑姿态切换，Superb Warfare AK-47 / TaCZ 持枪姿态与第一人称手臂正常生效，
  末日铃兰枪械持枪姿态与 TaCZ 齐平；挥剑（`swing:sword`）、挖矿（钻石镐手写
  `mine`）、砍树（钻石斧 `chop`）、收集（铁锹/空手 `gather`）四个挥动动作各自独立
  触发，挖掘不再自动弹出轮盘动作；跳跃/跑步时腿部不再穿过裙摆，裙摆随动作飘动。
- 2026-12-22 的改动（待机就地睡觉、裙摆不缩放靠屈膝收腿、裙摆外张 10°、手臂外张
  让手持物不穿裙、双手持枪隐藏副手物品）已通过上述离线校验，并按引擎旋转约定逐帧
  推算；游戏内确认了睡姿朝向与裙摆形态，但这一版的整批复验（持物走路/跑步、睡姿
  小腿不外露、持枪时副手隐藏）尚未执行。

## 许可证

- 代码（`tools/`）：GPL-3.0-or-later，见 `LICENSE`
- 美术（`art/`）：CC BY-NC-ND 4.0

## 相关

- 模组仓库：[SevenZeroMeowTeam/apocalypse_zombies](https://github.com/SevenZeroMeowTeam/apocalypse_zombies)
