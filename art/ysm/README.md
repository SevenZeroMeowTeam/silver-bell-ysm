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
- **裙摆蓬松 + 风摆 + 跑步起伏**：`裙摆随动_00..15` 共 16 片面板静止外张 10°（引擎有效角度，
  JSON 写 -10），面板横向加宽 1.12 倍；`walk/run/jump/fly` 里叠加循环风摆
  （幅度 4.5°/6.5°/6.5°/6.5°，按面板索引错开相位），风摆 x 分量只向外张开；`run`
  另给 `skirt` 叠加随步伐的上下起伏（峰峰值 0.7u、每步一次），只动高度不影响裙摆净空。
- **耳朵偶然动一下**：原模型走路 / 跑步时耳朵随步伐一路颠动、入睡时一路抖动的关键帧全部
  去掉；所有主片段的 `L_ear` / `R_ear` 旋转只留常量向量 `[0, 0, "<静止角度>+(<Molang>);"]`
  （`apply_ear_twitch`）。Molang 只看 `q.life_time`：每只耳朵用两个互质的周期各排一次
  （左耳 23s / 31s，右耳 29s / 37s），排期前 0.5s 抖一下（先甩出 ≈10° 再弹回 ≈4°），其余时间
  为 0；两套排期叠加后间隔长短不一（左耳平均 13.5s、右耳 16.7s 一次，只有 3~4% 的时间在动）。
  熟睡时静止角度是放松的 ±14°（`EAR_RELAX`），躺下过程（`sleep_intro_anim`）用 3 个关键帧
  从 0 缓动到放松角度、不另外抖。
- **手持物全部显示；手臂完全套用 YSM 原版配置**：没有白名单，原版与模组物品的第三人称
  手持模型都保留。手臂静止姿态直接用 YSM 自带默认模型的配置（`LeftArm` [0, 0, -18]、
  `RightArm` [0, 0, 18]，`apply_vanilla_arm_rest`），`arm`/`tac` 模板动作按它设计、原样套用
  （tac 只多了双手持枪条目的副手隐藏）。不做任何额外的偏移或抵消。手部方块挂在
  `Left/RightHand`（第一人称手臂挂在 `Left/RightForeArm`）。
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
- **睡觉不缩放裙摆，裙子「落下」摊开**：`sleep_in` / `sleep_breath` / `idle_nap` 里去掉
  bbmodel 原有的裙摆 / 裙侧垂链 0.5 倍缩放，改成 `apply_sleep_drape`：按「躺好后在世界里
  该指向哪、末端离地多高」给每片裙摆、腰间垂布、发束、头纱、尾巴节定目标，用前向运动学
  逐根反解旋转。腿平放贴地、后脑勺贴地，裙摆像折扇一样从腰部平摊开盖在腿上并铺到两侧
  地面，头发 / 头纱从头侧散到地面，尾巴搭在身侧裙摆上；入睡的 2 秒按世界空间插值采样，
  途中布片末端贴地滑过去不穿地。
- **轮盘（`extra.animation.json`）共 8 段，只手动从 Z 轮盘选择**：按 YSM 的轮盘规则命名为
  `extra0` 浇水、`extra1` 戴眼罩入睡、`extra2` 熟睡呼吸、`extra3` 尾巴掏零食、
  `extra4` 眼罩小憩、`extra5` 手持 Z 字书、`extra6` 尾巴放收迷你蓝鲸、`extra7` 舞蹈
  （生成器里 `WHEEL_ANIMATIONS` → `WHEEL_CLIP_NAMES`，内容仍是 bbmodel 里画师的
  `water` / `sleep_in` / `sleep_breath` / `idle_snack` / `idle_nap` / `idle_book` /
  `idle_whale` / `dance`）。`ysm.json` 的 `properties.extra_animation` 与
  `lang/zh_cn.json` / `en_us.json` 只提供 `properties.extra_animation.extraN` 显示名。
  移动键按下时 YSM 会停止轮盘动作并回到走/跑状态动画（Alt+L 或轮盘中央按钮可锁定）。
