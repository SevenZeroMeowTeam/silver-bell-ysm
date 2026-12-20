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

- **自动播放（主状态）**：静止时 `idle`（银铃待机，尾巴与迷你蓝鲸）；走路 `walk`；
  奔跑 `run`；跳跃/空中 `jump`、飞行 `fly`（手写循环动作，腿部只做小幅弯曲，
  全程留在钟形裙摆内 —— 覆盖 YSM 内置默认 `jump`/`fly` 的大幅抬腿，修复跳跃时
  腿部穿出裙子的问题）。
- **跑步不穿裙**：`run` 的腿部摆幅整体缩放到 0.7 倍（`RUN_LEG_SCALE`），保留跑步节奏
  同时让大腿/小腿留在裙摆内；生成器对 `idle/walk/run/jump/fly` 全部自动状态做逐帧
  裙摆净空射线检查（当前最小余量 `run 0.34u`、`idle 0.31u`、`walk 0.42u`，
  下限 0.1u）。
- **裙摆随风飘动**：16 片 `裙摆随动_00..15` 面板在 idle/walk/run/jump/fly 里叠加
  循环风摆关键帧（idle 2.5° / walk 3.0° / run 5° / jump 6° / fly 6°），各面板按索引
  相位错开，整体轻微向外张开并沿裙周形成飘动波浪。
- **手持物显示白名单**：YSM 的手持物定位骨 `RightHandLocator` / `LeftHandLocator`
  缩放写入 Molang 表达式，只对模组枪械返回 1，**隐藏原版物品与其他普通物品**：
  - TaCZ `tacz:modern_kinetic_gun`；
  - Superb Warfare 枪械标签 `superbwarfare:gun`；
  - 末日铃兰 `apocalypse_zombies:` 枪械（`awm`、`m1_garand`、`rsc_1917`、
    `mosin_nagant`、`kar98k`、`win94`、`crossbow`、`uzi`、`ump45`、`s686`、`colt_1878`）。
  手部方块已从定位骨挪到 `Left/RightHand`（第一人称手臂挪到 `Left/RightForeArm`），
  隐藏原版物品时手不会跟着消失。
- **末日铃兰枪械持枪姿态**：主手拿上述末日铃兰枪械时，`player.post_swing` 控制器进入
  `az_hold` 状态并循环播放 `az_gun_hold`（从 YSM 内置 `tac:hold:rifle` 复制的步枪持枪
  姿态），与 TaCZ 的持枪姿态/手臂位置齐平；放下枪后平滑回到默认状态。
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
- **轮盘动作（仅手动）**：`water`（浇水）、`sleep_in`（戴眼罩入睡）、
  `sleep_breath`（熟睡呼吸）、`idle_snack`（尾巴掏零食）、`idle_nap`（眼罩小憩）、
  `idle_book`（手持 Z 字书）、`idle_whale`（尾巴放收迷你蓝鲸）、`dance`（舞蹈）共 8 段，
  只通过 YSM 的 Z 轮盘选择；`ysm.json` 的 `extra_animation` 使用规范键
  `extra0..extra7` 映射到动画名，并由 `lang/zh_cn.json` / `lang/en_us.json` 提供
  `properties.extra_animation.extraN` 显示名；不会在平时无故自动播放。按住移动键时
  YSM 会自动中止轮盘动作，回到走/跑等状态动画（Alt+L 可锁定轮盘动作以便第三人称查看）。
- **迷你蓝鲸**：图集 tex1 中的鲸鱼贴花区域（106×104）单独用 Lanczos 平滑放大，
  鲸体 4180 片像素面片单独用 0.01u 纸片厚度烘焙（其余网格 0.1u），在 idle 31× /
  dance 45× 缩放后仍是清晰像素小人；其余脸部/服装区域保持 2× 最近邻像素风。
- **手持 / 左手持物（`arm`）**：移植 YSM 内置默认模型（CC0）的 57 段条件动作：
  主手/副手 × 空手、剑、镐、斧、铲、锄、弓、弩、装填弩、盾、钓竿、长矛/骑枪、
  投掷药水、进食、饮用、望远镜，以及 `$minecraft:mace` 等精确物品；原版与大多数
  模组物品都会按类别自动匹配，含左手（副手）持物品的 `hold_offhand:*` /
  `use_offhand:*` / `swing_offhand:*`。
- **枪械（`tac`）**：移植同一来源的 64 段 TaCZ / Superb Warfare 第三人称枪械动作
  （`tac:hold/aim/reload/run/climb/melee`、`tac:mainhand/offhand:grenade`、
  `$tacz:minigun`、`$superbwarfare:minigun`、`superbwarfare:lunge_mine_*` 等），
  YSM 2.6.5 检测到这两个模组后自动驱动。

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
- 主模型按 YSM 默认骨架改名并补了 8 个零方块传力空骨（127 骨），`arm`/`tac` 模板中
  银铃不存在的默认脸骨/头发/内置枪模通道会被 YSM 忽略；第一人称手臂模型保持 6 骨。
- 数据层验证已覆盖结构自检、12 个产物（含 `lang/` 两份与 zip）的字节级 `--check`、
  鲸鱼 UV/厚度/缩放上限、模板骨骼白名单与手写动作首尾归零、全部自动状态
  `idle/walk/run/jump/fly` 逐帧裙摆净空（射线检查腿部顶点不穿出裙摆外壳）；
  Forge 1.20.1 / YSM 2.6.5 实机已验证：迷你蓝鲸像素清晰，主手剑/弓、副手盾/剑
  姿态切换，Superb Warfare AK-47 / TaCZ 持枪姿态与第一人称手臂正常生效，原版物品
  手持模型被隐藏而模组枪械可见，末日铃兰枪械持枪姿态与 TaCZ 齐平；挥剑
  （`swing:sword`）、挖矿（钻石镐手写 `mine`）、砍树（钻石斧 `chop`）、收集
  （铁锹/空手 `gather`）四个挥动动作各自独立触发，挖掘不再自动弹出轮盘动作；
  跳跃/跑步时腿部不再穿过裙摆，裙摆随动作飘动。

## 许可证

- 代码（`tools/`）：GPL-3.0-or-later，见 `LICENSE`
- 美术（`art/`）：CC BY-NC-ND 4.0

## 相关

- 模组仓库：[SevenZeroMeowTeam/apocalypse_zombies](https://github.com/SevenZeroMeowTeam/apocalypse_zombies)
