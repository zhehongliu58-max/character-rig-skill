"""Pack the untrimmed PNG regions of a Spine rig into straight-alpha pages."""

from io import BytesIO

import numpy as np
from PIL import Image


PAGE_LIMIT = 2048
GUTTER = 2


def place_regions(images):
    pages = []
    for name, image in sorted(images.items(), key=lambda item: (-item[1].height, -item[1].width, item[0])):
        width, height = image.width + 2 * GUTTER, image.height + 2 * GUTTER
        if max(width, height) > PAGE_LIMIT:
            raise ValueError(f"{name} exceeds the atlas page limit of {PAGE_LIMIT} px including padding")
        for page in pages:
            shelves, regions = page
            shelf = next((s for s in shelves if s[1] >= height and s[2] + width <= PAGE_LIMIT), None)
            if shelf is None and sum(s[1] for s in shelves) + height <= PAGE_LIMIT:
                shelf = [sum(s[1] for s in shelves), height, 0]
                shelves.append(shelf)
            if shelf is not None:
                break
        else:
            shelf = [0, height, 0]
            shelves, regions = [shelf], []
            pages.append((shelves, regions))
        regions.append((name, shelf[2], shelf[0]))
        shelf[2] += width
    return [regions for _, regions in pages]


def atlas_files(source, rig, slug):
    names = {}
    for skin in rig["skins"]:
        for attachments in skin["attachments"].values():
            for name, attachment in attachments.items():
                path = attachment.get("path", name)
                if path not in names:
                    with Image.open(source / "images" / f"{path}.png") as image:
                        names[path] = image.convert("RGBA")
    pages = place_regions(names)
    if not pages:
        raise ValueError("The rig has no texture regions to pack")
    result = {}
    manifest = []
    for i, regions in enumerate(pages, 1):
        page_name = f"{slug}.png" if len(pages) == 1 else f"{slug}-{i}.png"
        width = max(x + names[name].width + 2 * GUTTER for name, x, _ in regions)
        height = max(y + names[name].height + 2 * GUTTER for name, _, y in regions)
        page = Image.new("RGBA", (width, height))
        if manifest:
            manifest.append("")
        manifest.extend((page_name, f"size: {width},{height}", "format: RGBA8888",
                         "filter: Linear,Linear", "repeat: none", "pma: false"))
        for name, x, y in regions:
            tile = names[name]
            padded = np.pad(np.asarray(tile), ((GUTTER, GUTTER), (GUTTER, GUTTER), (0, 0)), mode="edge")
            page.paste(Image.fromarray(padded), (x, y))
            manifest.extend((name, f"  bounds: {x + GUTTER},{y + GUTTER},{tile.width},{tile.height}"))
        encoded = BytesIO()
        page.save(encoded, format="PNG", optimize=True)
        result[page_name] = encoded.getvalue()
    result[f"{slug}.atlas"] = "\n".join(manifest) + "\n"
    return result
