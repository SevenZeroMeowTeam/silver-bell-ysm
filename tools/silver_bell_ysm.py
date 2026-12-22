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
    小憩、看书、鲸鱼、舞蹈等）；
  * arm.animation.json：YSM 内置默认模型（CC0）的手持条件动作（hold / use /
    swing 主手与副手，含各物品分类与 $命名空间:物品 精确匹配），第一人称手臂与
    第三人称主模型共用；只依赖 YSM 标准骨骼名，原样放入包内；
  * tac.animation.json：同一来源的 TaCZ / Superb Warfare 第三人称枪械动作
    （tac:hold / aim / reload / run / climb / melee 等），由 YSM 2.6.5 在检测到
    这两个模组时自动驱动；双手持枪（步枪 / 火箭筒 / 转管机枪等）的条目额外把
    LeftItemAnchor 缩放到 0，隐藏副手单手拿的物品。

坐标约定：引擎实际使用的旋转是 JSON 值取反（(-x, -y, -z)，相当于转置旋转）。
本文件里所有离线几何推算（裙摆净空、睡觉收腿）都按 ENGINE_SIGN 换算；手写的
外张角 / 屈膝角都先写成「引擎有效角度」，再取反写进 JSON。

裙摆与手持物：钟形裙很宽，手臂自然下垂时手正好贴在裙腰表面，任何手持物都会从裙摆
侧面穿出来。主模型在 Left/RightArm 上方各插一层只存在于主模型的空骨 LeftArmRest /
RightArmRest，让第三人称手臂总共外张 30°（ARM_REST_TOTAL_DEG），手离开裙腰。
  * 走路 / 跑步 / 手写挥动（mine、chop、gather、jump、fly）保持外张——手里是没有持有
    姿态的物品（方块等）时也不会蹭到裙摆；
  * 入睡、轮盘等 bbmodel 原动作把外张回收到原作者的 11°，保持原姿态；
  * arm / tac 模板里动了上臂的片段把外张回收成 YSM 默认模型的 18°（模板按它设计，
    双手持枪等姿态原样成立），没动的手臂保持外张。
回收通道只写在这两个空骨上：第一人称手臂模型（arm.json）没有它们，同一份 arm / tac
动画在第一人称里不受影响。只外张、不前抬——前抬会让模板姿态整体歪掉。
睡觉不再缩放裙摆：bbmodel 原睡姿是仰躺、腿伸直，小腿会从裙摆开口伸出去，这里在
躺下阶段叠加屈膝把小腿收回裙内（apply_sleep_legs）。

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
    "run": (5.5, 2, 16),
    "jump": (6.5, 2, 16),
    "fly": (6.5, 2, 16),
}
SKIRT_PANELS = tuple(f"裙摆随动_{index:02d}" for index in range(16))
# 引擎实际旋转 = JSON 值取反（(-x, -y, -z)，等价于转置 / 逆旋转）。离线几何推算必须按
# 这个约定算，否则裙摆外张方向、膝盖弯曲方向、手臂抬起方向全都会反。
ENGINE_SIGN = (-1.0, -1.0, -1.0)
# 裙摆面板静止外张角（引擎有效角度）：让钟形裙更蓬松，配合风摆不再显得僵硬。
SKIRT_FLARE_DEG = 10.0
# 裙摆面板横向加宽比例：外张之后相邻面板在裙脚会漏缝，加宽一点让它们重新搭接。
PANEL_WIDTH_SCALE = 1.12
SLEEP_LYING_CLIPS = ("sleep_in", "sleep_breath", "idle_nap")
# 熟睡（仰躺）时收腿：裙摆不缩放，靠弯膝盖把小腿收进钟形裙里（引擎有效角度）。
# 98° 屈膝 + 脚背前伸时，整个呼吸循环里腿离裙摆外壳最近 1.7u（离线按引擎约定推算）。
SLEEP_LEG_KNEE_DEG = 98.0
SLEEP_LEG_FOOT_DEG = -30.0
# 收腿时机：Root 完全下沉前 0.5s 开始、下沉后 SLEEP_LEG_RAMP_SECONDS 结束；
# 身体基本躺平后再屈膝，过渡帧里脚不会从裙摆上沿冒出来。
SLEEP_LEG_RAMP_SECONDS = 1.2
# 手臂静止外张：钟形裙很宽，手臂自然下垂时手正贴在裙腰表面。在 Left/RightArm 上方各插一层
# 只存在于主模型的空骨（LeftArmRest / RightArmRest，pivot 同肩关节），第三人称手臂总共外张
# ARM_REST_TOTAL_DEG。只外张、不前抬：YSM 自带默认模型的手臂静止外张 18°、没有前抬，
# arm / tac 模板动作（双手持枪等）都是按它设计的，前抬会让模板姿态整体歪掉。
# 抵消时只改空骨的通道：第一人称手臂模型（arm.json）没有这个骨，同一份 arm / tac 动画在
# 第一人称里不受影响。
ARM_REST_TOTAL_DEG = 30.0
YSM_DEFAULT_ARM_OUTWARD_DEG = 18.0
ARM_REST_BONES = {"LeftArm": "LeftArmRest", "RightArm": "RightArmRest"}
# 保持外张偏移的片段：走跑 / 手写挥动时手里没有持有姿态的物品（方块等）才不会蹭到裙摆。
# 其余 bbmodel 原动作（入睡、轮盘）在 compensate_arm_rest 里抵消偏移，保持原作者的手臂姿态。
ARM_REST_KEEP_CLIPS = ("walk", "run", "mine", "chop", "gather", "jump", "fly")
# 从 tac 模板深拷贝的末日铃兰持枪片段（在 main 动画文件里），按模板规则抵消
AZ_GUN_CLIPS = ("az_gun_hold", "az_gun_run")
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
# 待机睡觉：仅真正站立空闲且没在挥动/轮盘/持枪时触发
SLEEP_IDLE_COND = (
    "ctrl.idle && !ysm.swinging && !ctrl.playing_extra_animation && !(" + GUN_HOLD_COND + ")"
)
SLEEP_WAKE_COND = (
    "!ctrl.idle || ysm.swinging || ctrl.playing_extra_animation || (" + GUN_HOLD_COND + ")"
)
# 睡觉入睡动画时长（秒）；超过后切到熟睡呼吸循环
SLEEP_INTRO_SECONDS = 5.4
# 一次性挥动动作时长（秒），按时间切回默认状态
SWING_SECONDS = {"mine": 0.95, "chop": 0.85, "gather": 0.9}
WHEEL_ANIMATIONS = tuple(
    name for name in ANIM_DISPLAY if name not in {"walk", "run", "mine", "hammer"}
)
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
    """JSON 旋转角 → 引擎实际旋转矩阵（按 ENGINE_SIGN 取反）。"""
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


