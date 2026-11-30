# Motion review

Use the actual exported skeleton and its PNGs for validation. The helpers accept this skill's Spine 4.2 export, with a default skin and PNG-backed region and mesh attachments.

## Capture and render

From a checkout, install the Python requirements and the optional Spine runtime once. Substitute the actual export path and action names. Omit the action arguments to capture every exported action.

```sh
python -m pip install -r requirements.txt
npm install --prefix ./build/spine-runtime --ignore-scripts @esotericsoftware/spine-core@4.2.120
node character-rig/scripts/capture_spine.mjs ./build/spine-runtime/node_modules/@esotericsoftware/spine-core/dist/index.js ./build/example/base ./build/motion.json
python character-rig/scripts/review_spine.py ./build/example/base ./build/motion.json ./build/review
```

The output includes a GIF and numbered contact sheets for each clip. Captures include the first and last poses, evenly spaced samples, and authored key times. For a close-up with the same draw order and occlusion, rerun the renderer into another folder with `--focus` followed by the exact slot names such as `near_trouser far_trouser near_boot far_boot`. Inspect all the sheets in sequence and use playback to check timing and the transition from the last pose to the first in a loop.

## Check and correct

- In a walk, inspect both leg crossings, the deepest flex of each knee, and the stance-to-swing transition. Look for a hard double contour, exposed background, a knee that changes width abruptly, and a far leg that appears in front. Check relative foot motion and support on the ground.
- For other motions, inspect the fullest bends and every pose where a part passes behind another. Check the shape and occlusion as well as contact between pieces.
- Fix an internal cut line in the art or switch a visibly flexible surface to a continuous mesh. Fix a distorted silhouette by changing the vertex blend, adding a joint helper, or moving the joint center when the art warrants it. Fix depth errors in slot order or its timeline. Solve timing or footfall issues in the animation. Rebuild the affected asset and rerender the whole affected clip after each correction.
- The renderer checks for triangle inversion over opaque samples. It also produces the actual images for visual inspection. Readable silhouettes, convincing action and stable occlusion need visual review.

Hand off an animation as reviewed once the full rendered motion has been inspected. If runtime or image inspection is unavailable, provide the verified artifacts and identify the specific missing check.
