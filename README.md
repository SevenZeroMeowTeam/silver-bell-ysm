# 银铃 · Yes Steve Model 模型包

银铃（silver_bell）的 YSM（Yes Steve Model 2.6.x）玩家模型移植。源模型是末日铃兰
（Apocalypse Zombies）模组里的 GeckoLib 骨骼模型。**独立分发，不写入模组、不进 jar**。

## 安装

1. 把 `art/ysm/silver_bell/` 整个文件夹拷到
   `.minecraft/config/yes_steve_model/custom/silver_bell/`；或直接把
   `art/ysm/silver_bell.zip` 交给 YSM 的「导入模型」。
2. 进游戏后在 YSM 衣柜里选「银铃」皮肤（默认皮肤就是 `银铃`）。
3. 改过文件后 `/ysm reload`。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `art/silver_bell/silver_bell.bbmodel` | 真相源（Blockbench 5.0 导出，勿手改产物） |
| `art/ysm/silver_bell/` | YSM 模型包：清单 + 模型 + 动画 + 图集 |
| `art/ysm/silver_bell.zip` | 确定性打包，可直接导入 YSM |
| `art/ysm/README.md` | 模型包技术说明（烘焙方式、已知坑） |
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
  （855 个原方块 + 8784 个烘焙块），三角面补成半片平行四边形，误差 ≤0.1025 单位。
- 13 片细长三角的顶点 UV 偏移最大 78.8px（图集 512 宽，≈15%），预期在正常视距下
  为纯色过渡。
- 全部验证是数据层（结构自检、字节级 `--check`、与模组 geo 交叉比对）；
  **未在游戏内目视验证**。

## 许可证

- 代码（`tools/`）：GPL-3.0-or-later，见 `LICENSE`
- 美术（`art/`）：CC BY-NC-ND 4.0

## 相关

- 模组仓库：[SevenZeroMeowTeam/apocalypse_zombies](https://github.com/SevenZeroMeowTeam/apocalypse_zombies)
