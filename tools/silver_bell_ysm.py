"""silver_bell.bbmodel → Yes Steve Model 模型包（不写入模组）

产物放在 art/ysm/silver_bell/，与 mod 的 geo/animation 资源互不影响，也
不会进 jar。YSM（Yes Steve Model）只渲染 Bedrock 几何里的 cubes，bbmodel 的
mesh 元素（脸片、眼片、迷你蓝鲸、服装）在 YSM 里会整体消失，所以这里把
8784 个网格四边形烘焙成「两面薄方块」：

  * 四边形取一个循环起点，让四个 UV 尽量落在轴对齐矩形的四个角上；
  * 四边形 → 局部盒：X 轴 = q1-q0、Y 轴 = q0-q3、Z 轴 = X×Y（模型里所有
    网格面的绕序法线都是 -Z，即 Z 指向模型内侧），Z 向厚 0.1 单位；
  * 例外是「迷你蓝鲸」：4180 片像素面片，骨骼「迷你蓝鲸 · 总控」在 idle_whale 里会
    放大到 ~31 倍（dance 里 ~45 倍），0.1 厚的块放大后每片 3 单位厚、两面错开
    ±1.5 单位，整只鲸直接碎成马赛克；这些骨骼改用纸片厚度 WHALE_THICKNESS =
    0.01（放大后 0.31~0.45 单位），还原清晰的像素小人；
  * 三角面没有对应的原语，只能补成「占一半的平行四边形」，多出的半边一定
    压在邻面上；把整块沿 +Z 沉进去一个厚度，让它确定性地输给正常四边形，
    三角面之间只会有近乎同纹理的抢深度；
  * 方块旋转由轴向矩阵反解 Euler，按 GeoBuilder.applyTransform 的符号约定
    （rx=-x, ry=-y, rz=+z，组合顺序 Rz·Ry·Rx）写回；
  * 北面顶点表 [p3,p7,p5,p1] 与南面 [p8,p4,p2,p6] 的 UV 角点顺序不同，两面
    各写一份逐面 UV，保证两面贴图方向都与原 mesh 一致（YSM 默认双面渲染）。

YSM 一个皮肤只认一张贴图，所以两张 256² 并成 1024×512 图集（共用脸部、服装
和色板区域保持 2× 最近邻；tex1 中 106×104 的迷你蓝鲸贴花单独用 Lanczos
平滑放大，避免网格烘焙块采样时出现马赛克），所有 UV 同步 ×2 并取整。

动画拆分为四部分：
  * main.animation.json：自动播放的 walk / run，手写的 jump / fly 循环动作（腿部只做
    小幅弯曲，确保跳跃/飞行时不会从裙摆里穿出来），供 post_swing 控制器引用的
    一次性挥动动作：挖矿 mine（bbmodel 的「采矿 · 银镐」）、砍树 chop 与收集 gather
    （tools/ysm_actions.json 手写关键帧），待机睡觉的 sleep_intro_anim /
    sleep_breath_loop，以及末日铃兰枪械的 az_gun_hold / az_gun_run（复制自 YSM 内置
    tac:hold:rifle / tac:run:rifle）；idle 只是留给清单预览名的空片段；
  * extra.animation.json：只通过 YSM 轮盘选择的 8 段动作（浇水、睡眠、零食、
    小憩、看书、鲸鱼、舞蹈等），按 YSM 的轮盘规则命名为 extra0..extra7（轮盘只认
    这个名字，认不到就会去播 YSM 内置默认包的原版动作）；轮盘播放期间待机睡觉与
    持枪姿势都不插手，画师的原动画播完为止（实现见 AWAKE_BONE / BRIDGE_EXPR 处的说明）；
  * arm.animation.json：YSM 内置默认模型（CC0）的手持条件动作（hold / use /
    swing 主手与副手，含各物品分类与 $命名空间:物品 精确匹配），第一人称手臂与
    第三人称主模型共用；只依赖 YSM 标准骨骼名，原样放入包内；
  * tac.animation.json：同一来源的 TaCZ / Superb Warfare 第三人称枪械动作
    （tac:hold / aim / reload / run / climb / melee 等），由 YSM 2.6.5 在检测到
    这两个模组时自动驱动；双手持枪（步枪 / 火箭筒 / 转管机枪等）的条目额外把
    LeftItemAnchor 缩放到 0，隐藏副手单手拿的物品。

坐标约定：引擎实际使用的旋转是 JSON 的 X、Z 取反、Y 不取反，按 Rz·Ry·Rx 合成
（见 ENGINE_SIGN 处的实测依据；「三轴全取反」只对单轴旋转成立）。本文件里所有离线几何
推算（裙摆净空、睡姿反解）都按 ENGINE_SIGN 换算；手写的外张角 / 屈膝角都先写成
「引擎有效角度」，再按各轴符号换算写进 JSON。

手臂：静止姿态直接用 YSM 自带默认模型的配置（只绕 Z 轴外张 18°，
apply_vanilla_arm_rest），arm / tac 模板动作按它设计、原样套用，不做任何额外的偏移或
抵消——额外的手臂前抬 / 外张都会让模板姿态整体歪掉。

睡觉（apply_sleep_drape）：bbmodel 原睡姿是仰躺、腿伸直，还给裙摆叠了 0.5 倍缩放。
这里去掉缩放，改成按「躺好后在世界里该指向哪、末端离地多高」给每片裙摆 / 腰间垂布 /
发束 / 头纱 / 尾巴节定目标，用前向运动学逐根反解旋转（二分仰角让末端刚好贴地）：
腿平放贴地、裙摆像折扇一样从腰部平摊开盖在腿上并铺到两侧地面、头发头纱向头顶两侧
散到地面、尾巴搭在裙摆上。入睡片段在身体下沉的 2 秒里按世界空间插值采样成关键帧，
途中布片末端贴地滑过去不穿地；循环片段全程保持。

裙摆与耳朵的小动作：walk / run / jump / fly 叠加循环风摆，run 另加随步伐的上下起伏
（apply_skirt_wind）；耳朵平时不动，只留一段只看 q.life_time 的 Molang 时间函数，隔一阵
抖一下——原模型随步伐颠动、入睡抖动的耳朵关键帧全部去掉（apply_ear_twitch）。

为了让 arm / tac 动作原样生效，主模型骨骼按 YSM 默认骨架命名：root → Root、
body → UpperBody、head → Head、left_arm → LeftArm、left_forearm → LeftForeArm、
left_leg/shin/foot → LeftLeg/LeftLowerLeg/LeftFoot（右侧同理），并在中间补上
零方块的传力空骨 MAllBody / AllBody / UpBody / DownBody / AllHead / Arm /
LeftHand / RightHand；bbmodel 自带的 idle/walk/run 等动画同步改写到新名字。

四类挥动动作互相独立：
  * 挥剑：不占用控制器，由 arm.animation.json 的 YSM 内置 swing:sword（副手
    swing_offhand:sword、钉头锤 swing$minecraft:mace）自动播放；
  * 挖矿：主手镐（#minecraft:pickaxes / :pickaxe / 模组铜镐）→ mine；
  * 砍树：主手斧（:axe）→ chop；
  * 收集：其余主手挥动（空手、铲、锄、其他模组物品等）→ gather，并显式排除
    YSM 内置 swing:* 已接管的剑 / 长矛 / 骑枪 / 钓竿 / 投掷药水 / 钉头锤。

角色主模型拆出 YSM 标准的 LeftHandLocator / RightHandLocator 并单独导出
models/arm.json 作为第一人称手臂模型；原「银镐」角色骨骼不再进入主模型，
避免 YSM 在手持物定位骨上挂真实 ItemStack 时重复显示内置镐子。

用法：
    py tools/silver_bell_ysm.py            # 生成模型包 + zip（自动 .bak）
    py tools/silver_bell_ysm.py --check    # 只校验并与盘上产物比对
"""
import json
import math
import re
import sys
import zipfile
from copy import deepcopy
from io import BytesIO
from pathlib import Path

from PIL import Image

from silver_bell_build import (ANIM_NAMES, ART, FACES, ROOT, bedrock_pivot,
                               bedrock_rotation, build_animations,
                               decode_texture, fnum, time_key, write_or_backup)

PACK_DIR = ROOT / "art/ysm/silver_bell"
ZIP_PATH = ROOT / "art/ysm/silver_bell.zip"
MANIFEST_OUT = PACK_DIR / "ysm.json"
MODEL_OUT = PACK_DIR / "models/main.json"
ARM_MODEL_OUT = PACK_DIR / "models/arm.json"
ARM_ANIM_OUT = PACK_DIR / "animations/arm.animation.json"
ANIM_MAIN_OUT = PACK_DIR / "animations/main.animation.json"
ANIM_EXTRA_OUT = PACK_DIR / "animations/extra.animation.json"
TAC_ANIM_OUT = PACK_DIR / "animations/tac.animation.json"
CONTROLLER_OUT = PACK_DIR / "controller/main.animation_controllers.json"
TEXTURE_OUT = PACK_DIR / "textures/银铃.png"
# 取自 YSM 2.6.5 内置默认模型（ysm.json license: CC 0），按原字节放进包里。
ARM_TEMPLATE = ROOT / "tools/ysm_default/arm.animation.json"
TAC_TEMPLATE = ROOT / "tools/ysm_default/tac.animation.json"
# 手写的挥动动作（砍树 chop / 收集 gather），关键帧用 bbmodel 坐标与骨骼名书写。
ACTIONS_PATH = ROOT / "tools/ysm_actions.json"

ATLAS_W, ATLAS_H = 1024, 512
TEX_SCALE = 2           # 256² → 512²，两图并排
TEX_OFFSET = 512        # tex1 在图集里的横向偏移
MESH_THICKNESS = 0.1    # 网格面烘焙厚度（单位，1/160 格）
# 迷你蓝鲸在 idle 里经「迷你蓝鲸 · 总控」放大 ~31 倍：0.1 厚块放大后每片 3 单位厚，
# 前后两面错开 ±1.5 单位，像素面片碎成马赛克。鲸体单独用纸片厚度。
WHALE_GROUP_MARK = "迷你蓝鲸"
WHALE_THICKNESS = 0.01  # 0.01 × 45.16 ≈ 0.45 单位
WHALE_SCALE_PEAK = 45.16  # dance 里「迷你蓝鲸 · 总控」scale 峰值（idle 为 31.35）
WHALE_PEAK_THICKNESS = 0.5  # 鲸体放大后的有效厚度上限（单位）
# 与 mod 网格层同一判据：三角化后最大叉积长度（块²）仍小于 1e-9 的面跳过；
# 本工具坐标是模型单位（1 格 = 16 单位），叉积长度要乘 16²。
DEGENERATE_CROSS = 1e-9 * 16 * 16
FIT_LIMIT = 0.4         # 烘焙后角点位移上限（单位）；0.4u ≈ 0.025 格
MAX_UV_DEV = 96.0       # 逐顶点 UV 偏移上限（图集像素）；最差的是几片细长三角
TARGET_HEIGHT = 1.894   # 成品高度（格）：默认 YSM 模型 43.3u × 0.7 的高度

# bbmodel 骨骼名 → YSM 默认骨架名（内置 arm / tac 动画按这套名字写通道）。
# 未列出的骨骼（裙摆、尾巴、迷你蓝鲸、道具等）保持原名。
YSM_BONE_NAMES = {
    "root": "Root",
    "body": "UpperBody",
    "head": "Head",
    "left_arm": "LeftArm",
    "left_forearm": "LeftForeArm",
    "left_wrist_retrieval": "LeftHandLocator",
    "right_arm": "RightArm",
    "right_forearm": "RightForeArm",
    "right_wrist_retrieval": "RightHandLocator",
    "left_leg": "LeftLeg",
    "left_shin": "LeftLowerLeg",
    "left_foot": "LeftFoot",
    "right_leg": "RightLeg",
    "right_shin": "RightLowerLeg",
    "right_foot": "RightFoot",
}

# 默认骨架里位于这些骨骼上方的传力空骨（零方块、同 pivot，静止时不影响外观）。
# (骨骼名, 父骨骼, pivot 参考：骨骼名或 (左, 右) 取中点)
YSM_PASS_THROUGH_BONES = (
    ("MAllBody", "Root", "UpperBody"),
    ("AllBody", "MAllBody", "UpperBody"),
    ("UpBody", "AllBody", "UpperBody"),
    ("DownBody", "AllBody", "UpperBody"),
    ("AllHead", "UpperBody", "Head"),
    ("Arm", "UpperBody", ("LeftArm", "RightArm")),
    ("LeftHand", "LeftForeArm", "LeftHandLocator"),
    ("RightHand", "RightForeArm", "RightHandLocator"),
)

YSM_SKELETON_PARENTS = {
    "UpperBody": "UpBody",
    "Head": "AllHead",
    "LeftArm": "Arm",
    "RightArm": "Arm",
    "LeftLeg": "DownBody",
    "RightLeg": "DownBody",
    "LeftHandLocator": "LeftHand",
    "RightHandLocator": "RightHand",
}

ARM_BONES = {
    "LeftArm": ("LeftArm", None),
    "LeftForeArm": ("LeftForeArm", "LeftArm"),
    "LeftHandLocator": ("LeftHandLocator", "LeftForeArm"),
    "RightArm": ("RightArm", None),
    "RightForeArm": ("RightForeArm", "RightArm"),
    "RightHandLocator": ("RightHandLocator", "RightForeArm"),
}

# 模板里引用、但银铃模型没有的 YSM 默认专属骨骼（脸骨 / 头发 / 内置枪模等），
# 校验时允许存在（YSM 对缺失骨骼的通道直接忽略）。
ARM_TEMPLATE_EXTRA_BONES = {
    "RightEyebrow", "LeftEyebrow", "RightEyelid", "LeftEyelid",
    "RightPupil", "LeftPupil",
}
TAC_TEMPLATE_EXTRA_BONES = {"long_h1", "LongHead", "ak47", "g17", "rpg7", "LongHair"}
ARM_TEMPLATE_REQUIRED = {
    "hold_mainhand:empty", "hold_offhand:empty", "hold_mainhand:sword",
    "hold_offhand:sword", "use_mainhand:eat", "use_offhand:eat",
    "use_mainhand:drink", "use_offhand:drink", "use_mainhand:spyglass",
    "use_offhand:spyglass", "hold_offhand:shield", "use_offhand:bow",
}
TAC_TEMPLATE_REQUIRED = {
    "tac:idle", "tac:run", "tac:hold:rifle", "tac:aim:rifle",
    "tac:reload:rifle", "tac:hold:pistol", "tac:aim:pistol",
    "tac:hold:rpg", "tac:aim:rpg", "tac:mainhand:grenade",
}

