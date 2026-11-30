"""Create a portable test page, Spine ZIP, and previews from verified runtime poses."""

import argparse
import base64
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw

from build_courier import DEMO
from build_rig import warp


def write_tester(source, out, rig):
    encoded = {p.stem: base64.b64encode(p.read_bytes()).decode("ascii")
               for p in sorted((source / "images").glob("*.png"))}
    page = (DEMO / "tester.html").read_text(encoding="utf-8")
    out.write_text(page.replace("__RIG__", json.dumps(rig)).replace("__TEXTURES__", json.dumps(encoded)),
                   encoding="utf-8")


def write_spine_bundle(source, out):
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as bundle:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                bundle.write(path, Path("trail-courier") / path.relative_to(source))


def paint(frame, pictures, size):
    w, h = size
    scale = min(w / 1060, h / 1450)
    floor = round(h - 33)
    backdrop = Image.new("RGBA", size, "#e3edee")
    draw = ImageDraw.Draw(backdrop)
    draw.rectangle((0, floor, w, h), fill="#ccdfdd")
    draw.line((0, floor, w, floor), fill="#a0bbbe")
    origin = np.array([(w - 1180 * scale) / 2, floor + 58 * scale])
    draw.ellipse((origin[0] + 410 * scale, floor - 4, origin[0] + 850 * scale, floor + 4), fill="#aac3c1")
    for name, values in frame.items():
        sprite = pictures[name]
        bottom_left, top_left, top_right, _ = np.asarray(values).reshape(4, 2)
        draw_matrix = np.column_stack(((top_right - top_left) / sprite.width,
                                       (bottom_left - top_left) / sprite.height))
        flip = np.diag([scale, -scale])
        backdrop.alpha_composite(warp(sprite, size, flip @ draw_matrix, origin + flip @ top_left))
    return backdrop.convert("RGB")


def make_previews(capture, source, out):
    pictures = {p.stem: Image.open(p).convert("RGBA") for p in (source / "images").glob("*.png")}
    tiles = [("Idle", "idle", 0), ("Walk · contact", "walk", 0),
             ("Walk · passing", "walk", 22), ("Joint test", "joint_test", 16)]
    width, height = 300, 405
    board = Image.new("RGB", (2 * width, 2 * (height + 27)), "#243643")
    draw = ImageDraw.Draw(board)
    for i, (label, action, frame) in enumerate(tiles):
        x, y = (i % 2) * width, (i // 2) * (height + 27)
        draw.text((x + 12, y + 5), label, fill="#fff", font_size=15)
        board.paste(paint(capture[action]["frames"][frame], pictures, (width, height)), (x, y + 27))
    board.save(out / "poses.png", optimize=True)
    walk = capture["walk"]
    frames = [paint(frame, pictures, (440, 440)) for frame in walk["frames"][::2]]
    frames[0].save(out / "walk.gif", append_images=frames[1:], save_all=True,
                   duration=round(walk["duration"] * 1000 / len(frames)), loop=0)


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
    write_spine_bundle(source, args.output / "trail-courier-spine.zip")
    make_previews(capture, source, args.output)
