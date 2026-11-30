# Character Rig Skill

给 Codex 一张角色图，让它先写下读图结果，再制作透明部件并导出可摆姿势的 2D 立绘。这个原型用一张原创角色图实测了拆件、弯肘和袖口替换。

Give Codex one character image. It records the character's design, prepares individual transparent pieces and exports a Spine 4.2 cutout rig. The included prototype demonstrates an articulated arm and a local cuff edit.

![Base and wider cuff in setup and bent poses](examples/ivory-sleeve/result/comparison.png)

[看弯肘动画 / Elbow bend](examples/ivory-sleeve/result/bend.gif) · [看袖口细节 / Cuff close-up](examples/ivory-sleeve/result/cuff-detail.png)

The [Trail Courier example](examples/trail-courier/README.md) is a full-body, right-facing side-view rig with idle, an in-place walk, and a joint test.

The [Forest Scout example](examples/forest-scout/README.md) starts from a new artwork and uses mesh deformation at both knees and elbows. It includes a self-contained action tester.

For your own rig, use [motion review](character-rig/references/motion-review.md) to render the exported motion, inspect a whole cycle and zoom in on crossing limbs.

## Install the Codex skill

Copy the entire [`character-rig`](character-rig) folder into your target project's `.agents/skills/` directory. In Codex, invoke `$character-rig`, attach your reference, and describe the pose or the part you want to move. The skill works with the image-generation tool available in your session or with locally supplied PNGs and masks. Set up Python dependencies using the checkout instructions below.

> Run $character-rig on this character. Record the design, build a simple right-arm rig, and show a bend preview. Then widen only the cuff and reuse the same rig.

[Codex skill installation reference](https://developers.openai.com/api/reference/cli)

## Run the example locally

Run from this repository root with Python 3.10 or newer and the development environment activated. The example uses saved images and needs no image-generation account for replay.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS or Linux, then run these commands.

```sh
python -m pip install -r requirements.txt
python character-rig/scripts/build_rig.py examples/ivory-sleeve/layout.json examples/ivory-sleeve/result
python verify_demo.py examples/ivory-sleeve
```

The example outputs [`base`](examples/ivory-sleeve/result/base) and [`wide`](examples/ivory-sleeve/result/wide). Each folder has Spine JSON and the corresponding PNGs. To open a revision with Spine 4.2, import its `skeleton.json` with **Import Data** and keep its `images/` directory beside the JSON. The `bend` animation moves the forearm and hand around the elbow. [Spine import documentation](https://esotericsoftware.com/spine-import)

To independently inspect the official runtime check with Node.js, install Spine Core 4.2.120 in a temporary directory, then point the script at `dist/index.js`.

```sh
npm install --prefix ./build/spine-runtime --ignore-scripts @esotericsoftware/spine-core@4.2.120
node verify_runtime.mjs ./build/spine-runtime/node_modules/@esotericsoftware/spine-core/dist/index.js examples/ivory-sleeve
```

## What the example proves

- [`character.json`](examples/ivory-sleeve/character.json) captures the visible palette, clothing and face, plus the inferred elbow overlap. [The generation log](examples/ivory-sleeve/prompts.md) records the actual prompts and input images.
- The body, upper arm and glove were masked from the source. The forearm and its wider cuff were generated separately. Joint and cut coordinates were manually annotated in [`layout.json`](examples/ivory-sleeve/layout.json).
- The revisions export byte-identical skeleton JSON and identical body, upper-arm and glove PNGs. Only `right_forearm.png` changes. The measured cuff width near the wrist increases from **51.0 px to 70.0 px**, and every RGBA pixel outside its edit band matches.
- Spine Core 4.2.120 loads all five bones and four region attachments. It evaluates the same elbow pivot and wrist trajectory for both revisions. Preview images were rendered by the Python assembler.

The tested scope is one articulated arm on an upper-body illustration, with manually set joint coordinates and rigid region attachments. The flat-background mask in the example is tuned to this illustration. For similar subject and background colors or complex backgrounds, provide a grayscale mask. Actual image generation and the suitability of the initial mask still depend on the artwork and the available image tool. This repository contains original code and demo artwork. The optional Spine Runtime is separately licensed.

[Layout format](character-rig/references/layout.md) · [License](LICENSE)