ANIM_DISPLAY = {ascii_name: chinese for chinese, ascii_name in ANIM_NAMES.items()}
AUTO_ANIMATION_ORDER = ("walk", "run")
# 控制器驱动的三类一次性挥动动作：挖矿 / 砍树 / 收集（挥剑交给 YSM 内置 swing:sword）
SWING_ACTIONS = ("mine", "chop", "gather")
AUTHORED_ACTIONS = ("chop", "gather", "jump", "fly", "mine")
# 手写动作里允许覆盖 bbmodel 同名动画（采矿动画改成一次性手持镐挥动）
AUTHORED_OVERRIDES = {"mine"}
LOOP_ACTIONS = ("jump", "fly")
# 自动状态里需要核对裙摆净空的直立/移动动画（待机在控制器里播放睡觉动作）
CLEARANCE_CLIPS = ("walk", "run", "jump", "fly")
# 跑步动画腿部摆幅缩放：原跑步抬腿会戳出裙摆，0.7 后仍保留跑步节奏且留在裙内。
RUN_LEG_SCALE = 0.7
# 裙摆随风飘动：clip → (幅度°, 整段循环次数, 采样关键帧数)
SKIRT_WIND = {
    "walk": (4.5, 2, 16),
    "run": (6.5, 2, 16),
    "jump": (6.5, 2, 16),
    "fly": (6.5, 2, 16),
}
# 裙摆随步伐上下起伏（模型单位，峰峰值）：clip → (幅度, 每步一次的循环次数)
SKIRT_BOB = {"run": (0.7, 2)}
# 耳朵「偶然动一下」：平时不动，隔一阵抖一下（抖出去 0.25s、弹回 0.25s）。每只耳朵用两个互质的
# 周期各排一次，两套排期叠加后间隔长短不一（几秒到二十来秒），看上去像随机的；整套排期要
# 23×31s / 29×37s 才重复一遍。原模型走路 / 跑步时耳朵随步伐一路颠动、入睡时一路抖动，这里
# 全部去掉：耳朵通道只留「静止角度 + 这一条时间函数」，其余时间一动不动。
# 骨骼 → ((相位偏移秒, 周期秒), (相位偏移秒, 周期秒), 幅度°)
EAR_TWITCH = {"L_ear": ((1.3, 23.0), (9.7, 31.0), 14.0), "R_ear": ((4.6, 29.0), (17.2, 37.0), -12.0)}
EAR_TWITCH_SECONDS = 0.5
EAR_TWITCH_SKIP = ("idle", "empty")
# 熟睡后耳朵放松的角度（原模型 sleep_breath 的静止值）；躺下的过程从 0 缓动到这个角度。
EAR_RELAX = {"L_ear": 14.0, "R_ear": -14.0}
EAR_LYING_CLIPS = ("sleep_breath_loop",)
EAR_SETTLE_CLIPS = ("sleep_intro_anim",)
SKIRT_PANELS = tuple(f"裙摆随动_{index:02d}" for index in range(16))
# 引擎实际旋转（模型空间，Bedrock JSON 坐标）：各轴角度 = JSON 值乘 ENGINE_SIGN，再按
# Rz·Ry·Rx 合成（先绕 X、再绕 Y、最后绕 Z，与 GeckoLib rotateMatrixAroundBone 的
# Z→Y→X 依次相乘一致）。即 X、Z 取反，Y 不取反——不是「三轴全取反」：那只对单轴旋转
# 碰巧成立，复合角会算错（2026-12-22 实测：睡姿裙摆按三轴取反反解，离线全平，游戏里
# 4 片竖起、6 片埋进地面）。依据：YSM 内置 use_mainhand:eat 的前臂 [-110,0,0] 必须朝前
# 上弯（X 取反）；默认模型左手静止 [-18]（Z）必须向外张（Z 取反）；内置 tac 枪械姿势的
# 左手必须落在护木上、AllBody 的头部分旋 Molang 直接写 -ysm.head_yaw（Y 不取反）。
# 离线几何推算必须按这个约定算，否则裙摆外张方向、膝盖弯曲方向、手臂抬起方向全都会反。
ENGINE_SIGN = (-1.0, 1.0, -1.0)
# 裙摆面板静止外张角（引擎有效角度）：让钟形裙更蓬松，配合风摆不再显得僵硬。
SKIRT_FLARE_DEG = 10.0
# 裙摆面板横向加宽比例：外张之后相邻面板在裙脚会漏缝，加宽一点让它们重新搭接。
PANEL_WIDTH_SCALE = 1.12
SLEEP_LYING_CLIPS = ("sleep_in", "sleep_breath", "idle_nap")
# 睡觉姿态（bbmodel 原睡姿 = 仰躺、腿伸直，裙摆叠 0.5 倍缩放）：去掉缩放，腿平放贴地；
# 裙摆 / 腰间垂布 / 头发 / 头纱 / 尾巴都按「躺好后在世界里该指向哪」给目标方向，
# 用前向运动学反解每根骨骼的旋转（见 apply_sleep_drape）：前身裙摆盖在腿上，
# 两侧裙摆斜铺到地面，后身摊在身下；头发从头侧散到地面，头纱向头顶后方扇形铺开，尾巴搭在裙摆上。
SLEEP_DRAPE_SECONDS = 2.0        # 躺下过程中裙摆 / 头发 / 尾巴落到最终姿态的用时
SLEEP_DRAPE_SAMPLES = 16         # 上述过渡在世界空间里插值，采样成多少帧关键帧
SLEEP_DEBUG_NAMES = set()        # 调试：列在这里的骨骼会打印睡姿反解的中间量
SLEEP_HIP_HEIGHT = 2.65          # 躺好后髋关节离地高度（模型单位）：后背、后脑勺、腰间裙褶都刚好贴地
SLEEP_HIP_PIVOT_Y = 19.552       # 髋关节 / 上身 pivot 高度（bbmodel 原值，校验时与模型核对）
SLEEP_BODY_X = -82.0             # UpperBody X（JSON）：-90 完全躺平；略抬肩让后背贴地
SLEEP_HEAD = (-8.0, -7.0, 2.0)   # Head（JSON）：与上身旋转叠加后脸正好朝上，并略微偏向一边
SLEEP_HEAD_LIFT = 1.1            # 头沿脸的朝向抬起（相当于脖子垫住后脑勺），后脑勺刚好贴地
SLEEP_LEG_X = -81.0              # 大腿从髋部向膝盖微降，膝盖处大腿下面贴地
SLEEP_KNEE_X = -9.0              # 小腿抬回水平（脚踝与膝盖同高）
SLEEP_FOOT = (3.0, 12.0, 5.0)    # 脚背放松（左脚 y/z 取负）
SLEEP_LEG_MID = (-80.0, -60.0, 0.0)   # 入睡途中抬腿的姿势：大腿 X / 膝盖 X / 脚背 X（JSON，膝盖朝上弯）
SLEEP_LEG_TUCK = (-70.0, -85.0, 0.0)  # 身体刚开始下沉时先收腿（否则伸直的腿会把脚带进地里）
SLEEP_FABRIC_CLEARANCE = 0.4     # 入睡途中裙摆 / 头发自然下垂，末端贴着地面滑过去而不穿进去
SLEEP_FABRIC_LIFT = 3.0          # 途中末端额外抬起的高度，随过渡进行衰减到 0
# 裙摆面板（00 前片 → 04 侧片 → 08 后片，09..15 镜像）：躺下后像折扇一样从腰部平摊开来——
# 相邻面板的朝向从「指向脚」向身体侧面各转约 18°（裙脚处刚好搭接），全部摊平、逐片从上一片下面滑出来，
# 末端最低点离地 rest 高（盖在腿上的几片略高于腿，两侧的直接铺到地面）。
SLEEP_PANEL_LAYOUT = (
    (0.0, 4.1, 1.0), (18.0, 4.0, 1.0), (36.0, 3.2, 1.0), (54.0, 1.6, 1.0),
    (70.0, 0.5, 1.0), (85.0, 0.45, 1.0), (100.0, 0.6, 1.0), (112.0, 0.75, 1.0), (124.0, 0.9, 1.0),
)
# 腰间垂布（waist_fall_03/04 在正前，00 / 07 在两侧）：同样摊平盖在裙摆根部，yaw / 末端高度 / 摊平程度
SLEEP_TIER_LAYOUT = ((8.0, 4.9, 1.0), (20.0, 4.8, 1.0), (36.0, 4.2, 1.0), (54.0, 3.0, 1.0))
SLEEP_CHAIN_LAYOUT = (-15.0, 3.7)     # 裙侧垂链：从「指向脚」向 +X 偏的角度，最低点高度（搭在裙面上）
SLEEP_LOCK_LAYOUT = (90.0, 105.0, 120.0, 135.0, 150.0)  # 发束 0→4：从「指向脚」向头顶后方转的角度
SLEEP_SIDELOCK_YAW = 60.0             # 鬓发：同上
SLEEP_HAIR_CLEARANCE = 0.5            # 头发 / 头纱 / 尾巴尖最低点离地高度
SLEEP_MANTLE_LAYOUT = (105.0, 85.0, 60.0, 30.0)   # 头纱 00|08 → 03|05：从「指向头顶后方」向两侧转的角度（04 正后）
# 尾巴各节的水平朝向 (x, z) 与最低点高度：从身下钻出、搭在右侧裙摆上往脚端延伸
SLEEP_TAIL_LAYOUT = (
    ((0.90, 0.31), 0.3), ((0.45, -0.89), 2.4), ((0.30, -0.95), 2.2),
    ((0.25, -0.97), 2.0), ((0.30, -0.95), 1.8),
)
# 手臂静止姿态直接用 YSM 自带默认模型的配置：只绕 Z 轴外张 18°，不加任何额外偏移。
# arm / tac 模板动作（持剑 / 持枪 / 进食等）都是按这个静止姿态设计的，原样套用即可；
# 额外的前抬 / 外张都会让模板姿态整体歪掉（左手离开护木），所以手臂这边不做自定义。
YSM_DEFAULT_ARM_OUTWARD_DEG = 18.0
# 副手物品挂在 LeftHand → LeftItemAnchor → LeftHandLocator；双手持枪时把空骨缩放到 0，
# 模板动作不会去改这个骨，也就不会被副手持有动作覆盖回来。
OFFHAND_ANCHOR_BONE = "LeftItemAnchor"
TAC_TWO_HANDED_MARKS = (":rifle", ":rpg", "minigun", "m_2_hb", "tac:melee:")
# 末日铃兰枪械：主手拿这些枪时由控制器直接套用 YSM 内置 tac:hold / tac:run:rifle 动作。
AZ_GUN_ITEMS = (
    "apocalypse_zombies:awm",
    "apocalypse_zombies:m1_garand",
    "apocalypse_zombies:rsc_1917",
    "apocalypse_zombies:mosin_nagant",
    "apocalypse_zombies:kar98k",
    "apocalypse_zombies:win94",
    "apocalypse_zombies:crossbow",
    "apocalypse_zombies:uzi",
    "apocalypse_zombies:ump45",
    "apocalypse_zombies:s686",
    "apocalypse_zombies:colt_1878",
)
AZ_GUN_COND = "(" + " || ".join(
    f"q.is_item_name_any('mainhand', '{item}')" for item in AZ_GUN_ITEMS) + ")"
# 持枪判定（TaCZ / 超限武装 / 末日铃兰 / YSM 内置 tac_hold_gun）
GUN_HOLD_COND = (
    "ctrl.tac_hold_gun"
    " || q.equipped_item_any_tag('mainhand', 'superbwarfare:gun')"
    " || q.is_item_name_any('mainhand', 'tacz:modern_kinetic_gun')"
    " || (" + AZ_GUN_COND + ")"
)
# 轮盘（extra）动画播放期间不套用任何系统动作（待机睡觉 / 持枪姿势），让画师的原动画完整播放。
# YSM 2.6.5 实测：控制器条件里的 ctrl.playing_extra_animation 恒为 false，拦不住；动画里（骨骼表达式）
# 却读得到。动画里的 Molang 不能直接给控制器传值，但骨骼表达式支持复合表达式的副作用：控制器各状态
# 动画都挂上一根没有任何动画用到的骨骼（裙褶_00），rotation = [0, 0, 桥接表达式] —— 旋转恒为 0，
# 每帧却把动画上下文的播放状态写进变量供控制器条件读取：
#   v.awake = ctrl.idle                                  动画上下文的空闲标志（真正空闲才允许入睡）
#   v.wheel = (ctrl.playing_extra_animation ? 1 : 0)     轮盘播放期间为 1：入睡条件不成立、已睡着的醒来、
#                                                       持枪姿势让位；播完归 0，空闲时照常重新入睡
# （之前以为轮盘动画约 1.5s 就被「打断」，其实是包里的轮盘动画没按 extraN 命名，轮盘播的是 YSM 内置
#   默认模型的同名原版动作——extra4 是 1.5s 的摇头。见 WHEEL_CLIP_NAMES 处的说明。）
AWAKE_BONE = "裙褶_00"
BRIDGE_EXPR = (
    "v.awake = ctrl.idle; "
    "v.wheel = (ctrl.playing_extra_animation ? 1 : 0); "
    "return 0;"
)
BRIDGE_ROTATION = [0, 0, BRIDGE_EXPR]
# 挂桥接骨骼的片段 = 控制器的全部状态动画
BRIDGE_CLIPS = ("empty", "sleep_intro_anim", "sleep_breath_loop",
                "az_gun_run", "az_gun_hold", *SWING_ACTIONS)
# 待机睡觉：仅真正站立空闲且没在挥动/轮盘/持枪时触发
SLEEP_IDLE_COND = (
    "!v.wheel && v.awake && ctrl.idle && !ysm.swinging && !ctrl.playing_extra_animation"
    " && !(" + GUN_HOLD_COND + ")"
)
SLEEP_WAKE_COND = (
    "v.wheel || !v.awake || !ctrl.idle || ysm.swinging || ctrl.playing_extra_animation || (" + GUN_HOLD_COND + ")"
)
# 末日铃兰持枪 / 持枪奔跑：轮盘播放期间让位
AZ_RUN_COND = f"({AZ_GUN_COND}) && q.is_sprinting && !v.wheel"
AZ_HOLD_COND = f"({AZ_GUN_COND}) && !v.wheel"
AZ_LEAVE_COND = f"!({AZ_GUN_COND}) || v.wheel"
# 轮盘槽位名。YSM 2.6.5 的轮盘（以及 extra_animation.N 快捷键、/ysm play <目标> extraN）固定播放
# 「名字就叫 extraN」的动画，N = 槽位 0..7；模型自己没定义这个名字时，会去播 YSM 内置默认包里的同名
# 原版动作（诹访大舞 / 挥手 / 拍手 / YES / NO / 耶 / 摆手 / 跳舞，按原版玩家骨骼做的，在这个模型上
# 基本看不出动作，1~1.5s 就播完）。ysm.json 的 properties.extra_animation 与语言文件只管显示标题。
# 另外 extra.animation.json 里不要用 water 这类内置动作名：内置包有同名的船 / 箭动作，会被覆盖掉。
WHEEL_ANIMATIONS = tuple(
    name for name in ANIM_DISPLAY if name not in {"walk", "run", "mine", "hammer"}
)
WHEEL_CLIP_NAMES = tuple(f"extra{index}" for index in range(len(WHEEL_ANIMATIONS)))
WHEEL_TITLES_EN = {
    "water": "Watering Can",
    "sleep_in": "Eye Mask · Fall Asleep",
    "sleep_breath": "Asleep · Breathing",
    "idle_snack": "Idle · Tail Snack",
    "idle_nap": "Idle · Tail Eye-Mask Nap",
    "idle_book": "Idle · Reading",
    "idle_whale": "Idle · Little Blue Whale",
    "dance": "Dance · DeepSeek Duet",
}
# 睡觉入睡动画时长（秒）；超过后切到熟睡呼吸循环
SLEEP_INTRO_SECONDS = 5.4
# 一次性挥动动作时长（秒），按时间切回默认状态
SWING_SECONDS = {"mine": 0.95, "chop": 0.85, "gather": 0.9}
WHALE_TILE = (138, 4, 106, 104)
WHALE_MESH_NAMES = {"小鲸鱼刺绣围裙", "蓝鲸弯尾", "鲸尾分叉鳍"}
WHALE_UV_LIMIT = 2.0
YSM_OMITTED_BONES = {"银镐"}


def _ysm_bone_name(name):
    return YSM_BONE_NAMES.get(name, name)


def _remap_animation_bones(animations):
    for animation in animations.values():
        remapped = {}
        for name, channels in animation["bones"].items():
            target = _ysm_bone_name(name)
            assert target not in remapped, f"重映射后骨骼名重复: {target}"
            remapped[target] = channels
        animation["bones"] = remapped


def load_authored_actions(path):
    """读取 tools/ysm_actions.json 的手写关键帧 → YSM 动画片段。

    关键帧按 bbmodel 内部坐标与骨骼名书写（与 bbmodel 动画一致），这里按
    build_animations 的同一约定换算成 Bedrock JSON 空间：rotation 取
    [-x, -y, z]、position 取 [-x, y, z]，骨骼名留给 _remap_animation_bones 统一改。
    一次性挥动（chop / gather）要求每个通道从 0 秒到片尾都是全零，保证控制器进出
    状态时平滑接回待机/手持姿态；循环动作（jump / fly，clip 带 "loop": true）要求
    首尾关键帧相同，方便无缝循环。
    """
    document = json.loads(path.read_text(encoding="utf-8"))
    clips = {}
    for name, clip in document.items():
        assert name not in clips, f"手写动作重名: {name}"
        length = float(clip["length"])
        assert length > 0, f"{name} 时长非法"
        loop = bool(clip.get("loop", False))
        bones = {}
        for bone, channels in clip["bones"].items():
            entry = bones.setdefault(bone, {})
            for channel, frames in channels.items():
                assert channel in ("rotation", "position"), \
                    f"{name}/{bone} 不支持的通道 {channel}"
                parsed = sorted((float(t), [float(v) for v in vec])
                                for t, vec in frames.items())
                assert parsed[0][0] == 0.0 and parsed[-1][0] == length, \
                    f"{name}/{bone}/{channel} 关键帧必须覆盖 0..{length}"
                if loop:
                    assert all(abs(a - b) < 1e-6
                               for a, b in zip(parsed[0][1], parsed[-1][1])), \
                        f"{name}/{bone}/{channel} 循环动作首尾关键帧必须相同"
                else:
                    assert all(abs(v) < 1e-9 for v in parsed[0][1]) and \
                        all(abs(v) < 1e-9 for v in parsed[-1][1]), \
                        f"{name}/{bone}/{channel} 首尾关键帧必须归零"
                out = {}
                for t, vec in parsed:
                    assert len(vec) == 3, f"{name}/{bone}/{channel} 向量长度错误"
                    x, y, z = (fnum(v) for v in vec)
                    if channel == "rotation":
                        vector = [fnum(-x), fnum(-y), fnum(z)]
                    else:
                        vector = [fnum(-x), fnum(y), fnum(z)]
                    out[time_key(t)] = {"vector": vector, "easing": "catmullrom"}
                entry[channel] = out
        clips[name] = {"loop": loop, "animation_length": fnum(length), "bones": bones}
    return clips


def _uv_summary(values):
    if not values:
        return "无"
    ordered = sorted(values)
    p95 = ordered[math.ceil(len(ordered) * 0.95) - 1]
    return f"max={ordered[-1]:.1f}px p95={p95:.1f}px avg={sum(values) / len(values):.1f}px n={len(values)}"


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def _mul(a, s):
    return [a[0] * s, a[1] * s, a[2] * s]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _fit(value, sign):
    """UV 尺寸取整后不能为 0（YSM 2.6 要求），按原始方向补 1 像素。"""
    if value != 0:
        return int(value)
    return 1 if sign >= 0 else -1


def _clamp_rect(rect):
    """补出来的 1 像素不能戳出图集边界。"""
    u, v = rect["uv"]
    du, dv = rect["uv_size"]
    if u + du < 0:
        du = -u if u > 0 else 1
    if u + du > ATLAS_W:
        du = ATLAS_W - u
    if v + dv < 0:
        dv = -v if v > 0 else 1
    if v + dv > ATLAS_H:
        dv = ATLAS_H - v
    return {"uv": [u, v], "uv_size": [du, dv]}


def _quad_uv(t, texture):
    """四边形角点的像素 UV → 北/南两面的逐面 UV。

    t = [q0, q1, q2, q3] 的 UV。北面顶点表是 q0,q1,q2,q3，南面是 q1,q0,q3,q2，
    且 GeoBuilder 的角点配对是 [(u2,v1),(u1,v1),(u1,v2),(u2,v2)]，
    所以两面要用方向相反的 u 尺寸。
    """
    u_a, v_a = t[0]
    u_b = t[1][0]
    v_b = t[2][1]
    u0 = round(TEX_SCALE * u_a + texture * TEX_OFFSET)
    u1 = round(TEX_SCALE * u_b + texture * TEX_OFFSET)
    v0 = round(TEX_SCALE * v_a)
    v1 = round(TEX_SCALE * v_b)
    return {
        "north": _clamp_rect({"uv": [u1, v0],
                              "uv_size": [_fit(u0 - u1, u_a - u_b), _fit(v1 - v0, v_b - v_a)]}),
        "south": _clamp_rect({"uv": [u0, v0],
                              "uv_size": [_fit(u1 - u0, u_b - u_a), _fit(v1 - v0, v_b - v_a)]}),
    }


