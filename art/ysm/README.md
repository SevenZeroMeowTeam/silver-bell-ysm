# 银铃 · Yes Steve Model 模型包

银铃（silver_bell）的 YSM（Yes Steve Model 2.6.x）玩家模型移植。**只放在这里，
不进 jar，不改模组**：模组里的银铃仍是实体 + GeckoLib 渲染，这份是给玩家换皮用的。

## 装法
1. 把 `silver_bell/` 整个文件夹拷到
   `.minecraft/config/yes_steve_model/custom/silver_bell/`；或把 `silver_bell.zip`
   直接放进 `custom/`（或交给 YSM 的「导入模型」）。
2. 进游戏后 `/ysm model reload`，在衣柜里选「银铃」皮肤，或用命令应用：
   - 文件夹安装：`/ysm model set <玩家名> silver_bell -`（模型 ID 是目录名）；
   - zip 直接放进 `custom/`：`/ysm model set <玩家名> silver_bell.zip -`
     （2.6.5 实测模型 ID 带 `.zip` 后缀，写 `silver_bell` 会报「不存在」）。
3. 改过文件后 `/ysm model reload`。

zip 根目录含十一个文件：`ysm.json`、`models/main.json`、`models/arm.json`、
`animations/main.animation.json`、`animations/extra.animation.json`、
`animations/arm.animation.json`、`animations/tac.animation.json`、
`controller/main.animation_controllers.json`、`textures/银铃.png`、
`lang/zh_cn.json`、`lang/en_us.json`。

## 动画规则
- **待机 = 就地睡觉**：静止站立（`ctrl.idle`，且没在挥动、没放轮盘动作、手里没枪）
  时，`player.post_swing` 控制器从 `default` 进入 `sleep_intro`（播 `sleep_intro_anim`，
  入口记 `v.sleep_start = query.life_time`），`query.life_time > v.sleep_start + 5.4`
  后切到 `sleeping` 循环 `sleep_breath_loop`；任意唤醒条件（移动 / 挥动 / 轮盘 / 持枪）
  立刻回 `default`。`idle` 片段保留为空，只给清单的 `preview_animation` 用。
- 自动移动状态：走路 `walk`；奔跑 `run`；跳跃/空中 `jump`、飞行 `fly`。
  `jump`/`fly` 是手写循环动作（0.75s），腿部只做小幅弯曲，覆盖 YSM 内置默认
  `jump`/`fly` 的 -66.5°/+120° 抬腿姿势。`run` 的腿部摆幅缩放到 0.7 倍
  （生成器对 `walk/run/jump/fly` 逐帧做裙摆净空射线检查）。
- **裙摆蓬松 + 风摆**：`裙摆随动_00..15` 共 16 片面板静止外张 10°（引擎有效角度，
  JSON 写 -10），面板横向加宽 1.12 倍；`walk/run/jump/fly` 里叠加循环风摆
  （幅度 4.5°/5.5°/6.5°/6.5°，按面板索引错开相位），风摆 x 分量只向外张开。
- **手持物全部显示、不穿裙**：没有白名单，原版与模组物品的第三人称手持模型都保留。
  左右上臂各加一层只存在于主模型的外张空骨 `LeftArmRest` / `RightArmRest`
  （pivot 同肩关节，JSON 旋转 [0, 0, ∓19]，叠在原模型手臂的 ∓11 上，第三人称共外张 30°）：
  - `walk`/`run` 与手写挥动（`mine`/`chop`/`gather`/`jump`/`fly`）保持外张；
  - 入睡、轮盘等 bbmodel 原动作把空骨回收 19°（回到原作者的 11°）；
  - `arm`/`tac` 模板里动了上臂的片段把空骨回收 12°（= YSM 默认模型的 18°，模板按它
    设计），没动的那一侧手臂保持外张；`az_gun_hold` / `az_gun_run` 同模板。
  回收通道只写在这两个空骨上，第一人称手臂模型没有它们 → 同一份 `arm`/`tac` 动画在
  第一人称不受影响。手部方块挂在 `Left/RightHand`（第一人称手臂挂在 `Left/RightForeArm`）。
- **双手持枪隐藏副手物品**：副手挂点链是 `LeftHand → LeftItemAnchor → LeftHandLocator`；
  `tac.animation.json` 里名字含 `:rifle`、`:rpg`、`minigun`、`m_2_hb`、`tac:melee:`
  的 45 段条目，以及 `az_gun_hold` / `az_gun_run`，把 `LeftItemAnchor` 缩放到 0。
  单手的 `tac:hold/aim:pistol`、投掷物条目不动它。
