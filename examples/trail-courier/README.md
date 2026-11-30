# 骷髅巡路员 · Trail Courier

原创右朝侧视角色。全身使用 16 根骨骼和 14 张透明贴图。三个动作分别是待机、原地走路和抬手屈膝。

- [动作测试页](result/trail-courier-test.html) 是单文件。下载后用浏览器打开即可。可以切换动作、暂停逐帧拖动、调速和查看骨骼。
- [Spine 资源包](result/trail-courier-spine.zip) 解压后，在 Spine 4.2 中用 **Import Data** 导入 `trail-courier/skeleton.json`，保留与它同目录的 `images`。其中 `idle`、`walk`、`joint_test` 对应三个测试动作。
- [走路动画](result/walk.gif) 和 [姿势图](result/poses.png) 使用 Spine Core 4.2.120 模拟的顶点位置渲染。

[读图记录](character.json) · [关节及拆件标注](layout.json) · [生图记录](prompts.md)

远侧上臂和远侧大腿由生图补齐。其余部件从参考图提取，关节与拆分边界经过手动标注。走路动作按脚跟落地、全脚掌承重、脚尖蹬地和摆脚四个阶段计算，用两段逆运动学求膝盖角度。骨架和动作一起导出为关键帧，查看器直接使用同一份 Spine JSON 和贴图。

## 复跑

在仓库根目录运行以下命令。Python 依赖见根目录的 `requirements.txt`。

```sh
python examples/trail-courier/build_courier.py
npm install --prefix ./build/spine-runtime --ignore-scripts @esotericsoftware/spine-core@4.2.120
node examples/trail-courier/verify_courier.mjs ./build/spine-runtime/node_modules/@esotericsoftware/spine-core/dist/index.js examples/trail-courier/result/base ./build/courier-frames.json
python examples/trail-courier/pack_courier.py ./build/courier-frames.json
```

该角色使用刚性贴图。动作可在 Spine 中调整。衣物和面部随对应骨骼整体移动。