def _cube_face_uv(face, u1, v1, u2, v2):
    """方块面 UV → 图集 UV（tex0 固定）。上下两面按 Bedrock 约定翻转。"""
    if face in ("up", "down"):
        a, b = round(TEX_SCALE * u2), round(TEX_SCALE * u1)
        c, d = round(TEX_SCALE * v2), round(TEX_SCALE * v1)
        return _clamp_rect({"uv": [a, c],
                            "uv_size": [_fit(b - a, u1 - u2), _fit(d - c, v1 - v2)]})
    a, b = round(TEX_SCALE * u1), round(TEX_SCALE * u2)
    c, d = round(TEX_SCALE * v1), round(TEX_SCALE * v2)
    return _clamp_rect({"uv": [a, c],
                        "uv_size": [_fit(b - a, u2 - u1), _fit(d - c, v2 - v1)]})


def _euler_rotation(x_axis, y_axis, z_axis):
    """轴向矩阵 → YSM 方块欧拉角。

    目标旋转 R = [X Y Z]（列向量）。GeoBuilder 用
    M = Rz(rz)·Ry(ry)·Rx(rx) 作用在内部坐标上，内部坐标与 bbmodel 存储坐标
    一致，所以直接对 R 反解 Euler；再按 rx=-x、ry=-y、rz=+z 换回 JSON。
    """
    m20 = x_axis[2]
    b = math.asin(max(-1.0, min(1.0, -m20)))
    a = math.atan2(y_axis[2], z_axis[2])
    c = math.atan2(x_axis[1], x_axis[0])
    return [fnum(-math.degrees(a)), fnum(-math.degrees(b)), fnum(math.degrees(c))]


def _bake_candidate(start, points, uvs, texture, sink, quad, thickness):
    """按某个循环起点烘一个盒面，返回 (cube, approx, fit, far, dev)；无效起点返回 None。

    fit  = 北面三个真实角相对原网格顶点的最大位移（模型单位）；
    far  = 第 4 个角相对平行四边形补角的位移（只对四边形有意义）；
    dev  = 北面顶点实际 UV 相对原网格 UV 的最大偏移（图集像素）。
    """
    q = [points[(start + i) % 4] for i in range(4)]
    t = [uvs[(start + i) % 4] for i in range(4)]
    edge_x = _sub(q[1], q[0])
    edge_y = _sub(q[0], q[3])
    sx, sy = _len(edge_x), _len(edge_y)
    if sx < 1e-6 or sy < 1e-6:
        return None     # 这个起点会把盒面压成一条线
    x_axis = _mul(edge_x, 1.0 / sx)
    y_axis = _mul(edge_y, 1.0 / sy)
    z_axis = _cross(x_axis, y_axis)
    if _len(z_axis) < 1e-9:
        return None
    if sink:
        shift = _mul(z_axis, sink / _len(z_axis))
        q = [_add(p, shift) for p in q]
    corner = q[3]
    approx = _len(_sub(q[2], _add(q[3], _mul(x_axis, sx))))
    cube = {
        "origin": [fnum(-(corner[0] + sx)), fnum(corner[1]), fnum(corner[2])],
        "size": [fnum(sx), fnum(sy), fnum(thickness)],
        "pivot": [fnum(-corner[0]), fnum(corner[1]), fnum(corner[2])],
        "rotation": _euler_rotation(x_axis, y_axis, z_axis),
        "uv": _quad_uv(t, texture),
    }
    north, north_uv = _reconstruct_north(cube)
    fit = max(_len(_sub(north[i], q[i])) for i in (0, 1, 3))
    far = _len(_sub(north[2], _add(q[3], _mul(x_axis, sx))))
    indexes = range(4) if quad else (0, 1, 2)
    dev = max(math.hypot(north_uv[i][0] - (TEX_SCALE * t[i][0] + texture * TEX_OFFSET),
                         north_uv[i][1] - TEX_SCALE * t[i][1]) for i in indexes)
    return cube, approx, fit, far, dev


def bake_quad(points, uvs, texture, sink=0.0, quad=True, thickness=MESH_THICKNESS):
    """网格面（单位坐标 + 像素 UV）→ 单面薄方块，返回 (cube, approx, fit, dev)。

    刚性矩形只能近似还原剪切过的面，起点要同时照顾几何和贴图：1 单位误差
    ≈ 32 图集像素（16 像素/单位 × 2× 放大），按这个比例加权取最优起点。
    只看 UV 的话，细长三角会选出两条边近乎反平行的起点，把面转飞出去。

    sink>0 时整块沿 +Z（模型内侧）沉 sink 个厚度，用于三角面：补出来的
    「幻影半边」沉底后会输给所有正常面，只剩三角面之间同平面的抢深度。
    """
    best = None
    for start in range(4):
        candidate = _bake_candidate(start, points, uvs, texture, sink, quad, thickness)
        if candidate is None:
            continue
        score = candidate[2] * 32.0 + candidate[4]
        if best is None or score < best[0]:
            best = (score, candidate)
    if best is None:
        return None, 0.0, 0.0, 0.0
    cube, approx, fit, far, dev = best[1]
    # 自检：按 GeoBuilder 的解析路径走一遍，北面角点必须落回原面上。
    assert fit < FIT_LIMIT, f"北面角点偏差 {fit:.4f} 超过 {FIT_LIMIT}"
    if quad:
        assert far < FIT_LIMIT, f"北面近似角偏差 {far:.4f} 超过 {FIT_LIMIT}"
    assert dev < MAX_UV_DEV, f"贴图偏移 {dev:.1f}px 超过 {MAX_UV_DEV}px"
    return cube, approx, fit, dev


def _reconstruct_north(cube):
    """按 GeoBuilder 的解析路径还原北面四角与逐顶点 UV（内部坐标 = bbmodel 坐标）。"""
    ox = -(cube["origin"][0] + cube["size"][0])
    oy = cube["origin"][1]
    oz = cube["origin"][2]
    sx, sy, _ = cube["size"]
    corners = [[ox, oy + sy, oz], [ox + sx, oy + sy, oz],
               [ox + sx, oy, oz], [ox, oy, oz]]
    pivot = [-cube["pivot"][0], cube["pivot"][1], cube["pivot"][2]]
    rx, ry, rz = (math.radians(-cube["rotation"][0]),
                  math.radians(-cube["rotation"][1]),
                  math.radians(cube["rotation"][2]))
    cos_x, sin_x = math.cos(rx), math.sin(rx)
    cos_y, sin_y = math.cos(ry), math.sin(ry)
    cos_z, sin_z = math.cos(rz), math.sin(rz)
    out = []
    for p in corners:
        x, y, z = p[0] - pivot[0], p[1] - pivot[1], p[2] - pivot[2]
        y, z = y * cos_x - z * sin_x, y * sin_x + z * cos_x
        x, z = x * cos_y + z * sin_y, -x * sin_y + z * cos_y
        x, y = x * cos_z - y * sin_z, x * sin_z + y * cos_z
        out.append([x + pivot[0], y + pivot[1], z + pivot[2]])
    rect = cube["uv"]["north"]
    u, v = rect["uv"]
    du, dv = rect["uv_size"]
    uvs = [(u + du, v), (u, v), (u, v + dv), (u + du, v + dv)]
    return out, uvs


def _model_bounds(model):
    xs, ys, zs = [], [], []
    for element in model["elements"]:
        kind = element.get("type", "cube")
        if kind == "cube":
            points = [element["from"], element["to"]]
        elif kind == "mesh":
            ox, oy, oz = (float(v) for v in element.get("origin", (0, 0, 0)))
            points = [[ox + float(v[0]), oy + float(v[1]), oz + float(v[2])]
                      for v in element["vertices"].values()]
        else:
            continue
        for p in points:
            xs.append(float(p[0]))
            ys.append(float(p[1]))
            zs.append(float(p[2]))
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def build_geometry(model, diagnostics=None):
    groups = {g["uuid"]: g for g in model["groups"]}
    elements = {e["uuid"]: e for e in model["elements"]}
    parent = {}
    order = []
    by_bone = {}

    def walk(node, parent_uuid):
        if isinstance(node, dict):
            uuid = node["uuid"]
            parent[uuid] = parent_uuid
            order.append(("group", uuid))
            for child in node.get("children", []):
                walk(child, uuid)
        else:
            uuid = node
            parent[uuid] = parent_uuid
            order.append(("element", uuid))
            by_bone.setdefault(parent_uuid, []).append(uuid)

    walk(model["outliner"][0], None)

    stats = {"cubes": 0, "mesh_cubes": 0, "tex1": 0, "tri": 0,
             "whale_cubes": 0, "degenerate": 0, "approx": 0.0, "fit": 0.0, "uv_dev": 0.0}
    bones = []
    for kind, uuid in order:
        if kind != "group":
            continue
        group = groups[uuid]
        if group["name"] in YSM_OMITTED_BONES:
            continue
        bone = {"name": _ysm_bone_name(group["name"]),
                "pivot": bedrock_pivot(group["origin"])}
        if parent[uuid] is not None:
            bone["parent"] = _ysm_bone_name(groups[parent[uuid]]["name"])
        if any(abs(v) > 1e-6 for v in group["rotation"]):
            bone["rotation"] = bedrock_rotation(group["rotation"])

        cubes = []
        for element_uuid in by_bone.get(uuid, []):
            element = elements[element_uuid]
            if element.get("type", "cube") != "cube":
                continue
            fx, fy, fz = (float(v) for v in element["from"])
            tx, ty, tz = (float(v) for v in element["to"])
            size = [tx - fx, ty - fy, tz - fz]
            cube = {
                "origin": [fnum(-(fx + size[0])), fnum(fy), fnum(fz)],
                "size": [fnum(size[0]), fnum(size[1]), fnum(size[2])],
                "uv": {},
            }
            for face in FACES:
                data = element["faces"].get(face)
                if not data:
                    continue
                u1, v1, u2, v2 = (float(v) for v in data["uv"])
                cube["uv"][face] = _cube_face_uv(face, u1, v1, u2, v2)
            rotation = element.get("rotation")
            if rotation and any(abs(float(v)) > 1e-6 for v in rotation):
                cube["rotation"] = bedrock_rotation(rotation)
                cube["pivot"] = bedrock_pivot(element.get("origin", [0, 0, 0]))
            cubes.append(cube)
            stats["cubes"] += 1

        whale_group = WHALE_GROUP_MARK in group["name"]
        thickness = WHALE_THICKNESS if whale_group else MESH_THICKNESS
        for element_uuid in by_bone.get(uuid, []):
            element = elements[element_uuid]
            if element.get("type") != "mesh":
                continue
            ox, oy, oz = (float(v) for v in element.get("origin", (0, 0, 0)))
            for face_index, (face_name, face) in enumerate(element["faces"].items()):
                texture = int(face.get("texture", 0))
                assert texture in (0, 1), f"网格使用了第 {texture} 张贴图"
                points, uvs = [], []
                for vertex_key in face["vertices"]:
                    x, y, z = element["vertices"][vertex_key]
                    points.append([ox + float(x), oy + float(y), oz + float(z)])
                    u, v = face["uv"][vertex_key]
                    uvs.append((float(u), float(v)))
                four = len(points) == 4
                sink = 0.0
                if not four:
                    assert len(points) == 3, f"网格面顶点数 {len(points)}"
                    sink = thickness
                    stats["tri"] += 1
                spread = max(
                    _len(_cross(_sub(points[j], points[i]), _sub(points[k], points[i])))
                    for i, j, k in ((0, 1, 2), (0, 2, 3), (1, 2, 3), (0, 1, 3))
                    if i < len(points) and j < len(points) and k < len(points))
                if spread < DEGENERATE_CROSS:
                    stats["degenerate"] += 1
                    continue

                if not four:
                    points.append(points[2])
                    uvs.append(uvs[2])
                cube, approx, fit, dev = bake_quad(
                    points, uvs, texture, sink, quad=four, thickness=thickness)
                if diagnostics is not None and cube is not None:
                    record = diagnostics.setdefault(group["name"], [])
                    record.append((element["name"], face_index, face_name, dev))
                if cube is None:
                    stats["degenerate"] += 1
                    continue
                stats["mesh_cubes"] += 1
                stats["whale_cubes"] += 1 if whale_group else 0
                stats["tex1"] += 1 if texture else 0
                stats["fit"] = max(stats["fit"], fit)
                stats["uv_dev"] = max(stats["uv_dev"], dev)
                if four:
                    stats["approx"] = max(stats["approx"], approx)
                cubes.append(cube)

        if cubes:
            bone["cubes"] = cubes
        bones.append(bone)

    xmin, xmax, ymin, ymax, zmin, zmax = _model_bounds(model)
    geometry = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.silver_bell",
                "texture_width": ATLAS_W,
                "texture_height": ATLAS_H,
                "visible_bounds_width": round(max(xmax - xmin, zmax - zmin) / 16.0 * 1.2, 3),
                "visible_bounds_height": round((ymax - ymin) / 16.0 * 1.1, 3),
                "visible_bounds_offset": [0, round((ymin + ymax) / 2.0 / 16.0, 3), 0],
            },
            "bones": bones,
        }],
    }
    return geometry, stats, (ymax - ymin) / 16.0


def restructure_ysm_skeleton(geometry):
    """把主模型骨架接到 YSM 默认骨架上，供 arm / tac 动画原样驱动。

    只在已有骨骼之间插入零方块、零旋转的传力空骨并改写 parent，不移动任何方块，
    静止姿态与改名前完全一致。
    """
    bones = geometry["minecraft:geometry"][0]["bones"]
    by_name = {bone["name"]: bone for bone in bones}
    for name in YSM_SKELETON_PARENTS:
        assert name in by_name, f"缺少待挂接的骨骼 {name}"
    for bone in bones:
        if bone["name"] in YSM_SKELETON_PARENTS:
            bone["parent"] = YSM_SKELETON_PARENTS[bone["name"]]
    for name, parent, ref in YSM_PASS_THROUGH_BONES:
        assert name not in by_name, f"传力空骨 {name} 与已有骨骼重名"
        assert parent in by_name or parent in {n for n, _, _ in YSM_PASS_THROUGH_BONES}, \
            f"传力空骨 {name} 的父骨骼 {parent} 不存在"
        if isinstance(ref, tuple):
            a, b = by_name[ref[0]]["pivot"], by_name[ref[1]]["pivot"]
            pivot = [fnum((a[i] + b[i]) / 2.0) for i in range(3)]
        else:
            pivot = list(by_name[ref]["pivot"])
        bones.append({"name": name, "parent": parent, "pivot": pivot})


def load_template(path, extra_bones, required, bone_names):
    """读取 YSM 默认动作模板并核对骨骼名/必备条目，返回原字节。"""
    data = path.read_bytes()
    document = json.loads(data.decode("utf-8"))
    assert document.get("format_version") == "1.8.0", f"{path.name} format_version 异常"
    anims = document["animations"]
    missing = required - set(anims)
    assert not missing, f"{path.name} 缺少必备动画: {sorted(missing)}"
    used = set()
    for name, anim in anims.items():
        used |= set(anim.get("bones", {}))
    unknown = used - bone_names - extra_bones
    assert not unknown, f"{path.name} 引用了未知骨骼: {sorted(unknown)}"
    return data


def _keyframe_vectors(value):
    """收集 bbmodel 关键帧向量：兼容 {"vector":[...]}、{t: {...}}、纯列表与标量。"""
    if isinstance(value, dict):
        if "vector" in value:
            return [value["vector"]]
        if "post" in value or "pre" in value:
            return [value[k] for k in ("pre", "post") if k in value]
        result = []
        for item in value.values():
            result.extend(_keyframe_vectors(item))
        return result
    if isinstance(value, list):
        if value and all(isinstance(v, (int, float)) for v in value):
            return [value]
        result = []
        for item in value:
            result.extend(_keyframe_vectors(item))
        return result
    return []


def whale_scale_peak(animations):
    """迷你蓝鲸相关骨骼在所有动画里的 scale 峰值（含关键帧）。"""
    peak = 0.0
    for anim in animations.values():
        for name, channels in anim.get("bones", {}).items():
            if WHALE_GROUP_MARK not in name or "scale" not in channels:
                continue
            for vector in _keyframe_vectors(channels["scale"]):
                peak = max(peak, *(abs(float(v)) for v in vector))
    return peak


def build_atlas(model):
    res = int(model["resolution"]["width"])
    assert res * 4 == ATLAS_W and res * 2 == ATLAS_H
    atlas = Image.new("RGBA", (ATLAS_W, ATLAS_H), (0, 0, 0, 0))
    for index in range(2):
        image = Image.open(BytesIO(decode_texture(model, index))).convert("RGBA")
        assert image.size == (res, res), f"内嵌贴图 {index} 尺寸 {image.size}"
        enlarged = image.resize((res * 2, res * 2), Image.Resampling.NEAREST)
        if index == 1:
            x, y, width, height = WHALE_TILE
            tile = image.crop((x, y, x + width, y + height))
            mask = tile.getchannel("A")
            rgb = tile.convert("RGB").resize(
                (width * 2, height * 2), Image.Resampling.LANCZOS)
            alpha = mask.resize((width * 2, height * 2), Image.Resampling.LANCZOS)
            smooth = Image.merge("RGBA", (*rgb.split(), alpha))
            enlarged.paste(smooth, (x * 2, y * 2))
        atlas.paste(enlarged, (index * TEX_OFFSET, 0))
    buffer = BytesIO()
    atlas.save(buffer, format="PNG")
    return buffer.getvalue()


