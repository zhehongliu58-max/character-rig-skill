---
name: character-rig
description: Turn a reference illustration into transparent 2D parts and a Spine 4.2 cutout rig. Use for preparing articulated sprites, reviewing exported animation cycles, or replacing one existing part while retaining the rig's joint coordinates.
---

# Character Rig

Work from the supplied character image. Keep the original and record the character's visible design in `character.json` before asking an image model to draw any parts. Describe silhouette, palette, distinctive details and anatomical side. Record occluded geometry as an inference. Reuse these observations in each generation or edit request.

1. Choose a readable setup image. Mark joint centers, anatomical sides, stable attachment names and draw order. Before cutting or generating, identify which visible surfaces bend in the intended actions. For continuous cloth or skin that visibly bends at a knee or elbow, plan a single texture across the joint with a weighted mesh. For a side-view walk, plan one continuous trouser texture per leg with consistent near/far order. Gloves, boots and genuinely rigid pieces can use region attachments.
2. Extract intact art with alpha or a grayscale mask. Generate missing art by planned attachment, including a complete joint-spanning surface when it crosses a flexible joint. Give the image tool the local reference, relevant text observations, joint positions, mating boundaries, and the continuous silhouette. Inspect alpha, internal outlines and colors against light and dark backgrounds before binding. Record the aligned points yourself when they are readable. Ask for guidance if an unresolved detail would change the design.
3. Build with `scripts/build_rig.py` and [the layout contract](references/layout.md). Use a mesh transition around flexible joints and exercise each affected joint in the intended motion. For a local edit, align the candidate to the original joints and keep the reserved texture rectangle. Blend the requested region, and rebuild only the affected mesh if the silhouette changes. Replay every affected action.
4. Before handing off an animated asset, follow [motion review](references/motion-review.md). Render the exported rig through the Spine runtime, look through each complete cycle in order, and inspect the highest bends and both passing poses in a walk. Fix visible geometry, weight, draw-order and foot-contact problems yourself, then rerender the affected motion. A setup image and successful export only verify assembly. Report actual visual and runtime coverage, and state any blocker that prevents verification.

Use the available image tool or work with supplied PNGs and masks. Keep the original image and prior accepted revision. Record manually placed points and inferred hidden art.