- **末日铃兰枪械持枪姿态**：主手拿末日铃兰枪械时，控制器进入 `az_hold` 循环
  `az_gun_hold`（复制自 YSM 内置 `tac:hold:rifle`）；持枪奔跑切到 `az_run` 循环
  `az_gun_run`（复制自 `tac:run:rifle`），与 TaCZ 齐平；收枪后平滑回默认状态。
- **四类独立挥动动作**（`player.post_swing` 控制器 + YSM 内置条件动画）：
  - **挥剑**：主手剑由 `arm.animation.json` 内置的 `swing:sword` 直接播放横斩/上挑
    连段（不占控制器，也不落入收集动作；钉头锤 `swing$minecraft:mace`、副手剑
    `swing_offhand:sword` 同理）；
  - **挖矿**：主手拿镐（原版 `#minecraft:pickaxes`、YSM `:pickaxe` 分类或
    `apocalypse_zombies:copper_pickaxe`）触发一次 `mine`（`tools/ysm_actions.json`
    手写一次性举镐下挖动作，0.95s，首尾归零，替换 bbmodel 里首尾不归零、依赖已拆出
    「银镐」骨的旧采矿片段）；
  - **砍树**：主手拿斧（`:axe`）触发一次 `chop`（举斧过肩下劈，0.85s，手写关键帧）；
  - **收集**：其余主手挥动（空手、铲、锄、其他模组物品）触发一次 `gather`
    （俯身探手拾取再收手，0.9s，手写关键帧）；条件里显式排除 `:sword`、`:spear`、
    `:lance`、`:fishing_rod`、`:throwable_potion`、`$minecraft:mace`，避免与内置
    `swing:*` 叠加。
  控制器动作播完由 `q.all_animations_finished` 回到自动状态。bbmodel 的
  「敲打 · 工锤」（`hammer`）不再用于攻击，也不再导出到包里。
- **睡觉不缩放裙摆**：`sleep_in` / `sleep_breath` / `idle_nap` 里去掉 bbmodel 原有的
  裙摆 / 裙侧垂链 0.5 倍缩放，改为身体躺平时叠加屈膝 98°、脚背前伸 30°（引擎有效
  角度）把小腿收回裙内；熟睡循环全程保持屈膝。离线按引擎约定推算：整个呼吸循环里
  腿离裙摆外壳 ≥1.7u，脚离地 ≥2.7u。
- 轮盘（`extra_animation`）共 8 段：`water`、`sleep_in`、`sleep_breath`、
  `idle_snack`、`idle_nap`、`idle_book`、`idle_whale`、`dance`，仅手动从轮盘选择。
  清单使用 `extra0..extra7` 键映射动画名，`lang/zh_cn.json` 与 `lang/en_us.json`
  提供 `properties.extra_animation.extraN` 中文/英文显示名。移动键按下时 YSM 会停止
  轮盘动作并回到走/跑状态动画（Alt+L 可锁定轮盘动画）。
- **手持 / 使用 / 挥动条件动作（`arm`）**：57 段，覆盖主手与副手 × 各物品分类
  （空手、剑、镐、斧、铲、锄、弓、弩、装填弩、盾、钓竿、长矛/骑枪、投掷药水、
  进食、饮用、望远镜）以及 `$minecraft:mace` 等精确物品；YSM 按物品类别自动选择，
  原版和大多数模组物品都走这套，**包括左手（副手）持物品的 `hold_offhand:*` /
  `use_offhand:*` / `swing_offhand:*`**。
- **枪械条件动作（`tac`）**：64 段，YSM 2.6.5 检测到 TaCZ（永恒枪械工坊：零）或
  Superb Warfare（超限武装）时自动驱动：`tac:idle`、`tac:run`、`tac:hold:rifle/pistol/rpg`、
  `tac:aim:*`、`tac:reload:*`、`tac:climb*`、`tac:melee:*`、`tac:mainhand/offhand:grenade`，
  以及 `$tacz:minigun`、`$superbwarfare:minigun`、`$superbwarfare:m_2_hb` 和
  `superbwarfare:lunge_mine_*`。
