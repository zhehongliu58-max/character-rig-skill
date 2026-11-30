# 林径巡查员 · Forest Scout

新绘的右朝侧视角色。资源有 20 根骨骼、10 张透明贴图和三个动作 `idle`、`walk`、`joint_test`。裤腿和手臂使用四个跨关节的加权网格。

[浏览器动作测试](result/forest-scout-test.html) · [Spine 资源包](result/forest-scout-spine.zip) · [走路循环](result/walk.gif)

从[新原图](inputs/reference.png)记录角色特征。近侧肢体从原图提取，被遮挡的远侧裤腿和手臂使用同一角色的参考图补绘。[读图记录](character.json) · [拆件和关节标注](layout.json) · [出图提示词](prompts.md)

走路的 1.12 秒循环从导出的 Spine 4.2 骨架采集了 65 个姿势。检查整圈和两次交叉的局部图，再在 Chrome 检查约 0.34 秒、0.90 秒的交叉和抬手屈膝。所有三个动作的可见网格采样通过翻面检查，走路时裤口、靴口和腕部的贴图保持接合。

## 复跑

在仓库根目录运行。安装 Python 依赖和 Spine 运行库的命令见[动作验收说明](../../character-rig/references/motion-review.md)。

```sh
python character-rig/scripts/build_rig.py examples/forest-scout/layout.json examples/forest-scout/result
node character-rig/scripts/capture_spine.mjs ./build/spine-runtime/node_modules/@esotericsoftware/spine-core/dist/index.js examples/forest-scout/result/base ./build/forest-scout-motion.json walk
python character-rig/scripts/review_spine.py examples/forest-scout/result/base ./build/forest-scout-motion.json examples/forest-scout/result --ground 44
python character-rig/scripts/portable_rig.py examples/forest-scout/result/base examples/forest-scout/layout.json examples/forest-scout/result forest-scout 林径巡查员
```

打开测试页使用支持 WebGL 的浏览器。导入 Spine 时，解压后选择 `forest-scout/skeleton.json` 并保留同级 `images/`。
