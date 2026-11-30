import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { captureMotion, loadExport } from "../../character-rig/scripts/capture_spine.mjs";

const [runtimeEntry, folder, capturePath] = process.argv.slice(2);
const exported = await loadExport(runtimeEntry, folder);
const { data, skeleton, runtime: { MeshAttachment } } = exported;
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
  const times = Array.from({ length: samples + 1 }, (_, i) => clip.duration * i / samples);
  const { frames, markers } = captureMotion(exported, clip, times);
  for (const name of Object.keys(frames[0])) {
    frames[0][name].points.forEach((v, i) => assert.ok(Math.abs(v - frames.at(-1)[name].points[i]) < .05));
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