- **轮盘播放期间系统动作让位**（桥接变量 `v.awake` / `v.wheel`：`AWAKE_BONE`、`BRIDGE_EXPR`、
  `apply_awake_bridge` / `validate_awake_bridge`）：YSM 2.6.5 实测控制器条件里的
  `ctrl.playing_extra_animation` 恒为 false，拦不住轮盘；动画里（骨骼表达式）却读得到。
  动画里的 Molang 不能直接给控制器传值，但骨骼表达式支持复合表达式的副作用：控制器各状态
  动画（`empty` / `sleep_intro_anim` / `sleep_breath_loop` / `az_gun_hold` / `az_gun_run` /
  三个挥动动作）都挂上一根没有任何动画用到的骨骼 `裙褶_00`，
  `rotation = [0, 0, "v.awake = ctrl.idle; v.wheel = (ctrl.playing_extra_animation ? 1 : 0); return 0;"]`
  ——旋转恒为 0，每帧把动画上下文的播放状态写进变量。入睡条件 `!v.wheel && v.awake && …`、
  醒来条件 `v.wheel || …`、持枪条件 `… && !v.wheel`：轮盘播放期间 `v.wheel = 1`，入睡不
  触发、睡着的醒来、末日铃兰持枪姿势让位，画师的原动画完整播放；播完 `v.wheel` 归 0，
  回到站立待机，空闲时照常重新入睡、持枪姿势恢复。桥接骨骼不能被其它任何动画碰到
  （否则会被覆盖）；Molang 复合表达式开头不能是一元加号。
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
apply_skirt_flare → apply_vanilla_arm_rest → move_hand_cubes_to_hands`；动画流水线：
`_remap_animation_bones → apply_sleep_legs`，再组装 main / extra；模板：`load_template`
（arm 原样）、`load_template → hide_offhand_in_two_handed`（tac）。

## 产物
| 文件 | 内容 |
|---|---|
| `silver_bell/ysm.json` | spec 2 清单：`height_scale`/`width_scale` 0.84、`properties.extra_animation` 的 `extra0..extra7` → 轮盘显示名（只是标题，不是动画引用）；`files.player.animation` = main / extra / arm / tac |
| `silver_bell/models/main.json` | `geometry.silver_bell`，128 骨（YSM 默认骨架 + 8 个传力空骨 + 副手空骨 `LeftItemAnchor`）；手臂静止旋转与 YSM 默认模型相同（[0, 0, ∓18]）；839 个原方块 + 8784 个网格烘焙块；银镐已拆出主模型；手部方块挂在 `Left/RightHand` 而非定位骨上 |
| `silver_bell/models/arm.json` | YSM 第一人称专用手臂，6 骨（`LeftArm`/`LeftForeArm`/`LeftHandLocator` 与右侧），手部方块挂在 `Left/RightForeArm` 上 |
| `silver_bell/animations/main.animation.json` | 13 段：`walk` / `run` / `jump` / `fly`（含裙摆风摆，`jump`/`fly` 来自 `tools/ysm_actions.json`）、一次性挥动 `mine` / `chop` / `gather`、待机睡觉 `sleep_intro_anim` / `sleep_breath_loop`、末日铃兰持枪 `az_gun_hold` / `az_gun_run`，以及空片段 `idle` / `empty` |
| `silver_bell/animations/extra.animation.json` | 8 段轮盘动作，命名为 `extra0..extra7`（浇水 / 戴眼罩入睡 / 熟睡呼吸 / 尾巴掏零食 / 眼罩小憩 / 手持 Z 字书 / 尾巴放收迷你蓝鲸 / 舞蹈） |
| `silver_bell/animations/arm.animation.json` | YSM 内置默认模型（CC0）的 57 段手持条件动作（含 `swing:sword` 等挥剑动作），原样放入 |
| `silver_bell/animations/tac.animation.json` | YSM 内置默认模型（CC0）的 64 段枪械条件动作；其中 45 段双手持枪条目带 `LeftItemAnchor` 缩放 0，其余原样 |
| `silver_bell/controller/main.animation_controllers.json` | `player.post_swing`：末日铃兰枪械 → az_hold / az_run（持枪奔跑）；静止 → sleep_intro → sleeping；镐 → mine、斧 → chop、其余挥动 → gather（排除内置 swing 已接管的分类） |
| `silver_bell/lang/zh_cn.json` / `en_us.json` | 轮盘 `properties.extra_animation.extra0..extra7` 的中文/英文显示名 |
| `silver_bell/textures/银铃.png` | 1024×512 图集；tex0 最近邻放大，tex1 的 106×104 蓝鲸区域 Lanczos 平滑 |
| `silver_bell.zip` | 上面十一个文件的确定性打包（固定时间戳，可复现，可直接导入 YSM） |
| `silver_bell.zip.ysm` | YSM 加密导出（见下方「加密格式导出」），由游戏内 `/ysm export silver_bell.zip` 生成，不在 `--check` 的复现范围内 |

## 技术要点 / 已知坑
- **引擎旋转约定**：YSM 实际使用的旋转（模型空间，Bedrock JSON 坐标）= JSON 值的 X、Z 取反、
  Y 不取反（`ENGINE_SIGN = (-1, 1, -1)`），再按 `Rz·Ry·Rx` 合成（先绕 X、再绕 Y、最后绕 Z，
  与 GeckoLib `rotateMatrixAroundBone` 的 Z→Y→X 依次相乘一致）。「三轴全取反」只对单轴旋转
  碰巧成立，复合角会算错：睡姿裙摆按三轴取反反解时离线全平，游戏里 4 片竖起、6 片埋进地面。
  实机依据：YSM 内置 `use_mainhand:eat` 的前臂 [-110,0,0] 必须朝前上弯（X 取反）；默认模型
  左手静止 Z=-18 必须向外张（Z 取反）；内置 tac 枪械姿势的左手必须落在护木上、`AllHead`
  的头部分旋 Molang 直接写 `-ysm.head_yaw`（Y 不取反）。生成器里所有离线几何推算
  （`_engine_matrix`：裙摆净空、睡姿反解）都按 `ENGINE_SIGN` 换算；手写的外张角 / 屈膝角 /
  手臂前抬角先写成「引擎有效角度」，再换算写进 JSON。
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
- 手臂不做任何自定义偏移（教训）：手部定位骨在 (±3.34, 17.41, -0.08)，与裙腰半径齐平，
  手持物贴着裙摆。试过两种避让都放弃——① 上臂前抬 30° + 外张：YSM 自带默认模型的手臂
  静止外张 18°、没有前抬，`arm`/`tac` 模板按它设计，前抬后双手持枪的左手直接离开护木；
  ② 只外张 30° 并在模板片段里按骨骼回收：姿态能对齐，但走跑时手臂张开得像 A-pose，
  用户要求「完全用原版配置」。现在 `apply_vanilla_arm_rest` 把手臂静止旋转设成 YSM 默认
  模型的 [0, 0, ∓18]（bbmodel 原动作按 11° 设计，差 7° 可忽略），模板原样套用。
  代价：手持方块、火把这类没有持有姿态的物品走跑时仍可能蹭到裙子上沿。
  另记两条 YSM 机制（官方 wiki）：手部条件动画优先级高于主动画、**按骨骼覆盖**同名通道
  （不是相加）；`hold_mainhand:empty` 只在真正空手时播放，方块等未知物品没有任何持有动画。
- 副手物品空骨（`insert_offhand_anchor` / `hide_offhand_in_two_handed`）：
  `LeftHandLocator` 的父骨骼改为新建空骨 `LeftItemAnchor`（pivot 同定位骨）。YSM 模板里
  `tac:run:rifle`、`tac:run:rpg`、`tac:melee:*` 本来就把 `LeftHandLocator` 缩到 0，但
  副手的 `hold_offhand:*` 动作也会改定位骨，会把它覆盖回来；空骨不在任何模板动作里，
  缩放 0 不会被覆盖。手部方块已挪到 `Left/RightHand`，隐藏物品不会把整只手一起隐藏。
- 末日铃兰枪械的 `az_gun_hold` / `az_gun_run` 直接从 `tools/ysm_default/tac.animation.json`
  的 `tac:hold:rifle` / `tac:run:rifle` 深拷贝并设为循环，保证持枪姿态与 TaCZ 完全一致；
  控制器 `az_hold` / `az_run` 状态按主手末日铃兰枪械 id（`az_run` 再加 `q.is_sprinting`）
  进入/退出（blend 0.15）。
- 睡姿反解（`apply_sleep_drape`）：去掉 `skirt` / `裙侧垂链` 的 `scale` 通道；身体先定好
  （髋离地 2.65u、UpperBody -82、Head 与上身叠加后脸正好朝上并沿脸的方向抬起 1.1u 让后脑勺
  贴地、腿走「收腿屈膝 → 抬平 → 伸直」的路径），然后对每片裙摆 / 腰间垂布 / 发束 / 头纱 /
  尾巴节：目标 = 水平朝向（`SLEEP_*_LAYOUT` 里的 yaw）+ 仰角 + 摊平程度，二分仰角让
  「末端最低点」（沿伸出方向较远一半的顶点，铰链那端本来就压在身下）刚好离地指定高度，
  再用 `_solve_orientation` 由父链的当前世界矩阵反解这根骨骼的欧拉角。循环片段
  （`sleep_breath`）把差量常量叠加到所有关键帧上，保留作者原有的呼吸摆动；入库片段
  （`sleep_in` / `idle_nap`）在 Root 开始下沉后的 2s 里每 0.125s 采一帧（之后到片段结束
  再按 0.125s 采几帧跟着身体落定），水平朝向 / 仰角 / 摊平程度平滑插值，途中末端离地
  目标 = 0.4u + 随过渡衰减的 3u 抬升量（身体下沉快时两帧之间也不会穿地），并受
  「竖起来也够得到的高度」限制。
  踩过的坑：① 「保持自身扭转」的最小旋转要以**当前帧**的朝向为基准，若以躺好后的朝向为
  基准，目标方向转到它的反方向附近时滚转会突然翻半圈；② 摊平有两种（一面朝上 / 朝下），
  相邻采样帧之间要用上一帧的滚转角做提示选最近的那种，否则线性插值会绕远路把布片甩进
  地里；③ 欧拉角有两组等价解，取离上一帧最近的；④ 面板是多节方块拼成的，判断「腿在不在
  裙摆下面」要逐节方块算板面；⑤ 父链可能带缩放，取旋转部分要按列正交化（x、z 列取自原
  矩阵，y = z × x）；⑥ 欧拉角的等价解会让相邻两帧从 -167.6° 跳到 +179.3°，引擎对每个分量
  线性插值就会整圈甩过去（实测 `idle_nap` 的裙摆在 4.90s 处因此埋地 -12.8u）——每个分量要
  先展开到离上一帧最近的等价角，`validate_sleep_pose` 再逐通道核对相邻数值关键帧相差 < 180°。
- `validate_sleep_pose`：离线前向运动学核对三个片段——落定后腿 ≥-0.15u 且不高于
  髋 +2.4u、裙摆 ≥-0.5u 且最高不超过髋 +5.2u、后脑勺 ≥-0.3u、头发 ≥-0.2u、尾巴 ≥-1u，
  大腿 / 小腿朝上的顶点在裙摆范围内的都在盖腿面板下方 ≥0.2u；入睡全过程腿 ≥-0.3u、
  头 ≥-1u。
- `validate_keyframes` 核对所有片段（main + extra）的关键帧时间 ≥ 0 且不超过动画长度。
- `sleep_in` / `idle_nap` 不循环，其余循环；`step` 缓动在 YSM 里退化为线性。
- **Molang 陷阱**（2026-12-22 游戏内 A/B 实测）：① 表达式开头不能是一元加号——`+14+(...)` 整条
  解析失败、被当成常量，耳朵一动不动；写成 `14+(...)` 或 `-14+(...)` 都正常（`_molang_number`）；
  ② 常量向量里写 `q.life_time` 时间函数是逐帧求值的（`[0, 0, "90*math.sin(360*q.life_time);"]`
  游戏内看到每秒 ±90° 摆动）；③ 尾随分号可以留着。
- **加密格式导出**：`.ysm` 只能由游戏内指令 `/ysm export <模型ID>` 生成（需要 OP；`export` 挂在
  `/ysm` 根下而不是 `/ysm model` 下，加密在 YSM 自带的原生核心里，没有离线工具）。输出在
  `<实例>/config/yes_steve_model/export/<模型ID>.ysm`，文件头明文（名称 / 许可证 / 各源文件
  SHA-256 / 导出时间 / 随机数），正文加密。放进 `custom/` 目录即可加载，但**模型 ID 变成
  `<模型ID>.ysm`**（`silver_bell.zip.ysm`），授权名单 / 预设里引用的 ID 都要跟着改。
- **轮盘只认 `extraN` 这个名字**（2026-12-23 反编译 + 实机确认）：YSM 2.6.5 的轮盘、
  `extra_animation.N` 快捷键和 `/ysm play … extraN` 都是按名字 `extraN` 去找动画
  （N = 槽位 0..7），客户端找不到就去播内置默认包（jar 内 `builtin/default/animations/
  extra.animation.json`）里的同名原版动作：诹访大舞 / 挥手 / 拍手 / YES / NO / 耶 / 摆手 /
  跳舞，按原版玩家骨骼做的，1~1.5s 播完。命令形式是 `/ysm play <目标> <动画名>`（不是
  `/ysm animation play`；`stop` 表示停止）。`properties.extra_animation` 的值只是显示标题
  （空字符串隐藏该槽，`#xxx` 开头是子轮盘 / 配置入口），不是动画引用。之前 8 段用画师动画的
  自由命名，轮盘播的一直是内置原版动作（`extra4` = 1.5s 摇头），被误判成「轮盘动画 1.5s 就被
  打断」排查了很久。`validate_wheel_clips` 现在锁定 8 段必须正好是 `extra0..extra7`。
  另外 `extra.animation.json` 里别用 `water` 这种名字：内置默认包有同名的船 / 箭动作，会被
  本包覆盖掉。
