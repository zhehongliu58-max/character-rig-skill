"""Verify that the example changes only one region and widens its cuff."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def inspect(demo):
    layout = json.loads((demo / "layout.json").read_text(encoding="utf-8"))
    layer = next(item for item in layout["layers"] if item["name"] == layout["cuff_edit"]["layer"])
    result = demo / "result"
    base = result / "base"
    wide = result / "wide"
    assert (base / "skeleton.json").read_bytes() == (wide / "skeleton.json").read_bytes()
    base_images = {p.name for p in (base / "images").glob("*.png")}
    wide_images = {p.name for p in (wide / "images").glob("*.png")}
    assert len(base_images) == 4 and base_images == wide_images
    changed = [name for name in sorted(base_images)
               if (base / "images" / name).read_bytes() != (wide / "images" / name).read_bytes()]
    assert changed == [f"{layer['name']}.png"], changed
    original, revised = (
        np.array(Image.open(folder / "images" / changed[0]).convert("RGBA"))
        for folder in (base, wide)
    )
    assert original.shape == revised.shape
    x0, y0 = layer["texture_box"][:2]
    y, x = np.ogrid[:original.shape[0], :original.shape[1]]
    elbow, wrist = np.array(layer["target_anchors"])
    axis = wrist - elbow
    length = np.linalg.norm(axis)
    dx, dy = x + x0 - elbow[0], y + y0 - elbow[1]
    t = (dx * axis[0] + dy * axis[1]) / length**2
    cross = (-dx * axis[1] + dy * axis[0]) / length
    protected = t <= layout["cuff_edit"]["blend_band"][0]
    assert np.array_equal(original[protected], revised[protected])
    band = (t > .945) & (t < .96)
    widths = [float(np.ptp(cross[band & (image[..., 3] >= 225)])) for image in (original, revised)]
    assert widths[1] >= widths[0] * 1.12, widths
    print(f"Same skeleton and three unchanged PNGs. Changed texture: {changed[0]}.")
    print(f"Outside the cuff edit band: {protected.sum():,} RGBA pixels exactly equal.")
    print(f"Cuff width near wrist: {widths[0]:.1f} px -> {widths[1]:.1f} px.")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/ivory-sleeve"))
