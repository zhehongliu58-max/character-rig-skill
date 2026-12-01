# Character Rig · 侧视图转游戏角色

给 Codex 一张全身人物侧视图，一次请求就能交付可测试的 2D 游戏角色资源。Skill 负责读图、补画遮挡部件、拆件绑骨和复看完整动作。默认交付 Spine 4.2 骨架、透明贴图、待机和原地走路，以及浏览器动作测试页。

Turn one full-body side-view character image into a Spine 4.2 rig with transparent textures, idle and in-place walk, and a self-contained browser tester. The skill handles the visual breakdown, rigging, and review of the exported motion in one request.

![林径巡查员走路循环](examples/forest-scout/result/walk.gif)

[打开林径巡查员测试页](examples/forest-scout/result/forest-scout-test.html) · [下载 Spine 资源包](examples/forest-scout/result/forest-scout-spine.zip) · [查看从原图到资源的记录](examples/forest-scout/README.md)

同一个林径巡查员 ZIP 也包含 Godot 测试工程、骨架和已打包的纹理图集。解压后一次性安装官方 Spine 扩展，打开 `forest-scout/godot/project.godot`，用 A/D 或左右方向键试走。 [Godot 安装说明](examples/forest-scout/godot/README.md)

The automatic gait has been tested on full-body, right-facing human bipeds. [Forest Scout](examples/forest-scout/README.md) uses continuous meshes across both knees and elbows. [Trail Courier](examples/trail-courier/README.md) is a second full-body example. The [motion review](character-rig/references/motion-review.md) shows how the skill checks the actual export and inspects crossing limbs.

## Install the Codex skill

Copy the entire [`character-rig`](character-rig) folder into your target project's `.agents/skills/` directory. In Codex, attach your full-body side-view image and invoke `$character-rig`. The skill can work with the image-generation tool available in your session or with locally supplied PNGs and masks. Set up Python and the Spine runtime using the checkout instructions below.

> 用 $character-rig 把这张人物侧视图做成可测试的游戏角色。

[Codex skill installation reference](https://developers.openai.com/api/reference/cli)

## Replay the Forest Scout locally

Run from this repository root with Python 3.10 or newer and the development environment activated. The example uses saved images and needs no image-generation account for replay.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS or Linux, then run these commands.

```sh
python -m pip install -r requirements.txt
npm install --prefix ./build/spine-runtime --ignore-scripts @esotericsoftware/spine-core@4.2.120
python character-rig/scripts/build_rig.py examples/forest-scout/layout.json ./build/forest-scout
node character-rig/scripts/capture_spine.mjs ./build/spine-runtime/node_modules/@esotericsoftware/spine-core/dist/index.js ./build/forest-scout/base ./build/forest-scout-motion.json walk
python character-rig/scripts/review_spine.py ./build/forest-scout/base ./build/forest-scout-motion.json ./build/forest-scout-review --ground 44
python character-rig/scripts/portable_rig.py ./build/forest-scout/base examples/forest-scout/layout.json ./build/forest-scout forest-scout "Forest Scout" --godot-demo examples/forest-scout/godot
```

To open the rig in Spine 4.2, unpack the ZIP, import its `skeleton.json` with **Import Data**, and keep its `images/` folder beside the JSON. [Spine import documentation](https://esotericsoftware.com/spine-import)

## Targeted edits

The [cuff edit example](examples/ivory-sleeve/result/cuff-detail.png) shows how an existing part can be replaced and replayed. The sleeve changes from 51.0 px to 70.0 px at the wrist. Both revisions use the same skeleton, elbow pivot, and wrist trajectory. [Original and edited bend](examples/ivory-sleeve/result/bend.gif) · [Edit layout](examples/ivory-sleeve/layout.json)

This repository contains original code and demo artwork. The optional Spine Runtime is separately licensed.

[Layout format](character-rig/references/layout.md) · [License](LICENSE)