- 轮盘点选后界面自己关闭，但 `mouseClicked` 返回 false，同一次左键会漏给原版的攻击
  （挥一下手）；自动化测试时视角要朝天空或空处，别对着方块 / 实体点。
- 本模型不含 hurt/death/ride 等专用剪辑。
- 跳舞动画里有一个 `effects` animator 不对应任何骨骼，转换器会跳过并打印警告，属正常。

## 核验口径
- `--check` 字节级比对 12 个输出：YSM 清单、主模型、手臂模型、主动画、轮盘动画、
  手臂条件动画、枪械条件动画、攻击控制器、图集 PNG、中文/英文语言文件、ZIP。
- 结构自检：128 骨名唯一、父骨骼存在、逐面 UV 落在 1024×512 内且尺寸非零、
  动画骨骼引用存在（允许动画引用已拆出的 `银镐`）、`approx/fit/uv_dev` 上限、
  鲸鱼网格（`小鲸鱼刺绣围裙` / `蓝鲸弯尾` / `鲸尾分叉鳍`）专属 UV ≤2px、
  全部鲸体方块厚度 = `WHALE_THICKNESS`、鲸鱼缩放峰值上限、控制器状态/条件
  （持枪 → 睡觉 → 挖矿 → 砍树 → 收集顺序与条件）、轮盘 8 段必须正好是 `extra0..extra7`
  且标题非空 / 不以 `#` 开头（`validate_wheel_clips`）、桥接骨骼只挂在控制器状态动画上、
  桥接表达式与各条件使用 `v.awake` / `v.wheel`（`validate_awake_bridge`）、手写动作首尾归零（循环动作首尾一致）、
  全部关键帧时间非负、三个睡姿片段的落定姿态与入睡全过程（见上）、全部自动状态
  （walk/run/jump/fly）逐帧裙摆净空 ≥0.1u、`tac` 里双手持枪条目隐藏 `LeftItemAnchor`
  而手枪持有/瞄准不隐藏、耳朵通道（除躺下过程外都是常量向量、Molang 字符白名单、开头不是
  一元加号 + Python 镜像 20 分钟的幅度 / 次数 / 占时 / 间隔）。
