"""Render contact sheets and GIFs from a Spine runtime capture."""

import argparse
import math
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from build_rig import read_json, warp


def read_art(folder):
    rig = read_json(folder / "skeleton.json")
    attachments = next(skin["attachments"] for skin in rig["skins"] if skin["name"] == "default")
    pictures = {}
    for slot in attachments.values():
        for name, attachment in slot.items():
            if name not in pictures:
                texture = folder / "images" / f"{attachment.get('path', name)}.png"
                with Image.open(texture) as source:
                    pictures[name] = source.convert("RGBA")
    return pictures, attachments


def mesh_pose(sprite, points, region, size):
    """Rasterize the official runtime's mesh vertices with one UV map per frame."""
    width, height = size
    uvs = np.asarray(region["uvs"]).reshape(-1, 2) * [sprite.width, sprite.height] - .5
    map_x = np.full((height, width), -1, np.float32)
    map_y = map_x.copy()
    for triangle in np.asarray(region["triangles"]).reshape(-1, 3):
        dest = points[triangle]
        low = np.maximum(np.floor(dest.min(axis=0)).astype(int), [0, 0])
        high = np.minimum(np.ceil(dest.max(axis=0)).astype(int) + 1, [width, height])
        left, top = low
        right, bottom = high
        if right <= left or bottom <= top:
            continue
        matrix = np.column_stack((dest[1] - dest[0], dest[2] - dest[0]))
        if abs(np.linalg.det(matrix)) < 1e-5:
            continue
        source = uvs[triangle]
        mapping = np.column_stack((source[1] - source[0], source[2] - source[0])) @ np.linalg.inv(matrix)
        y, x = np.ogrid[top:bottom, left:right]
        pixels = np.zeros((bottom - top, right - left), np.uint8)
        cv2.fillConvexPoly(pixels, np.int32(np.rint((dest - low - .5) * 16)), 1, shift=4)
        inside = pixels.astype(bool)
        x = x + .5 - dest[0, 0]
        y = y + .5 - dest[0, 1]
        map_x[top:bottom, left:right][inside] = (source[0, 0] + x * mapping[0, 0] + y * mapping[0, 1])[inside]
        map_y[top:bottom, left:right][inside] = (source[0, 1] + x * mapping[1, 0] + y * mapping[1, 1])[inside]
    samples = cv2.remap(np.asarray(sprite.convert("RGBa")), map_x, map_y, cv2.INTER_LINEAR)
    return Image.frombytes("RGBa", size, samples.tobytes()).convert("RGBA")


def draw_frame(backdrop, frame, pictures, attachments, origin, scale):
    flip = np.diag([scale, -scale])
    for slot, sprite in frame.items():
        name = sprite["attachment"]
        texture = pictures[name]
        region = attachments[slot][name]
        xy = np.asarray(sprite["points"]).reshape(-1, 2)
        if region["type"] == "mesh":
            posed = mesh_pose(texture, xy @ flip + origin, region, backdrop.size)
        else:
            bottom_left, top_left, top_right, _ = xy
            basis = np.column_stack(((top_right - top_left) / texture.width,
                                    (bottom_left - top_left) / texture.height))
            posed = warp(texture, backdrop.size, flip @ basis, origin + flip @ top_left)
        backdrop.alpha_composite(posed)
    return backdrop.convert("RGB")


def check_mesh_winding(capture, pictures, attachments):
    for slot, choices in attachments.items():
        for name, region in choices.items():
            if region["type"] != "mesh":
                continue
            texture = pictures[name]
            triangles = np.asarray(region["triangles"]).reshape(-1, 3)
            uvs = np.asarray(region["uvs"]).reshape(-1, 2)[triangles]
            centers = (uvs.mean(axis=1) * [texture.width - 1, texture.height - 1]).astype(int)
            painted = np.asarray(texture.getchannel("A"))[centers[:, 1], centers[:, 0]] > 160
            direction = np.sign(np.linalg.det(uvs[painted, 1:] - uvs[painted, :1]))
            for action, clip in capture.items():
                for index, frame in enumerate(clip["frames"]):
                    attachment = frame.get(slot)
                    if not attachment or attachment["attachment"] != name:
                        continue
                    points = np.asarray(attachment["points"]).reshape(-1, 2)[triangles[painted]]
                    edges = points[:, 1:] - points[:, :1]
                    if np.any(np.linalg.det(edges) * direction >= 0):
                        raise ValueError(f"Visible mesh face folded over in {name}: {action}, frame {index}")


