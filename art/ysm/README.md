# 银铃 · Yes Steve Model 模型包

银铃（silver_bell）的 YSM（Yes Steve Model 2.6.x）玩家模型移植。**只放在这里，
不进 jar，不改模组**：模组里的银铃仍是实体 + GeckoLib 渲染，这份是给玩家换皮用的。

## 装法
1. 把 `silver_bell/` 整个文件夹拷到
   `.minecraft/config/yes_steve_model/custom/silver_bell/`；或直接把
   `silver_bell.zip` 交给 YSM 的「导入模型」。
2. 进游戏后在 YSM 衣柜里选「银铃」皮肤（默认皮肤就是 `银铃`）。
3. 改过文件后 `/ysm reload`。

zip 里 `ysm.json` 在最外层，成员固定五个：
`ysm.json`、`models/main.json`、`animations/main.animation.json`、
`animations/extra.animation.json`、`textures/银铃.png`。

## 生成（真相源是 bbmodel，别手改产物）
```bash
py tools/silver_bell_ysm.py            # 从 art/silver_bell/silver_bell.bbmodel 重生成（自动 .bak）
py tools/silver_bell_ysm.py --check    # 只校验与盘上产物是否一致，不写
```

## 产物
| 文件 | 内容 |
|---|---|
| `silver_bell/ysm.json` | spec 2 清单：`height_scale`/`width_scale` 0.84、12 段扩展动画的中文名 |
| `silver_bell/models/main.json` | `geometry.silver_bell`，120 骨；855 个原方块 + 8784 个网格烘焙块 |
| `silver_bell/animations/main.animation.json` | 状态机 9 条（idle/walk/run/sneak/sneaking/sit/sleep/swim/swing_hand） |
| `silver_bell/animations/extra.animation.json` | 原 12 段剪辑（walk/run/mine/hammer/water/sleep_in/sleep_breath/idle_snack/idle_nap/idle_book/idle_whale/dance） |
| `silver_bell/textures/银铃.png` | 1024×512 图集：tex0 在左、tex1 在右，均 2× 最近邻放大 |
| `silver_bell.zip` | 上面五个文件的确定性打包（固定时间戳，可复现） |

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
  这几片在正常视距下是纯色过渡，预期不明显，但**未在游戏内目视确认**。
- 模型高 2.247 格，`height_scale = round(1.894 / 2.247, 2) = 0.84`
  （1.894 = YSM 默认模型 43.3u × 0.7 的视觉高度）。
- 状态映射：`sneak → walk`、`sneaking → idle_whale`、`sit → idle_book`、
  `sleep → sleep_breath`、`swim → water`、`swing_hand → hammer`。
  `sleep_in` / `idle_nap` 不循环，其余循环；`step` 缓动在 YSM 里退化为线性。
- 没有 arm.json / locators：YSM 的手臂和手持物沿用其默认逻辑，本模型不含
  hurt/death/ride 等专用剪辑。

## 核验口径
- `--check` 字节级比对（文本按 UTF-8 读回比，规避 Windows `\r\n`）。
- 结构自检：120 骨名唯一、父骨骼存在、逐面 UV 落在 1024×512 内且尺寸非零、
  动画骨骼引用存在、`approx/fit/uv_dev` 上限。
- 与模组 geo JSON 交叉验证：120 根骨骼的 pivot/rotation/parent 完全一致，
  855 个方块的 origin/size/rotation 一致到 1e-4 舍入（UV 是 ×2 图集映射，不比数值）。
- 本机无法启动 Minecraft，**以上都是数据层验证，没有游戏内目验**。
