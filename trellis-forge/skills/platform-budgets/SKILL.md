---
name: platform-budgets
description: Use before delivering any 3D asset or XR/mobile feature, and when profiling. Hard performance budgets (triangles, textures, draw calls, frame time) per platform - Quest, PCVR, Vision Pro, mobile - stored in budgets.json and checked by glb_stats.py.
---

# Platform budgets

`budgets.json` (next to this file) is the single source of truth. These are **starting defaults** — tighten or
loosen them from real profiling on the device, and record why in the file's `notes`.

## Rules

1. Every asset is classed `hero` (player looks at it up close / holds it), `prop`, or `background`.
2. An asset must pass the budget of the **strictest** platform it ships on. Shipping on Quest + PCVR → Quest budget.
3. Check with:
   ```bash
   python ${CLAUDE_PLUGIN_ROOT}/skills/asset-pipeline/scripts/glb_stats.py model.glb --platform quest3 --class prop
   ```
   Exit code 0 = pass, 1 = over budget (the JSON says which limit). Over budget is a hard fail: re-run
   generation with more `simplify` / smaller `texture_size`, or decimate, then check again.
4. Scale: GLB units are metres. A generated asset must be rescaled to its real-world size (ask or infer:
   a crate ≈ 0.5 m, a door ≈ 2 m) and have its pivot at the bottom centre.
5. Frame time is checked on the device (Unity Profiler / OVR Metrics Tool / Xcode Instruments), never assumed.

## Per-platform notes

- **Quest**: draw calls and fill rate hurt before triangles do. One material per prop, atlas where possible, no real-time shadows from props, 72 Hz minimum, aim for 90.
- **PC VR**: 90 Hz. Much more headroom, but still stereo: double the cost of a flat game.
- **Vision Pro**: 90 Hz, RealityKit/visionOS rendering; keep materials simple (PBR/unlit), watch transparency.
- **Mobile**: thermals throttle after minutes. Budget for 30 fps sustained even if 60 is the target.
