# Character Rig · 侧视图转游戏角色

给 Codex 一张全身人物侧视图，一次请求就能交付可测试的 2D 游戏角色资源。Skill 负责读图、补画遮挡部件、拆件绑骨和复看完整动作。默认交付 Spine 4.2 骨架、透明贴图、待机和原地走路，以及浏览器动作测试页。

Turn one full-body side-view character image into a Spine 4.2 rig with transparent textures, idle and in-place walk, and a self-contained browser tester. The skill handles the visual breakdown, rigging, and review of the exported motion in one request.

![林径巡查员走路循环](examples/forest-scout/result/walk.gif)

[打开林径巡查员测试页](examples/forest-scout/result/forest-scout-test.html) · [下载 Spine 资源包](examples/forest-scout/result/forest-scout-spine.zip) · [查看从原图到资源的记录](examples/forest-scout/README.md)

同一个林径巡查员 ZIP 也包含 Godot 测试工程、骨架和已打包的纹理图集。解压后一次性安装官方 Spine 扩展，打开 `forest-scout/godot/project.godot`，用 A/D 或左右方向键试走。 [Godot 安装说明](examples/forest-scout/godot/README.md)

The automatic gait has been tested on full-body, right-facing human bipeds. [Forest Scout](examples/forest-scout/README.md) uses continuous meshes across both knees and elbows. [Trail Courier](examples/trail-courier/README.md) is a second full-body example. The [motion review](character-rig/references/motion-review.md) shows how the skill checks the actual export and inspects crossing limbs.

## Install the Codex skill

Download **Source code (zip)** from [GitHub Releases](https://github.com/zhehongliu58-max/character-rig-skill/releases) and extract it, or clone this repository. Install Python 3.10 or newer and Node.js with npm. Keep the extracted repository available while using the skill.

From the extracted repository root, create and activate a virtual environment, then install the Python dependencies and the Spine runtime.

```sh
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS or Linux.

```sh
python -m pip install -r requirements.txt
npm install --prefix ./build/spine-runtime --ignore-scripts @esotericsoftware/spine-core@4.2.120
```

If PowerShell blocks activation, run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` directly. Use `npm.cmd install` in place of `npm install` if PowerShell blocks `npm.ps1`.

Copy the entire [`character-rig`](character-rig) folder to `.agents/skills/character-rig/`. To test quickly, use the extracted repository as the Codex project so `.venv` and `build/spine-runtime` are in the same workspace. To install in a different project, copy the skill there and keep the extracted repository accessible to Codex for Python, the Spine runtime, and the layout examples. The installed scripts are in `.agents/skills/character-rig/scripts/`.

To install in the extracted repository with PowerShell, run:

```powershell
New-Item -ItemType Directory -Force .agents/skills | Out-Null
Copy-Item -Recurse character-rig .agents/skills/
```

Open that project in Codex, attach one full-body, right-facing human side-view image, and send the following request. Use a Codex session with an image-generation tool when covered parts need to be redrawn. The skill can also use locally supplied PNGs and masks when available.

> 用 $character-rig 把这张人物侧视图做成可测试的游戏角色。

Open the generated `*-test.html` in a browser to try idle and walk. Use `*-spine.zip` for the editable skeleton, transparent parts and runtime atlas.

[Codex skill installation reference](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

## Replay the Forest Scout locally

Run from this repository root with the environment set up as described above. The example uses saved images and needs no image-generation account for replay.

```sh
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
