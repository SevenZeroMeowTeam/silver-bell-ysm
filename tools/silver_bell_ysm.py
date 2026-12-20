"""silver_bell.bbmodel → Yes Steve Model 模型包（不写入模组）

产物放在 art/ysm/silver_bell/，与 mod 的 geo/animation 资源互不影响，也
不会进 jar。YSM（Yes Steve Model）只渲染 Bedrock 几何里的 cubes，bbmodel 的
mesh 元素（脸片、眼片、迷你蓝鲸、服装）在 YSM 里会整体消失，所以这里把
8784 个网格四边形烘焙成「两面薄方块」：

  * 四边形取一个循环起点，让四个 UV 尽量落在轴对齐矩形的四个角上；
  * 四边形 → 局部盒：X 轴 = q1-q0、Y 轴 = q0-q3、Z 轴 = X×Y（模型里所有
    网格面的绕序法线都是 -Z，即 Z 指向模型内侧），Z 向厚 0.1 单位；
  * 例外是「迷你蓝鲸」：4180 片像素面片，骨骼「迷你蓝鲸 · 总控」在 idle 里会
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
  * main.animation.json：自动播放的 idle / walk / run，以及供 post_swing 控制器
    引用的一次性挥动动作：挖矿 mine（bbmodel 的「采矿 · 银镐」）、砍树 chop 与
    收集 gather（tools/ysm_actions.json 手写关键帧）；
  * extra.animation.json：只通过 YSM 轮盘选择的 8 段动作（浇水、睡眠、零食、
    小憩、看书、鲸鱼、舞蹈等）；
  * arm.animation.json：YSM 内置默认模型（CC0）的手持条件动作（hold / use /
    swing 主手与副手，含各物品分类与 $命名空间:物品 精确匹配），第一人称手臂与
    第三人称主模型共用；只依赖 YSM 标准骨骼名，原样放入包内；
  * tac.animation.json：同一来源的 TaCZ / Superb Warfare 第三人称枪械动作
    （tac:hold / aim / reload / run / climb / melee 等），由 YSM 2.6.5 在检测到
    这两个模组时自动驱动。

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
AUTO_ANIMATION_ORDER = ("idle_whale", "walk", "run")
# 控制器驱动的三类一次性挥动动作：挖矿 / 砍树 / 收集（挥剑交给 YSM 内置 swing:sword）
SWING_ACTIONS = ("mine", "chop", "gather")
AUTHORED_ACTIONS = ("chop", "gather")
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
    要求每个通道从 0 秒到片尾都是全零，保证控制器进出状态时平滑接回待机/手持姿态。
    """
    document = json.loads(path.read_text(encoding="utf-8"))
    clips = {}
    for name, clip in document.items():
        assert name not in clips, f"手写动作重名: {name}"
        length = float(clip["length"])
        assert length > 0, f"{name} 时长非法"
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
        clips[name] = {"loop": False, "animation_length": fnum(length), "bones": bones}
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
                            {"mine": MINE_SWING_CONDITION},
                            {"chop": CHOP_SWING_CONDITION},
                            {"gather": GATHER_SWING_CONDITION},
                        ],
                    },
                    **{
                        action: {
                            "animations": [action],
                            "transitions": [{"default": "q.all_animations_finished"}],
                            "blend_transition": 0.05,
                        }
                        for action in SWING_ACTIONS
                    },
                },
            },
        },
    }


