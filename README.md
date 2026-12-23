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
  4.8s）。移动、挥动、播放轮盘动作或切到枪械任意一个都会立刻回到默认状态；轮盘动作
  播完后回到站立待机，空闲时照常重新入睡。
- **走路 / 奔跑 / 跳跃 / 飞行**：走路 `walk`；奔跑 `run`；跳跃/空中 `jump`、飞行
  `fly`（手写循环动作，腿部只做小幅弯曲，全程留在钟形裙摆内 —— 覆盖 YSM 内置默认
  `jump`/`fly` 的大幅抬腿）。`run` 的腿部摆幅缩放到 0.7 倍（`RUN_LEG_SCALE`）。
  生成器对 `walk/run/jump/fly` 逐帧做裙摆净空射线检查（当前最小余量
  `walk 0.48u`、`run 0.48u`、`jump 0.55u`、`fly 0.55u`，下限 0.1u）。
- **裙摆更蓬松、随风飘动**：16 片 `裙摆随动_00..15` 面板静止外张 10°
  （`SKIRT_FLARE_DEG`，引擎有效角度），面板横向加宽 1.12 倍让裙脚重新搭接；
  `walk/run/jump/fly` 里叠加循环风摆（幅度 4.5° / 6.5° / 6.5° / 6.5°，各面板按索引
  错开相位），风摆只向外张开，整体形成飘动波浪而不显得僵硬；`run` 另加随步伐的
  上下起伏（`SKIRT_BOB`，峰峰值 0.7u，每步一次），只动高度、不影响裙摆净空。
- **耳朵偶然动一下**：平时完全不动，隔一阵抖 0.5s（先甩出 ≈10° 再弹回 ≈4°）。原模型
  走路 / 跑步时耳朵随步伐一路颠动、入睡时一路抖动的关键帧全部去掉，所有主片段的
  `L_ear` / `R_ear` 旋转只留「静止角度 + 一条只看 `q.life_time` 的 Molang 时间函数」
  （`apply_ear_twitch`）。每只耳朵用两个互质的周期各排一次（左耳 23s / 31s，右耳 29s /
  37s），两套排期叠加后间隔长短不一，看上去像随机的：左耳平均 13.5s 一次、右耳 16.7s 一次，
  20 分钟里只有 3~4% 的时间在动。只有躺下过程保留一次从站立角度到放松角度的缓动。
- **手持物正常显示；手臂完全套用 YSM 原版配置**：原版物品和模组物品的手持模型全部
  显示（没有白名单）。手臂静止姿态直接用 YSM 自带默认模型的配置（只绕 Z 轴外张 18°，
  `YSM_DEFAULT_ARM_OUTWARD_DEG`），`arm`/`tac` 模板动作按它设计、原样套用，不做任何额外的
  偏移或抵消——试过给手臂加前抬 / 外张来避开裙摆，结果双手持枪时左手离开护木，所以放弃。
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
- **睡觉不缩放裙摆，裙子「落下」摊开**：原 bbmodel 睡姿是仰躺、腿伸直并给裙摆叠
  0.5 倍压扁，小腿会从裙摆开口伸出去。现在 `sleep_in` / `sleep_breath` / `idle_nap`
  里去掉缩放，改成按「躺好后在世界里该指向哪、末端离地多高」给每片裙摆、腰间垂布、
  发束、头纱、尾巴节定目标，用前向运动学逐根反解旋转（`apply_sleep_drape`）：
  腿平放贴地（大腿略向膝盖下斜、小腿水平、脚背放松），后脑勺刚好贴地；
  裙摆像折扇一样从腰部平摊开——盖在腿上的几片略高于腿，两侧的直接铺到地面，逐片
  从上一片下面滑出来；头发 / 头纱从头侧散到地面，尾巴搭在身侧的裙摆上。
  入睡片段在身体下沉的 2 秒里按世界空间插值采样成关键帧，途中布片末端贴地滑过去
  而不穿地；循环片段全程保持。离线前向运动学核对：三个片段里腿 ≥−0.1u、裙摆 ≥−0.45u
  （压在身下的腰间裙褶）、头发 ≥−0.2u，腿在裙摆范围内的朝上顶点都在盖腿面板之下。