- **迷你蓝鲸**：鲸体贴图区域（106×104）单独 Lanczos 平滑，且鲸体 4180 片像素面片
  单独用纸片厚度 `WHALE_THICKNESS = 0.01` 烘焙（见下「技术要点」），
  在 `idle_whale`（31.35×）与 `dance`（45.15×）缩放后仍是清晰的像素小人，不再碎成马赛克。

## 生成（真相源是 bbmodel，别手改产物）
```bash
py tools/silver_bell_ysm.py            # 从 art/silver_bell/silver_bell.bbmodel 重生成（自动 .bak）
py tools/silver_bell_ysm.py --check    # 只校验与盘上产物是否一致，不写
```

几何流水线（`main()`）：`restructure_ysm_skeleton → insert_offhand_anchor →
apply_skirt_flare → apply_arm_rest → move_hand_cubes_to_hands`；动画流水线：
`_remap_animation_bones → apply_sleep_legs → compensate_arm_rest`（走跑 / 手写挥动保持
外张，其余 bbmodel 片段两侧回收）；模板流水线：`load_template →
compensate_template_arm_rest`（arm）与 `hide_offhand_in_two_handed →
compensate_template_arm_rest`（tac）。

## 产物
| 文件 | 内容 |
|---|---|
| `silver_bell/ysm.json` | spec 2 清单：`height_scale`/`width_scale` 0.84、`extra_animation` 的 `extra0..extra7` → 轮盘动画名；`files.player.animation` = main / extra / arm / tac |
| `silver_bell/models/main.json` | `geometry.silver_bell`，130 骨（YSM 默认骨架 + 8 个传力空骨 + 副手空骨 `LeftItemAnchor` + 手臂外张空骨 `LeftArmRest`/`RightArmRest`）；839 个原方块 + 8784 个网格烘焙块；银镐已拆出主模型；手部方块挂在 `Left/RightHand` 而非定位骨上 |
| `silver_bell/models/arm.json` | YSM 第一人称专用手臂，6 骨（`LeftArm`/`LeftForeArm`/`LeftHandLocator` 与右侧），手部方块挂在 `Left/RightForeArm` 上 |
| `silver_bell/animations/main.animation.json` | 13 段：`walk` / `run` / `jump` / `fly`（含裙摆风摆，`jump`/`fly` 来自 `tools/ysm_actions.json`）、一次性挥动 `mine` / `chop` / `gather`、待机睡觉 `sleep_intro_anim` / `sleep_breath_loop`、末日铃兰持枪 `az_gun_hold` / `az_gun_run`，以及空片段 `idle` / `empty` |
| `silver_bell/animations/extra.animation.json` | 8 段轮盘动作（water/sleep_in/sleep_breath/idle_snack/idle_nap/idle_book/idle_whale/dance） |
| `silver_bell/animations/arm.animation.json` | YSM 内置默认模型（CC0）的 57 段手持条件动作（含 `swing:sword` 等挥剑动作）；动了上臂的 55 段带对应一侧的外张回收通道 |
| `silver_bell/animations/tac.animation.json` | YSM 内置默认模型（CC0）的 64 段枪械条件动作；动了上臂的 61 段带外张回收通道，其中 45 段双手持枪条目带 `LeftItemAnchor` 缩放 0 |
| `silver_bell/controller/main.animation_controllers.json` | `player.post_swing`：末日铃兰枪械 → az_hold / az_run（持枪奔跑）；静止 → sleep_intro → sleeping；镐 → mine、斧 → chop、其余挥动 → gather（排除内置 swing 已接管的分类） |
| `silver_bell/lang/zh_cn.json` / `en_us.json` | 轮盘 `properties.extra_animation.extra0..extra7` 的中文/英文显示名 |
| `silver_bell/textures/银铃.png` | 1024×512 图集；tex0 最近邻放大，tex1 的 106×104 蓝鲸区域 Lanczos 平滑 |
| `silver_bell.zip` | 上面十一个文件的确定性打包（固定时间戳，可复现，可直接导入 YSM） |

## 技术要点 / 已知坑
- **引擎旋转约定**：YSM 实际使用的旋转是 JSON 值三轴取反（(-x, -y, -z)，等价于转置 /
  逆旋转，组合顺序 `Rz·Ry·Rx`）。实机依据：入睡动作背面视角下头朝向镜头（仰躺）、
  手臂静止 Z=-11 时手臂向外张、裙摆面板方块 -35° 的静止旋转形成钟形。生成器里所有
  离线几何推算（`_engine_matrix`：裙摆净空、睡觉收腿）都按 `ENGINE_SIGN` 换算；
  手写的外张角 / 屈膝角 / 手臂前抬角先写成「引擎有效角度」，再取反写进 JSON。
  按原始 JSON 值直接算会把外张方向、膝盖弯曲方向、手臂抬起方向全算反。
