"""Build the original Trail Courier rig and its in-place motion clips."""

import math
import sys
from pathlib import Path


DEMO = Path(__file__).resolve().parent
sys.path.insert(0, str(DEMO.parents[1] / "character-rig" / "scripts"))
from build_rig import build, read_json


GROUND = 1253
SOLE_POINTS = {
    "near": [(822, 1254), (872, 1251), (918, 1241), (968, 1227), (1023, 1204)],
    "far": [(174, 1231), (227, 1243), (270, 1248), (320, 1252), (375, 1250)],
}
BOOT_LEVEL = {"near": 14, "far": -5}


def bone_angle(item):
    x, y = item["start"]
    end_x, end_y = item.get("end", (x + 1, y))
    return math.degrees(math.atan2(end_y - y, end_x - x))


def bone_length(item):
    return math.dist(item["start"], item["end"])


def ik_angles(hip, target, upper, lower):
    dx, dy = target[0] - hip[0], target[1] - hip[1]
    bearing = math.atan2(dy, dx)
    distance = min(upper + lower - 0.5, max(abs(upper - lower) + 0.5, math.hypot(dx, dy)))
    bend = math.acos(max(-1, min(1, (upper * upper + distance * distance - lower * lower) /
                                (2 * upper * distance))))
    first = bearing - bend
    second = math.atan2(distance * math.sin(bearing) - upper * math.sin(first),
                        distance * math.cos(bearing) - upper * math.cos(first))
    return math.degrees(first), math.degrees(second)


def smoothstep(amount):
    amount = max(0, min(1, amount))
    return amount * amount * (3 - 2 * amount)


def sole_position(bones, side, x, pitch):
    pivot_x, pivot_y = bones[f"{side}_boot"]["start"]
    angle = math.radians(BOOT_LEVEL[side] + pitch)
    c, s = math.cos(angle), math.sin(angle)
    sole = [(px - pivot_x, py - pivot_y) for px, py in SOLE_POINTS[side]]
    bottom = max(px * s + py * c for px, py in sole)
    # Roll about the heel on landing and about the toe on push-off.
    contact_x, contact_y = sole[0 if pitch < 0 else -1]
    flat = math.radians(BOOT_LEVEL[side])
    flat_x = contact_x * math.cos(flat) - contact_y * math.sin(flat)
    rolled_x = contact_x * c - contact_y * s
    heel, toe = sole[0], sole[-1]
    center_x = ((heel[0] + toe[0]) * math.cos(flat) - (heel[1] + toe[1]) * math.sin(flat)) / 2
    centerline = bones["pelvis"]["start"][0] + 36
    return centerline + x - center_x + flat_x - rolled_x, GROUND - bottom, pitch


def foot_cycle(bones, side, phase):
    phase %= 1
    support = .61
    half_step = 159
    heel_pitch = -12
    toe_pitch = 20
    if phase < support:
        stance = phase / support
        landing = 1 - smoothstep(stance / .19)
        push_off = smoothstep((stance - .66) / .34)
        pitch = heel_pitch * landing + toe_pitch * push_off
        return sole_position(bones, side, half_step * (1 - 2 * stance), pitch)

    swing = (phase - support) / (1 - support)
    start = sole_position(bones, side, -half_step, toe_pitch)
    end = sole_position(bones, side, half_step, heel_pitch)
    progress = smoothstep(swing)
    x = start[0] + progress * (end[0] - start[0])
    y = start[1] + progress * (end[1] - start[1]) - 76 * math.sin(math.pi * swing) ** 2
    pitch = toe_pitch + smoothstep(swing / .83) * (heel_pitch - toe_pitch)
    return x, y, pitch


def fit_pelvis(bones, feet, preferred, reserve):
    minimum_y = preferred
    for side, (x, y, _) in feet.items():
        thigh = bones[f"{side}_thigh"]
        hip_x, hip_y = thigh["start"]
        reach = bone_length(thigh) + bone_length(bones[f"{side}_shin"]) - reserve
        clearance = math.sqrt(max(0, reach**2 - (x - hip_x)**2))
        minimum_y = max(minimum_y, y - hip_y - clearance)
    return minimum_y


