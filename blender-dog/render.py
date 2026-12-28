"""Render frames from the animated file. Frames already on disk are skipped.

    python render.py nutmeg_animated.blend frames/ [--scale 100] [--samples 64]
                     [--frames 1,48,96 | --step 4] [--gpu]
"""
import argparse
import os
import time
import bpy

ap = argparse.ArgumentParser()
ap.add_argument("blend")
ap.add_argument("out")
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--frames")
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--gpu", action="store_true")
a = ap.parse_args()

bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
sc = bpy.context.scene
sc.render.resolution_percentage = a.scale
sc.cycles.samples = a.samples
if a.gpu:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            print("rendering on", kind)
            break
    else:
        print("no GPU found, rendering on CPU")

frames = [int(x) for x in a.frames.split(",")] if a.frames else range(sc.frame_start, sc.frame_end + 1, a.step)
os.makedirs(a.out, exist_ok=True)
for f in frames:
    path = os.path.abspath(os.path.join(a.out, f"{f:04d}.png"))
    if os.path.exists(path):
        continue
    t = time.time()
    sc.frame_set(f)
    sc.render.filepath = path + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    os.replace(path + ".tmp.png", path)
    print(f"frame {f} {time.time() - t:.1f}s", flush=True)
