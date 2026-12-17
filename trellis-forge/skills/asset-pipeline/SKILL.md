---
name: asset-pipeline
description: Use to generate or post-process a 3D asset (GLB) with TRELLIS or SAM 3D for a game/XR app - image or text to 3D, multi-view, variants, rescaling, budget checks, renders for review. Owns scripts/forge.py and scripts/glb_stats.py.
---

# Asset pipeline

```
brief → reference image → generate (TRELLIS | SAM 3D) → GLB → scale/pivot → budget gate → critic → deliver
```

## 0. Brief (ask only what's missing)
Name, what it is, real-world size, style, class (`hero`/`prop`/`background`), platforms (default: `quest3`).

## 1. Reference image
- User gave a photo of a real thing → **SAM 3D** route (step 2b).
- User gave concept art / a clean image → TRELLIS (2a).
- Text only → produce a clean reference image first: single object, centred, plain background, 3/4 view, even
  lighting, no cast shadows. If no text-to-image tool is available, ask the user for one or fall back to
  TRELLIS-text (`example_text.py`).

## 2a. TRELLIS (on the GPU machine, from the TRELLIS repo root)
```bash
python ${PLUGIN}/skills/asset-pipeline/scripts/forge.py --image ref.png --out out/<name> \
  --seed 1 --simplify 0.95 --texture-size 1024
```
`${PLUGIN}` = this plugin's install dir (`${CLAUDE_PLUGIN_ROOT}`). Set `TRELLIS_MODEL` to the local weights
folder to avoid Hugging Face downloads. Multiple `--image` = multi-view conditioning. Knobs that matter:
`seed` (biggest effect — try 3–4 seeds before anything else), `simplify` (higher = fewer tris),
`texture_size`, `ss_cfg`/`slat_cfg`, steps. Every run writes `meta.json` so it can be reproduced.

## 2b. SAM 3D (Objects for things, Body for people)
SAM 3D is installed separately on the GPU machine. Its exact command is configured, not guessed:
`~/.config/trellis-forge/config.json`
```json
{ "sam3d_objects_cmd": "python /path/to/sam3d/run.py --image {image} --mask {mask} --out {out_dir}",
  "sam3d_body_cmd":    "python /path/to/sam3d-body/run.py --image {image} --out {out_dir}" }
```
If the key is missing, ask the user for their SAM 3D run command once and save it there. SAM 3D needs a mask of
the object; get it from SAM (point/box prompt) or ask the user to click. Convert its output to GLB if it isn't one
(trimesh / Blender), then continue at step 3. Renders for the critic: Unity/Blender screenshots, or the user's viewer.

## 3. Scale, pivot, budget
```bash
python ${PLUGIN}/skills/asset-pipeline/scripts/glb_stats.py out/<name>/model.glb \
  --platform quest3 --class prop --fix-scale 0.5 --out out/<name>/stats.json
```
Exit 1 = over budget → regenerate with higher `--simplify` / lower `--texture-size` (or decimate) and re-check.
Never deliver an over-budget asset.

## 4. Critic
Dispatch the `asset-critic` agent with `views.png`, the reference image, `stats.json` and the brief.
FAIL → apply its single top fix, regenerate, re-critique. Max 3 rounds, then show the user the best attempt
and what's still wrong.

## 5. Deliver
`Assets/Generated/<name>/` in the Unity project (or the path the user names): `model.scaled.glb`, `stats.json`,
`views.png`, `review.md`, `meta.json`. Show the user the sheet and the stats line, not just "done".