def set_leg(angles, bones, side, pelvis_y, target):
    thigh, shin, boot = (f"{side}_{piece}" for piece in ("thigh", "shin", "boot"))
    hip_x, hip_y = bones[thigh]["start"]
    x, y, pitch = target
    angles[thigh], angles[shin] = ik_angles((hip_x, hip_y + pelvis_y), (x, y),
                                          bone_length(bones[thigh]), bone_length(bones[shin]))
    angles[boot] = bone_angle(bones[boot]) + BOOT_LEVEL[side] + pitch


def motion_pose(name, phase, bones, base):
    angles = base.copy()
    stride = math.cos(2 * math.pi * phase)
    breathing = math.sin(2 * math.pi * phase)
    if name == "walk":
        feet = {"near": foot_cycle(bones, "near", phase),
                "far": foot_cycle(bones, "far", phase + .5)}
        pelvis_y = fit_pelvis(bones, feet, -87 + 8 * math.cos(4 * math.pi * phase), reserve=5)
        upper_arm = {"near": 96 + 35 * stride, "far": 92 - 35 * stride}
        forearm = {"near": 78 + 42 * stride, "far": 74 - 41 * stride}
        head = 4 * breathing
    else:
        reach = math.sin(math.pi * phase) ** 2 if name == "joint_test" else 0
        near_x, near_y, pitch = sole_position(bones, "near", 65 + 105 * reach, -11 * reach)
        feet = {"near": (near_x, near_y - 128 * reach, pitch),
                "far": sole_position(bones, "far", -55, 0)}
        pelvis_y = fit_pelvis(bones, feet, -78 + 3 * breathing + 6 * reach, reserve=7)
        upper_arm = {"near": 100 - 33 * reach + 2 * breathing, "far": 82 + 20 * reach}
        forearm = {"near": 89 - 93 * reach + 2 * breathing, "far": 71 + 10 * reach}
        head = 2 * breathing - 6 * reach
    angles["head"] = head
    for side, target in feet.items():
        set_leg(angles, bones, side, pelvis_y, target)
        blend, thigh, shin = (f"{side}_{part}" for part in ("knee_blend", "thigh", "shin"))
        angles[blend] = base[blend] + ((angles[thigh] - base[thigh]) + (angles[shin] - base[shin])) / 2
        angles[f"{side}_upper_arm"] = upper_arm[side]
        angles[f"{side}_forearm"] = forearm[side]
        hand = f"{side}_hand"
        angles[hand] = forearm[side] + base[hand] - base[f"{side}_forearm"]
    return angles, pelvis_y


def make_motions(layout):
    bones = {item["name"]: item for item in layout["bones"]}
    base = {name: bone_angle(item) for name, item in bones.items()}
    moving = set(bones) - {"root", "body", "pelvis"}
    durations = {"idle": 2.2, "walk": 1.12, "joint_test": 1.65}
    motions = {}
    for action, duration in durations.items():
        tracks = {name: {"rotate": []} for name in bones if name in moving}
        tracks["pelvis"] = {"translate": []}
        frames = 32
        for index in range(frames + 1):
            # The final sample repeats the first pose exactly for a seamless loop.
            phase = 0 if index == frames else index / frames
            time = round(duration * index / frames, 6)
            pose, pelvis = motion_pose(action, phase, bones, base)
            tracks["pelvis"]["translate"].append({"time": time, "x": 0, "y": round(-pelvis, 4)})
            for name in tracks.keys() - {"pelvis"}:
                parent = bones[name]["parent"]
                delta = (base[name] - pose[name]) - (base[parent] - pose[parent])
                tracks[name]["rotate"].append({"time": time, "value": round(delta, 4)})
        motions[action] = {"bones": tracks}
    return motions


if __name__ == "__main__":
    layout_path = DEMO / "layout.json"
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEMO / "result"
    build(layout_path, target, animations=make_motions(read_json(layout_path)))
