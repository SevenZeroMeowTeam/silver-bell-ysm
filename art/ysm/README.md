# 银铃 · Yes Steve Model 模型包

银铃（silver_bell）的 YSM（Yes Steve Model 2.6.x）玩家模型移植。**只放在这里，
不进 jar，不改模组**：模组里的银铃仍是实体 + GeckoLib 渲染，这份是给玩家换皮用的。

## 装法
1. 把 `silver_bell/` 整个文件夹拷到
   `.minecraft/config/yes_steve_model/custom/silver_bell/`；或直接把
   `silver_bell.zip` 交给 YSM 的「导入模型」。
2. 进游戏后 `/ysm model reload`，在衣柜里选「银铃」皮肤，或执行
   `/ysm model set <玩家名> silver_bell -` 应用（模型 ID 是目录名 `silver_bell`）。
3. 改过文件后 `/ysm model reload`。

zip 根目录含八个文件：`ysm.json`、`models/main.json`、`models/arm.json`、
`animations/main.animation.json`、`animations/extra.animation.json`、
`animations/arm.animation.json`、`controller/main.animation_controllers.json`、
`textures/银铃.png`。

## 动画规则
- 自动状态：静止播 `idle`；走路播 `walk`；奔跑播 `run`。
- 主手挥动：主手拿镐（原版 `#minecraft:pickaxes`、YSM `:pickaxe` 分类或
  `apocalypse_zombies:copper_pickaxe`）触发一次 `mine`；其他主手挥动触发一次
  `hammer`。播完由 `q.all_animations_finished` 回到自动状态。
- 轮盘（`extra_animation`）共 8 段：`water`、`sleep_in`、`sleep_breath`、
  `idle_snack`、`idle_nap`、`idle_book`、`idle_whale`、`dance`，仅手动从轮盘选择。
  移动键按下时 YSM 会停止轮盘动作并回到走/跑状态动画（Alt+L 可锁定轮盘动画）。
- 迷你蓝鲸贴图区域单独 Lanczos 平滑，消除 YSM 网格块采样马赛克。

## 生成（真相源是 bbmodel，别手改产物）
```bash
py tools/silver_bell_ysm.py            # 从 art/silver_bell/silver_bell.bbmodel 重生成（自动 .bak）
py tools/silver_bell_ysm.py --check    # 只校验与盘上产物是否一致，不写
```

## 产物
| 文件 | 内容 |
|---|---|
| `silver_bell/ysm.json` | spec 2 清单：`height_scale`/`width_scale` 0.84、8 段轮盘动作中文名；自动播放的 walk/run/mine/hammer 不进入轮盘 |
| `silver_bell/models/main.json` | `geometry.silver_bell`，119 骨；839 个原方块 + 8784 个网格烘焙块；银镐已拆出主模型 |
| `silver_bell/models/arm.json` | YSM 第一人称专用手臂，左右臂/前臂及 `LeftHandLocator` / `RightHandLocator` |
| `silver_bell/animations/main.animation.json` | 自动状态 idle / walk / run 与一次性 mine / hammer / attack，加 `empty` |
| `silver_bell/animations/extra.animation.json` | 8 段轮盘动作（water/sleep_in/sleep_breath/idle_snack/idle_nap/idle_book/idle_whale/dance） |
| `silver_bell/animations/arm.animation.json` | 空的手臂动画文件占位 |
| `silver_bell/controller/main.animation_controllers.json` | `player.post_swing`：主手挥镐/挥动触发 mine 或 hammer |
| `silver_bell/textures/银铃.png` | 1024×512 图集；tex0 最近邻放大，tex1 的 106×104 蓝鲸区域 Lanczos 平滑 |
| `silver_bell.zip` | 上面八个文件的确定性打包（固定时间戳，可复现，可直接导入 YSM） |

## 技术要点 / 已知坑
- **YSM 只渲染 cubes**，bbmodel 的 103 个 mesh 元素（脸片、眼片、迷你蓝鲸、服装）
  必须烘焙：每个网格面 → 一片 `MESH_THICKNESS = 0.1` 单薄的盒子（北/南两面同形，
  对应 mod 里的双面 `entityCutoutNoCull`）。共 8784 面；20 个零面积面按 mod 网格层
  同一判据跳过。
- 三角面没有对应原语，补成「占一半的平行四边形」；多出来的半边沿面法线沉进模型
  0.1 单位，保证它输给所有正常面（三角面之间只剩同平面、几乎同纹理的抢深度）。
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
- 控制器中通用攻击判断使用 `ysm.swinging && ysm.swinging_arm == 0`（YSM 2.6.5 内置
  query）；旧的 `v.swing_hand` 变量并无内置赋值来源，不能作为触发条件。
- `sleep_in` / `idle_nap` 不循环，其余循环；`step` 缓动在 YSM 里退化为线性。
- 本模型不含 hurt/death/ride 等专用剪辑。
- 跳舞动画里有一个 `effects` animator 不对应任何骨骼，转换器会跳过并打印警告，属正常。

## 核验口径
- `--check` 字节级比对 9 个输出：YSM 清单、主模型、手臂模型、主动画、轮盘动画、
  手臂动画占位、攻击控制器、图集 PNG、ZIP。
- 结构自检：119 骨名唯一、父骨骼存在、逐面 UV 落在 1024×512 内且尺寸非零、
  动画骨骼引用存在（允许动画引用已拆出的 `银镐`）、`approx/fit/uv_dev` 上限及
  鲸鱼网格（`小鲸鱼刺绣围裙` / `蓝鲸弯尾` / `鲸尾分叉鳍`）专属 UV ≤2px。
- 模型资源在 Forge 1.20.1 / YSM 2.6.5 实例中成功加载并应用；`idle/walk/run` 与
  挥镐/攻击动画姿态仍建议在第三人称实机观察确认。