def _rotation_at(clip, bone, time):
    frames = clip.get("bones", {}).get(bone, {}).get("rotation")
    if not frames:
        return [0.0, 0.0, 0.0]
    parsed = sorted((float(key), entry["vector"]) for key, entry in frames.items())
    if time <= parsed[0][0]:
        return [float(v) for v in parsed[0][1]]
    if time >= parsed[-1][0]:
        return [float(v) for v in parsed[-1][1]]
    for (t0, v0), (t1, v1) in zip(parsed, parsed[1:]):
        if t0 <= time <= t1:
            ratio = 0.0 if t1 == t0 else (time - t0) / (t1 - t0)
            return [float(v0[i]) + (float(v1[i]) - float(v0[i])) * ratio
                    for i in range(3)]
    return [float(v) for v in parsed[-1][1]]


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
    frames = clip.get("bones", {}).get(bone, {}).get("rotation")
    if not frames:
        return [0.0, 0.0, 0.0]
    parsed = sorted((float(key), entry["vector"] if isinstance(entry, dict)
                     and "vector" in entry else entry)
                    for key, entry in frames.items())
    if time <= parsed[0][0]:
        return [float(v) for v in parsed[0][1]]
    if time >= parsed[-1][0]:
        return [float(v) for v in parsed[-1][1]]
    for (t0, v0), (t1, v1) in zip(parsed, parsed[1:]):
        if t0 <= time <= t1:
            ratio = 0.0 if t1 == t0 else (time - t0) / (t1 - t0)
            return [float(v0[i]) + (float(v1[i]) - float(v0[i])) * ratio
                    for i in range(3)]
    return [float(v) for v in parsed[-1][1]]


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