def validate(geometry, anims, stats):
    bones = geometry["minecraft:geometry"][0]["bones"]
    names = [b["name"] for b in bones]
    assert len(names) == len(set(names)), "骨骼名重复"
    name_set = set(names)
    cubes = 0
    for bone in bones:
        assert bone.get("parent") is None or bone["parent"] in name_set, \
            f"{bone['name']} 父骨骼缺失"
        whale_bone = WHALE_GROUP_MARK in bone["name"]
        for cube in bone.get("cubes", []):
            cubes += 1
            if whale_bone:
                assert cube["size"][2] == fnum(WHALE_THICKNESS), \
                    f"{bone['name']} 鲸体方块厚度 {cube['size'][2]} 不是 {WHALE_THICKNESS}"
            if "rotation" in cube:
                assert "pivot" in cube, f"{bone['name']} 旋转块缺 pivot"
            for face, data in cube["uv"].items():
                u, v = data["uv"]
                du, dv = data["uv_size"]
                xs = sorted((u, u + du))
                vs = sorted((v, v + dv))
                assert 0 <= xs[0] and xs[1] <= ATLAS_W, \
                    f"{bone['name']}/{face} u 越界: {data}"
                assert 0 <= vs[0] and vs[1] <= ATLAS_H, \
                    f"{bone['name']}/{face} v 越界: {data}"
                assert du != 0 and dv != 0, f"{bone['name']}/{face} 零尺寸 UV"
    for name, anim in anims.items():
        for bone in anim["bones"]:
            assert bone in name_set or bone in YSM_OMITTED_BONES, \
                f"{name} 引用未知骨骼 {bone}"
    assert 0.0 <= stats["approx"] < FIT_LIMIT, f"四边形平行四边形误差过大 {stats['approx']}"
    assert 0.0 <= stats["fit"] < FIT_LIMIT, f"角点拟合残差过大 {stats['fit']}"
    assert 0.0 <= stats["uv_dev"] < MAX_UV_DEV, f"顶点贴图偏移过大 {stats['uv_dev']:.1f}px"
    return cubes


# 跳跃 / 飞行时腿部不能从钟形裙摆里穿出来：拿裙摆外壳的三角面做径向射线检查，
# 要求每个时刻的腿部顶点都留在裙摆外表面之内（余量 ≥ 0.1 单位）。
SKIRT_BONE_PREFIXES = ("裙褶_", "裙摆随动_", "waist_fall_", "裙侧垂链")
LEG_BONES = ("LeftLeg", "LeftLowerLeg", "LeftFoot",
             "RightLeg", "RightLowerLeg", "RightFoot")
SKIRT_CLEARANCE_MIN = 0.1
# 裙摆外壳射线的有效交点距离范围：裙脚半径约 14u，超过 30u 的交点只可能是近平行误判
SKIRT_RAY_MIN = 1e-3
SKIRT_RAY_MAX = 30.0
CUBE_FACES = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
              (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))


def _rotation_matrix(rx, ry, rz):
    rx, ry, rz = math.radians(rx), math.radians(ry), math.radians(rz)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    rx_m = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    ry_m = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rz_m = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))

    def mul(a, b):
        return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3))
                           for j in range(3)) for i in range(3))
    return mul(rz_m, mul(ry_m, rx_m))


def _engine_matrix(x, y, z):
    """JSON 旋转角 → 引擎实际旋转矩阵（各轴按 ENGINE_SIGN 换算，Rz·Ry·Rx 合成）。"""
    return _rotation_matrix(*(ENGINE_SIGN[i] * float(v) for i, v in enumerate((x, y, z))))


def _apply_rotation(matrix, point, pivot):
    vec = (point[0] - pivot[0], point[1] - pivot[1], point[2] - pivot[2])
    return [sum(matrix[i][j] * vec[j] for j in range(3)) + pivot[i]
            for i in range(3)]


def _cube_corners(cube):
    ox, oy, oz = cube["origin"]
    sx, sy, sz = cube["size"]
    corners = [[ox + (sx if mask & 1 else 0),
                oy + (sy if mask & 2 else 0),
                oz + (sz if mask & 4 else 0)] for mask in range(8)]
    if "rotation" in cube:
        matrix = _engine_matrix(*cube["rotation"])
        corners = [_apply_rotation(matrix, p, cube["pivot"]) for p in corners]
    return corners


def _bone_chain(bones_by_name, name):
    chain = []
    while name is not None:
        bone = bones_by_name[name]
        chain.append(bone)
        name = bone.get("parent")
    return chain


def _world_point(bones_by_name, bone_name, local, anim):
    point = local
    for bone in _bone_chain(bones_by_name, bone_name):
        rest = bone.get("rotation", (0.0, 0.0, 0.0))
        posed = anim.get(bone["name"], (0.0, 0.0, 0.0))
        matrix = _engine_matrix(*(rest[i] + posed[i] for i in range(3)))
        point = _apply_rotation(matrix, point, bone.get("pivot", (0.0, 0.0, 0.0)))
    return point


def _numeric(value):
    """通道分量转数值；Molang 字符串（耳朵抖动等）离线一律按 0 处理。"""
    return 0.0 if isinstance(value, str) else float(value)


def _sample_frames(frames, time):
    """采样通道（常量 list 或关键帧字典）在 time 的数值向量，关键帧之间线性插值。"""
    if isinstance(frames, list):
        return [_numeric(v) for v in frames]
    parsed = sorted((float(key), [_numeric(v) for v in
                                  (entry["vector"] if isinstance(entry, dict) else entry)])
                    for key, entry in frames.items())
    if time <= parsed[0][0]:
        return list(parsed[0][1])
    if time >= parsed[-1][0]:
        return list(parsed[-1][1])
    for (t0, v0), (t1, v1) in zip(parsed, parsed[1:]):
        if t0 <= time <= t1:
            ratio = 0.0 if t1 == t0 else (time - t0) / (t1 - t0)
            return [v0[i] + (v1[i] - v0[i]) * ratio for i in range(3)]
    return list(parsed[-1][1])


def _rotation_at(clip, bone, time):
    frames = clip.get("bones", {}).get(bone, {}).get("rotation")
    return _sample_frames(frames, time) if frames else [0.0, 0.0, 0.0]


def _skirt_triangles(bones_by_name, anim):
    triangles = []
    for bone in bones_by_name.values():
        name = bone["name"]
        if name != "skirt" and not name.startswith(SKIRT_BONE_PREFIXES):
            continue
        for cube in bone.get("cubes", []):
            world = [_world_point(bones_by_name, name, corner, anim)
                     for corner in _cube_corners(cube)]
            for face in CUBE_FACES:
                a, b, c, d = (world[i] for i in face)
                triangles.append((a, b, c))
                triangles.append((a, c, d))
    return triangles


def _leg_vertices(bones_by_name, anim):
    vertices = []
    for bone_name in LEG_BONES:
        for cube in bones_by_name[bone_name].get("cubes", []):
            vertices.extend(_world_point(bones_by_name, bone_name, corner, anim)
                            for corner in _cube_corners(cube))
    return vertices


def _skirt_radius_at(triangles, y, dx, dz):
    """在高度 y 上从角色中轴向 (dx, dz) 方向打水平射线，返回裙摆外壳最远交点距离。"""
    length = math.hypot(dx, dz)
    dx, dz = dx / length, dz / length
    far = 0.0
    for a, b, c in triangles:
        e1 = [b[i] - a[i] for i in range(3)]
        e2 = [c[i] - a[i] for i in range(3)]
        # 3D 射线 p = (0, y, 0) + t * (dx, 0, dz) 与三角形求交（Möller–Trumbore）
        # h = d × e2；d 的 y 分量为 0
        h = [-e2[1] * dz, e2[0] * dz - e2[2] * dx, e2[1] * dx]
        det = e1[0] * h[0] + e1[1] * h[1] + e1[2] * h[2]
        # 射线与面板几乎平行时 det 很小但不为 0，求出的交点会远在模型之外：
        # 用相对阈值剔除平行情形，并限制交点距离在裙摆尺寸以内
        scale = math.sqrt((e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2)
                          * (e2[0] ** 2 + e2[1] ** 2 + e2[2] ** 2))
        if abs(det) < 1e-6 * scale:
            continue
        inv = 1.0 / det
        pv = [-a[0], y - a[1], -a[2]]
        u = (pv[0] * h[0] + pv[1] * h[1] + pv[2] * h[2]) * inv
        if u < -1e-6 or u > 1.0 + 1e-6:
            continue
        q = [pv[1] * e1[2] - pv[2] * e1[1],
             pv[2] * e1[0] - pv[0] * e1[2],
             pv[0] * e1[1] - pv[1] * e1[0]]
        v = (dx * q[0] + dz * q[2]) * inv
        if v < -1e-6 or u + v > 1.0 + 1e-6:
            continue
        t = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) * inv
        if SKIRT_RAY_MIN < t <= SKIRT_RAY_MAX and t > far:
            far = t
    return far


def _skirt_shell(triangles, y, dx, dz):
    """裙摆外壳半径：对方向和高度做小幅扰动取最远交点。

    单条射线正好擦过面板接缝 / 水平棱边时会漏判成「没打到」，这里在 ±6° 方向、
    ±0.3u 高度范围内取最大值，避免把接缝误判成穿裙。
    """
    azimuth = math.atan2(dz, dx)
    best = 0.0
    for delta in (-6.0, -3.0, 0.0, 3.0, 6.0):
        angle = azimuth + math.radians(delta)
        for offset in (-0.3, 0.0, 0.3):
            best = max(best, _skirt_radius_at(triangles, y + offset,
                                              math.cos(angle), math.sin(angle)))
    return best


def move_hand_cubes_to_hands(geometry):
    """把挂在 Left/RightHandLocator 上的手部方块挪到父骨 Left/RightHand。

    YSM 默认模型里 HandLocator 是纯定位空骨（用来挂手持物）；缩放/位移定位骨只应
    影响手持物，不应把手部方块一起缩放或带飞。Left/RightHand 与 Locator 同 pivot，
    静止姿态完全不变。
    """
    bones = geometry["minecraft:geometry"][0]["bones"]
    by_name = {bone["name"]: bone for bone in bones}
    for locator_name, hand_name in (("LeftHandLocator", "LeftHand"),
                                    ("RightHandLocator", "RightHand")):
        locator = by_name[locator_name]
        hand = by_name[hand_name]
        assert locator.get("pivot") == hand.get("pivot"), \
            f"{locator_name} 与 {hand_name} 的 pivot 不一致"
        assert not locator.get("rotation"), f"{locator_name} 不应带静止旋转"
        cubes = locator.pop("cubes", [])
        if cubes:
            hand.setdefault("cubes", []).extend(cubes)


def _sample_rotation(clip, bone, time):
    return _rotation_at(clip, bone, time)


def apply_run_legs(clips):
    """压低跑步腿部摆幅，避免大腿/小腿穿过裙摆。"""
    clip = clips["run"]
    for bone in LEG_BONES:
        rotation = clip.get("bones", {}).get(bone, {}).get("rotation")
        if not rotation:
            continue
        for entry in rotation.values():
            if isinstance(entry, dict) and "vector" in entry:
                entry["vector"] = [fnum(float(v) * RUN_LEG_SCALE) for v in entry["vector"]]


def apply_skirt_wind(clips):
    """给移动/跳跃动画叠加裙摆面板的循环风摆（相位错开 + 二次谐波飘动）。"""
    for clip_name, (amplitude, cycles, samples) in SKIRT_WIND.items():
        clip = clips[clip_name]
        length = float(clip["animation_length"])
        original_bones = {bone: {ch: dict(frames) for ch, frames in channels.items()}
                          for bone, channels in clip.get("bones", {}).items()}
        base_clip = {"bones": original_bones}
        for index, bone in enumerate(SKIRT_PANELS):
            frames = {}
            for step in range(samples + 1):
                time = length * step / samples
                base = _sample_rotation(base_clip, bone, time)
                phase = 2.0 * math.pi * cycles * time / length + index * 0.62
                flutter = math.sin(2.0 * phase + 0.7 + index * 0.23)
                wind = [
                    # 裙摆整体向外微张（引擎里 0..amp 向外；JSON 取负），再叠加呼吸式与二次谐波摆动
                    -amplitude * (0.5 - 0.5 * math.cos(phase) + 0.05 * flutter),
                    amplitude * (0.22 * math.sin(phase + 0.5) + 0.05 * flutter),
                    amplitude * (0.32 * math.sin(phase + 1.1) + 0.07 * flutter),
                ]
                vector = [fnum(base[i] + wind[i]) for i in range(3)]
                frames[time_key(time)] = {"vector": vector, "easing": "catmullrom"}
            clip.setdefault("bones", {}).setdefault(bone, {})["rotation"] = frames
        # 随步伐上下起伏：脚落地时裙子被带起一点再落回（只动高度，不影响裙摆净空）
        if clip_name in SKIRT_BOB:
            amplitude, cycles = SKIRT_BOB[clip_name]
            channels = clip.setdefault("bones", {}).setdefault("skirt", {})
            assert "position" not in channels, f"{clip_name} 的 skirt 已有位置通道"
            channels["position"] = {
                time_key(length * step / samples): {
                    "vector": [0.0, fnum(amplitude * 0.5
                                         * math.sin(2.0 * math.pi * cycles * step / samples + 1.2)), 0.0],
                    "easing": "catmullrom",
                } for step in range(samples + 1)
            }


def apply_skirt_flare(geometry):
    """给裙摆面板加静止外张角（引擎里向外，裙摆更蓬松），并把面板横向加宽一点。

    外张后裙脚处相邻面板会漏缝，加宽后重新搭接，避免走路时从缝里看到腿。
    面板方块只绕 X 轴倾斜，方块的 X 轴就是面板宽度方向，按中心向两侧加宽。
    """
    for bone in geometry["minecraft:geometry"][0]["bones"]:
        if bone["name"] in SKIRT_PANELS:
            bone["rotation"] = [fnum(-SKIRT_FLARE_DEG), 0.0, 0.0]
            for cube in bone.get("cubes", []):
                assert all(abs(float(v)) < 1e-9 for v in cube.get("rotation", (0, 0, 0))[1:]), \
                    f"{bone['name']} 的方块不能绕 Y/Z 旋转，否则加宽方向不是面板宽度"
                width = float(cube["size"][0])
                grown = width * PANEL_WIDTH_SCALE - width
                cube["origin"][0] = fnum(float(cube["origin"][0]) - grown / 2.0)
                cube["size"][0] = fnum(width * PANEL_WIDTH_SCALE)


def _ear_pulse(u, amplitude):
    """u∈[0,0.5) 里的「抖出去再弹回」：Molang 的三角函数按度算，math.sin(720*u) 在这段里正好
    一整圈，再乘 (1-2*u) 让后半圈（弹回）比前半圈（抖出去）小。"""
    return f"{amplitude:g}*math.sin(720*{u})*(1-2*{u})"


def _ear_twitch_term(offsets, amplitude):
    """Molang：两套排期里任意一套进入前 EAR_TWITCH_SECONDS 秒就抖一次，其余时间为 0。"""
    (offset, period), (offset2, period2) = offsets
    u = f"math.mod(q.life_time+{offset:g},{period:g})"
    u2 = f"math.mod(q.life_time+{offset2:g},{period2:g})"
    window = f"{EAR_TWITCH_SECONDS:g}"
    return f"(({u}<{window})?({_ear_pulse(u, amplitude)}):(({u2}<{window})?({_ear_pulse(u2, amplitude)}):(0)))"


def apply_ear_twitch(clips):
    """把每个主片段的耳朵通道换成「静止角度 + 偶尔抖一下的 Molang 时间函数」。

    抖动只看 q.life_time，与片段长度 / 循环无关：走路、跑步、跳跃、睡觉、持枪时耳朵平时
    不动，隔一阵抖一下。原片段给耳朵做的随步伐颠动、入睡抖动一律去掉（用户要求耳朵不要
    一直动）；只有躺下过程保留一次从站立角度到放松角度的缓动。手部条件动画不动耳朵，
    按骨骼覆盖时不会把这条通道冲掉。
    """
    for name, clip in clips.items():
        if name in EAR_TWITCH_SKIP:
            continue
        for bone, (first, second, amplitude) in EAR_TWITCH.items():
            channels = clip.setdefault("bones", {}).setdefault(bone, {})
            frames = channels.get("rotation")
            if name in EAR_SETTLE_CLIPS and isinstance(frames, dict):
                items = sorted((float(key), float(_numeric(entry["vector"][2])))
                               for key, entry in frames.items())
                start, end = items[0][1], items[-1][1]
                length = float(clip["animation_length"])
                channels["rotation"] = {
                    time_key(0.0): {"vector": [0.0, 0.0, fnum(start)], "easing": "catmullrom"},
                    time_key(length / 2.0): {"vector": [0.0, 0.0, fnum((start + end) / 2.0)], "easing": "catmullrom"},
                    time_key(length): {"vector": [0.0, 0.0, fnum(end)], "easing": "catmullrom"},
                }
                continue
            base = EAR_RELAX[bone] if name in EAR_LYING_CLIPS else 0.0
            # 常量向量里写 Molang：开头不能是一元加号（见 _molang_number）
            channels["rotation"] = [0, 0, f"{_molang_number(base)}+({_ear_twitch_term((first, second), amplitude)});"]


def _molang_number(value):
    """写进 Molang 表达式开头的数字：Molang 不认一元加号，正数不能写成 +14（整条表达式会解析失败、
    被当成常量，耳朵就一动不动——2026-12-22 游戏内 A/B 实测），负号是一元负号、可以。"""
    return f"{value:g}"


