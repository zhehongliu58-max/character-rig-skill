"""Create a portable test page, Spine ZIP, and previews from verified runtime poses."""

import argparse
import base64
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import cv2
import numpy as np
from PIL import Image, ImageDraw

from build_courier import DEMO
from build_rig import warp


def write_tester(source, out, rig):
    encoded = {}
    for slot in rig["slots"]:
        name = slot["attachment"]
        path = source / "images" / f"{name}.png"
        encoded[name] = base64.b64encode(path.read_bytes()).decode("ascii")
    page = (DEMO / "tester.html").read_text(encoding="utf-8")
    out.write_text(page.replace("__RIG__", json.dumps(rig)).replace("__TEXTURES__", json.dumps(encoded)),
                   encoding="utf-8")


def write_spine_bundle(source, out, rig):
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as bundle:
        bundle.write(source / "skeleton.json", "trail-courier/skeleton.json")
        for slot in rig["slots"]:
            relative = Path("images") / f"{slot['attachment']}.png"
            bundle.write(source / relative, Path("trail-courier") / relative)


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


def paint(frame, pictures, size, attachments):
    w, h = size
    scale = min(w / 1060, h / 1450)
    floor = round(h - 33)
    backdrop = Image.new("RGBA", size, "#e3edee")
    draw = ImageDraw.Draw(backdrop)
    draw.rectangle((0, floor, w, h), fill="#ccdfdd")
    draw.line((0, floor, w, floor), fill="#a0bbbe")
    origin = np.array([(w - 1180 * scale) / 2, floor + 58 * scale])
    flip = np.diag([scale, -scale])
    draw.ellipse((origin[0] + 410 * scale, floor - 4, origin[0] + 850 * scale, floor + 4), fill="#aac3c1")
    for name, values in frame.items():
        sprite = pictures[name]
        region = attachments[name][name]
        if region["type"] == "mesh":
            points = np.asarray(values).reshape(-1, 2) @ flip + origin
            backdrop.alpha_composite(mesh_pose(sprite, points, region, size))
            continue
        bottom_left, top_left, top_right, _ = np.asarray(values).reshape(4, 2)
        draw_matrix = np.column_stack(((top_right - top_left) / sprite.width,
                                       (bottom_left - top_left) / sprite.height))
        backdrop.alpha_composite(warp(sprite, size, flip @ draw_matrix, origin + flip @ top_left))
    return backdrop.convert("RGB")


def make_previews(capture, source, out, rig):
    pictures = {p.stem: Image.open(p).convert("RGBA") for p in (source / "images").glob("*.png")}
    attachments = rig["skins"][0]["attachments"]
    check_mesh_winding(capture, pictures, attachments)
    tiles = [("Idle", "idle", 0), ("Walk · contact", "walk", 0),
             ("Walk · passing", "walk", 22), ("Joint test", "joint_test", 16)]
    width, height = 300, 405
    board = Image.new("RGB", (2 * width, 2 * (height + 27)), "#243643")
    draw = ImageDraw.Draw(board)
    for i, (label, action, frame) in enumerate(tiles):
        x, y = (i % 2) * width, (i // 2) * (height + 27)
        draw.text((x + 12, y + 5), label, fill="#fff", font_size=15)
        board.paste(paint(capture[action]["frames"][frame], pictures, (width, height), attachments), (x, y + 27))
    board.save(out / "poses.png", optimize=True)
    walk = capture["walk"]
    frames = [paint(frame, pictures, (440, 440), attachments) for frame in walk["frames"]]
    times = [10 * round(i * walk["duration"] * 100 / len(frames)) for i in range(len(frames) + 1)]
    durations = [end - start for start, end in zip(times, times[1:])]
    frames[0].save(out / "walk.gif", append_images=frames[1:], save_all=True, duration=durations, loop=0)


def check_mesh_winding(capture, pictures, attachments):
    for name, slot in attachments.items():
        region = slot[name]
        if region["type"] != "mesh":
            continue
        texture = pictures[name]
        triangles = np.asarray(region["triangles"]).reshape(-1, 3)
        uvs = np.asarray(region["uvs"]).reshape(-1, 2)
        centers = (uvs[triangles].mean(axis=1) * [texture.width - 1, texture.height - 1]).astype(int)
        painted = np.asarray(texture.getchannel("A"))[centers[:, 1], centers[:, 0]] > 160
        for action, clip in capture.items():
            for index, frame in enumerate(clip["frames"]):
                points = np.asarray(frame[name]).reshape(-1, 2)[triangles[painted]]
                edges = points[:, 1:] - points[:, :1]
                if np.any(np.linalg.det(edges) >= 0):
                    raise ValueError(f"Visible mesh face folded over in {name}: {action}, frame {index}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime_capture", type=Path)
    parser.add_argument("--source", type=Path, default=DEMO / "result" / "base")
    parser.add_argument("--output", type=Path, default=DEMO / "result")
    args = parser.parse_args()
    source = args.source
    rig = json.loads((source / "skeleton.json").read_text(encoding="utf-8"))
    capture = json.loads(args.runtime_capture.read_text(encoding="utf-8"))
    args.output.mkdir(parents=True, exist_ok=True)
    write_tester(source, args.output / "trail-courier-test.html", rig)
    write_spine_bundle(source, args.output / "trail-courier-spine.zip", rig)
    make_previews(capture, source, args.output, rig)
