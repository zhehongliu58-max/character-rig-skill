import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

export async function loadExport(runtimeEntry, folder) {
  const runtime = await import(pathToFileURL(resolve(runtimeEntry)));
  const rig = JSON.parse(await readFile(join(folder, "skeleton.json"), "utf8"));
  const skin = rig.skins.find(skin => skin.name === "default");
  assert.ok(skin, "The exported default skin is missing");
  const regions = new Map();
  for (const attachments of Object.values(skin.attachments)) {
    for (const [name, attachment] of Object.entries(attachments)) {
      const path = attachment.path ?? name;
      if (regions.has(path)) continue;
      const png = await readFile(join(folder, "images", `${path}.png`));
      assert.equal(png.toString("hex", 0, 8), "89504e470d0a1a0a", `${path} is not a PNG`);
      assert.equal(png[25], 6, `${path} must be RGBA`);
      const width = png.readUInt32BE(16), height = png.readUInt32BE(20);
      regions.set(path, {
        width, height, originalWidth: width, originalHeight: height, offsetX: 0, offsetY: 0,
        u: 0, v: 0, u2: 1, v2: 1, degrees: 0,
      });
    }
  }
  const attach = (Type, name, path) => {
    const attachment = new Type(name, path);
    attachment.region = regions.get(path);
    assert.ok(attachment.region, `Missing PNG for ${path}`);
    return attachment;
  };
  const reader = new runtime.SkeletonJson({
    newRegionAttachment(_skin, name, path) {
      return attach(runtime.RegionAttachment, name, path);
    },
    newMeshAttachment(_skin, name, path) {
      return attach(runtime.MeshAttachment, name, path);
    },
  });
  const data = reader.readSkeletonData(rig);
  return { runtime, data, skeleton: new runtime.Skeleton(data) };
}

export function captureMotion({ runtime, data, skeleton }, clip, times) {
  const frames = [];
  const markers = [];
  const { AnimationState, AnimationStateData, MeshAttachment, Physics } = runtime;
  for (const time of times) {
    skeleton.setToSetupPose();
    const state = new AnimationState(new AnimationStateData(data));
    state.setAnimation(0, clip.name, false);
    state.update(time);
    state.apply(skeleton);
    skeleton.updateWorldTransform(Physics.none);
    const frame = {};
    for (const slot of skeleton.drawOrder) {
      const attachment = slot.getAttachment();
      if (!attachment) continue;
      const name = slot.data.name;
      assert.equal(attachment.width, attachment.region.width, `Width mismatch in ${name}`);
      assert.equal(attachment.height, attachment.region.height, `Height mismatch in ${name}`);
      const mesh = attachment instanceof MeshAttachment;
      const points = new Float32Array(mesh ? attachment.worldVerticesLength : 8);
      if (mesh) {
        attachment.computeWorldVertices(slot, 0, points.length, points, 0, 2);
      } else {
        attachment.computeWorldVertices(slot, points, 0, 2);
      }
      assert.ok(points.every(Number.isFinite), `Invalid coordinates in ${clip.name}: ${name}`);
      frame[name] = { attachment: attachment.name, points: Array.from(points) };
    }
    frames.push(frame);
    markers.push(Object.fromEntries(skeleton.bones.map(b => [b.data.name, [b.worldX, b.worldY]])));
  }
  return { duration: clip.duration, times, frames, markers };
}

function selectedTimes(clip, keyedTracks) {
  const count = Math.max(32, Math.ceil(clip.duration * 30));
  const times = new Set(Array.from({ length: count + 1 }, (_, i) => clip.duration * i / count));
  function addKeyTimes(node) {
    if (!node || typeof node !== "object") return;
    if (typeof node.time === "number") times.add(node.time);
    for (const value of Object.values(node)) addKeyTimes(value);
  }
  addKeyTimes(keyedTracks);
  return [...times].sort((a, b) => a - b).filter((time, i, all) => i === 0 || time - all[i - 1] > .0001);
}

async function main() {
  const [runtimeEntry, folder, destination, ...requested] = process.argv.slice(2);
  assert.ok(runtimeEntry && folder && destination,
    "Usage: node capture_spine.mjs runtime/dist/index.js export-folder capture.json [clip ...]");
  const exported = await loadExport(runtimeEntry, folder);
  const source = JSON.parse(await readFile(join(folder, "skeleton.json"), "utf8"));
  const names = requested.length ? requested : exported.data.animations.map(clip => clip.name);
  assert.ok(names.length, "Add an animation that exercises the intended joints before reviewing the export");
  const capture = {};
  for (const name of names) {
    const clip = exported.data.findAnimation(name);
    assert.ok(clip, `Unknown animation: ${name}`);
    const { times, frames, duration } = captureMotion(exported, clip, selectedTimes(clip, source.animations[name]));
    capture[name] = { duration, times, frames };
    console.log(`${name}: captured ${frames.length} poses across ${duration.toFixed(2)} seconds.`);
  }
  await writeFile(destination, JSON.stringify(capture));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) await main();