def validate_ear_twitch(clips):
    """耳朵通道自检：除躺下过程外都是「常量 + Molang」的常量向量（没有随步伐 / 呼吸一路动的
    关键帧）；表达式只用到标准函数 / 查询、括号配对、开头不是一元加号。再按同一公式在 Python 里
    采样 20 分钟：平时为 0、只在排期窗口里抖，幅度落在设定值内；平均间隔够长、间隔长短不一
    （耳朵是「偶然动一下」，不是一直动，也不是匀速滴答）。"""
    allowed = re.compile(r"^(?:[\d.+\-*/()<>=?:,]|math\.mod|math\.sin|q\.life_time|;$)+$")
    shape = re.compile(r"^-?\d+(?:\.\d+)?\+\(\(\(math\.mod\(q\.life_time\+[\d.]+,[\d.]+\)<[\d.]+\)\?.*\);$")
    for name, clip in clips.items():
        for bone in EAR_TWITCH:
            frames = clip.get("bones", {}).get(bone, {}).get("rotation")
            if name in EAR_TWITCH_SKIP:
                assert frames is None, f"{name} 不该带耳朵通道"
                continue
            assert frames is not None, f"{name} 缺耳朵抖动通道"
            if name in EAR_SETTLE_CLIPS:
                assert isinstance(frames, dict) and len(frames) == 3, f"{name}/{bone} 躺下过程应是 3 个缓动关键帧"
                values = [float(_numeric(entry["vector"][2])) for entry in frames.values()]
                assert values[-1] == EAR_RELAX[bone], f"{name}/{bone} 躺下过程末尾应停在放松角度 {values}"
                assert all(b >= a for a, b in zip(values, values[1:])) or all(b <= a for a, b in zip(values, values[1:])), \
                    f"{name}/{bone} 躺下过程耳朵应单向缓动 {values}"
                continue
            assert isinstance(frames, list), \
                f"{name}/{bone} 耳朵通道应是不带关键帧的常量向量（不要随步伐 / 呼吸一直动）"
            assert frames[0] == 0 and frames[1] == 0, f"{name}/{bone} 耳朵只动 Z 分量"
            expr = frames[2]
            assert isinstance(expr, str) and "q.life_time" in expr, f"{name}/{bone} 耳朵通道不是 Molang"
            assert allowed.match(expr), f"{name}/{bone} 耳朵表达式有意外字符: {expr}"
            # 开头不能是一元加号（Molang 解析失败）；整体形状 = 常量 + (三元表达式);
            assert not expr.lstrip().startswith("+"), f"{name}/{bone} 耳朵表达式开头是一元加号: {expr}"
            assert shape.match(expr), f"{name}/{bone} 耳朵表达式形状不对: {expr}"
            assert expr.count("(") == expr.count(")"), expr
            expected_base = EAR_RELAX[bone] if name in EAR_LYING_CLIPS else 0.0
            assert float(expr.split("+", 1)[0]) == expected_base, f"{name}/{bone} 耳朵静止角度应为 {expected_base}: {expr}"
    step = 1.0 / 60.0
    total = 1200.0
    for bone, (first, second, amplitude) in EAR_TWITCH.items():
        offsets = (first, second)
        peak = rebound = 0.0
        fires = 0
        busy = 0
        starts = []
        was_busy = False
        for tick in range(int(total / step)):
            time = tick * step
            windows = [math.fmod(time + offset, period) for offset, period in offsets]
            active = next((u for u in windows if u < EAR_TWITCH_SECONDS), None)
            if active is not None:
                busy += 1
                if not was_busy:
                    fires += 1
                    starts.append(time)
                was_busy = True
                value = amplitude * math.sin(math.radians(720.0 * active)) * (1.0 - 2.0 * active)
                if abs(value) > abs(peak):
                    peak = value
                if value * peak < 0.0 and abs(value) > abs(rebound):
                    rebound = value
            else:
                was_busy = False
        assert 0.3 * abs(amplitude) <= abs(peak) <= abs(amplitude), f"{bone} 抖动幅度异常 {peak:.1f}"
        assert abs(rebound) >= 0.05 * abs(amplitude), f"{bone} 没有弹回"
        expected = sum(total / period for _, period in offsets)
        assert abs(fires - expected) <= 3, f"{bone} 抖动次数 {fires} 与排期 {expected:.0f} 次不符"
        duty = busy * step / total
        gaps = [b - a for a, b in zip(starts, starts[1:])]
        assert duty <= 0.08, f"{bone} 有 {duty:.0%} 的时间在动，不算「偶然动一下」"
        assert total / fires >= 8.0, f"{bone} 平均 {total / fires:.1f}s 抖一次，太频繁"
        assert max(gaps) >= 1.6 * min(gaps), f"{bone} 抖动间隔太规整 {min(gaps):.1f}~{max(gaps):.1f}s"
        print(f"耳朵抖动 {bone}: 20 分钟 {fires} 次，平均 {total / fires:.1f}s 一次"
              f"（间隔 {min(gaps):.1f}~{max(gaps):.1f}s，中位 {sorted(gaps)[len(gaps) // 2]:.1f}s），"
              f"抖出 {peak:+.1f}° / 弹回 {rebound:+.1f}°，每次 {EAR_TWITCH_SECONDS:g}s，"
              f"只有 {duty:.1%} 的时间在动")


def apply_vanilla_arm_rest(geometry):
    """手臂静止姿态改成 YSM 自带默认模型的配置：只绕 Z 轴外张 18°，不加任何额外偏移。

    arm / tac 模板动作是按这个静止姿态设计的，原样套用即可；bbmodel 原动作按 11° 设计，
    差 7° 在视觉上可以忽略。
    """
    bones = {bone["name"]: bone for bone in geometry["minecraft:geometry"][0]["bones"]}
    for arm_name, direction in (("LeftArm", -1.0), ("RightArm", 1.0)):
        rotation = bones[arm_name].get("rotation", (0.0, 0.0, 0.0))
        assert float(rotation[0]) == 0.0 and float(rotation[1]) == 0.0, \
            f"{arm_name} 的静止旋转应只绕 Z 轴"
        bones[arm_name]["rotation"] = [0.0, 0.0, fnum(direction * YSM_DEFAULT_ARM_OUTWARD_DEG)]


def insert_offhand_anchor(geometry):
    """LeftHand → LeftItemAnchor → LeftHandLocator：副手物品挂在空骨下面。"""
    bones = geometry["minecraft:geometry"][0]["bones"]
    by_name = {bone["name"]: bone for bone in bones}
    assert OFFHAND_ANCHOR_BONE not in by_name, "副手空骨重名"
    locator = by_name["LeftHandLocator"]
    anchor = {"name": OFFHAND_ANCHOR_BONE, "parent": locator["parent"],
              "pivot": list(locator["pivot"])}
    locator["parent"] = OFFHAND_ANCHOR_BONE
    bones.insert(bones.index(locator), anchor)


def hide_offhand_in_two_handed(doc, extra_names=()):
    """双手持枪的 tac 条目把副手空骨缩放到 0，隐藏副手单手拿的物品。"""
    hidden = []
    for name, anim in doc["animations"].items():
        if name in extra_names or any(mark in name for mark in TAC_TWO_HANDED_MARKS):
            anim.setdefault("bones", {})[OFFHAND_ANCHOR_BONE] = {"scale": [0.0, 0.0, 0.0]}
            hidden.append(name)
    return hidden


def _add_channel_delta(clip, bone, channel, delta, ramp=None):
    """给骨骼某通道（JSON 值）叠加 delta。

    ramp=None：所有关键帧常量叠加；ramp=(t_start, t_end)：从 t_start 的 0 线性渐变到
    t_end 的全量，之后保持全量，并保证这两个时刻有关键帧。
    """
    channels = clip.setdefault("bones", {}).setdefault(bone, {})
    frames = channels.get(channel)
    if frames is None:
        if ramp is None:
            channels[channel] = [fnum(v) for v in delta]
        else:
            channels[channel] = {
                time_key(ramp[0]): {"vector": [0.0, 0.0, 0.0], "easing": "catmullrom"},
                time_key(ramp[1]): {"vector": [fnum(v) for v in delta], "easing": "catmullrom"},
            }
        return
    if isinstance(frames, list):
        assert ramp is None, f"{bone}.{channel} 是常量通道，不能做渐变"
        channels[channel] = [fnum(_numeric(frames[i]) + delta[i]) for i in range(3)]
        return
    easing = next(iter(frames.values())).get("easing", "catmullrom")
    if ramp is not None:
        for time in ramp:
            if not any(abs(float(key) - time) < 1e-6 for key in frames):
                frames[time_key(time)] = {"vector": [fnum(v) for v in _sample_frames(frames, time)],
                                          "easing": easing}
    span = 1.0 if ramp is None else max(1e-6, ramp[1] - ramp[0])
    for key, entry in frames.items():
        weight = 1.0 if ramp is None else min(1.0, max(0.0, (float(key) - ramp[0]) / span))
        if weight > 0.0:
            entry["vector"] = [fnum(_numeric(v) + delta[i] * weight)
                               for i, v in enumerate(entry["vector"])]


