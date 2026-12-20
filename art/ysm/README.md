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
- 自动状态：静止播 `idle`；走路播 `walk`；奔跑播 `run`；跳跃/空中播 `jump`、
  飞行播 `fly`。`jump`/`fly` 是手写循环动作（0.75s），腿部只做小幅弯曲，
  覆盖 YSM 内置默认 `jump`/`fly` 的 -66.5°/+120° 抬腿姿势，修复跳跃时腿部
  从钟形裙摆里穿出来的问题。`run` 的腿部摆幅缩放到 0.7 倍，避免跑步穿裙
  （生成器对 `idle/walk/run/jump/fly` 全部自动状态做逐帧裙摆净空射线检查）。
- **裙摆随风飘动**：`裙摆随动_00..15` 共 16 片面板在 `idle/walk/run/jump/fly`
  里叠加循环风摆关键帧（幅度 2.5°/3°/5°/6°/6°，按面板索引错开相位），裙摆整体
  轻微外张并形成波浪式飘动。
- **手持物显示白名单**：`RightHandLocator` / `LeftHandLocator` 的缩放写入 Molang
  表达式，只显示 `tacz:modern_kinetic_gun`、`superbwarfare:gun` 标签枪械与
  末日铃兰枪械（`awm`、`m1_garand`、`rsc_1917`、`mosin_nagant`、`kar98k`、`win94`、
  `crossbow`、`uzi`、`ump45`、`s686`、`colt_1878`），原版与其他普通物品的手持模型
  隐藏；手部方块已挪到 `Left/RightHand`（第一人称手臂挪到 `Left/RightForeArm`），
  不会随定位骨一起消失。
- **末日铃兰枪械持枪姿态**：主手拿末日铃兰枪械时，`player.post_swing` 控制器进入
  `az_hold` 状态循环播放 `az_gun_hold`（复制自 YSM 内置 `tac:hold:rifle` 的持枪
  姿态），与 TaCZ 齐平；收枪后平滑回默认状态。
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
- 轮盘（`extra_animation`）共 8 段：`water`、`sleep_in`、`sleep_breath`、
  `idle_snack`、`idle_nap`、`idle_book`、`idle_whale`、`dance`，仅手动从轮盘选择。
  清单使用 `extra0..extra7` 键映射动画名，`lang/zh_cn.json` 与 `lang/en_us.json`
  提供 `properties.extra_animation.extraN` 中文/英文显示名（修复挖矿等动作误触发
  轮盘动画的问题）。移动键按下时 YSM 会停止轮盘动作并回到走/跑状态动画
  （Alt+L 可锁定轮盘动画）。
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
  在 idle（31.35×）与 dance（45.15×）缩放后仍是清晰的像素小人，不再碎成马赛克。

## 生成（真相源是 bbmodel，别手改产物）
```bash
py tools/silver_bell_ysm.py            # 从 art/silver_bell/silver_bell.bbmodel 重生成（自动 .bak）
py tools/silver_bell_ysm.py --check    # 只校验与盘上产物是否一致，不写
```

## 产物
| 文件 | 内容 |
|---|---|
| `silver_bell/ysm.json` | spec 2 清单：`height_scale`/`width_scale` 0.84、`extra_animation` 的 `extra0..extra7` → 轮盘动画名；`files.player.animation` = main / extra / arm / tac |
| `silver_bell/models/main.json` | `geometry.silver_bell`，127 骨（YSM 默认骨架 + 8 个传力空骨）；839 个原方块 + 8784 个网格烘焙块；银镐已拆出主模型；手部方块挂在 `Left/RightHand` 而非定位骨上 |
| `silver_bell/models/arm.json` | YSM 第一人称专用手臂，6 骨（`LeftArm`/`LeftForeArm`/`LeftHandLocator` 与右侧），手部方块挂在 `Left/RightForeArm` 上 |
| `silver_bell/animations/main.animation.json` | 自动状态 idle / walk / run / jump / fly（含裙摆风摆），一次性挥动 mine / chop / gather，持枪 az_gun_hold，加 `empty`；全部动画的定位骨带显示白名单表达式（`chop`/`gather`/`jump`/`fly`/`mine` 来自 `tools/ysm_actions.json`） |
| `silver_bell/animations/extra.animation.json` | 8 段轮盘动作（water/sleep_in/sleep_breath/idle_snack/idle_nap/idle_book/idle_whale/dance），定位骨同样带显示白名单表达式 |
| `silver_bell/animations/arm.animation.json` | YSM 内置默认模型（CC0）的 57 段手持条件动作（含 `swing:sword` 等挥剑动作），定位骨写入显示白名单表达式 |
| `silver_bell/animations/tac.animation.json` | YSM 内置默认模型（CC0）的 64 段枪械条件动作，定位骨写入显示白名单表达式 |
| `silver_bell/controller/main.animation_controllers.json` | `player.post_swing`：末日铃兰枪械 → az_hold（播 az_gun_hold）；镐 → mine、斧 → chop、其余挥动 → gather（排除内置 swing 已接管的分类） |
| `silver_bell/lang/zh_cn.json` / `en_us.json` | 轮盘 `properties.extra_animation.extra0..extra7` 的中文/英文显示名 |
| `silver_bell/textures/银铃.png` | 1024×512 图集；tex0 最近邻放大，tex1 的 106×104 蓝鲸区域 Lanczos 平滑 |
| `silver_bell.zip` | 上面十一个文件的确定性打包（固定时间戳，可复现，可直接导入 YSM） |

