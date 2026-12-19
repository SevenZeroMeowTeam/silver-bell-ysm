# 银铃 · Yes Steve Model 模型包

银铃（silver_bell）的 YSM（Yes Steve Model 2.6.x）玩家模型移植。源模型是末日铃兰
（Apocalypse Zombies）模组里的 GeckoLib 骨骼模型。**独立分发，不写入模组、不进 jar**。

## 安装

1. 把 `art/ysm/silver_bell/` 整个文件夹拷到
   `.minecraft/config/yes_steve_model/custom/silver_bell/`；或直接把
   `art/ysm/silver_bell.zip` 交给 YSM 的「导入模型」。
2. 进游戏后执行 `/ysm model reload`，在 YSM 衣柜选择「银铃」皮肤，或用
   `/ysm model set <玩家名> silver_bell -` 直接应用（模型 ID 即目录名 `silver_bell`）。
3. 改过文件后 `/ysm model reload`。

## 动画行为

- **自动播放（主状态）**：静止时 `idle`（银铃待机，尾巴与迷你蓝鲸）；走路 `walk`；
  奔跑 `run`；主手挥动镐子（原版 `#minecraft:pickaxes`、YSM `:pickaxe` 分类或
  `apocalypse_zombies:copper_pickaxe`）触发一次 `mine`；其他主手挥动触发一次
  `hammer`。一次性动作播放完毕后自动回到当前状态动画。
- **轮盘动作（仅手动）**：`water`（浇水）、`sleep_in`（戴眼罩入睡）、
  `sleep_breath`（熟睡呼吸）、`idle_snack`（尾巴掏零食）、`idle_nap`（眼罩小憩）、
  `idle_book`（手持 Z 字书）、`idle_whale`（尾巴放收迷你蓝鲸）、`dance`（舞蹈）共 8 段，
  只通过 YSM 的 Z 轮盘选择；不会在平时无故自动播放。按住移动键时 YSM 会自动中止轮盘动作，
  回到走/跑等状态动画（Alt+L 可锁定轮盘动作以便第三人称查看）。
- **迷你蓝鲸**：图集 tex1 中的鲸鱼贴花区域（106×104）单独用 Lanczos 平滑放大，
  修复网格烘焙块采样时出现的马赛克；其余脸部/服装区域保持 2× 最近邻像素风。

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
- 数据层验证已覆盖结构自检、9 个产物的字节级 `--check` 与鲸鱼 UV 上限；模型已在
  Forge 1.20.1 / YSM 2.6.5 中成功加载并应用，挥镐/攻击等姿态仍建议在第三人称实机确认。

## 许可证

- 代码（`tools/`）：GPL-3.0-or-later，见 `LICENSE`
- 美术（`art/`）：CC BY-NC-ND 4.0

## 相关

- 模组仓库：[SevenZeroMeowTeam/apocalypse_zombies](https://github.com/SevenZeroMeowTeam/apocalypse_zombies)
