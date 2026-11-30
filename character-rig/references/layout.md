# Layout file

Run `python character-rig/scripts/build_rig.py path/to/layout.json path/to/output` from a checkout. It needs the packages in the repository's `requirements.txt`. For a concrete layout, see the repository's `examples/ivory-sleeve/layout.json`.

- `canvas` is `[width,height]` in pixels. `reference.image` is relative to the layout file. For an opaque reference, supply an equal-sized grayscale `reference.mask` with white foreground. A controlled flat backdrop can use sampled `reference.background.rgb` and two color-distance thresholds in `distance`.
- `bones` are listed in parent-first order. Each entry has a `name`, a setup pixel `start`, an optional `parent`, and an optional pixel `end` denoting its angle and length. Pixel Y goes down. The exporter converts world points into parent-relative, Y-up Spine transforms.
- `layers` are listed back to front. Each has a stable `name` and `bone`. A `polygon` clips a part from the reference. Otherwise supply `image`, two `source_anchors` in that image, and the corresponding two `target_anchors` in the setup canvas. Optional `mask` multiplies the input alpha. Optional `width_scale` adjusts the perpendicular dimension. Use `clean_isolated` for a single connected sprite whose tiny detached islands should be discarded.
- Reserve a `texture_box` on locally editable layers, given as `[left,top,right,bottom]` in setup pixels. The export checks that all alpha pixels fit. Both revisions share the same texture dimensions and attachment offsets.
- `test_motion` selects a bone and Spine rotation angle. Omit `cuff_edit` for a first rig. To replace a generated layer, supply its name and the replacement image fields in `cuff_edit`. The optional `blend_band` makes an end-only edit. It sets the start and end of the transition along the anchor axis, from elbow at 0 to wrist at 1. Old RGBA pixels are copied byte for byte up to the start of the band.

The builder exports two folders, `base` and `wide`, each containing `skeleton.json` and `images/`. It also renders a side-by-side preview and a GIF with both revisions. The demonstration uses rigid region attachments and one animated elbow.
