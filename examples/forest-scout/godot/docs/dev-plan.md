# Godot acceptance

- Extracted the final `forest-scout-spine.zip` into a fresh folder and installed the official Spine 4.2 extension built for Godot 4.6.1. Tested with stock Godot 4.6.2 on Windows x64.
- Ran the first opening path and checked the actual rendering. The scene can read raw bundled assets on a first launch while the extension-specific importer is registering.
- Replayed five checkpoints in Godot and again in the standalone Windows debug export. Both runs reached idle right, walk right, walk left, idle left and walk right. Reversing direction preserved the walk track. Releasing input stopped movement and preserved facing.
- All ten atlas rectangles match the source PNGs byte for byte after RGBA decoding. The atlas is 2039 × 771 and uses straight alpha.
- SHA-256 of the tested ZIP is `a3a2f2cdc847ce936c335b3a102ef47769fa29736c4b955f92b09570dc5db61b`.

Keep the scene and publish the tested ZIP as the Godot example. [Rendered checkpoints](../../result/godot-replay.png)
