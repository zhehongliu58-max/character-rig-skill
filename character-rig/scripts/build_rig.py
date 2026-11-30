"""Assemble alpha-masked artwork and export a Spine 4.2 region rig."""

import argparse
import json
import math
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


PREVIEW_PADDING = 160


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cutout(path, mask_path=None, background=None):
    image = Image.open(path).convert("RGBA")
    if mask_path is not None:
        mask = Image.open(mask_path).convert("L")
        if mask.size != image.size:
            raise ValueError(f"Mask dimensions do not match: {path}")
        alpha = np.asarray(image.getchannel("A"), dtype=np.uint16)
        image.putalpha(Image.fromarray(((alpha * np.asarray(mask) + 127) // 255).astype(np.uint8)))
    elif image.getchannel("A").getextrema()[0] == 255:
        if background is None:
            raise ValueError(f"Supply a grayscale mask for opaque input: {path}")
        # Explicitly sampled backdrop, for a controlled flat-color input only.
        pixels = np.asarray(image, dtype=np.float32)
        distance = np.linalg.norm(pixels[:, :, :3] - background["rgb"], axis=2)
        low, high = background["distance"]
        matte = np.uint8(np.clip((distance - low) / (high - low), 0, 1) * 255)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(np.uint8(matte > 16))
        if count < 2:
            raise ValueError(f"No foreground on the sampled backdrop: {path}")
        main = np.uint8(labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        contours, _ = cv2.findContours(main, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(main, contours, -1, 1, cv2.FILLED)
        rim = cv2.dilate(main, np.ones((3, 3), dtype=np.uint8))
        image.putalpha(Image.fromarray(np.where(main, 255, matte * rim).astype(np.uint8)))
    if image.getchannel("A").getbbox() is None:
        raise ValueError(f"Cutout is fully transparent: {path}")
    return image


def clean_isolated_part(image):
    pixels = np.array(image)
    alpha = pixels[..., 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats(np.uint8(alpha >= 12))
    if count < 2:
        raise ValueError("Isolated sprite has no usable foreground")
    main = np.uint8(labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    edge = cv2.dilate(main, np.ones((5, 5), dtype=np.uint8))
    pixels[edge == 0] = 0
    return Image.fromarray(pixels)


def clip_polygon(image, points):
    supersample = 3
    size = tuple(n * supersample for n in image.size)
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon(
        [(round(x * supersample), round(y * supersample)) for x, y in points], fill=255
    )
    alpha = np.asarray(image.getchannel("A"), dtype=np.uint16)
    matte = np.asarray(mask.resize(image.size, Image.Resampling.LANCZOS))
    piece = image.copy()
    piece.putalpha(Image.fromarray(((alpha * matte + 127) // 255).astype(np.uint8)))
    return piece


def axis_matrix(points):
    start, end = np.asarray(points, dtype=float)
    delta = end - start
    length = np.linalg.norm(delta)
    if length < 1:
        raise ValueError("Anchor points must be at least one pixel apart")
    return start, np.column_stack((delta, [-delta[1], delta[0]]))


def warp(image, size, matrix, offset):
    inverse = np.linalg.inv(matrix)
    translate = -inverse @ offset
    coefficients = np.column_stack((inverse, translate)).ravel()
    return image.transform(size, Image.Transform.AFFINE, coefficients, Image.Resampling.BICUBIC)


def place(image, size, source, destination, width_scale):
    src_origin, src_axis = axis_matrix(source)
    dst_origin, dst_axis = axis_matrix(destination)
    matrix = dst_axis @ np.diag([1, width_scale]) @ np.linalg.inv(src_axis)
    return warp(image, size, matrix, dst_origin - matrix @ src_origin)


def cuff_position(size, anchors):
    origin, axis = axis_matrix(anchors)
    y, x = np.ogrid[:size[1], :size[0]]
    d = axis[:, 0]
    return ((x - origin[0]) * d[0] + (y - origin[1]) * d[1]) / (d @ d)


def merge_cuff(base, edited, anchors, band):
    start, end = band
    if not 0 <= start < end <= 1:
        raise ValueError("Cuff blend positions must be increasing fractions between zero and one")
    position = cuff_position(base.size, anchors)
    weight = np.clip((position - start) / (end - start), 0, 1)[..., None]
    old = np.asarray(base)
    new = np.asarray(edited)
    old_alpha = old[..., 3:] / 255
    new_alpha = new[..., 3:] / 255
    alpha = old_alpha * (1 - weight) + new_alpha * weight
    rgb = old[..., :3] * old_alpha * (1 - weight) + new[..., :3] * new_alpha * weight
    rgb = np.divide(rgb, alpha, out=np.zeros_like(rgb), where=alpha > 0)
    merged = np.uint8(np.clip(np.rint(np.concatenate([rgb, alpha * 255], axis=2)), 0, 255))
    return Image.fromarray(np.where(weight == 0, old, np.where(weight == 1, new, merged)))


def bone_geometry(layout):
    canvas_height = layout["canvas"][1]
    positions = {}
    angles = {}
    bones = []
    for item in layout["bones"]:
        name, parent = item["name"], item.get("parent")
        point = np.array(item["start"], dtype=float)
        point[1] = canvas_height - point[1]
        angle, length = 0.0, 0.0
        if "end" in item:
            x, y = item["end"]
            dx, dy = x - point[0], canvas_height - y - point[1]
            length = math.hypot(dx, dy)
            angle = math.degrees(math.atan2(dy, dx))
        if name in positions or (parent is None and bones):
            raise ValueError(f"Duplicate bone or multiple roots: {name}")
        positions[name], angles[name] = point, angle
        if parent is None:
            local, rotation = point, angle
        else:
            local = rotate(-angles[parent]) @ (point - positions[parent])
            rotation = angle - angles[parent]
        bone = {"name": name, "x": rounded(local[0]), "y": rounded(local[1]),
                "rotation": rounded(rotation), "length": rounded(length)}
        if parent is not None:
            bone["parent"] = parent
        bones.append(bone)
    return bones, positions, angles


def rotate(degrees):
    a = math.radians(degrees)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def rounded(number):
    return round(float(number), 5) or 0


def mesh_grid(alpha, columns=6, rows=20):
    """Cover the shirt or trouser silhouette with a narrow, triangulated strip."""
    height, width = alpha.shape
    ys = np.linspace(0, height, rows + 1)
    grid = []
    for i, y in enumerate(ys):
        low = max(0, math.floor(ys[max(0, i - 1)]))
        high = min(height, math.ceil(ys[min(rows, i + 1)]))
        _, visible_x = np.nonzero(alpha[low:high] > 0)
        left = max(0, visible_x.min() - 3) if visible_x.size else 0
        right = min(width, visible_x.max() + 4) if visible_x.size else width
        grid.append([(x, y) for x in np.linspace(left, right, columns + 1)])
    border = ([(0, x) for x in range(columns + 1)] + [(y, columns) for y in range(1, rows + 1)]
              + [(rows, x) for x in range(columns - 1, -1, -1)] + [(y, 0) for y in range(rows - 1, 0, -1)])
    inside = [(y, x) for y in range(1, rows) for x in range(1, columns)]
    ordered = border + inside
    indices = {key: i for i, key in enumerate(ordered)}
    triangles = []
    for y in range(rows):
        for x in range(columns):
            a, b, c, d = (indices[item] for item in ((y, x), (y, x + 1), (y + 1, x + 1), (y + 1, x)))
            triangles.extend((a, b, c, a, c, d))
    return [grid[y][x] for y, x in ordered], triangles, len(border)


def weighted_region(spec, texture, box, canvas_height, bones, positions, angles):
    upper, lower = spec["bones"]
    helper = spec.get("helper")
    weight_radius = spec.get("radius", 80)
    if weight_radius <= 0:
        raise ValueError("Mesh weight radius must be positive")
    numbers = {item["name"]: i for i, item in enumerate(bones)}
    axis = rotate(angles[upper])[:, 0] + rotate(angles[lower])[:, 0]
    axis /= np.linalg.norm(axis)
    points, triangles, hull = mesh_grid(np.asarray(texture.getchannel("A")))
    vertices, uvs = [], []
    chain = (upper, helper, lower) if helper else (upper, lower)
    inverse = {name: rotate(-angles[name]) for name in chain}
    for x, y in points:
        uvs.extend((round(x / texture.width, 7), round(y / texture.height, 7)))
        point = np.array([box[0] + x, canvas_height - (box[1] + y)])
        distance = float((point - positions[lower]) @ axis)
        t = min(1, max(0, .5 + distance / (2 * weight_radius)))
        left, right = upper, lower
        if helper:
            left, right = (upper, helper) if t < .5 else (helper, lower)
            t = 2 * t if t < .5 else 2 * t - 1
        weight = round(t * t * (3 - 2 * t), 6)
        influences = [(bone, amount) for bone, amount in ((left, 1 - weight), (right, weight)) if amount]
        vertices.append(len(influences))
        for name, amount in influences:
            dx, dy = inverse[name] @ (point - positions[name])
            vertices.extend((numbers[name], rounded(dx), rounded(dy), round(amount, 6)))
    return {"type": "mesh", "width": texture.width, "height": texture.height,
            "uvs": uvs, "triangles": triangles, "vertices": vertices, "hull": hull}


def spine_data(layout, boxes, layers, animations=None):
    bones, positions, angles = bone_geometry(layout)
    slots = []
    skin = {}
    for layer in layout["layers"]:
        name, bone = layer["name"], layer["bone"]
        slots.append({"name": name, "bone": bone, "attachment": name})
        if "mesh" in layer:
            region = weighted_region(layer["mesh"], layers[name].crop(boxes[name]), boxes[name],
                                     layout["canvas"][1], bones, positions, angles)
            skin[name] = {name: region}
            continue
        x0, y0, x1, y1 = boxes[name]
        center = np.array([(x0 + x1) / 2, layout["canvas"][1] - (y0 + y1) / 2])
        local = rotate(-angles[bone]) @ (center - positions[bone])
        skin[name] = {name: {"type": "region", "x": rounded(local[0]), "y": rounded(local[1]),
                             "rotation": rounded(-angles[bone]), "width": x1 - x0, "height": y1 - y0}}
    if animations is None:
        test_bone = layout["test_motion"]["bone"]
        bend = layout["test_motion"]["angle"]
        timeline = [{"time": 0, "value": 0}, {"time": 0.72, "value": bend},
                    {"time": 1.08, "value": bend}, {"time": 1.8, "value": 0}]
        animations = {"bend": {"bones": {test_bone: {"rotate": timeline}}}}
    return {
        "skeleton": {"spine": "4.2.00", "images": "./images/"},
        "bones": bones,
        "slots": slots,
        "skins": [{"name": "default", "attachments": skin}],
        "animations": animations,
    }


def render(layout, layers, angle=0, padding=0):
    canvas = Image.new("RGBA", tuple(n + 2 * padding for n in layout["canvas"]))
    pose = {}
    test_bone = layout.get("test_motion", {}).get("bone")
    for bone in layout["bones"]:
        start = np.asarray(bone["start"])
        matrix, offset = pose.get(bone.get("parent"), (np.eye(2), np.zeros(2)))
        if bone["name"] == test_bone:
            rotated = matrix @ rotate(-angle)
            matrix, offset = rotated, offset + matrix @ start - rotated @ start
        pose[bone["name"]] = matrix, offset
    for item in layout["layers"]:
        image = layers[item["name"]]
        matrix, offset = pose[item["bone"]]
        if angle or padding:
            image = warp(image, canvas.size, matrix, offset + padding)
        canvas.alpha_composite(image)
    return canvas


def save_spine(folder, spine, layers, boxes):
    images = folder / "images"
    images.mkdir(parents=True, exist_ok=True)
    write_json(folder / "skeleton.json", spine)
    for name, image in layers.items():
        image.crop(boxes[name]).save(images / f"{name}.png", optimize=True)


def backdrop(image, color):
    canvas = Image.new("RGBA", image.size, color)
    canvas.alpha_composite(image)
    return canvas.convert("RGB")


def save_previews(out, layout, original, revised):
    width, height = 380, 380
    board = Image.new("RGB", (2 * width, 2 * (height + 26)), "#263247")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=15)
    angle = layout["test_motion"]["angle"]
    for row, (label, layers) in enumerate((("Original sleeve", original), ("Widened cuff", revised))):
        for col, (pose, degrees) in enumerate((("Setup", 0), ("Elbow bend", angle))):
            tile = backdrop(render(layout, layers, degrees, padding=PREVIEW_PADDING),
                            ("#e1e8ef", "#33465d")[col])
            tile.thumbnail((width, height), Image.Resampling.LANCZOS)
            x, y = col * width, row * (height + 26)
            board.paste(tile, (x, y + 26))
            draw.text((x + 12, y + 4), f"{label} / {pose}", font=font, fill="#ffffff")
    board.save(out / "comparison.png", optimize=True)
    detail_box = layout.get("detail_box")
    if detail_box:
        save_detail(out, layout, original, revised, detail_box, font)
    frames = []
    for t in (0, .15, .3, .5, .7, .85, 1, 1, .85, .7, .5, .3, .15, 0):
        frame = Image.new("RGB", (760, 380), "#dfe7f0")
        for index, layers in enumerate((original, revised)):
            sprite = backdrop(render(layout, layers, angle * t, padding=PREVIEW_PADDING), "#dfe7f0")
            sprite.thumbnail((380, 380), Image.Resampling.LANCZOS)
            frame.paste(sprite, (index * 380, 0))
        frames.append(frame)
    frames[0].save(out / "bend.gif", save_all=True, append_images=frames[1:], duration=95, loop=0)


def save_detail(out, layout, original, revised, box, font):
    width, height = box[2] - box[0], box[3] - box[1]
    detail = Image.new("RGB", (2 * width, height + 26), "#263247")
    draw = ImageDraw.Draw(detail)
    for i, (label, layers) in enumerate((("Original sleeve", original), ("Widened cuff", revised))):
        tile = backdrop(render(layout, layers).crop(box), "#dfe7f0")
        detail.paste(tile, (i * width, 26))
        draw.text((i * width + 12, 4), label, font=font, fill="#ffffff")
    draw.line((width, 26, width, height + 26), fill="#708093")
    detail.save(out / "cuff-detail.png", optimize=True)


def require_inside(image, box, name):
    actual = image.getchannel("A").getbbox()
    if actual is None or any(a < b for a, b in zip(actual[:2], box[:2])) or any(
        a > b for a, b in zip(actual[2:], box[2:])
    ):
        raise ValueError(f"Artwork for {name} must fit its fixed texture rectangle: {box}; got {actual}")


def build(layout_path, out, animations=None):
    layout = read_json(layout_path)
    if animations is None:
        animations = layout.get("animations")
    if animations is None and "gait" in layout:
        from side_walk import make_motions
        animations = make_motions(layout)
    directory = layout_path.parent
    size = tuple(layout["canvas"])
    reference = layout["reference"]
    reference_alpha = cutout(directory / reference["image"],
                             directory / reference["mask"] if "mask" in reference else None,
                             reference.get("background"))
    if reference_alpha.size != size:
        raise ValueError("Reference and setup canvas dimensions must match")
    layers, boxes = {}, {}
    for layer in layout["layers"]:
        name = layer["name"]
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", name) or name in layers:
            raise ValueError(f"Invalid or duplicate layer name: {name}")
        if "polygon" in layer:
            image = clip_polygon(reference_alpha, layer["polygon"])
        else:
            image = place_input(directory, layer, size)
        box = layer.get("texture_box") or image.getchannel("A").getbbox()
        if box is None:
            raise ValueError(f"No visible pixels for {name}")
        require_inside(image, box, name)
        layers[name], boxes[name] = image, box

    spine = spine_data(layout, boxes, layers, animations)
    has_meshes = any("mesh" in layer for layer in layout["layers"])
    change = layout.get("cuff_edit")
    if change is None:
        save_spine(out / "base", spine, layers, boxes)
        backdrop(render(layout, layers, padding=PREVIEW_PADDING), "#e1e8ef").save(out / "setup.png")
        if "test_motion" in layout and not has_meshes:
            angle = layout["test_motion"]["angle"]
            backdrop(render(layout, layers, angle, padding=PREVIEW_PADDING), "#33465d").save(out / "elbow-test.png")
        return
    name = change["layer"]
    layer = next(item for item in layout["layers"] if item["name"] == name)
    if "texture_box" not in layer:
        raise ValueError(f"Reserve a fixed texture_box before replacing {name}")
    candidate = place_input(directory, {**layer, **change["replacement"]}, size)
    merged = candidate
    if "blend_band" in change:
        merged = merge_cuff(layers[name], candidate, layer["target_anchors"], change["blend_band"])
    require_inside(merged, boxes[name], name)
    revised = {**layers, name: merged}
    save_spine(out / "base", spine, layers, boxes)
    revised_spine = spine_data(layout, boxes, revised, animations) if "mesh" in layer else spine
    save_spine(out / "wide", revised_spine, revised, boxes)
    if not has_meshes and "test_motion" in layout:
        save_previews(out, layout, layers, revised)


def place_input(directory, source, size):
    image = cutout(directory / source["image"], directory / source["mask"] if "mask" in source else None,
                   source.get("background"))
    if source.get("clean_isolated"):
        image = clean_isolated_part(image)
    return place(image, size, source["source_anchors"], source["target_anchors"],
                 source.get("width_scale", 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    parser.add_argument("output", type=Path)
    arguments = parser.parse_args()
    build(arguments.layout, arguments.output)
