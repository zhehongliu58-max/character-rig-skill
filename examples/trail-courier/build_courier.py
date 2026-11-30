"""Build the original Trail Courier rig and its in-place motion clips."""

import math
import sys
from pathlib import Path


DEMO = Path(__file__).resolve().parent
sys.path.insert(0, str(DEMO.parents[1] / "character-rig" / "scripts"))
from build_rig import build, read_json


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


def foot_cycle(phase, span):
    phase %= 1
    if phase < .60:
        return span * (1 - 2 * phase / .60), 0, 0
    swing = (phase - .60) / .40
    ease = swing * swing * (3 - 2 * swing)
    return span * (2 * ease - 1), -94 * math.sin(math.pi * swing), 13 * math.sin(2 * math.pi * swing)


def set_leg(angles, bones, side, pelvis_y, x, height, rock):
    thigh, shin, boot = (f"{side}_{piece}" for piece in ("thigh", "shin", "boot"))
    hip_x, hip_y = bones[thigh]["start"]
    floor_y = {"near": 1070, "far": 1057}[side]
    angles[thigh], angles[shin] = ik_angles((hip_x, hip_y + pelvis_y), (hip_x + x, floor_y + height),
                                          bone_length(bones[thigh]), bone_length(bones[shin]))
    level_correction = {"near": 11, "far": -3}[side]
    angles[boot] = bone_angle(bones[boot]) + level_correction + rock


def motion_pose(name, phase, bones, base):
    angles = base.copy()
    stride = math.cos(2 * math.pi * phase)
    breathing = math.sin(2 * math.pi * phase)
    if name == "walk":
        pelvis_y = -49 + 7 * math.cos(4 * math.pi * phase)
        near_foot = foot_cycle(phase, 122)
        far_foot = foot_cycle(phase + .5, 108)
        upper_arm = {"near": 96 + 35 * stride, "far": 92 - 35 * stride}
        forearm = {"near": 78 + 42 * stride, "far": 74 - 41 * stride}
        head = 4 * breathing
    else:
        reach = math.sin(math.pi * phase) ** 2 if name == "joint_test" else 0
        pelvis_y = -58 + 3 * breathing + 9 * reach
        near_foot = (78 + 110 * reach, -124 * reach, -11 * reach)
        far_foot = (-72, 0, 0)
        upper_arm = {"near": 100 - 33 * reach + 2 * breathing, "far": 82 + 20 * reach}
        forearm = {"near": 89 - 93 * reach + 2 * breathing, "far": 71 + 10 * reach}
        head = 2 * breathing - 6 * reach
    angles["head"] = head
    for side, targets in (("near", near_foot), ("far", far_foot)):
        set_leg(angles, bones, side, pelvis_y, *targets)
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
