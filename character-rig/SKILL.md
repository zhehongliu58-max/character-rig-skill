---
name: character-rig
description: Turn a single reference image of an illustrated character into separate transparent 2D parts and a Spine 4.2 cutout rig. Use for preparing articulated sprites or replacing one existing part while retaining the rig's joint coordinates.
---

# Character Rig

Work from the supplied character image. Keep the original and record the character's visible design in `character.json` before asking an image model to draw any parts. Describe silhouette, palette, distinctive details and anatomical side. Record occluded geometry as an inference. Reuse these observations in each generation or edit request.

1. Choose a setup image, preferably the input if the joints and silhouette are readable. Mark joints in its pixel space and give each piece a bone, stable name, and draw order. For one-off rigs, inspect points on an enlarged reference and record them yourself. Ask for guidance if the visible geometry does not establish a character-defining detail.
2. Extract intact visible art with alpha or a separate grayscale mask. Generate obstructed or revised art one part per request. Give the image tool the local reference, relevant text observations, and mating boundaries. Keep the produced image as a candidate and inspect outlines, color bands, and transparent edges against both a light and dark background. Mark two corresponding points on the generated part and the setup image before assembling it.
3. Write a layout and use `scripts/build_rig.py`. Follow [the layout contract](references/layout.md) for masks, anchor placement, crop bounds and command arguments. Inspect the assembled pose and the test bend, especially shoulder, elbow and wrist overlaps.
4. For a local edit such as widening a cuff, provide the current isolated sprite as the image edit target. Describe the region and the design to preserve. Register the candidate to the same joints and blend only the requested end of the part. Use the previously reserved texture rectangle so the original skeleton and other PNGs remain reusable. Compare before/after textures, inspect the motion again, and keep the old revision available.

Use the image-generation tool when the environment provides one. An externally generated edit candidate, an alpha PNG or a grayscale mask can also be provided locally. Report any missing required asset, manually set point, mask cleanup or untested import when handing off. Describe the deliverable as a region-attachment prototype unless mesh deformation was implemented and tested.