- **轮盘动作（仅手动，播的是本包自己的动画）**：共 8 段，按 YSM 的轮盘规则命名为
  `extra0` 浇水、`extra1` 戴眼罩入睡、`extra2` 熟睡呼吸、`extra3` 尾巴掏零食、
  `extra4` 眼罩小憩、`extra5` 手持 Z 字书、`extra6` 尾巴放收迷你蓝鲸、`extra7` 舞蹈，
  只通过 YSM 的 Z 轮盘（或未绑定的 `extra_animation.N` 快捷键）选择，不会在平时无故
  自动播放。轮盘播放期间不套用任何系统动作：待机睡觉不触发、已睡着的会醒来播放、
  末日铃兰持枪姿势让位；播完后回到站立待机，空闲时照常重新入睡。
  YSM 2.6.5 的轮盘**固定播放「名字就叫 `extraN`」的动画**（N = 槽位），
  `ysm.json` 的 `properties.extra_animation` 和 `lang/*.json` 只提供显示名——之前 8 段
  用画师动画的自由命名（`water` / `idle_nap`…），轮盘找不到同名动画，播的是 YSM 内置
  默认包的原版手势（`extra4` 是 1.5s 的摇头），看起来就像「套用了原版」或「1.5s 就被
  打断」。按住移动键时 YSM 会自动中止轮盘动作，回到走/跑等状态动画（Alt+L 或轮盘
  中央按钮可锁定轮盘动作，以便第三人称查看）。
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
- 主模型按 YSM 默认骨架改名并补了 8 个零方块传力空骨和 1 个副手物品空骨
  `LeftItemAnchor`（128 骨），`arm`/`tac` 模板中银铃不存在的默认脸骨/头发/内置枪模
  通道会被 YSM 忽略；第一人称手臂模型保持 6 骨。
- 手臂按 YSM 原版配置、不做避让：钟形裙很宽，手持方块、火把这类贴着手且没有持有姿态的
  物品走跑时仍可能蹭到裙子上沿（剑 / 工具 / 枪械有自己的持有姿态，基本不受影响）。
- 数据层验证已覆盖结构自检、12 个产物（含 `lang/` 两份与 zip）的字节级 `--check`、
  鲸鱼 UV/厚度/缩放上限、模板骨骼白名单与手写动作首尾归零、全部关键帧时间非负、
  全部自动状态 `walk/run/jump/fly` 逐帧裙摆净空（射线检查腿部顶点不穿出裙摆外壳）、
  三个睡姿片段的落定姿态与入睡全过程（离线前向运动学：腿 / 裙摆 / 头 / 头发 / 尾巴
  离地高度，盖腿面板压在腿上；躺下过程每个旋转通道相邻关键帧逐分量 < 180°，防止欧拉角
  跨 ±180° 插值成整圈甩动）、耳朵通道（除躺下过程外都是常量向量、Molang 字符白名单、
  开头不是一元加号 + 按同一公式在 Python 里镜像 20 分钟的幅度 / 次数 / 占时 / 间隔）。
- Forge 1.20.1 / YSM 2.6.5 实机（2026-12-20）已验证：迷你蓝鲸像素清晰，主手剑/弓、
  副手盾/剑姿态切换，Superb Warfare AK-47 / TaCZ 持枪姿态与第一人称手臂正常生效，
  末日铃兰枪械持枪姿态与 TaCZ 齐平；挥剑（`swing:sword`）、挖矿（钻石镐手写
  `mine`）、砍树（钻石斧 `chop`）、收集（铁锹/空手 `gather`）四个挥动动作各自独立
  触发，挖掘不再自动弹出轮盘动作；跳跃/跑步时腿部不再穿过裙摆，裙摆随动作飘动。