def apply_arm_rest(geometry):
    """在 Left/RightArm 上方插入外张空骨，第三人称手臂总共外张 ARM_REST_TOTAL_DEG。

    返回 {空骨名: (相对原模型新增的外张角度, JSON 符号)}，供抵消时使用。
    """
    bones = geometry["minecraft:geometry"][0]["bones"]
    by_name = {bone["name"]: bone for bone in bones}
    deltas = {}
    for arm_name, rest_name in ARM_REST_BONES.items():
        arm = by_name[arm_name]
        assert rest_name not in by_name, f"外张空骨 {rest_name} 重名"
        rotation = arm.get("rotation", (0.0, 0.0, 0.0))
        assert float(rotation[0]) == 0.0 and float(rotation[1]) == 0.0, \
            f"{arm_name} 的静止旋转应只绕 Z 轴，否则外张不能单独叠加"
        direction = -1.0 if float(rotation[2]) < 0.0 else 1.0     # JSON 里负值 = 向外（左臂）
        delta = fnum(ARM_REST_TOTAL_DEG - abs(float(rotation[2])))
        assert delta > 0.0, f"{arm_name} 原外张角已超过 {ARM_REST_TOTAL_DEG}"
        bones.append({"name": rest_name, "parent": arm["parent"], "pivot": list(arm["pivot"]),
                      "rotation": [0.0, 0.0, fnum(direction * delta)]})
        arm["parent"] = rest_name
        deltas[rest_name] = (delta, direction)
    assert len({delta for delta, _ in deltas.values()}) == 1, "左右臂原外张角不对称"
    return deltas


def _arm_rest_channel(deltas, rest_name, cancel):
    """外张空骨的回收通道：JSON 值与静止偏移相反。"""
    _, direction = deltas[rest_name]
    return {"rotation": [0.0, 0.0, fnum(-direction * cancel)]}


def compensate_arm_rest(clips, names, deltas, cancel):
    """在这些 bbmodel 片段里把手臂外张空骨往回收 cancel（两侧都回收），保持原作者的手臂姿态。"""
    for name in names:
        clip = clips.get(name)
        if not clip:
            continue
        bones = clip.setdefault("bones", {})
        for rest_name in ARM_REST_BONES.values():
            bones[rest_name] = _arm_rest_channel(deltas, rest_name, cancel)


def compensate_template_arm_rest(doc, deltas):
    """arm / tac 模板里动了上臂的片段：把外张空骨转回 YSM 默认模型的外张角，模板姿态原样成立。

    只回收片段自己动了上臂的那一侧，没动的手臂保持外张；通道加在只存在于主模型的空骨上，
    第一人称手臂模型会忽略。返回处理过的片段名。
    """
    cancel = ARM_REST_TOTAL_DEG - YSM_DEFAULT_ARM_OUTWARD_DEG
    done = []
    for name, anim in doc["animations"].items():
        bones = anim.setdefault("bones", {})
        touched = False
        for arm_name, rest_name in ARM_REST_BONES.items():
            if arm_name in bones:
                bones[rest_name] = _arm_rest_channel(deltas, rest_name, cancel)
                touched = True
        if touched:
            done.append(name)
    return done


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


def validate_arm_rest(bones_by_name, deltas, docs):
    """外张空骨结构正确，且模板里动了上臂的片段都带了对应的回收通道。"""
    for arm_name, rest_name in ARM_REST_BONES.items():
        arm, rest = bones_by_name[arm_name], bones_by_name[rest_name]
        assert arm["parent"] == rest_name and rest["pivot"] == arm["pivot"], \
            f"{rest_name} 必须是 {arm_name} 的父骨骼且 pivot 相同"
        delta, direction = deltas[rest_name]
        assert float(rest["rotation"][2]) == fnum(direction * delta)
    for doc in docs:
        for name, anim in doc["animations"].items():
            bones = anim.get("bones", {})
            for arm_name, rest_name in ARM_REST_BONES.items():
                assert (arm_name in bones) == (rest_name in bones), \
                    f"{name} 动了 {arm_name} 却没有回收 {rest_name} 的外张（或相反）"


def validate_built_arm_rest(*clip_docs):
    """main / extra 片段：保持外张的片段不带回收通道，其余片段两侧都回收。"""
    for clips in clip_docs:
        for name, clip in clips.items():
            bones = clip.get("bones", {})
            rest_bones = {rest_name for rest_name in ARM_REST_BONES.values() if rest_name in bones}
            if name in ARM_REST_KEEP_CLIPS or name in ("idle", "empty"):
                assert not rest_bones, f"{name} 应保持手臂外张"
            else:
                assert rest_bones == set(ARM_REST_BONES.values()), \
                    f"{name} 必须两侧都回收手臂外张"