def _mat3_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mat3_transpose(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def _mat3_vec(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def _normalize(v):
    norm = math.sqrt(sum(c * c for c in v)) or 1.0
    return [c / norm for c in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _mat3_axes(x, y, z):
    """以 x / y / z 为列向量（骨骼自身 X / Y / Z 轴在世界里的指向）组成旋转矩阵。"""
    return [[x[i], y[i], z[i]] for i in range(3)]


def _rotation_between(a, b):
    """把单位向量 a 转到单位向量 b 的最小旋转矩阵（Rodrigues 公式）。"""
    v = _cross(a, b)
    s = math.sqrt(sum(c * c for c in v))
    c = sum(a[i] * b[i] for i in range(3))
    if s < 1e-9:
        if c > 0.0:
            return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        # 方向正好相反：绕任意一根垂直轴转 180°
        axis = _normalize(_cross(a, [1.0, 0.0, 0.0] if abs(a[0]) < 0.9 else [0.0, 1.0, 0.0]))
        return [[2.0 * axis[i] * axis[j] - (1.0 if i == j else 0.0) for j in range(3)]
                for i in range(3)]
    vx = [[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]]
    vx2 = _mat3_mul(vx, vx)
    k = (1.0 - c) / (s * s)
    return [[(1.0 if i == j else 0.0) + vx[i][j] + k * vx2[i][j] for j in range(3)] for i in range(3)]


def _axis_rotation(axis, degrees):
    """绕单位轴 axis 旋转 degrees 度的矩阵（Rodrigues 公式）。"""
    angle = math.radians(degrees)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    x, y, z = axis
    vx = [[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]]
    vx2 = _mat3_mul(vx, vx)
    return [[(1.0 if i == j else 0.0) + sin_a * vx[i][j] + (1.0 - cos_a) * vx2[i][j]
             for j in range(3)] for i in range(3)]


def _euler_zyx(m):
    """把 R = Rz·Ry·Rx 形式的旋转矩阵拆成 (rx, ry, rz)（度），返回两组等价解。"""
    sin_b = max(-1.0, min(1.0, -m[2][0]))
    b = math.asin(sin_b)
    if abs(math.cos(b)) > 1e-6:
        a = math.atan2(m[2][1], m[2][2])
        c = math.atan2(m[1][0], m[0][0])
    else:
        a = 0.0
        c = math.atan2(-m[0][1], m[0][2] if sin_b > 0.0 else -m[0][2])
    first = [math.degrees(v) for v in (a, b, c)]
    second = [math.degrees(v) for v in (a + math.pi, math.pi - b, c + math.pi)]
    return first, second


def _channel_value(frames, time):
    value = _sample_frames(frames, time) if frames else [0.0, 0.0, 0.0]
    return [float(v) for v in value]


def _wrap_deg(value):
    """角度折回 (-180, 180]。"""
    return (value + 180.0) % 360.0 - 180.0


def _rotation_part(matrix):
    """取 4×4 矩阵的旋转部分（3×3，按列正交化，去掉父链可能带的缩放）。"""
    x = _normalize([matrix[i][0] for i in range(3)])
    z = _normalize([matrix[i][2] for i in range(3)])
    return _mat3_axes(x, _cross(z, x), z)


def _solve_orientation(bones_by_name, world, name, target, hint):
    """反解让 name 的世界朝向等于 target（3×3）的动画旋转（JSON 度）。

    world 是该时刻整副骨架的前向运动学结果（父链已定），只反解这一根骨骼；
    两组等价欧拉解里取离 hint（上一帧的值）最近的，插值时不会绕远路。
    """
    bone = bones_by_name[name]
    parent = bone.get("parent")
    parent_rot = _rotation_part(world[parent]) if parent else \
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    local_rot = _mat3_mul(_mat3_transpose(parent_rot), target)
    rest = [float(v) for v in bone.get("rotation", (0.0, 0.0, 0.0))]
    # 引擎角 = ENGINE_SIGN · (rest + anim)，所以 anim = ENGINE_SIGN · 欧拉角 - rest（Y 不取反）
    options = [[ENGINE_SIGN[i] * euler[i] - rest[i] for i in range(3)] for euler in _euler_zyx(local_rot)]
    # 两组解都落在 (-180, 180]，相邻两帧可能一帧 -168°、下一帧 +179°（同一个方向），引擎按分量
    # 线性插值会让布片在两帧之间整圈甩过去；所以每个分量都取离上一帧最近的等价角（允许越过 ±180°），
    # 再按折算后的距离挑两组解里更近的一组
    def unwrap(vector):
        return [value + 360.0 * round((hint[i] - value) / 360.0) for i, value in enumerate(vector)]

    anim = min((unwrap(vector) for vector in options),
               key=lambda v: sum((v[i] - hint[i]) ** 2 for i in range(3)))
    # 自检：按引擎约定重建局部旋转，应与目标一致
    rebuilt = _mat3_mul(parent_rot, _engine_matrix(*[rest[i] + anim[i] for i in range(3)]))
    assert max(abs(rebuilt[i][j] - target[i][j]) for i in range(3) for j in range(3)) < 1e-3, \
        f"{name} 世界朝向反解失败"
    return anim


def _posed_bone(bones_by_name, world, name, anim, position, scale):
    """只重算一根骨骼：父矩阵取自 world，自己用给定的动画值。"""
    bone = bones_by_name[name]
    rest = [float(v) for v in bone.get("rotation", (0.0, 0.0, 0.0))]
    local = _bone_matrix(bone, [rest[i] + anim[i] for i in range(3)], position, scale)
    parent = bone.get("parent")
    return _matrix_mul(world[parent], local) if parent else local


def _strand_direction(bones_by_name, name):
    """骨骼静止时自身的「伸出方向」（自身坐标）：有子骨骼就指向子骨骼枢轴，
    否则取方块下半部分的中心 → 上半部分的中心。"""
    bone = bones_by_name[name]
    pivot = bone.get("pivot", (0.0, 0.0, 0.0))
    kids = [child for child in bones_by_name.values() if child.get("parent") == name]
    if kids:
        vec = [kids[0]["pivot"][i] - pivot[i] for i in range(3)]
        if math.sqrt(sum(c * c for c in vec)) > 1e-6:
            return _normalize(vec)
    dirs = []
    for cube in bone.get("cubes", []):
        corners = sorted(_cube_corners(cube), key=lambda p: p[1])
        half = len(corners) // 2
        low = [sum(p[i] for p in corners[:half]) / half for i in range(3)]
        high = [sum(p[i] for p in corners[half:]) / (len(corners) - half) for i in range(3)]
        dirs.append([low[i] - high[i] for i in range(3)])
    assert dirs, f"{name} 没有可用来判断伸出方向的方块"
    return _normalize([sum(d[i] for d in dirs) for i in range(3)])


def apply_sleep_drape(geometry, animations):
    """睡觉不缩放裙摆、腿平放：按 SLEEP_* 常量给出的世界方向，反解裙摆 / 头发 / 尾巴各骨骼的旋转。

    bbmodel 原睡姿是仰躺、腿伸直，并给裙摆叠了 0.5 倍压扁。这里去掉缩放通道；
    躺好的目标姿态见 SLEEP_* 常量：先定身体和腿，再用前向运动学依次给每根布片 / 发束
    求「伸向目标方向、最低点贴到目标高度」的旋转。入库片段在 Root 开始下沉后的
    SLEEP_DRAPE_SECONDS 里按世界空间插值落到目标，循环片段全程保持。
    """
    bones_by_name = {bone["name"]: bone for bone in geometry["minecraft:geometry"][0]["bones"]}
    for name in SLEEP_LYING_CLIPS:
        clip = animations.get(name)
        if not clip:
            continue
        for bone in ("skirt", "裙侧垂链"):
            clip.get("bones", {}).get(bone, {}).pop("scale", None)
        looping = bool(clip.get("loop"))
        end = _animation_end_time(clip)
        base_time = 0.0
        if looping:
            ramp = None
        else:
            pos = clip.get("bones", {}).get("Root", {}).get("position")
            assert isinstance(pos, dict), f"{name} 没有 Root 位置关键帧"
            sinking = [float(key) for key, entry in pos.items() if float(entry["vector"][1]) <= -0.5]
            assert sinking, f"{name} 没有 Root 下沉的关键帧"
            ramp = (min(sinking), min(sinking) + SLEEP_DRAPE_SECONDS)
            assert ramp[1] <= end - 0.3, f"{name} 太短，裙摆来不及落下"
            base_time = end

        def target(bone, channel, goal):
            """goal 为 None 的分量保持原值，其余分量落到 goal。"""
            frames = clip.get("bones", {}).get(bone, {}).get(channel)
            base = _sample_frames(frames, base_time) if frames else [0.0, 0.0, 0.0]
            return [0.0 if goal[i] is None else goal[i] - base[i] for i in range(3)]

        def apply(bone, channel, delta):
            _add_channel_delta(clip, bone, channel, delta, ramp)

        # 身体：髋关节离地 SLEEP_HIP_HEIGHT，上身略抬肩，脸朝上并垫起后脑勺，腿平放贴地
        apply("Root", "position", target("Root", "position",
                                         (None, SLEEP_HIP_HEIGHT - SLEEP_HIP_PIVOT_Y, None)))
        apply("UpperBody", "rotation", target("UpperBody", "rotation", (SLEEP_BODY_X, None, None)))
        apply("Head", "rotation", target("Head", "rotation", SLEEP_HEAD))
        apply("Head", "position", (0.0, 0.0, -SLEEP_HEAD_LIFT))
        for side, sign in (("Left", -1.0), ("Right", 1.0)):
            goals = {
                f"{side}Leg": (SLEEP_LEG_X, None, None),
                f"{side}LowerLeg": (SLEEP_KNEE_X, None, None),
                f"{side}Foot": (SLEEP_FOOT[0], sign * SLEEP_FOOT[1], sign * SLEEP_FOOT[2]),
            }
            if looping:
                for bone, goal in goals.items():
                    apply(bone, "rotation", target(bone, "rotation", goal))
            else:
                # 作者的抬腿动作是给高一点的躺姿做的：腿会先荡过水平再回来，脚要蹭地。
                # 换成「收腿屈膝 → 抬平 → 伸直」的路径，从身体开始下沉前的原值出发，到落定时刻放平。
                t0, t1 = ramp
                t_tuck, t_mid = t0 + 0.15 * (t1 - t0), t0 + 0.5 * (t1 - t0)
                mids = {f"{side}Leg": SLEEP_LEG_MID[0], f"{side}LowerLeg": SLEEP_LEG_MID[1],
                        f"{side}Foot": sign * SLEEP_LEG_MID[2]}
                tucks = {f"{side}Leg": SLEEP_LEG_TUCK[0], f"{side}LowerLeg": SLEEP_LEG_TUCK[1],
                         f"{side}Foot": sign * SLEEP_LEG_TUCK[2]}
                for bone, goal in goals.items():
                    frames = clip.get("bones", {}).get(bone, {}).get("rotation")
                    start = _sample_frames(frames, t0 - 0.42) if frames else [0.0, 0.0, 0.0]
                    final = _sample_frames(frames, end) if frames else [0.0, 0.0, 0.0]
                    finish = [final[i] if goal[i] is None else goal[i] for i in range(3)]
                    _override_path(clip, bone, "rotation",
                                   [(t0 - 0.42, start), (t_tuck, [tucks[bone], start[1], start[2]]),
                                    (t_mid, [mids[bone], start[1], start[2]]), (t1, finish)])

        # 布片 / 发束：在世界空间里给方向和离地高度，反解旋转
        snapshots = {}

        def snapshot(time):
            if time not in snapshots:
                snapshots[time] = _posed_matrices(bones_by_name, clip, time)
            return snapshots[time]

        def drape(name, horizontal, rest_height, flat):
            """让 name 伸向 horizontal（水平方向）、末端最低点离地 rest_height；
            flat 见 SLEEP_PANEL_LAYOUT。循环片段全程保持，入库片段从 ramp[0] 的原朝向过渡到目标。"""
            world = snapshot(base_time)
            channels = clip.get("bones", {}).get(name, {})
            position = _channel_value(channels.get("position"), base_time)
            scale = _channel_value(channels.get("scale"), base_time) if "scale" in channels else [1.0, 1.0, 1.0]
            now_rot = _rotation_part(world[name])
            strand = _strand_direction(bones_by_name, name)
            strand_now = _mat3_vec(now_rot, strand)
            # 高度只看末端（沿伸出方向较远的一半顶点）：铰链那端本来就压在身下
            pivot = bones_by_name[name].get("pivot", (0.0, 0.0, 0.0))
            corners = [corner for cube in bones_by_name[name].get("cubes", []) for corner in _cube_corners(cube)]
            reach = [sum((corner[i] - pivot[i]) * strand[i] for i in range(3)) for corner in corners]
            assert reach, f"{name} 没有方块，无法安排睡姿"
            cut = sorted(reach)[len(reach) // 2]
            tip = [corner for corner, value in zip(corners, reach) if value >= cut]

            def target_rot_for(frame, heading, elev, blend, roll_hint=None):
                """伸向 heading（水平方向）、仰角 elev（度，正值 = 末端翘起）、摊平程度 blend 的目标朝向。

                返回 (旋转矩阵, 摊平滚转角)。以 frame 里这根骨骼当下的朝向为基准做最小旋转（保持它自身的
                扭转），基准取「当前」而不是「躺好后的」，目标方向再怎么变也不会出现翻转。
                摊平有两种（一面朝上 / 朝下），没给 roll_hint 时取滚转不超过 90° 的那种，
                给了就取离上一帧最近的那种，保证过渡途中不会突然翻半圈。
                """
                rot_now = _rotation_part(frame[name])
                here = _mat3_vec(rot_now, strand)
                cos_e, sin_e = math.cos(math.radians(elev)), math.sin(math.radians(elev))
                direction = _normalize([heading[0] * cos_e, sin_e, heading[2] * cos_e])
                natural = _mat3_mul(_rotation_between(here, direction), rot_now)
                if blend <= 0.0:
                    return natural, None
                # 摊平：绕伸出方向滚转，让宽度方向（自身 X 轴）转成水平
                width_natural = [natural[i][0] for i in range(3)]
                width_flat = _normalize(_cross([0.0, 1.0, 0.0], direction))
                width_perp = [width_natural[i] - sum(width_natural[k] * direction[k] for k in range(3))
                              * direction[i] for i in range(3)]
                if math.sqrt(sum(c * c for c in width_perp)) < 1e-6:
                    return natural, None
                base = math.degrees(math.atan2(
                    sum(_cross(width_perp, width_flat)[i] * direction[i] for i in range(3)),
                    sum(width_perp[i] * width_flat[i] for i in range(3))))
                options = (base, base + 180.0 if base <= 0.0 else base - 180.0)
                if roll_hint is None:
                    angle = min(options, key=abs)
                else:
                    def unwrap(value):
                        while value - roll_hint > 180.0:
                            value -= 360.0
                        while value - roll_hint < -180.0:
                            value += 360.0
                        return value
                    angle = min((unwrap(option) for option in options),
                                key=lambda value: abs(value - roll_hint))
                return _mat3_mul(_axis_rotation(direction, angle * blend), natural), angle

            hint = _channel_value(channels.get("rotation"), base_time)

            def lowest(anim, frame=world):
                matrix = _posed_bone(bones_by_name, frame, name, anim, position, scale)
                return min(sum(matrix[1][k] * corner[k] for k in range(3)) + matrix[1][3] for corner in tip)

            def solve(elev, reference):
                target = target_rot_for(world, horizontal, elev, flat)[0]
                return _solve_orientation(bones_by_name, world, name, target, reference)

            # 二分仰角让末端最低点正好离地 rest_height；落定后摊平的布片最多翘 12°，其余最多 45°
            cap = 12.0 if flat >= 1.0 else 45.0
            if lowest(solve(cap, hint)) < rest_height:
                low, high = cap, cap
            else:
                low, high = -80.0, cap
                for _ in range(20):
                    mid = 0.5 * (low + high)
                    if lowest(solve(mid, hint)) < rest_height:
                        low = mid
                    else:
                        high = mid
            final_elev = 0.5 * (low + high)
            final = solve(final_elev, hint)
            if name in SLEEP_DEBUG_NAMES:
                posed = _posed_bone(bones_by_name, world, name, final, position, scale)
                after = _mat3_vec(_rotation_part(posed), strand)
                print(f"[sleep] {name} 伸出方向 原 {[round(c, 3) for c in strand_now]} → "
                      f"{[round(c, 3) for c in after]}  仰角 {final_elev:.1f}  "
                      f"末端最低点 {lowest(final):.2f}（目标 {rest_height}）")
            if looping:
                # 循环片段：所有关键帧叠同一个常量偏移；偏移折回 (-180, 180]，JSON 里不出现整圈
                _add_channel_delta(clip, name, "rotation",
                                   [fnum(_wrap_deg(final[i] - hint[i])) for i in range(3)])
                if name.startswith("tail_"):
                    snapshots.clear()      # 后一节接着前一节，缓存里的父链已经变了
                return
            # 入睡：水平朝向 / 仰角 / 摊平程度从 ramp[0] 时的原样平滑过渡到目标，按时间采样反解成关键帧；
            # 途中布片自然下垂，但末端不穿过地面（离地 SLEEP_FABRIC_CLEARANCE 以上）
            t0, t1 = ramp
            start_dir = _mat3_vec(_rotation_part(snapshot(t0)[name]), strand)
            start_yaw = math.atan2(start_dir[0], -start_dir[2])
            final_yaw = math.atan2(horizontal[0], -horizontal[2])
            start_elev = math.degrees(math.asin(max(-1.0, min(1.0, start_dir[1]))))
            if final_yaw - start_yaw > math.pi:
                start_yaw += 2.0 * math.pi
            elif start_yaw - final_yaw > math.pi:
                final_yaw += 2.0 * math.pi
            # 过渡：t0 → t1 按世界空间插值；之后到片段结束身体还会微微落定，布片要留在地上跟着反解几帧
            path = []
            roll_hint = None
            t0, t1 = ramp
            settle_step = 0.125
            settle_count = max(0, int((end - t1) / settle_step + 0.5))
            times = [t0 + (t1 - t0) * step / SLEEP_DRAPE_SAMPLES for step in range(SLEEP_DRAPE_SAMPLES + 1)]
            times += [t1 + (end - t1) * step / settle_count for step in range(1, settle_count)] if settle_count \
                else []
            for time in times:
                s = min(1.0, max(0.0, (time - t0) / (t1 - t0)))
                smooth = s * s * (3.0 - 2.0 * s)
                at = snapshot(time)
                yaw = start_yaw + (final_yaw - start_yaw) * smooth
                heading = (math.sin(yaw), 0.0, -math.cos(yaw))
                elev = start_elev + (final_elev - start_elev) * smooth
                blend = flat * smooth

                def lowest_at(value, frame=at, head=heading, mix=blend, hint_roll=roll_hint):
                    target = target_rot_for(frame, head, value, mix, hint_roll)[0]
                    return lowest(_solve_orientation(bones_by_name, frame, name, target, hint), frame)

                # 离地目标 = 贴地余量 + 一段随过渡衰减的抬升量（身体下沉快时两帧之间也不会穿地），
                # 再受「竖起来也够得到的高度」限制，够不着就只保持插值
                clear = min(SLEEP_FABRIC_CLEARANCE + SLEEP_FABRIC_LIFT * (1.0 - smooth),
                            lowest_at(89.0) - 0.05)
                if lowest_at(-89.0) < clear:
                    # 保持水平朝向，只抬仰角，直到末端离地
                    low_e, high_e = -89.0, 89.0
                    for _ in range(12):
                        mid = 0.5 * (low_e + high_e)
                        if lowest_at(mid) < clear:
                            low_e = mid
                        else:
                            high_e = mid
                    elev = max(elev, 0.5 * (low_e + high_e))
                target, roll_hint = target_rot_for(at, heading, elev, blend, roll_hint)
                reference = path[-1][1] if path else _channel_value(
                    clip.get("bones", {}).get(name, {}).get("rotation"), time)
                key = _solve_orientation(bones_by_name, at, name, target, reference)
                path.append((time, key))
                if name in SLEEP_DEBUG_NAMES:
                    here = _mat3_vec(_rotation_part(at[name]), strand)
                    print(f"[sleep]   {name} t={time:.3f} 朝向 {math.degrees(yaw):7.1f} 仰角插值 "
                          f"{start_elev + (final_elev - start_elev) * smooth:6.1f} → {elev:6.1f} "
                          f"摊平 {blend:.2f} 滚转 {roll_hint} 当前伸出 {[round(c, 2) for c in here]} → "
                          f"{[round(c, 1) for c in key]}")
            # 落定帧沿用最后一帧的摊平方向，避免最后再翻半圈
            final = path[-1][1] if abs(end - times[-1]) < 1e-6 else _solve_orientation(
                bones_by_name, world, name,
                target_rot_for(world, horizontal, final_elev, flat, roll_hint)[0], path[-1][1])
            path.append((end, final))
            _override_path(clip, name, "rotation", path, easing="linear")
            if name.startswith("tail_"):
                snapshots.clear()      # 后一节接着前一节，缓存里的父链已经变了

        for index, name in enumerate(SKIRT_PANELS):
            yaw, rest_height, flat = SLEEP_PANEL_LAYOUT[min(index, len(SKIRT_PANELS) - 1 - index)]
            side = -1.0 if index <= 8 else 1.0            # 后片（08）归到 -X 侧
            drape(name, (side * math.sin(math.radians(yaw)), 0.0, -math.cos(math.radians(yaw))),
                  rest_height, flat)
        for index in range(8):
            yaw, rest_height, flat = SLEEP_TIER_LAYOUT[min(index, 7 - index)]
            side = 1.0 if index <= 3 else -1.0            # waist_fall_00..03 在 +X 侧
            drape(f"waist_fall_{index:02d}",
                  (side * math.sin(math.radians(yaw)), 0.0, -math.cos(math.radians(yaw))), rest_height, flat)
        yaw, rest_height = SLEEP_CHAIN_LAYOUT
        drape("裙侧垂链", (math.sin(math.radians(yaw)), 0.0, -math.cos(math.radians(yaw))), rest_height, 0.0)
        # 头发从头侧散到地面（略向头顶后方），鬓发同理；头纱向头顶后方扇形铺开
        for index, yaw in enumerate(SLEEP_LOCK_LAYOUT):
            for prefix, side in (("L", 1.0), ("R", -1.0)):
                drape(f"{prefix}_lock_{index}",
                      (side * math.sin(math.radians(yaw)), 0.0, -math.cos(math.radians(yaw))),
                      SLEEP_HAIR_CLEARANCE, 0.0)
        yaw = math.radians(SLEEP_SIDELOCK_YAW)
        drape("left_sidelock", (math.sin(yaw), 0.0, -math.cos(yaw)), SLEEP_HAIR_CLEARANCE, 0.0)
        drape("right_sidelock", (-math.sin(yaw), 0.0, -math.cos(yaw)), SLEEP_HAIR_CLEARANCE, 0.0)
        for index in range(9):
            offset = abs(index - 4)
            yaw = 0.0 if offset == 0 else SLEEP_MANTLE_LAYOUT[offset - 1]
            side = 0.0 if offset == 0 else (1.0 if index < 4 else -1.0)
            drape(f"mantle_{index:02d}",
                  (side * math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))),
                  SLEEP_HAIR_CLEARANCE, 0.0)
        # 尾巴从身下钻出，搭在 +X 侧的裙摆上往脚端延伸（逐节反解，后一节接着前一节）
        for index, ((dx, dz), rest_height) in enumerate(SLEEP_TAIL_LAYOUT):
            norm = math.hypot(dx, dz)
            drape(f"tail_{index:02d}", (dx / norm, 0.0, dz / norm), rest_height, 0.0)


def _override_path(clip, bone, channel, path, easing="catmullrom"):
    """把骨骼通道从 path[0] 时刻起的走向换成给定路径（之前的原关键帧保留）。"""
    channels = clip.setdefault("bones", {}).setdefault(bone, {})
    frames = channels.get(channel)
    if frames is None or isinstance(frames, list):
        frames = channels[channel] = {}
    t0 = path[0][0]
    for key in [key for key in frames if float(key) > t0 + 1e-6]:
        del frames[key]
    for time, vector in path:
        frames[time_key(time)] = {"vector": [fnum(v) for v in vector], "easing": easing}


def _matrix_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def _bone_matrix(bone, rotation, position, scale):
    """骨骼局部矩阵（模型空间）：沿父骨骼坐标平移 position，再绕 pivot 旋转 + 缩放。"""
    r = _engine_matrix(*rotation)
    pivot = bone.get("pivot", (0.0, 0.0, 0.0))
    return [[r[i][j] * scale[j] for j in range(3)] +
            [pivot[i] + position[i] - sum(r[i][j] * scale[j] * pivot[j] for j in range(3))]
            for i in range(3)] + [[0.0, 0.0, 0.0, 1.0]]


def _posed_matrices(bones_by_name, clip, time):
    """按引擎约定做前向运动学，返回每根骨骼的模型空间矩阵（支持 rotation / position / scale）。"""
    world = {}

    def compute(name):
        if name in world:
            return world[name]
        bone = bones_by_name[name]
        channels = clip.get("bones", {}).get(name, {})
        rest = bone.get("rotation", (0.0, 0.0, 0.0))
        rot = _sample_frames(channels["rotation"], time) if "rotation" in channels else [0.0, 0.0, 0.0]
        pos = _sample_frames(channels["position"], time) if "position" in channels else [0.0, 0.0, 0.0]
        scale = _sample_frames(channels["scale"], time) if "scale" in channels else [1.0, 1.0, 1.0]
        local = _bone_matrix(bone, [float(rest[i]) + rot[i] for i in range(3)], pos, scale)
        parent = bone.get("parent")
        world[name] = _matrix_mul(compute(parent), local) if parent else local
        return world[name]

    for name in bones_by_name:
        compute(name)
    return world


def _posed_vertices(bones_by_name, world, names):
    vertices = []
    for name in names:
        m = world[name]
        for cube in bones_by_name[name].get("cubes", []):
            for corner in _cube_corners(cube):
                vertices.append([m[i][0] * corner[0] + m[i][1] * corner[1]
                                 + m[i][2] * corner[2] + m[i][3] for i in range(3)])
    return vertices


def validate_sleep_pose(geometry, clips, samples=8):
    """躺好后的姿态核对（离线前向运动学，地面 y=0）：腿平放贴地不陷地、裙摆盖在腿上并落到地面附近、
    后脑勺 / 头发 / 尾巴不埋进地里；入睡全过程脚和头不蹭地。"""
    bones_by_name = {bone["name"]: bone for bone in geometry["minecraft:geometry"][0]["bones"]}
    assert abs(bones_by_name["LeftLeg"]["pivot"][1] - SLEEP_HIP_PIVOT_Y) < 1e-3, "髋关节高度变了，睡姿常量要同步"
    groups = (("legs", LEG_BONES), ("top", [SKIRT_PANELS[index] for index in (0, 1, 2, 14, 15)]),
              ("skirt", [name for name in bones_by_name
                         if name != "skirt" and name.startswith(SKIRT_BONE_PREFIXES)]),
              ("head", ["Head"]),
              ("hair", [name for name in bones_by_name if "_lock" in name or name.startswith("mantle_")]),
              ("tail", [name for name in bones_by_name if name.startswith("tail_")]))

    def bounds(clip, start, end, count):
        result = {}
        for step in range(count + 1):
            world = _posed_matrices(bones_by_name, clip, start + (end - start) * step / count)
            for group, names in groups:
                ys = [v[1] for v in _posed_vertices(bones_by_name, world, names)]
                lo, hi = result.get(group, (float("inf"), -float("inf")))
                result[group] = (min(lo, min(ys)), max(hi, max(ys)))
        return result

    for clip_name in SLEEP_LYING_CLIPS:
        assert clip_name in clips, f"缺少 {clip_name} 动画"
        clip = clips[clip_name]
        end = _animation_end_time(clip)
        settled = bounds(clip, 0.0 if clip.get("loop") else end - 0.8, end, samples)
        for key, (lo, hi) in settled.items():
            print(f"  {clip_name} {key:6s} y {lo:6.2f}..{hi:6.2f}")
        if not clip.get("loop"):
            whole = bounds(clip, 0.0, end, 6 * samples)
            print(f"  {clip_name} 入睡全过程 腿最低 {whole['legs'][0]:.2f}  头最低 {whole['head'][0]:.2f}  "
                  f"裙摆最低 {whole['skirt'][0]:.2f}")
            assert whole["legs"][0] >= -0.3, f"{clip_name} 躺下过程中脚蹭地 {whole['legs'][0]:.2f}u"
            assert whole["head"][0] >= -1.0, f"{clip_name} 躺下过程中头埋地 {whole['head'][0]:.2f}u"
            assert whole["skirt"][0] >= -1.0, f"{clip_name} 躺下过程中裙摆穿地 {whole['skirt'][0]:.2f}u"
        # 相邻关键帧的同一分量不能跨过 ±180°：引擎按分量线性插值，-168° → +179° 会让布片整圈甩过去
        for bone, channels in clip.get("bones", {}).items():
            frames = channels.get("rotation")
            if not isinstance(frames, dict):
                continue
            vectors = []
            for key in sorted(frames, key=float):
                item = frames[key]
                raw = item.get("post", item.get("vector")) if isinstance(item, dict) else item
                if not isinstance(raw, list) or len(raw) != 3 or any(isinstance(v, str) for v in raw):
                    vectors.append(None)
                    continue
                vectors.append([float(v) for v in raw])
            for prev, cur in zip(vectors, vectors[1:]):
                if prev is None or cur is None:
                    continue
                jump = max(abs(cur[i] - prev[i]) for i in range(3))
                assert jump < 180.0, f"{clip_name} {bone} 旋转关键帧跨过 ±180°（跳变 {jump:.1f}°），插值会整圈甩过去"
        assert settled["legs"][0] >= -0.15, f"{clip_name} 腿陷进地里 {settled['legs'][0]:.2f}u"
        assert settled["legs"][1] <= SLEEP_HIP_HEIGHT + 2.4, f"{clip_name} 腿没有平放"
        assert settled["skirt"][1] <= SLEEP_HIP_HEIGHT + 5.2, \
            f"{clip_name} 裙摆还立着（最高 {settled['skirt'][1]:.2f}u）"
        assert settled["skirt"][0] >= -0.5, f"{clip_name} 裙摆埋地 {settled['skirt'][0]:.2f}u"
        assert settled["head"][0] >= -0.3, f"{clip_name} 后脑勺埋进地里 {settled['head'][0]:.2f}u"
        assert settled["hair"][0] >= -0.2, f"{clip_name} 头发埋进地里 {settled['hair'][0]:.2f}u"
        assert settled["tail"][0] >= -1.0, f"{clip_name} 尾巴埋进地里 {settled['tail'][0]:.2f}u"
        # 大腿 / 小腿朝上的顶点，只要在裙摆范围内，就必须有盖腿的裙摆面板压在上面（不露腿、不戳穿）
        covered = 0
        world = _posed_matrices(bones_by_name, clip, end - 0.01)
        slabs = [(f"{name}#{index}", _panel_slab(bones_by_name, world, name, cube))
                 for name in groups[1][1]
                 for index, cube in enumerate(bones_by_name[name].get("cubes", []))]
        for leg in ("LeftLeg", "RightLeg", "LeftLowerLeg", "RightLowerLeg"):
            matrix = world[leg]
            for cube in bones_by_name[leg].get("cubes", []):
                for corner in _cube_corners(cube):
                    point = [sum(matrix[i][k] * corner[k] for k in range(3)) + matrix[i][3] for i in range(3)]
                    if point[1] < SLEEP_HIP_HEIGHT - 0.6 or not -16.5 < point[2] < -1.5:
                        continue      # 髋部那端在腰身下面，脚踝露在裙摆外，都不归裙摆面板管
                    above = [(name, _slab_height(slab, point)) for name, slab in slabs
                             if _slab_covers(slab, point)]
                    assert above, f"{clip_name} {leg} 的腿露在裙摆外面（{[round(c, 1) for c in point]}）"
                    name, lowest = min(above, key=lambda item: item[1])
                    assert point[1] <= lowest - 0.2, \
                        f"{clip_name} {leg} 戳穿 {name}（腿顶 {point[1]:.2f}u，裙面 {lowest:.2f}u，" \
                        f"位置 {[round(c, 1) for c in point]}）"
                    covered += 1
        assert covered >= 8, f"{clip_name} 裙摆没有盖在腿上"
    print("睡姿核对通过：腿平放贴地、裙摆盖在腿上并落到地面、头 / 头发 / 尾巴不埋地")


def _panel_slab(bones_by_name, world, name, cube):
    """布片的一节方块在当前姿态下的「板」：中心、法线、两条边方向与半长，用来判断某点是否在它的正下方。"""
    matrix = world[name]
    corners = [[sum(matrix[i][k] * corner[k] for k in range(3)) + matrix[i][3] for i in range(3)]
               for corner in _cube_corners(cube)]
    edges = [_normalize([corners[index][i] - corners[0][i] for i in range(3)]) for index in (1, 2, 4)]
    lengths = [math.sqrt(sum((corners[index][i] - corners[0][i]) ** 2 for i in range(3))) for index in (1, 2, 4)]
    center = [sum(c[i] for c in corners) / len(corners) for i in range(3)]
    thin = lengths.index(min(lengths))
    wide = [index for index in range(3) if index != thin]
    return {"center": center, "normal": edges[thin], "u": edges[wide[0]], "hu": lengths[wide[0]] / 2.0,
            "v": edges[wide[1]], "hv": lengths[wide[1]] / 2.0}


def _slab_covers(slab, point):
    delta = [point[i] - slab["center"][i] for i in range(3)]
    return (abs(sum(delta[i] * slab["u"][i] for i in range(3))) <= slab["hu"]
            and abs(sum(delta[i] * slab["v"][i] for i in range(3))) <= slab["hv"])


def _slab_height(slab, point):
    """板面在 point 正上方处的高度。"""
    normal = slab["normal"]
    assert abs(normal[1]) > 1e-3, "布片竖起来了，无法判断遮挡"
    delta = [point[i] - slab["center"][i] for i in range(3)]
    return slab["center"][1] - (delta[0] * normal[0] + delta[2] * normal[2]) / normal[1]


def validate_keyframes(clips):
    """所有关键帧时间必须 ≥ 0，动画长度必须覆盖最后一个关键帧。"""
    for name, clip in clips.items():
        length = _animation_end_time(clip)
        for bone, channels in clip.get("bones", {}).items():
            for channel, frames in channels.items():
                if not isinstance(frames, dict):
                    continue
                for key in frames:
                    time = float(key)
                    assert time >= 0.0, f"{name}/{bone}/{channel} 关键帧时间为负: {key}"
                    assert time <= length + 1e-6, \
                        f"{name}/{bone}/{channel} 关键帧 {key} 超出动画长度 {length}"


def _animation_end_time(anim):
    end = float(anim.get("animation_length") or 0.0)
    for channels in anim.get("bones", {}).values():
        for channel in channels.values():
            if isinstance(channel, dict):
                for key in channel:
                    try:
                        end = max(end, float(key))
                    except (TypeError, ValueError):
                        continue
    return end or 0.0417


def validate_skirt_clearance(geometry, clips, samples=8):
    """核对 walk/run/jump/fly 每个采样时刻的腿部都在裙摆内（不穿裙）。

    只检查裙脚高度以上的腿：裙脚以下露出来的小腿 / 脚是正常的。
    """
    bones_by_name = {bone["name"]: bone
                     for bone in geometry["minecraft:geometry"][0]["bones"]}
    rest_triangles = _skirt_triangles(bones_by_name, {})
    hem_y = min(point[1] for triangle in rest_triangles for point in triangle)
    worst_overall = None
    for clip_name in CLEARANCE_CLIPS:
        assert clip_name in clips, f"缺少 {clip_name} 动画"
        clip = clips[clip_name]
        assert clip.get("loop") is True, f"{clip_name} 必须循环播放"
        length = float(clip["animation_length"])
        worst = (float("inf"), None)
        for step in range(samples + 1):
            time = length * step / samples
            anim = {name: _rotation_at(clip, name, time)
                    for name in clip.get("bones", {})}
            triangles = _skirt_triangles(bones_by_name, anim)
            for vertex in _leg_vertices(bones_by_name, anim):
                y = vertex[1]
                if not (hem_y + 0.1 < y < 20.4):
                    continue
                radius = math.hypot(vertex[0], vertex[2])
                if radius < 0.05:
                    continue
                shell = _skirt_shell(triangles, y, vertex[0], vertex[2])
                if shell <= 0.0:
                    continue
                margin = shell - radius
                if margin < worst[0]:
                    worst = (margin, (step, round(y, 2), round(radius, 2),
                                      round(shell, 2)))
        assert worst[0] >= SKIRT_CLEARANCE_MIN, \
            f"{clip_name} 腿部穿出裙摆：最小余量 {worst[0]:.2f}u（采样 {worst[1]}）"
        print(f"{clip_name} 裙摆净空余量 ≥ {worst[0]:.2f}u")
        if worst_overall is None or worst[0] < worst_overall:
            worst_overall = worst[0]
    return worst_overall


# YSM 内置 arm.animation.json 的 swing:* 条件动作已经接管的物品分类，收集动作要排除它们，
# 避免控制器与内置挥动动作叠在一起。
GATHER_SWING_EXCLUSIONS = (
    ":sword", ":spear", ":lance", ":fishing_rod", ":throwable_potion",
    "$minecraft:mace",
)
MINE_SWING_CONDITION = (
    "ctrl.swing('mainhand', '#minecraft:pickaxes') || ctrl.swing('mainhand', ':pickaxe')"
    " || ctrl.swing('mainhand', '$apocalypse_zombies:copper_pickaxe')"
)
CHOP_SWING_CONDITION = "ctrl.swing('mainhand', ':axe')"
GATHER_SWING_CONDITION = "ysm.swinging && ysm.swinging_arm == 0" + "".join(
    f" && !ctrl.swing('mainhand', '{item}')" for item in GATHER_SWING_EXCLUSIONS)


def apply_awake_bridge(clips):
    """控制器各状态动画挂上桥接骨骼：旋转恒为 0，副作用是每帧刷新 v.awake / v.wheel。"""
    for name in BRIDGE_CLIPS:
        clip = clips[name]
        bones = clip.setdefault("bones", {})
        assert AWAKE_BONE not in bones, f"{name} 已经动了 {AWAKE_BONE}，桥接骨骼必须没有任何动画用到"
        bones[AWAKE_BONE] = {"rotation": list(BRIDGE_ROTATION)}


def validate_awake_bridge(main_clips, other_docs, controller, bone_names):
    """桥接骨骼只挂在控制器状态动画上，其余任何动画都不能碰它；条件必须用到桥接变量。"""
    assert AWAKE_BONE in bone_names, f"模型缺少桥接骨骼 {AWAKE_BONE}"
    expr = BRIDGE_ROTATION[2]
    assert expr.count("(") == expr.count(")") and not expr.lstrip().startswith("+"), \
        "桥接表达式括号不配对或以一元加号开头（Molang 会整条失效）"
    assert expr.endswith("return 0;"), "桥接表达式必须返回 0，骨骼旋转保持不变"
    assert "v.wheel = (ctrl.playing_extra_animation ? 1 : 0);" in expr, \
        "轮盘标志必须直接跟随动画上下文的播放状态：播放期间为 1，播完归 0"
    assert expr.count(";") == 3, "桥接表达式只能有 v.awake / v.wheel 两条赋值加 return"
    states = controller["animation_controllers"]["player.post_swing"]["states"]
    state_clips = {anim for state in states.values() for anim in state.get("animations", [])}
    assert state_clips == set(BRIDGE_CLIPS), "桥接必须覆盖控制器的全部状态动画"
    for name in state_clips:
        assert main_clips[name]["bones"].get(AWAKE_BONE) == {"rotation": BRIDGE_ROTATION}, \
            f"{name} 缺少桥接骨骼 {AWAKE_BONE}"
    touched = [f"main:{name}" for name, clip in main_clips.items()
               if name not in state_clips and AWAKE_BONE in clip.get("bones", {})]
    for doc_name, doc in other_docs.items():
        touched += [f"{doc_name}:{anim}" for anim, clip in doc["animations"].items()
                    if AWAKE_BONE in clip.get("bones", {})]
    assert not touched, f"桥接骨骼 {AWAKE_BONE} 不能被其他动画使用: {touched}"
    transitions = states["default"]["transitions"]
    assert transitions[2]["sleep_intro"] == SLEEP_IDLE_COND, "待机睡觉条件必须是 SLEEP_IDLE_COND"
    assert SLEEP_IDLE_COND.startswith("!v.wheel && v.awake && ctrl.idle && !ysm.swinging"), \
        "待机睡觉必须同时满足 没在播轮盘(!v.wheel)、动画上下文空闲（v.awake）与 ctrl.idle，且没在挥动"
    assert "ctrl.playing_extra_animation" in SLEEP_IDLE_COND, "待机睡觉条件必须保留轮盘标志"
    for state in ("sleep_intro", "sleeping"):
        wakes = [entry["default"] for entry in states[state]["transitions"] if "default" in entry]
        assert wakes and all(wake == SLEEP_WAKE_COND for wake in wakes), f"{state} 的醒来条件必须是 SLEEP_WAKE_COND"
    assert SLEEP_WAKE_COND.startswith("v.wheel || !v.awake || !ctrl.idle || ysm.swinging"), \
        "醒来条件必须以 轮盘播放中(v.wheel) / 不再空闲 / 挥动 开头"
    assert transitions[0]["az_run"] == AZ_RUN_COND and transitions[1]["az_hold"] == AZ_HOLD_COND, \
        "持枪奔跑 / 持枪条件必须是 AZ_RUN_COND / AZ_HOLD_COND"
    for cond in (AZ_RUN_COND, AZ_HOLD_COND):
        assert AZ_GUN_COND in cond and cond.endswith("!v.wheel"), "持枪条件必须在轮盘播放期间让位"
    for state in ("az_run", "az_hold"):
        assert all("v.wheel" in next(iter(entry.values())) for entry in states[state]["transitions"]), \
            f"{state} 的离开条件必须包含轮盘标志 v.wheel"


def validate_wheel_clips(extra_clips):
    """轮盘只认 extraN 这个名字：8 段动作必须正好是 extra0..extra7，标题只用于显示。"""
    assert len(WHEEL_CLIP_NAMES) == 8 and WHEEL_CLIP_NAMES == tuple(f"extra{i}" for i in range(8)), \
        "YSM 轮盘固定 8 个槽位，动画名必须是 extra0..extra7"
    assert tuple(extra_clips) == WHEEL_CLIP_NAMES, \
        f"轮盘动画必须命名为 {WHEEL_CLIP_NAMES}: {tuple(extra_clips)}"
    for clip_name, clip in extra_clips.items():
        assert clip.get("bones"), f"{clip_name} 不能是空片段"
    assert set(WHEEL_TITLES_EN) == set(WHEEL_ANIMATIONS), "英文轮盘标题与轮盘动画不对应"
    titles = [ANIM_DISPLAY[name] for name in WHEEL_ANIMATIONS] + list(WHEEL_TITLES_EN.values())
    for title in titles:
        assert title and not title.startswith("#"), \
            f"轮盘标题不能为空、也不能以 # 开头（会被当成子轮盘 / 配置入口）: {title!r}"


def build_swing_controller():
    return {
        "format_version": "1.19.0",
        "animation_controllers": {
            "player.post_swing": {
                "states": {
                    "default": {
                        "animations": ["empty"],
                        "transitions": [
                            {"az_run": AZ_RUN_COND},
                            {"az_hold": AZ_HOLD_COND},
                            {"sleep_intro": SLEEP_IDLE_COND},
                            {"mine": MINE_SWING_CONDITION},
                            {"chop": CHOP_SWING_CONDITION},
                            {"gather": GATHER_SWING_CONDITION},
                        ],
                    },
                    # 直接套用 YSM 内置默认模型的持枪 / 持枪奔跑动作（来自 tac.animation.json）
                    "az_run": {
                        "animations": ["az_gun_run"],
                        "transitions": [
                            {"default": AZ_LEAVE_COND},
                            {"az_hold": f"{AZ_LEAVE_COND} || !q.is_sprinting"},
                        ],
                        "blend_transition": 0.15,
                    },
                    "az_hold": {
                        "animations": ["az_gun_hold"],
                        "transitions": [{"default": AZ_LEAVE_COND}],
                        "blend_transition": 0.15,
                    },
                    # 待机：戴上眼罩就地睡觉（5.6s）→ 循环熟睡呼吸
                    "sleep_intro": {
                        "animations": ["sleep_intro_anim"],
                        "on_entry": ["v.sleep_start = query.life_time;"],
                        "transitions": [
                            {"default": SLEEP_WAKE_COND},
                            {"sleeping": f"query.life_time > v.sleep_start + {SLEEP_INTRO_SECONDS}"},
                        ],
                        "blend_transition": 0.2,
                    },
                    "sleeping": {
                        "animations": ["sleep_breath_loop"],
                        "transitions": [
                            {"default": SLEEP_WAKE_COND},
                        ],
                        "blend_transition": 0.2,
                    },
                    **{
                        action: {
                            "animations": [action],
                            "on_entry": ["v.swing_start = query.life_time;"],
                            "transitions": [
                                {"default": f"query.life_time > v.swing_start + {SWING_SECONDS[action]}"},
                            ],
                            "blend_transition": 0.05,
                        }
                        for action in SWING_ACTIONS
                    },
                },
            },
        },
    }


def validate_controller(controller, animation_names, tac_animation_names):
    controllers = controller["animation_controllers"]
    assert set(controllers) == {"player.post_swing"}, "挥手控制器集合不正确"
    states = controllers["player.post_swing"]["states"]
    assert set(states) == {"default", "az_run", "az_hold", "sleep_intro", "sleeping",
                           *SWING_ACTIONS}, "挥手控制器状态不正确"
    for state_name, state in states.items():
        for anim in state.get("animations", []):
            name = anim if isinstance(anim, str) else next(iter(anim))
            assert name in animation_names or name in tac_animation_names, \
                f"{state_name} 控制器引用了未定义的动画 {name}"
    for action in SWING_ACTIONS:
        assert states[action]["animations"] == [action], f"{action} 状态必须播放同名动画"
        assert states[action]["on_entry"] == ["v.swing_start = query.life_time;"], \
            f"{action} 状态必须记录起始时间"
        assert states[action]["transitions"] == [
            {"default": f"query.life_time > v.swing_start + {SWING_SECONDS[action]}"}], \
            f"{action} 状态必须按动作时长回到 default"
    transitions = states["default"].get("transitions", [])
    assert [next(iter(entry)) for entry in transitions] == [
        "az_run", "az_hold", "sleep_intro", *SWING_ACTIONS], \
        "状态顺序必须是 持枪奔跑 → 持枪 → 待机睡觉 → 挖矿 → 砍树 → 收集"
    assert states["az_run"]["animations"] == ["az_gun_run"], \
        "持枪奔跑必须直接套用 YSM 内置 tac:run:rifle（深拷贝为 az_gun_run）"
    assert states["az_hold"]["animations"] == ["az_gun_hold"], \
        "持枪待机必须直接套用 YSM 内置 tac:hold:rifle（深拷贝为 az_gun_hold）"
    assert "q.is_item_name_any('mainhand'" in transitions[0]["az_run"], \
        "持枪状态必须按主手物品 id 判断末日铃兰枪械"
    assert states["sleep_intro"]["animations"] == ["sleep_intro_anim"], \
        "待机睡觉必须先播放 sleep_intro_anim"
    assert states["sleep_intro"]["on_entry"] == ["v.sleep_start = query.life_time;"], \
        "入睡状态必须记录起始时间"
    assert states["sleeping"]["animations"] == ["sleep_breath_loop"], \
        "熟睡状态必须循环 sleep_breath_loop"
    assert "ctrl.idle" in transitions[2]["sleep_intro"], "待机睡觉必须由 ctrl.idle 触发"
    mine_cond = transitions[3]["mine"]
    assert ("#minecraft:pickaxes" in mine_cond
            and ":pickaxe'" in mine_cond
            and "$apocalypse_zombies:copper_pickaxe" in mine_cond), \
        "挖掘状态必须覆盖原版镐子标签、YSM 镐分类和模组铜镐"
    assert "ctrl.swing('mainhand'" in mine_cond, "挖掘状态必须检测主手挥动"
    chop_cond = transitions[4]["chop"]
    assert CHOP_SWING_CONDITION == chop_cond and ":axe'" in chop_cond, \
        "砍树状态必须检测主手斧分类"
    gather_cond = transitions[5]["gather"]
    assert "ysm.swinging" in gather_cond and "ysm.swinging_arm" in gather_cond, \
        "收集状态必须检测玩家主手挥动"
    for item in GATHER_SWING_EXCLUSIONS:
        assert f"!ctrl.swing('mainhand', '{item}')" in gather_cond, \
            f"收集状态必须排除 YSM 内置挥动已接管的 {item}"
    assert ":sword'" in gather_cond and ":axe'" not in gather_cond, \
        "挥剑交给内置 swing:sword，不能落入收集状态"


def build_manifest(anims, height_scale):
    return {
        "spec": 2,
        "metadata": {
            "name": "银铃",
            "tips": "《末日铃兰》的蓝鲸小裁缝 —— Yes Steve Model 移植版\n"
                    "网格面已烘焙为方块，不写入模组本体。",
        },
        "properties": {
            "height_scale": height_scale,
            "width_scale": height_scale,
            "preview_animation": "idle",
            "disable_preview_rotation": False,
            "gui_no_lighting": False,
            "default_texture": "银铃",
            "render_layers_first": False,
            "free": True,
            "extra_animation": {
                f"extra{index}": ANIM_DISPLAY[name] for index, name in enumerate(WHEEL_ANIMATIONS)
            },
        },
        "files": {
            "player": {
                "model": {"main": "models/main.json", "arm": "models/arm.json"},
                "animation": {
                    "main": "animations/main.animation.json",
                    "extra": "animations/extra.animation.json",
                    "arm": "animations/arm.animation.json",
                    "tac": "animations/tac.animation.json",
                },
                "animation_controllers": ["controller/main.animation_controllers.json"],
                "texture": ["textures/银铃.png"],
            },
        },
    }


def build_arm_geometry(geometry):
    """Extract the first-person arm rig: the 6 YSM conventional arm bones.

    主模型里 LeftForeArm → LeftHand → LeftHandLocator，第一人称手臂模型按 YSM 默认
    结构拍平成 LeftForeArm → LeftHandLocator（手部方块本来就挂在这个骨上）。
    """
    source = geometry["minecraft:geometry"][0]
    source_bones = {bone["name"]: bone for bone in source["bones"]}
    hand_sources = {"LeftHandLocator": "LeftHand", "RightHandLocator": "RightHand"}
    bones = []
    for bone in source["bones"]:
        mapped = ARM_BONES.get(bone["name"])
        if mapped is None:
            continue
        name, parent = mapped
        arm_bone = deepcopy(bone)
        arm_bone["name"] = name
        arm_bone.pop("parent", None)
        arm_bone.pop("rotation", None)
        if parent:
            arm_bone["parent"] = parent
        bones.append(arm_bone)
    # 手部方块挂到前臂骨上，HandLocator 只做定位（缩放隐藏手持物时不连手一起隐藏）
    by_name = {bone["name"]: bone for bone in bones}
    for locator_name, hand_source in hand_sources.items():
        hand = source_bones.get(hand_source)
        forearm_name = "LeftForeArm" if locator_name.startswith("Left") else "RightForeArm"
        if hand and hand.get("cubes"):
            by_name[forearm_name].setdefault("cubes", []).extend(deepcopy(hand["cubes"]))

    assert [bone["name"] for bone in bones] == list(ARM_BONES), \
        "第一人称手臂骨骼不完整"
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                **source["description"],
                "identifier": "geometry.silver_bell_arm",
            },
            "bones": bones,
        }],
    }