## 技术要点 / 已知坑
- **YSM 只渲染 cubes**，bbmodel 的 103 个 mesh 元素（脸片、眼片、迷你蓝鲸、服装）
  必须烘焙：每个网格面 → 一片 `MESH_THICKNESS = 0.1` 单薄的盒子（北/南两面同形，
  对应 mod 里的双面 `entityCutoutNoCull`）。共 8784 面；20 个零面积面按 mod 网格层
  同一判据跳过。
- **迷你蓝鲸用 0.01 纸片厚度**（`WHALE_THICKNESS`）：这只鲸是 4180 片 ~0.001–0.015u
  大小的纯色像素面片，挂在 `tail_03` 下的「迷你蓝鲸 · 总控」在 idle / dance 里会被
  放大 31–45 倍。0.1u 厚的烘焙块放大后变成 3–4.5u 厚、前后两面错开 ±1.5–2.2u，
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
  内部坐标手写（rotation 取负 x/负 y 换算到 Bedrock JSON 空间，与 bbmodel 动画同规则）。
  一次性挥动每个通道首尾关键帧必须归零，方便与待机/手持姿态平滑衔接；循环动作带
  `"loop": true`，首尾关键帧必须相同。`mine` 通过 `AUTHORED_OVERRIDES` 覆盖 bbmodel
  同名旧片段；`hammer`（敲打 · 工锤）留在 bbmodel 源文件，不再导出到 main/extra。
- 跳跃/跑步穿裙的根因：本包模型缺少 `jump`/`fly` 时 YSM 会回落到内置默认模型的同名
  动画，默认 `jump` 把右腿向后抬 -66.5°、小腿弯 120°，大腿直接戳出裙摆外壳（实测穿出
  6.2u）；`run` 原腿部摆幅也会穿裙。手写 `jump`/`fly` 并把 `run` 腿部缩放到 0.7 倍后，
  生成器用裙摆三角面做径向射线检查，逐帧核对腿部顶点到裙摆外壳的最小余量
  （当前 `run ≥ 0.34u`、`idle ≥ 0.31u`、`walk ≥ 0.42u`、`jump ≥ 0.71u`、`fly ≥ 0.73u`，
  下限 0.1u）。
- 裙摆风摆公式：对每片裙摆面板在基础旋转上叠加
  `[amp*(0.5-0.5*cos(phase)), amp*0.15*sin(phase+0.5), amp*0.25*sin(phase+1.1)]`，
  `phase = 2π*cycles*t/len + i*0.62`；x 分量只向外张开（0..amp），y/z 侧摆较小，
  既形成波浪又不会把裙摆甩进腿里。
- 原版物品隐藏/模组枪械显示由 `apply_locator_visibility` 统一写入每个动画的
  `RightHandLocator` / `LeftHandLocator` 缩放通道，表达式为
  `q.is_item_name_any(slot, <白名单>) || q.equipped_item_any_tag(slot, 'superbwarfare:gun')`；
  YSM 手持物渲染器在缩放为 0 时跳过原版物品渲染。手部方块原本挂在定位骨下，
  必须先 `move_hand_cubes_to_hands` 搬到 `Left/RightHand`（第一人称手臂搬到
  `Left/RightForeArm`），否则隐藏物品会把整只手一起隐藏。
- 末日铃兰枪械的 `az_gun_hold` 直接从 `tools/ysm_default/tac.animation.json` 的
  `tac:hold:rifle` 深拷贝并设为循环、长度 0.0417s，保证持枪姿态与 TaCZ 完全一致；
  控制器 `az_hold` 状态按主手末日铃兰枪械 id 进入/退出（blend 0.15）。
- `sleep_in` / `idle_nap` 不循环，其余循环；`step` 缓动在 YSM 里退化为线性。
- 本模型不含 hurt/death/ride 等专用剪辑。
- 跳舞动画里有一个 `effects` animator 不对应任何骨骼，转换器会跳过并打印警告，属正常。

## 核验口径
- `--check` 字节级比对 12 个输出：YSM 清单、主模型、手臂模型、主动画、轮盘动画、
  手臂条件动画、枪械条件动画、攻击控制器、图集 PNG、中文/英文语言文件、ZIP。
- 结构自检：127 骨名唯一、父骨骼存在、逐面 UV 落在 1024×512 内且尺寸非零、
  动画骨骼引用存在（允许动画引用已拆出的 `银镐`）、`approx/fit/uv_dev` 上限、
  鲸鱼网格（`小鲸鱼刺绣围裙` / `蓝鲸弯尾` / `鲸尾分叉鳍`）专属 UV ≤2px、
  全部鲸体方块厚度 = `WHALE_THICKNESS`、鲸鱼缩放峰值上限、控制器状态/条件
  （持枪 → 挖矿 → 砍树 → 收集顺序与条件）、手写动作首尾归零（循环动作首尾一致）
  与全部自动状态（idle/walk/run/jump/fly）逐帧裙摆净空 ≥0.1u。
- Forge 1.20.1 / YSM 2.6.5 实机验证（2026-12-20）：迷你蓝鲸为清晰像素小人；
  主手钻石剑/弓、副手盾/铁剑姿态随物品切换；Superb Warfare AK-47 / TaCZ 触发
  `tac:hold:rifle` 持枪姿态；第一人称手臂渲染与内置默认模型行为一致；原版物品
  手持模型隐藏、模组枪械可见；末日铃兰枪械持枪姿态与 TaCZ 齐平；挥剑（钻石剑 →
  内置 `swing:sword` 横斩）、挖矿（钻石镐 → 手写 `mine` 举镐）、砍树（钻石斧 →
  `chop` 举斧下劈）、收集（铁锹/空手 → `gather` 俯身拾取）四个动作各自独立触发，
  挖掘不再自动触发轮盘动作；跳跃/跑步腿部不穿裙、裙摆随风飘动。