- 2026-12-22 版本（待机就地睡觉、裙摆不缩放、裙摆外张 10°、手臂套用 YSM 原版配置、
  双手持枪隐藏副手物品、跑步裙摆起伏、耳朵偶然抖动）实机复验结果：
  - 站姿：M2HB 抵肩、Trachelium 手枪握持、步枪低位持枪，手臂不再向外张开；持 M2HB /
    TaCZ AK-47 / 弓走路与疾跑，裙摆随风摆动，腿不穿出裙面；副手末地烛在 M2HB、AK-47 下
    隐藏、在 Trachelium 下正常显示；持枪站定不入睡（按设计）。
  - 睡姿：站定约 3 秒入睡，落定后仰躺、腿平放贴地并被裙摆盖住，裙摆摊成一圈平铺在
    地面（不再缩放，也没有竖起的裙片），头发平铺在地面，蝴蝶结在胸前；俯视 / 低位
    背面视角都看不到腿穿出。
  - 跑步：裙摆随步伐上下起伏、左右摆动，腿不穿出裙面。
  - 耳朵：把正式表达式原样放大到 90° 的诊断包里，持 RSC 1917 站定 32s，左耳抖 1 次、
    右耳抖 2 次，间隔与 23/31s、29/37s 的排期吻合，其余时间两耳像素级不动；正式包的
    表达式与诊断包只差幅度数字。
  - 第一人称（主手 6 个槽位，silver_bell 与 YSM 默认模型同物品同视角对照）：枪械 /
    物品的画面位置两者完全一致，双手霰弹枪下左手都在护木上；空手时右臂都从右下角
    竖起，银铃的手比默认模型偏右约 80px（手臂骨架几何不同，不是偏移配置）。
- 2026-12-23 版本（轮盘动画按 YSM 规则改名为 `extra0..extra7`、轮盘播放期间系统动作
  让位）实机复验结果（YSM 调试浮层 `/ysmclient debug @s` + `/ysmclient watch var v.wheel` /
  `watch state player.cap`、`player.post_swing`，逐帧截图）：
  - 入睡过程中轮盘点「待机 · 尾巴掏眼罩小憩」：播的是本包动画（尾巴取眼罩 → 躺下
    小憩），`player.cap = Coded -> extra4`、`v.wheel = 1`、控制器停在 `default`，9.9s
    播满、不被待机睡觉打断；播完 `v.wheel` 归 0，随即接回 `sleep_intro` 重新入睡。
  - 熟睡中（`sleeping`）点同一项：立刻回到 `default` 醒来播放，播完后重新入睡。
  - 轮盘点「舞蹈 · DeepSeek 双人舞」：`Coded -> extra7` 连续 13s 以上（8s 循环，迷你
    蓝鲸在场）；按 W 走动后立刻回 `Coded`、`v.wheel` 归 0，主状态切到 `walk`。
  - 手持末日铃兰 AWM（控制器 `az_hold`）时触发小憩：播放期间控制器退到 `default`，
    手臂跟着小憩动画走；播完立刻恢复 `az_hold`。
  - 第一人称副手物品（补验）：副手临时放一个原版火把，silver_bell 与 YSM 默认模型同视角
    对照。主手拿普通物品（火龙果）时，副手火把在两个模型下逐像素同位（火把贴图的色块
    边界逐行一致）；主手拿 RPK / AWM / 莫辛纳甘 / 温彻斯特 M1894 / 夕雾花 / TaCZ 枪械时，
    两个模型在第一人称都不画副手物品，双手持枪露出的左前臂位置一致；主手枪械 / 物品
    本身的位置也再次一致。
  轮盘八个槽位显示的都是本包的中文标题；测试全程「锁定：关」，结束后位置 / 槽位 / 视角
  已复原，副手清回空气。
- **YSM 加密格式导出**：游戏内 `/ysm export silver_bell.zip`（需要 OP，导出指令在
  原生核心里，没有离线工具），生成 `<实例>/config/yes_steve_model/export/silver_bell.zip.ysm`，
  已放入 `art/ysm/silver_bell.zip.ysm`。文件头是明文（名称 / 许可证 / 各源文件 SHA-256 /
  导出时间 / 随机数），正文加密。放进 `custom/` 目录即可加载，但**模型 ID 变成
  `silver_bell.zip.ysm`**，授权名单、预设里引用的 ID 都要跟着改。已实测：只放 .ysm、
  `/ysm model set @s silver_bell.zip.ysm -` 后模型正常渲染，重载无报错。

## 许可证

- 代码（`tools/`）：GPL-3.0-or-later，见 `LICENSE`
- 美术（`art/`）：CC BY-NC-ND 4.0

## 相关

- 模组仓库：[SevenZeroMeowTeam/apocalypse_zombies](https://github.com/SevenZeroMeowTeam/apocalypse_zombies)
