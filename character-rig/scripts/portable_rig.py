"""Package a side-view rig as a self-contained tester and a Spine ZIP."""

import argparse
import base64
import json
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_rig import read_json


def write_tester(source, out, rig, label, view):
    textures = {}
    for slot in rig["slots"]:
        name = slot["attachment"]
        path = source / "images" / f"{name}.png"
        textures[name] = base64.b64encode(path.read_bytes()).decode("ascii")
    template = Path(__file__).with_name("rig-tester.html").read_text(encoding="utf-8")
    rig_json = json.dumps(rig).replace("<", "\\u003c")
    out.write_text(template.replace("__LABEL__", escape(label)).replace("__RIG__", rig_json)
                   .replace("__VIEW__", json.dumps(view)).replace("__TEXTURES__", json.dumps(textures)),
                   encoding="utf-8")


def write_spine_bundle(source, out, rig, slug):
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as bundle:
        bundle.write(source / "skeleton.json", f"{slug}/skeleton.json")
        for slot in rig["slots"]:
            relative = Path("images") / f"{slot['attachment']}.png"
            bundle.write(source / relative, Path(slug) / relative)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("layout", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("slug")
    parser.add_argument("label")
    args = parser.parse_args()
    if not args.slug.isascii() or not args.slug.replace("-", "").isalnum():
        parser.error("The slug must be a plain ASCII name with optional hyphens")
    layout = read_json(args.layout)
    rig = read_json(args.export / "skeleton.json")
    view = {"width": layout["canvas"][0], "floor": layout["canvas"][1] - layout["gait"]["ground"],
            "center": next(bone["start"][0] for bone in layout["bones"] if bone["name"] == "pelvis")}
    args.output.mkdir(parents=True, exist_ok=True)
    write_tester(args.export, args.output / f"{args.slug}-test.html", rig, args.label, view)
    write_spine_bundle(args.export, args.output / f"{args.slug}-spine.zip", rig, args.slug)