- **YSM 只渲染 cubes**，bbmodel 的 103 个 mesh 元素（脸片、眼片、迷你蓝鲸、服装）
  必须烘焙：每个网格面 → 一片 `MESH_THICKNESS = 0.1` 单薄的盒子（北/南两面同形，
  对应 mod 里的双面 `entityCutoutNoCull`）。共 8784 面；20 个零面积面按 mod 网格层
  同一判据跳过。
- **迷你蓝鲸用 0.01 纸片厚度**（`WHALE_THICKNESS`）：这只鲸是 4180 片 ~0.001–0.015u
  大小的纯色像素面片，挂在 `tail_03` 下的「迷你蓝鲸 · 总控」在 `idle_whale` / `dance`
  里会被放大 31–45 倍。0.1u 厚的烘焙块放大后变成 3–4.5u 厚、前后两面错开 ±1.5–2.2u，
  像素画直接碎成马赛克；改成 0.01u（放大后 0.31–0.45u）后恢复成清晰的像素小人。
  生成器会从动画里核对缩放峰值（`WHALE_SCALE_PEAK = 45.16`），超过就报错提醒。
- **主模型骨骼对齐 YSM 默认骨架**（这样内置 `arm` / `tac` 动作可以原样复用）：
  `root→Root`、`body→UpperBody`、`head→Head`、`left_arm→LeftArm`、
  `left_forearm→LeftForeArm`、`left_leg/shin/foot→LeftLeg/LeftLowerLeg/LeftFoot`
  （右侧同理），并插入零方块/零旋转的传力空骨 `MAllBody`、`AllBody`、`UpBody`、
  `DownBody`、`AllHead`、`Arm`、`LeftHand`、`RightHand`（pivot 取参考骨骼/两肩中点），
  静止姿态与改名前逐像素一致；bbmodel 的 idle/walk/run 等动画同步改写到新名称。
  `arm` / `tac` 模板里引用但银铃没有的默认专属骨骼（`LeftEyebrow`/`Pupil` 等脸骨、
  `long_h1`/`ak47` 等头发/枪模）由校验白名单允许，YSM 会忽略缺失骨骼的通道。
- 三角面没有对应原语，补成「占一半的平行四边形」；多出来的半边沿面法线沉进模型
  一个厚度，保证它输给所有正常面（三角面之间只剩同平面、几乎同纹理的抢深度）。
- 网格块的旋转由轴向矩阵反解 Euler（`Rz·Ry·Rx`，`rx=-x, ry=-y, rz=+z`），
  逐块自检角点回代误差：`fit ≤ 0.35u`（≈0.022 格），`approx ≤ 0.10u`。
- 起点选择按「几何位移 ×32 + 逐顶点 UV 偏移」打分。只看 UV 会让细长三角选出
  近乎反平行的两条边，把面转飞出去。
- 已知偏差：13 片脸颊细长三角的顶点 UV 偏移最大 78.8px（图集 512 宽，≈15%），
  由刚性矩形拟合倾斜 UV 所致；其余面 95% 在 2px 内。贴图是插值采样，
  这几片在正常视距下是纯色过渡，预期不明显。
- 模型高 2.247 格，`height_scale = round(1.894 / 2.247, 2) = 0.84`
  （1.894 = YSM 默认模型 43.3u × 0.7 的视觉高度）。
- 角色主模型不再包含 `银镐` 骨，避免 YSM 在 `RightHandLocator` 挂真实 ItemStack 时
  重复显示内置镐子；`left_wrist_retrieval` / `right_wrist_retrieval` 重命名为 YSM
  标准的 `LeftHandLocator` / `RightHandLocator`。
- 控制器的收集判断使用 `ysm.swinging && ysm.swinging_arm == 0` 再逐个 `!ctrl.swing(...)`
  排除 YSM 内置 `swing:*` 已接管的分类（YSM 2.6.5 的 `ctrl.swing(hand, arg)` 支持
  `#tag` / `:分类` / `$物品` 三种匹配，`!` 为 Molang 逻辑非）；旧的 `v.swing_hand`
  变量无内置赋值来源，不能作为触发条件。
