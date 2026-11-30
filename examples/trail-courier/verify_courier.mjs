import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [runtimeEntry, folder, capturePath] = process.argv.slice(2);
const { AnimationState, AnimationStateData, MeshAttachment, Physics, RegionAttachment, Skeleton, SkeletonJson } =
  await import(pathToFileURL(resolve(runtimeEntry)));
const rig = JSON.parse(await readFile(join(folder, "skeleton.json"), "utf8"));
const regions = new Map();
for (const slot of rig.slots) {
  const png = await readFile(join(folder, "images", `${slot.attachment}.png`));
  assert.equal(png.toString("hex", 0, 8), "89504e470d0a1a0a");
  assert.equal(png[25], 6, "Each source must be RGBA");
  const width = png.readUInt32BE(16), height = png.readUInt32BE(20);
  regions.set(slot.attachment, {
    width, height, originalWidth: width, originalHeight: height, offsetX: 0, offsetY: 0,
    u: 0, v: 0, u2: 1, v2: 1, degrees: 0,
  });
}
const reader = new SkeletonJson({
  newRegionAttachment(_skin, name, path) {
    const attachment = new RegionAttachment(name, path);
    assert.ok(regions.has(path), `Missing region ${path}`);
    attachment.region = regions.get(path);
    return attachment;
  },
  newMeshAttachment(_skin, name, path) {
    assert.ok(regions.has(path), `Missing mesh texture ${path}`);
    const attachment = new MeshAttachment(name, path);
    attachment.region = regions.get(path);
    return attachment;
  },
});
const data = reader.readSkeletonData(rig);
const skeleton = new Skeleton(data);
assert.equal(skeleton.bones.length, 18);
assert.equal(skeleton.slots.length, 12);
const meshNames = skeleton.slots.filter(slot => slot.getAttachment() instanceof MeshAttachment)
  .map(slot => slot.data.name);
assert.deepEqual(meshNames, ["far_trouser", "near_trouser"]);
for (const name of meshNames) {
  const { bones } = skeleton.findSlot(name).getAttachment();
  const helper = data.findBone(name.replace("_trouser", "_knee_blend")).index;
  let blended = false;
  let helperUsed = false;
  for (let i = 0; i < bones.length;) {
    const count = bones[i++];
    blended ||= count > 1;
    helperUsed ||= bones.slice(i, i + count).includes(helper);
    i += count;
  }
  assert.ok(blended && helperUsed, `Missing knee weighting on ${name}`);
}
assert.deepEqual(data.animations.map(anim => anim.name).sort(), ["idle", "joint_test", "walk"]);
const capture = {};
for (const clip of data.animations) {
  const samples = 32;
  const frames = [];
  const markers = [];
  for (let i = 0; i <= samples; i++) {
    skeleton.setToSetupPose();
    const state = new AnimationState(new AnimationStateData(data));
    state.setAnimation(0, clip.name, false);
    state.update(clip.duration * i / samples);
    state.apply(skeleton);
    skeleton.updateWorldTransform(Physics.none);
    const frame = {};
    for (const slot of skeleton.drawOrder) {
      const attachment = slot.getAttachment();
      assert.equal(attachment.width, attachment.region.width);
      assert.equal(attachment.height, attachment.region.height);
      if (attachment instanceof MeshAttachment) {
        const world = new Float32Array(attachment.worldVerticesLength);
        attachment.computeWorldVertices(slot, 0, world.length, world, 0, 2);
        assert.ok(world.every(Number.isFinite));
        frame[slot.data.name] = Array.from(world);
      } else {
        const corners = new Float32Array(8);
        attachment.computeWorldVertices(slot, corners, 0, 2);
        assert.ok(corners.every(Number.isFinite));
        frame[slot.data.name] = Array.from(corners);
      }
    }
    frames.push(frame);
    markers.push(Object.fromEntries(skeleton.bones.map(b => [b.data.name, [b.worldX, b.worldY]])));
  }
  for (const name of Object.keys(frames[0])) {
    frames[0][name].forEach((v, i) => assert.ok(Math.abs(v - frames.at(-1)[name][i]) < .05));
  }
  if (clip.name === "walk") {
    for (const name of ["near_boot", "far_boot", "near_hand", "far_hand"]) {
      const x = markers.map(frame => frame[name][0]);
      assert.ok(Math.max(...x) - Math.min(...x) > 125, `Walk movement of ${name}`);
    }
    for (const [side, offset] of [["near", 0], ["far", 0.5]]) {
      for (const [i, frame] of markers.entries()) {
        const phase = (i / samples + offset) % 1;
        if (phase < .12 || phase > .40) continue;
        const hip = frame[`${side}_thigh`], knee = frame[`${side}_shin`], foot = frame[`${side}_boot`];
        const upper = [knee[0] - hip[0], knee[1] - hip[1]];
        const lower = [foot[0] - knee[0], foot[1] - knee[1]];
        const cosine = (upper[0] * lower[0] + upper[1] * lower[1]) /
          (Math.hypot(...upper) * Math.hypot(...lower));
        assert.ok(cosine > Math.cos(29 * Math.PI / 180), `Crouched ${side} support leg at sample ${i}`);
      }
    }
  }
  if (clip.name === "joint_test") {
    for (const name of ["near_boot", "near_hand"]) {
      const y = markers.map(frame => frame[name][1]);
      assert.ok(Math.max(...y) - Math.min(...y) > 100, `Lift movement of ${name}`);
    }
  }
  capture[clip.name] = { duration: clip.duration, frames: frames.slice(0, -1) };
}
await writeFile(capturePath, JSON.stringify(capture));
console.log("Spine Core 4.2 loaded 18 bones, 10 rigid regions, 2 weighted trousers and 3 seamless motions.");