def viewport(frames, size, focus):
    samples = [sprite["points"] for frame in frames for slot, sprite in frame.items() if not focus or slot in focus]
    if not samples:
        raise ValueError("No visible attachments for the selected viewport")
    points = np.concatenate([np.asarray(item).reshape(-1, 2) for item in samples])
    left, bottom = points.min(axis=0)
    right, top = points.max(axis=0)
    scale = min((size[0] - 24) / max(1, right - left), (size[1] - 24) / max(1, top - bottom))
    origin = np.asarray([size[0] / 2 - scale * (left + right) / 2, size[1] / 2 + scale * (bottom + top) / 2])
    return origin, scale


def same_pose(a, b):
    return (list(a) == list(b) and all(
        a[slot]["attachment"] == b[slot]["attachment"]
        and np.allclose(a[slot]["points"], b[slot]["points"], rtol=0, atol=.05)
        for slot in a
    ))


def save_gif(path, frames, times, loop):
    # GIF supports centisecond timing. Keep all unquantized poses in the sheets.
    end = max(10, 10 * round(times[-1] * 100))
    scheduled = {0: frames[0]}
    for frame, time in zip(frames[1:], times[1:]):
        tick = 10 * round(time * 100)
        if tick > 0 and (not loop or tick < end):
            scheduled[tick] = frame
    ticks = list(scheduled)
    stop = end if loop else end + 100
    durations = [b - a for a, b in zip(ticks, ticks[1:] + [stop])]
    options = {"loop": 0} if loop else {}
    frames[0].save(path, save_all=True, append_images=list(scheduled.values())[1:],
                   duration=durations, **options)


def save_review(out, name, clip, pictures, attachments, focus, ground=None):
    stem = re.sub(r"[^\w-]+", "-", name).strip("-") or "motion"
    times, poses = clip["times"], clip["frames"]
    loop = len(poses) > 1 and same_pose(poses[0], poses[-1])
    size = (420, 420)
    origin, scale = viewport(poses, size, focus)
    backdrop = Image.new("RGBA", size, "#e2e9ec")
    if ground is not None:
        floor = round(origin[1] - ground * scale)
        draw = ImageDraw.Draw(backdrop)
        if floor < size[1]:
            draw.rectangle((0, max(0, floor), size[0], size[1]), fill="#cbdedb")
        if 0 <= floor < size[1]:
            draw.line((0, floor, size[0], floor), fill="#a5bfbb")
    frames = [draw_frame(backdrop.copy(), pose, pictures, attachments, origin, scale) for pose in poses]
    save_gif(out / f"{stem}.gif", frames, times, loop)
    columns, tile, label_height = 6, 180, 18
    page_size = 36
    for start in range(0, len(frames), page_size):
        group = frames[start:start + page_size]
        board = Image.new("RGB", (columns * tile, math.ceil(len(group) / columns) * (tile + label_height)), "#293746")
        draw = ImageDraw.Draw(board)
        for local, frame in enumerate(group):
            index = start + local
            x, y = local % columns * tile, local // columns * (tile + label_height)
            draw.text((x + 6, y + 2), f"{index + 1:02d}   {times[index]:.3f}s", fill="#ffffff")
            board.paste(frame.resize((tile, tile), Image.Resampling.LANCZOS), (x, y + label_height))
        board.save(out / f"{stem}-frames-{start // page_size + 1}.png", optimize=True)
    print(f"{name}: rendered all {len(poses)} poses for visual review.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--focus", nargs="+", help="Attachment slot names used to frame close-ups")
    parser.add_argument("--ground", type=float, help="Spine world Y of the ground in pixels")
    args = parser.parse_args()
    art, skin = read_art(args.export)
    focus = set(args.focus or [])
    if focus - skin.keys():
        parser.error(f"Unknown slot(s): {', '.join(sorted(focus - skin.keys()))}")
    capture = read_json(args.capture)
    check_mesh_winding(capture, art, skin)
    args.output.mkdir(parents=True, exist_ok=True)
    for action, clip in capture.items():
        save_review(args.output, action, clip, art, skin, focus, ground=args.ground)