def validate_controller(controller, animation_names):
    controllers = controller["animation_controllers"]
    assert set(controllers) == {"player.post_swing"}, "挥手控制器集合不正确"
    states = controllers["player.post_swing"]["states"]
    assert set(states) == {"default", *SWING_ACTIONS}, "挥手控制器状态不正确"
    for state_name, state in states.items():
        assert set(state.get("animations", [])) <= animation_names, \
            f"{state_name} 控制器引用了未定义的动画"
    for action in SWING_ACTIONS:
        assert states[action]["animations"] == [action], f"{action} 状态必须播放同名动画"
        assert states[action]["transitions"] == [{"default": "q.all_animations_finished"}], \
            f"{action} 状态必须播完回到 default"
    transitions = states["default"].get("transitions", [])
    assert [next(iter(entry)) for entry in transitions] == list(SWING_ACTIONS), \
        "挥动状态顺序必须是 挖矿 → 砍树 → 收集"
    mine_cond = transitions[0]["mine"]
    assert ("#minecraft:pickaxes" in mine_cond
            and ":pickaxe'" in mine_cond
            and "$apocalypse_zombies:copper_pickaxe" in mine_cond), \
        "挖掘状态必须覆盖原版镐子标签、YSM 镐分类和模组铜镐"
    assert "ctrl.swing('mainhand'" in mine_cond, "挖掘状态必须检测主手挥动"
    chop_cond = transitions[1]["chop"]
    assert CHOP_SWING_CONDITION == chop_cond and ":axe'" in chop_cond, \
        "砍树状态必须检测主手斧分类"
    gather_cond = transitions[2]["gather"]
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
            "extra_animation": {name: ANIM_DISPLAY[name] for name in WHEEL_ANIMATIONS},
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

    built = build_animations(model)["animations"]
    authored = load_authored_actions(ACTIONS_PATH)
    assert set(authored) == set(AUTHORED_ACTIONS), \
        f"手写动作集合不匹配: {sorted(authored)}"
    for name in authored:
        assert name not in built, f"手写动作与 bbmodel 动画重名: {name}"
        built[name] = authored[name]
    _remap_animation_bones(built)
    main_clips = {
        "idle": deepcopy(built["idle_whale"]),
        "walk": deepcopy(built["walk"]),
        "run": deepcopy(built["run"]),
    }
    for action in SWING_ACTIONS:
        main_clips[action] = deepcopy(built[action])
        main_clips[action]["loop"] = False
    main_clips["empty"] = {"loop": True, "animation_length": 1.0}
    extra_clips = {
        name: deepcopy(built[name])
        for name in WHEEL_ANIMATIONS
    }
    main_anims = {"format_version": "1.8.0", "animations": main_clips}
    extra_anims = {"format_version": "1.8.0", "animations": extra_clips}
    controller = build_swing_controller()
    validate_controller(controller, set(main_clips))

    uv_diagnostics = {}
    scale_peak = whale_scale_peak(built)
    assert scale_peak <= WHALE_SCALE_PEAK, \
        f"迷你蓝鲸缩放峰值 {scale_peak:.2f} 超过 {WHALE_SCALE_PEAK}，需同步调整厚度"
    assert WHALE_THICKNESS * scale_peak <= WHALE_PEAK_THICKNESS, \
        f"迷你蓝鲸放大后厚度 {WHALE_THICKNESS * scale_peak:.2f}u 超过 {WHALE_PEAK_THICKNESS}u"

    geometry, stats, height_blocks = build_geometry(model, uv_diagnostics)
    restructure_ysm_skeleton(geometry)
    cubes = validate(geometry, built, stats)
    assert cubes == stats["cubes"] + stats["mesh_cubes"], "方块统计不一致"
    arm_geometry = build_arm_geometry(geometry)
    bone_names = {bone["name"] for bone in geometry["minecraft:geometry"][0]["bones"]}
    assert {"LeftHandLocator", "RightHandLocator"} <= bone_names, \
        "主模型缺少 YSM 手持物定位骨骼"
    arm_anim_bytes = load_template(ARM_TEMPLATE, ARM_TEMPLATE_EXTRA_BONES,
                                   ARM_TEMPLATE_REQUIRED, bone_names)
    tac_anim_bytes = load_template(TAC_TEMPLATE, TAC_TEMPLATE_EXTRA_BONES,
                                   TAC_TEMPLATE_REQUIRED, bone_names)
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
          f"图集 {ATLAS_W}x{ATLAS_H}；自动 idle/walk/run；挥动 slash(内置)/mine/chop/gather；"
          f"轮盘 {len(extra_clips)} 段；"
          f"arm/tac 默认动作 {len(json.loads(arm_anim_bytes)['animations'])}/"
          f"{len(json.loads(tac_anim_bytes)['animations'])} 段")

    outputs = ((MANIFEST_OUT, files[0][1]), (MODEL_OUT, files[1][1]),
               (ARM_MODEL_OUT, files[2][1]), (ANIM_MAIN_OUT, files[3][1]),
               (ANIM_EXTRA_OUT, files[4][1]), (ARM_ANIM_OUT, files[5][1]),
               (TAC_ANIM_OUT, files[6][1]), (CONTROLLER_OUT, files[7][1]),
               (TEXTURE_OUT, files[8][1]), (ZIP_PATH, archive))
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
