# Nutmeg

An original scruffy puppy, built, rigged, groomed and animated entirely from
Python with Blender (tested with `bpy` 5.3.1).

| File | What it does |
|---|---|
| `build.py` | meshes, skeleton, materials, fur, studio lights and camera |
| `pose.py` | face controls (smile, lids, gaze, ears, ...) to bone transforms |
| `animate.py` | the 14 s performance, baked to keyframes |
| `render.py` | renders frames, resumable; `--gpu` uses your graphics card |

```
pip install bpy numpy scipy scikit-image      # Python 3.13
python animate.py nutmeg.blend
python render.py nutmeg.blend frames --samples 128 --scale 150 --gpu
ffmpeg -framerate 24 -i frames/%04d.png -c:v libx264 -crf 17 -pix_fmt yuv420p nutmeg.mp4
```

With an installed Blender instead of the pip package, open `nutmeg.blend` and
render the animation as usual. Select `NutmegRig` in Pose Mode to pose the jaw,
tongue, eyes, lids, brows, mouth corners, cheeks, nose and ears.