- `mine` / `chop` / `gather` / `jump` / `fly` 在 `tools/ysm_actions.json` 里按 bbmodel
  内部坐标手写（转 JSON 时 rotation 取负 x/负 y，与 bbmodel 动画同规则）。一次性挥动
  每个通道首尾关键帧必须归零，方便与待机/手持姿态平滑衔接；循环动作带 `"loop": true`，
  首尾关键帧必须相同。`mine` 通过 `AUTHORED_OVERRIDES` 覆盖 bbmodel 同名旧片段；
  `hammer`（敲打 · 工锤）留在 bbmodel 源文件，不再导出到 main/extra。
- 跳跃/跑步穿裙的根因：本包模型缺少 `jump`/`fly` 时 YSM 会回落到内置默认模型的同名
  动画，默认 `jump` 把右腿向后抬 -66.5°、小腿弯 120°，大腿直接戳出裙摆外壳（实测穿出
  6.2u）；`run` 原腿部摆幅也会穿裙。手写 `jump`/`fly` 并把 `run` 腿部缩放到 0.7 倍后，
  生成器用裙摆三角面做径向射线检查，逐帧核对腿部顶点到裙摆外壳的最小余量
  （`_skirt_shell` 在方位 ±6°/±3°、高度 ±0.3u 内取最大裙摆半径，避免射线正好落在
  两片面板接缝上误报）。当前 `walk ≥ 0.46u`、`run ≥ 0.45u`、`jump ≥ 0.55u`、
  `fly ≥ 0.55u`，下限 0.1u。
  坑：`_skirt_radius_at` 里 `h = d × e2` 的 y 分量曾写反符号，会算出落在裙外的假交点
  （余量虚高到 1.0–1.6u）；修正后还加了近平行射线的相对阈值和 30u 的交点距离上限。
- 裙摆风摆公式（`apply_skirt_wind`）：对每片裙摆面板在基础旋转上叠加
  `[-amp*(0.5-0.5*cos(phase)+0.05*flutter), amp*(0.22*sin(phase+0.5)+0.05*flutter),
  amp*(0.32*sin(phase+1.1)+0.07*flutter)]`，`phase = 2π*cycles*t/len + i*0.62`，
  `flutter = sin(2*phase + 0.7 + i*0.23)`；x 分量在 JSON 里为负 = 引擎里向外张开
  （0..amp），y/z 侧摆较小，既形成波浪又不会把裙摆甩进腿里。
- 裙摆外张（`apply_skirt_flare`）：面板骨骼静止旋转写 `[-10, 0, 0]`（引擎有效 +10°，
  向外）；外张后裙脚相邻面板漏缝，面板方块沿 X（面板宽度方向）按中心加宽 1.12 倍。
- 手臂外张空骨（`apply_arm_rest` / `compensate_arm_rest` / `compensate_template_arm_rest`）：
  手部定位骨在 (±3.34, 17.41, -0.08)，与裙腰半径齐平，所以手持物必然穿裙。在 `Arm` 与
  `LeftArm`/`RightArm` 之间各插一个零方块空骨（pivot 同肩关节），静止旋转 [0, 0, ∓19]，
  叠在原模型手臂的 ∓11 上 = 第三人称共外张 30°；走跑时手部方块离裙摆外壳 ≥4.1u、定位骨
  ≥5.7u、4u 手持物代理 ≥2.1u（离线按引擎约定推算）。回收靠空骨的旋转通道：bbmodel 原动作
  +19（回到 11°），模板片段 +12（= YSM 默认模型手臂静止外张 18°，模板按它设计；偏到 30°
  时双手持枪的左手会离开护木约 1.3u）。只外张、不前抬：前抬 30° 会让模板姿态整体歪掉。
  第一人称手臂模型没有这两个空骨，同一份 `arm`/`tac` 动画在第一人称里不受影响。
  YSM 的持有/使用/挥动手部动画优先级高于主动画，会**覆盖**主动画里同名骨骼的通道，
  所以模板片段的回收通道不会和 bbmodel 片段的叠加成双重回收。
- 副手物品空骨（`insert_offhand_anchor` / `hide_offhand_in_two_handed`）：
  `LeftHandLocator` 的父骨骼改为新建空骨 `LeftItemAnchor`（pivot 同定位骨）。YSM 模板里
  `tac:run:rifle`、`tac:run:rpg`、`tac:melee:*` 本来就把 `LeftHandLocator` 缩到 0，但
  副手的 `hold_offhand:*` 动作也会改定位骨，会把它覆盖回来；空骨不在任何模板动作里，
  缩放 0 不会被覆盖。手部方块已挪到 `Left/RightHand`，隐藏物品不会把整只手一起隐藏。