def _bend_bone_x(clip, bone, degrees, ramp=None):
    """给骨骼 rotation 通道的 X 分量叠加 degrees（已是 JSON 值）。

    ramp=None：所有关键帧常量叠加；ramp=(t_start, t_end)：从 t_start 的 0 线性渐变到
    t_end 的全量，之后保持全量，并保证这两个时刻有关键帧。
    """
    channels = clip.setdefault("bones", {}).setdefault(bone, {})
    rotation = channels.get("rotation")
    if rotation is None:
        channels["rotation"] = [fnum(degrees), 0.0, 0.0]
        return
    if isinstance(rotation, list):
        rotation[0] = fnum(float(rotation[0]) + degrees)
        return
    assert isinstance(rotation, dict), f"{bone} rotation 通道格式异常"
    if ramp is None:
        for entry in rotation.values():
            entry["vector"][0] = fnum(float(entry["vector"][0]) + degrees)
        return
    t_start, t_end = ramp
    for time in (t_start, t_end):
        if not any(abs(float(key) - time) < 1e-6 for key in rotation):
            value = _sample_rotation({"bones": {bone: {"rotation": rotation}}}, bone, time)
            easing = next(iter(rotation.values())).get("easing", "catmullrom")
            rotation[time_key(time)] = {"vector": [fnum(v) for v in value], "easing": easing}
    span = max(1e-6, t_end - t_start)
    for key, entry in rotation.items():
        time = float(key)
        if time <= t_start:
            continue
        weight = min(1.0, (time - t_start) / span)
        entry["vector"][0] = fnum(float(entry["vector"][0]) + degrees * weight)


def apply_sleep_legs(animations):
    """熟睡时不缩放裙摆，改为弯膝盖把小腿收回裙内。

    bbmodel 原睡姿是仰躺、双腿伸直，并给裙摆叠了 0.5 倍压扁；小腿会从裙摆开口伸出去。
    这里去掉裙摆 / 裙侧垂链的缩放通道，在 Root 完全下沉前的一小段里给大腿 / 小腿叠加
    前抬与屈膝（引擎有效角度取反写入 JSON），让脚留在裙里。
    """
    for name in SLEEP_LYING_CLIPS:
        clip = animations.get(name)
        if not clip:
            continue
        for bone in ("skirt", "裙侧垂链"):
            clip.get("bones", {}).get(bone, {}).pop("scale", None)
        if clip.get("loop"):
            # 熟睡呼吸循环一进来就是躺好的姿势：全程保持屈膝，不做渐变
            ramp = None
        else:
            pos = clip.get("bones", {}).get("Root", {}).get("position")
            sunk = [float(key) for key, entry in pos.items()
                    if float(entry["vector"][1]) <= -14.0] if isinstance(pos, dict) else []
            assert sunk, f"{name} 没有 Root 完全下沉的关键帧"
            ramp = (min(sunk) - 0.5, min(sunk) + SLEEP_LEG_RAMP_SECONDS)
        for side in ("Left", "Right"):
            _bend_bone_x(clip, f"{side}LowerLeg", fnum(-SLEEP_LEG_KNEE_DEG), ramp)
            _bend_bone_x(clip, f"{side}Foot", fnum(-SLEEP_LEG_FOOT_DEG), ramp)
        if ramp is None:
            for side in ("Left", "Right"):
                vectors = [entry["vector"] for entry in clip["bones"][f"{side}LowerLeg"]["rotation"].values()] \
                    if isinstance(clip["bones"][f"{side}LowerLeg"]["rotation"], dict) \
                    else [clip["bones"][f"{side}LowerLeg"]["rotation"]]
                assert all(float(v[0]) <= -SLEEP_LEG_KNEE_DEG + 15.0 for v in vectors), \
                    f"{name} 熟睡循环必须全程屈膝 {SLEEP_LEG_KNEE_DEG}°"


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