def build_zip(files):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return buffer.getvalue()


def main():
    check = "--check" in sys.argv
    model = json.loads(ART.read_text(encoding="utf-8"))
    assert len(model["textures"]) == 2, "预期两张内嵌贴图"

    uv_diagnostics = {}
    geometry, stats, height_blocks = build_geometry(model, uv_diagnostics)
    restructure_ysm_skeleton(geometry)
    insert_offhand_anchor(geometry)
    apply_skirt_flare(geometry)
    apply_vanilla_arm_rest(geometry)
    move_hand_cubes_to_hands(geometry)

    built = build_animations(model)["animations"]
    authored = load_authored_actions(ACTIONS_PATH)
    assert set(authored) == set(AUTHORED_ACTIONS), \
        f"手写动作集合不匹配: {sorted(authored)}"
    for name in authored:
        if name in built:
            assert name in AUTHORED_OVERRIDES, f"手写动作与 bbmodel 动画重名: {name}"
        built[name] = authored[name]
    _remap_animation_bones(built)
    # 睡觉不缩放裙摆、腿平放：裙摆 / 头发 / 尾巴按世界方向反解落下（入库片段渐变、循环片段保持）。
    apply_sleep_drape(geometry, built)
    # 待机状态留给控制器播放「戴眼罩入睡 → 熟睡呼吸」，主状态动画 idle 置空；
    # 其余 walk/run/jump/fly 仍由 YSM 自动主状态播放。
    main_clips = {
        "idle": {"loop": True, "animation_length": 1.0},
        "walk": deepcopy(built["walk"]),
        "run": deepcopy(built["run"]),
    }
    for action in SWING_ACTIONS:
        main_clips[action] = deepcopy(built[action])
        main_clips[action]["loop"] = False
    for loop_action in LOOP_ACTIONS:
        main_clips[loop_action] = deepcopy(built[loop_action])
        main_clips[loop_action]["loop"] = True
    main_clips["empty"] = {"loop": True, "animation_length": 1.0}
    main_clips["sleep_intro_anim"] = deepcopy(built["sleep_in"])
    main_clips["sleep_intro_anim"]["loop"] = False
    main_clips["sleep_breath_loop"] = deepcopy(built["sleep_breath"])
    main_clips["sleep_breath_loop"]["loop"] = True
    # 直接深拷贝 YSM 内置默认模型的持枪 / 持枪奔跑动作（内容不变），
    # 控制器只能引用 main 动画文件里的片段名。
    tac_template_doc = json.loads(TAC_TEMPLATE.read_text(encoding="utf-8"))
    az_hold = deepcopy(tac_template_doc["animations"]["tac:hold:rifle"])
    az_hold["loop"] = True
    az_hold.setdefault("animation_length", 0.0417)
    az_run = deepcopy(tac_template_doc["animations"]["tac:run:rifle"])
    az_run["loop"] = True
    main_clips["az_gun_hold"] = az_hold
    main_clips["az_gun_run"] = az_run
    for name in ("az_gun_hold", "az_gun_run"):
        main_clips[name].setdefault("bones", {})[OFFHAND_ANCHOR_BONE] = {"scale": [0.0, 0.0, 0.0]}
    apply_run_legs(main_clips)
    apply_skirt_wind(main_clips)
    # 耳朵时不时抖一下：所有主片段都带（idle / empty 是空片段，由控制器播放睡觉动作）
    apply_ear_twitch(main_clips)
    # 轮盘播放期间不套用待机睡觉 / 持枪姿势：控制器状态动画挂桥接骨骼（v.awake / v.wheel）
    apply_awake_bridge(main_clips)
    # 轮盘只认 extraN 这个名字：8 段画师动作按槽位改名放进 extra.animation.json
    extra_clips = {
        clip_name: deepcopy(built[name])
        for clip_name, name in zip(WHEEL_CLIP_NAMES, WHEEL_ANIMATIONS)
    }
    validate_wheel_clips(extra_clips)
    main_anims = {"format_version": "1.8.0", "animations": main_clips}
    extra_anims = {"format_version": "1.8.0", "animations": extra_clips}
    validate_keyframes({**main_clips, **extra_clips})
    controller = build_swing_controller()
    validate_controller(controller, set(main_clips), set(tac_template_doc["animations"]))

    scale_peak = whale_scale_peak(built)
    assert scale_peak <= WHALE_SCALE_PEAK, \
        f"迷你蓝鲸缩放峰值 {scale_peak:.2f} 超过 {WHALE_SCALE_PEAK}，需同步调整厚度"
    assert WHALE_THICKNESS * scale_peak <= WHALE_PEAK_THICKNESS, \
        f"迷你蓝鲸放大后厚度 {WHALE_THICKNESS * scale_peak:.2f}u 超过 {WHALE_PEAK_THICKNESS}u"

    cubes = validate(geometry, built, stats)
    validate_skirt_clearance(geometry, main_clips)
    validate_sleep_pose(geometry, built)
    validate_ear_twitch(main_clips)
    assert cubes == stats["cubes"] + stats["mesh_cubes"], "方块统计不一致"
    arm_geometry = build_arm_geometry(geometry)
    bone_names = {bone["name"] for bone in geometry["minecraft:geometry"][0]["bones"]}
    assert {"LeftHandLocator", "RightHandLocator"} <= bone_names, \
        "主模型缺少 YSM 手持物定位骨骼"
    arm_doc = json.loads(load_template(ARM_TEMPLATE, ARM_TEMPLATE_EXTRA_BONES,
                                       ARM_TEMPLATE_REQUIRED, bone_names).decode("utf-8"))
    # 原样套用 YSM 内置默认模型的手臂 / 枪械动作（不做任何修改）
    arm_anim_bytes = json.dumps(arm_doc, ensure_ascii=False,
                                separators=(",", ":")).encode("utf-8")
    tac_doc = json.loads(load_template(TAC_TEMPLATE, TAC_TEMPLATE_EXTRA_BONES,
                                       TAC_TEMPLATE_REQUIRED, bone_names).decode("utf-8"))
    # 双手持枪条目隐藏副手物品（空骨缩放 0，不会被副手持有动作覆盖）
    two_handed = hide_offhand_in_two_handed(tac_doc)
    assert OFFHAND_ANCHOR_BONE in bone_names, "主模型缺少副手空骨"
    assert two_handed and all(
        tac_doc["animations"][name]["bones"][OFFHAND_ANCHOR_BONE] == {"scale": [0.0, 0.0, 0.0]}
        for name in two_handed), "双手持枪条目必须隐藏副手物品"
    assert not any(name in two_handed for name in ("tac:hold:pistol", "tac:aim:pistol")), \
        "单手枪械条目不能隐藏副手物品"
    tac_anim_bytes = json.dumps(tac_doc, ensure_ascii=False,
                                separators=(",", ":")).encode("utf-8")
    validate_awake_bridge(main_clips, {"extra": extra_anims, "arm": arm_doc, "tac": tac_doc},
                          controller, bone_names)
    whale_records, other_records = [], []
    whale_faces = []
    for group_name, records in uv_diagnostics.items():
        for element_name, face_index, face_name, dev in records:
            is_whale = "迷你蓝鲸" in group_name or "迷你蓝鲸" in element_name
            is_whale_mesh = element_name in WHALE_MESH_NAMES
            (whale_records if is_whale_mesh else other_records).append(dev)
            if is_whale:
                whale_faces.append((dev, group_name, element_name, face_index, face_name))
    print(f"UV 偏差迷你蓝鲸: {_uv_summary(whale_records)}")
    print(f"UV 偏差其他网格: {_uv_summary(other_records)}")
    whale_uv_max = max(whale_records, default=0.0)
    assert whale_uv_max <= WHALE_UV_LIMIT, \
        f"迷你蓝鲸 UV 偏差过大: {whale_uv_max:.1f}px"
    for dev, group_name, element_name, face_index, face_name in sorted(whale_faces, reverse=True)[:12]:
        print(f"  鲸体高偏差 {dev:.1f}px: {group_name}/{element_name}/{face_index}:{face_name}")

    height_scale = round(TARGET_HEIGHT / height_blocks, 2)
    manifest = build_manifest(extra_clips, height_scale)
    texture = build_atlas(model)

    files = [
        ("ysm.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"),
        ("models/main.json", json.dumps(geometry, ensure_ascii=False, separators=(",", ":"))),
        ("models/arm.json", json.dumps(arm_geometry, ensure_ascii=False, separators=(",", ":"))),
        ("animations/main.animation.json",
         json.dumps(main_anims, ensure_ascii=False, separators=(",", ":"))),
        ("animations/extra.animation.json",
         json.dumps(extra_anims, ensure_ascii=False, separators=(",", ":"))),
        ("animations/arm.animation.json", arm_anim_bytes),
        ("animations/tac.animation.json", tac_anim_bytes),
        ("controller/main.animation_controllers.json",
         json.dumps(controller, ensure_ascii=False, separators=(",", ":"))),
        ("textures/银铃.png", texture),
        ("lang/zh_cn.json", json.dumps({
            f"properties.extra_animation.extra{index}": ANIM_DISPLAY[name]
            for index, name in enumerate(WHEEL_ANIMATIONS)
        }, ensure_ascii=False, indent=2) + "\n"),
        ("lang/en_us.json", json.dumps({
            f"properties.extra_animation.extra{index}": WHEEL_TITLES_EN[name]
            for index, name in enumerate(WHEEL_ANIMATIONS)
        }, ensure_ascii=False, indent=2) + "\n"),
    ]
    archive = build_zip(files)

    print(f"骨骼 {len(geometry['minecraft:geometry'][0]['bones'])}；"
          f"方块 {stats['cubes']} 个普通 + {stats['mesh_cubes']} 个网格烘焙"
          f"（其中迷你蓝鲸 {stats['whale_cubes']} 片厚 {WHALE_THICKNESS}u，缩放峰值 {scale_peak:.2f}×；"
          f"{stats['tri']} 个三角面补成半片平行四边形烘焙"
          f"{'，跳过 %d 个退化面' % stats['degenerate'] if stats['degenerate'] else ''}）；"
          f"tex1 面 {stats['tex1']}；顶点 UV 偏移 ≤{stats['uv_dev']:.1f}px / "
          f"平行四边形误差 {stats['approx']:.4f} 单位 / 角点残差 {stats['fit']:.4f} 单位")
    print(f"模型高 {height_blocks:.3f} 格 → height_scale {height_scale}；"
          f"图集 {ATLAS_W}x{ATLAS_H}；自动 walk/run/jump/fly（待机睡眠 sleep_in→sleep_breath）；"
          f"挥动 slash(内置)/mine/chop/gather；持枪 tac:hold/tac:run:rifle（直接套用内置）；"
          f"轮盘 {len(extra_clips)} 段；"
          f"arm/tac 默认动作 {len(json.loads(arm_anim_bytes)['animations'])}/"
          f"{len(json.loads(tac_anim_bytes)['animations'])} 段")

    lang_dir = PACK_DIR / "lang"
    outputs = ((MANIFEST_OUT, files[0][1]), (MODEL_OUT, files[1][1]),
               (ARM_MODEL_OUT, files[2][1]), (ANIM_MAIN_OUT, files[3][1]),
               (ANIM_EXTRA_OUT, files[4][1]), (ARM_ANIM_OUT, files[5][1]),
               (TAC_ANIM_OUT, files[6][1]), (CONTROLLER_OUT, files[7][1]),
               (TEXTURE_OUT, files[8][1]),
               (lang_dir / "zh_cn.json", files[9][1]),
               (lang_dir / "en_us.json", files[10][1]),
               (ZIP_PATH, archive))
    if check:
        failures = []
        for path, expected in outputs:
            if not path.is_file():
                failures.append(f"{path.relative_to(ROOT)} 缺失")
                continue
            if isinstance(expected, str):
                # write_text 在 Windows 会把 \n 写成 \r\n，按文本读回来再比
                if path.read_text(encoding="utf-8") != expected:
                    failures.append(f"{path.relative_to(ROOT)} 与 bbmodel 不一致")
            elif path.read_bytes() != expected:
                failures.append(f"{path.relative_to(ROOT)} 与 bbmodel 不一致")
        if failures:
            print("--check 失败：" + "；".join(failures))
            return 1
        print("--check 通过（未写入）")
        return 0

    for path, expected in outputs:
        write_or_backup(path, expected, binary=isinstance(expected, bytes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