- Forge 1.20.1 / YSM 2.6.5 实机验证（2026-12-20，手持物白名单版本）：迷你蓝鲸为清晰
  像素小人；主手钻石剑/弓、副手盾/铁剑姿态随物品切换；Superb Warfare AK-47 / TaCZ
  触发 `tac:hold:rifle` 持枪姿态；第一人称手臂渲染与内置默认模型行为一致；末日铃兰
  枪械持枪姿态与 TaCZ 齐平；挥剑（钻石剑 → 内置 `swing:sword` 横斩）、挖矿（钻石镐 →
  手写 `mine` 举镐）、砍树（钻石斧 → `chop` 举斧下劈）、收集（铁锹/空手 → `gather`
  俯身拾取）四个动作各自独立触发，挖掘不再自动触发轮盘动作；跳跃/跑步腿部不穿裙、
  裙摆随风飘动。
- 2026-12-22 版本（待机就地睡觉、裙摆不缩放、裙摆外张、手臂套用 YSM 原版配置、双手持枪
  隐藏副手物品、跑步裙摆起伏、耳朵偶然抖动）实机复验：站姿（M2HB 抵肩、Trachelium 手枪
  握持、步枪低位持枪）；持 M2HB / TaCZ AK-47 / 弓走路与疾跑，腿不穿出裙面，跑动时裙摆随
  步伐起伏摆动；副手末地烛在 M2HB、AK-47 下隐藏、在 Trachelium 下显示；站定约 3 秒入睡、
  随后进入熟睡循环——仰躺、腿平放贴地并被裙摆盖住，裙摆摊成一圈平铺在地面（修正引擎旋转
  约定之前有 4 片裙摆竖起、6 片埋进地面），头发平铺在地面；持枪站定不入睡（按设计）。
  耳朵：把正式表达式原样放大到 90° 的诊断包里，持 RSC 1917 站定 32s，左耳抖 1 次、右耳
  抖 2 次，间隔与排期吻合，其余时间两耳像素级不动。第一人称（主手 6 个槽位与 YSM 默认模型
  同物品同视角对照）：枪械 / 物品的画面位置完全一致，双手霰弹枪下左手都在护木上；空手时
  银铃的右臂比默认模型偏右约 80px（手臂骨架几何不同）。副手物品在第一人称的位置这一轮
  没验成，2026-12-23 补验通过（见下 ⑤）。