def build_swing_controller():
    return {
        "format_version": "1.19.0",
        "animation_controllers": {
            "player.post_swing": {
                "states": {
                    "default": {
                        "animations": ["empty"],
                        "transitions": [
                            {"az_run": f"({AZ_GUN_COND}) && q.is_sprinting"},
                            {"az_hold": AZ_GUN_COND},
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
                            {"default": f"!({AZ_GUN_COND})"},
                            {"az_hold": f"!({AZ_GUN_COND}) || !q.is_sprinting"},
                        ],
                        "blend_transition": 0.15,
                    },
                    "az_hold": {
                        "animations": ["az_gun_hold"],
                        "transitions": [{"default": f"!({AZ_GUN_COND})"}],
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
                f"extra{index}": name for index, name in enumerate(WHEEL_ANIMATIONS)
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
    arm_rest = apply_arm_rest(geometry)
    move_hand_cubes_to_hands(geometry)
    full_cancel = next(iter(arm_rest.values()))[0]

    built = build_animations(model)["animations"]
    authored = load_authored_actions(ACTIONS_PATH)
    assert set(authored) == set(AUTHORED_ACTIONS), \
        f"手写动作集合不匹配: {sorted(authored)}"
    for name in authored:
        if name in built:
            assert name in AUTHORED_OVERRIDES, f"手写动作与 bbmodel 动画重名: {name}"
        built[name] = authored[name]
    _remap_animation_bones(built)
    # 熟睡收腿（裙摆不缩放）；走跑 / 手写挥动保持手臂外张，其余 bbmodel 动作回收外张，保持原姿态。
    apply_sleep_legs(built)
    compensate_arm_rest(built, [name for name in built if name not in ARM_REST_KEEP_CLIPS],
                        arm_rest, full_cancel)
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
    # 与 TaCZ 模板一致：回收外张到 YSM 默认模型的角度，持枪姿态原样成立
    compensate_arm_rest(main_clips, AZ_GUN_CLIPS, arm_rest,
                        ARM_REST_TOTAL_DEG - YSM_DEFAULT_ARM_OUTWARD_DEG)
    apply_run_legs(main_clips)
    apply_skirt_wind(main_clips)
    extra_clips = {
        name: deepcopy(built[name])
        for name in WHEEL_ANIMATIONS
    }
    main_anims = {"format_version": "1.8.0", "animations": main_clips}
    extra_anims = {"format_version": "1.8.0", "animations": extra_clips}
    validate_keyframes({**main_clips, **extra_clips})
    validate_built_arm_rest(main_clips, extra_clips)
    controller = build_swing_controller()
    validate_controller(controller, set(main_clips), set(tac_template_doc["animations"]))

    scale_peak = whale_scale_peak(built)
    assert scale_peak <= WHALE_SCALE_PEAK, \
        f"迷你蓝鲸缩放峰值 {scale_peak:.2f} 超过 {WHALE_SCALE_PEAK}，需同步调整厚度"
    assert WHALE_THICKNESS * scale_peak <= WHALE_PEAK_THICKNESS, \
        f"迷你蓝鲸放大后厚度 {WHALE_THICKNESS * scale_peak:.2f}u 超过 {WHALE_PEAK_THICKNESS}u"

    cubes = validate(geometry, built, stats)
    validate_skirt_clearance(geometry, main_clips)
    assert cubes == stats["cubes"] + stats["mesh_cubes"], "方块统计不一致"
    arm_geometry = build_arm_geometry(geometry)
    bone_names = {bone["name"] for bone in geometry["minecraft:geometry"][0]["bones"]}
    assert {"LeftHandLocator", "RightHandLocator"} <= bone_names, \
        "主模型缺少 YSM 手持物定位骨骼"
    arm_doc = json.loads(load_template(ARM_TEMPLATE, ARM_TEMPLATE_EXTRA_BONES,
                                       ARM_TEMPLATE_REQUIRED, bone_names).decode("utf-8"))
    # 原样套用 YSM 内置默认模型的手臂 / 枪械动作：动了上臂的片段回收外张，姿态与默认模型一致
    compensate_template_arm_rest(arm_doc, arm_rest)
    validate_arm_rest({bone["name"]: bone for bone in geometry["minecraft:geometry"][0]["bones"]},
                      arm_rest, (arm_doc,))
    arm_anim_bytes = json.dumps(arm_doc, ensure_ascii=False,
                                separators=(",", ":")).encode("utf-8")
    tac_doc = json.loads(load_template(TAC_TEMPLATE, TAC_TEMPLATE_EXTRA_BONES,
                                       TAC_TEMPLATE_REQUIRED, bone_names).decode("utf-8"))
    compensate_template_arm_rest(tac_doc, arm_rest)
    # 双手持枪条目隐藏副手物品（空骨缩放 0，不会被副手持有动作覆盖）
    two_handed = hide_offhand_in_two_handed(tac_doc)
    assert OFFHAND_ANCHOR_BONE in bone_names, "主模型缺少副手空骨"
    assert two_handed and all(
        tac_doc["animations"][name]["bones"][OFFHAND_ANCHOR_BONE] == {"scale": [0.0, 0.0, 0.0]}
        for name in two_handed), "双手持枪条目必须隐藏副手物品"
    assert not any(name in two_handed for name in ("tac:hold:pistol", "tac:aim:pistol")), \
        "单手枪械条目不能隐藏副手物品"
    validate_arm_rest({bone["name"]: bone for bone in geometry["minecraft:geometry"][0]["bones"]},
                      arm_rest, (tac_doc,))
    tac_anim_bytes = json.dumps(tac_doc, ensure_ascii=False,
                                separators=(",", ":")).encode("utf-8")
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
            f"properties.extra_animation.extra{index}": name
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
