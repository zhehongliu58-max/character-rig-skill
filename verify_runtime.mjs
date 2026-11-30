import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [runtimeEntry, demoFolder] = process.argv.slice(2);
if (!runtimeEntry || !demoFolder) {
  throw new Error("Usage: node verify_runtime.mjs path/to/spine-core/dist/index.js path/to/ivory-sleeve");
}
const { AnimationState, AnimationStateData, Physics, RegionAttachment, Skeleton, SkeletonJson } =
  await import(pathToFileURL(resolve(runtimeEntry)));
const layout = JSON.parse(await readFile(join(demoFolder, "layout.json"), "utf8"));
const outcomes = [];

for (const version of ["base", "wide"]) {
  const folder = join(demoFolder, "result", version);
  const json = JSON.parse(await readFile(join(folder, "skeleton.json"), "utf8"));
  const regions = new Map();
  for (const slot of json.slots) {
    const png = await readFile(join(folder, "images", `${slot.attachment}.png`));
    assert.equal(png.toString("hex", 0, 8), "89504e470d0a1a0a");
    const width = png.readUInt32BE(16);
    const height = png.readUInt32BE(20);
    regions.set(slot.attachment, {
      width, height, originalWidth: width, originalHeight: height, offsetX: 0, offsetY: 0,
      u: 0, v: 0, u2: 1, v2: 1, degrees: 0,
    });
  }
  const reader = new SkeletonJson({
    newRegionAttachment(_skin, name, path) {
      assert.ok(regions.has(path), `No PNG for ${path}`);
      const region = new RegionAttachment(name, path);
      region.region = regions.get(path);
      return region;
    },
  });
  const data = reader.readSkeletonData(json);
  const skeleton = new Skeleton(data);
  skeleton.updateWorldTransform(Physics.none);
  assert.equal(skeleton.bones.length, layout.bones.length);
  for (const slot of skeleton.slots) {
    const attachment = slot.getAttachment();
    assert.ok(attachment instanceof RegionAttachment);
    assert.equal(attachment.width, attachment.region.originalWidth);
    assert.equal(attachment.height, attachment.region.originalHeight);
    const corners = new Float32Array(8);
    attachment.computeWorldVertices(slot, corners, 0, 2);
    assert.ok(corners.every(Number.isFinite));
  }
  for (const expected of layout.bones) {
    const bone = skeleton.findBone(expected.name);
    assert.ok(Math.abs(bone.worldX - expected.start[0]) < 0.01);
    assert.ok(Math.abs(bone.worldY - (layout.canvas[1] - expected.start[1])) < 0.01);
  }
  const forearm = skeleton.findBone(layout.test_motion.bone);
  const wrist = skeleton.findBone("right_hand");
  const start = [wrist.worldX, wrist.worldY];
  const pivot = [forearm.worldX, forearm.worldY];
  const setupRotation = forearm.rotation;
  const state = new AnimationState(new AnimationStateData(data));
  state.setAnimation(0, "bend", false);
  state.update(0.72);
  state.apply(skeleton);
  skeleton.updateWorldTransform(Physics.none);
  const bend = [wrist.worldX, wrist.worldY];
  assert.ok(Math.abs(forearm.rotation - setupRotation - layout.test_motion.angle) < 0.01);
  assert.ok(Math.hypot(bend[0] - start[0], bend[1] - start[1]) > 100);
  assert.ok(Math.abs(forearm.worldX - pivot[0]) < 0.01 && Math.abs(forearm.worldY - pivot[1]) < 0.01);
  outcomes.push({ version, start, bend, pivot });
}
assert.deepEqual(outcomes[0].start, outcomes[1].start);
assert.deepEqual(outcomes[0].bend, outcomes[1].bend);
assert.deepEqual(outcomes[0].pivot, outcomes[1].pivot);
console.log(JSON.stringify(outcomes, null, 2));
console.log("Spine Runtime loaded both rigs with four regions and the same elbow and wrist animation.");