- 2026-12-23 版本（轮盘动画改名 `extra0..extra7` + 轮盘播放期间系统动作让位）实机复验
  （YSM 2.6.5 调试浮层 `/ysmclient debug @s` + `/ysmclient watch var v.wheel` / `watch state
  player.cap` / `player.post_swing`，逐帧截图）：① 入睡中轮盘点小憩 → `Coded -> extra4`、
  `v.wheel = 1`、控制器 `default`，尾巴取眼罩 → 躺下小憩 9.9s 播满，播完 `v.wheel` 归 0 后
  接回 `sleep_intro`；② 熟睡中点小憩 → 立刻 `default` 醒来播放，播完重新入睡；③ 轮盘点
  舞蹈 → `Coded -> extra7` 连续 13s 以上（8s 循环），按 W 后立刻 `Coded`、主状态 `walk`；
  ④ 持末日铃兰 AWM（`az_hold`）时触发小憩 → 播放期间 `default`，播完立刻回 `az_hold`。
  ⑤ 第一人称副手物品（补验）：副手临时放原版火把（无 NBT），主手依次拿火龙果、RPK、AWM、
  莫辛纳甘、温彻斯特 M1894、夕雾花、TaCZ 枪械，silver_bell 与 YSM 默认模型同视角对照。
  主手是火龙果时副手火把逐像素同位（贴图色块边界逐行一致，有差异的像素全部来自 HUD 层
  的遮挡）；主手是枪时两个模型都不画副手物品，双手持枪露出的左前臂位置一致；主手物品
  的位置再次一致。复验手法上的坑：玩家 NBT 里副手是 `Inventory[{Slot:-106b}]`（不是
  -40b）；F5 循环是第一人称 → 第三人称背面 → 正面，躺着的角色「头在画面远处」说明当前
  是正面视角；第一人称副手物品在画面左下角、正被聊天栏挡住，要等聊天栏淡出（10s）后
  直接按 F2 拍；本实例画面左下角还有一个跟随玩家模型与动作的伙伴形象（相机抬头 30°
  仍停在原位，`@e[type=!minecraft:player,distance=..6]` 查不到），会挡住副手物品的上半截，
  比对时只取没被挡住的行。
