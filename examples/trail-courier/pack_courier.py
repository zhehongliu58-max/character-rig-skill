"""Create a portable test page, Spine ZIP, and previews from verified runtime poses."""

import argparse
import base64
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, ImageDraw

from build_courier import DEMO
from review_spine import check_mesh_winding, draw_frame, read_art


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


def paint(frame, pictures, size, attachments):
    w, h = size
    scale = min(w / 1060, h / 1450)
    floor = round(h - 33)
    backdrop = Image.new("RGBA", size, "#e3edee")
    draw = ImageDraw.Draw(backdrop)
    draw.rectangle((0, floor, w, h), fill="#ccdfdd")
    draw.line((0, floor, w, floor), fill="#a0bbbe")
    origin = np.array([(w - 1180 * scale) / 2, floor + 58 * scale])
    draw.ellipse((origin[0] + 410 * scale, floor - 4, origin[0] + 850 * scale, floor + 4), fill="#aac3c1")
    return draw_frame(backdrop, frame, pictures, attachments, origin, scale)


def make_previews(capture, source, out):
    pictures, attachments = read_art(source)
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
    make_previews(capture, source, args.output)