- 末日铃兰枪械的 `az_gun_hold` / `az_gun_run` 直接从 `tools/ysm_default/tac.animation.json`
  的 `tac:hold:rifle` / `tac:run:rifle` 深拷贝并设为循环，保证持枪姿态与 TaCZ 完全一致；
  控制器 `az_hold` / `az_run` 状态按主手末日铃兰枪械 id（`az_run` 再加 `q.is_sprinting`）
  进入/退出（blend 0.15）。
- 睡觉收腿（`apply_sleep_legs`）：去掉 `skirt` / `裙侧垂链` 的 `scale` 通道；给
  `Left/RightLowerLeg` 的 X 叠加 -98、`Left/RightFoot` 叠加 -30（JSON 值，引擎有效
  即屈膝 / 脚背前伸）。一次性片段（`sleep_in` / `idle_nap`）从 Root 完全下沉
  （y ≤ -14）前 0.5s 开始、之后 1.2s 内线性渐变到全量，身体基本躺平再屈膝，过渡帧里
  脚不会从裙摆上沿冒出来；熟睡循环 `sleep_breath` 一进来就是躺好的姿势，全程常量
  叠加（给循环片段做渐变会算出负时间关键帧、且 t=0 时屈膝不足）。
- `validate_keyframes` 核对所有片段（main + extra）的关键帧时间 ≥ 0 且不超过动画长度。
- `sleep_in` / `idle_nap` 不循环，其余循环；`step` 缓动在 YSM 里退化为线性。
- 本模型不含 hurt/death/ride 等专用剪辑。
- 跳舞动画里有一个 `effects` animator 不对应任何骨骼，转换器会跳过并打印警告，属正常。

## 核验口径
- `--check` 字节级比对 12 个输出：YSM 清单、主模型、手臂模型、主动画、轮盘动画、
  手臂条件动画、枪械条件动画、攻击控制器、图集 PNG、中文/英文语言文件、ZIP。
- 结构自检：130 骨名唯一、父骨骼存在、逐面 UV 落在 1024×512 内且尺寸非零、
  动画骨骼引用存在（允许动画引用已拆出的 `银镐`）、`approx/fit/uv_dev` 上限、
  鲸鱼网格（`小鲸鱼刺绣围裙` / `蓝鲸弯尾` / `鲸尾分叉鳍`）专属 UV ≤2px、
  全部鲸体方块厚度 = `WHALE_THICKNESS`、鲸鱼缩放峰值上限、控制器状态/条件
  （持枪 → 睡觉 → 挖矿 → 砍树 → 收集顺序与条件）、手写动作首尾归零（循环动作首尾一致）、
  全部关键帧时间非负、熟睡循环全程屈膝、全部自动状态（walk/run/jump/fly）逐帧
  裙摆净空 ≥0.1u、`tac` 里双手持枪条目隐藏 `LeftItemAnchor` 而手枪持有/瞄准不隐藏、
  外张空骨结构正确且模板里动了上臂的片段必带对应一侧的回收通道。
- Forge 1.20.1 / YSM 2.6.5 实机验证（2026-12-20，手持物白名单版本）：迷你蓝鲸为清晰
  像素小人；主手钻石剑/弓、副手盾/铁剑姿态随物品切换；Superb Warfare AK-47 / TaCZ
  触发 `tac:hold:rifle` 持枪姿态；第一人称手臂渲染与内置默认模型行为一致；末日铃兰
  枪械持枪姿态与 TaCZ 齐平；挥剑（钻石剑 → 内置 `swing:sword` 横斩）、挖矿（钻石镐 →
  手写 `mine` 举镐）、砍树（钻石斧 → `chop` 举斧下劈）、收集（铁锹/空手 → `gather`
  俯身拾取）四个动作各自独立触发，挖掘不再自动触发轮盘动作；跳跃/跑步腿部不穿裙、
  裙摆随风飘动。
- 2026-12-22 版本（待机就地睡觉、裙摆不缩放靠屈膝收腿、裙摆外张、手臂外张空骨、双手持枪
  隐藏副手物品）：离线校验与按引擎约定逐帧推算通过，游戏内确认了睡姿朝向与裙摆形态；
  整批复验（持方块/剑走跑、睡姿小腿不外露、持枪时副手隐藏）尚未执行。
