---
name: forge-router
description: Use at the start of any request about 3D assets, TRELLIS, SAM 3D, VR/XR, Quest, PCVR, Apple Vision Pro, mobile games, Unity/Godot/Unreal, or tuning/training models. Decides which trellis-forge skill, command, sub-agent and Superpowers skill to use, and how much process the request deserves.
---

# Forge router

Pick the lightest route that fits. Announce the route in one line ("Route: asset pipeline → critic → budget gate").

## 1. Size the request first

| Size | Example | Process |
|---|---|---|
| **Tiny** | "convert this PLY to GLB", "what's the tri count of x.glb" | Just do it. No brainstorm, no plan. Still verify output. |
| **Asset** | "make a wooden crate for the Quest game" | `/forge-asset` flow. Ask only what's missing: style, target platform(s), hero vs background prop. |
| **Feature** | "add grab-and-throw", "build a main menu" | Superpowers `brainstorming` → `writing-plans` → `subagent-driven-development`, using the crew below. |
| **Project** | "new VR game about…", "port to Vision Pro" | `engine-selection` first, then Feature process per milestone. |
| **Improve over time** | "make the meshes better", "get Quest to 90 fps", "tune overnight" | `autoresearch-loop` (`/overnight-tune`). |

## 2. Which generator

| Input | Use |
|---|---|
| Photo of a **real object** | SAM 3D Objects (faithful reconstruction) — see `asset-pipeline` |
| Photo of a **person / body** | SAM 3D Body |
| Concept art / single clean image of an imagined thing | TRELLIS image-to-3D |
| Text only | Text → image first (or ask the user for a reference image), then TRELLIS image-to-3D. TRELLIS-text is the fallback, its README says image route is better. |
| Several views of one object | TRELLIS `run_multi_image` |
| Variations of an existing asset | TRELLIS-text `run_variant` (`example_variant.py`) |

Every generated asset, whatever the generator, goes through **asset-critic** and the **platform-budgets** gate before it is called done.

## 3. The crew (sub-agents in this plugin)

Main session = manager. Delegate, don't do everything inline.

- `game-designer` — mechanic specs, asset lists, comfort-aware design
- `asset-artist` — runs generators, post-processing, owns `asset-pipeline`
- `asset-critic` — read-only judge of renders + stats
- `xr-engineer` — engine code (Unity default; also Godot/Unreal), uses the `unity:using-unity` / Unreal skills if installed
- `perf-engineer` — profiling, enforces `platform-budgets`
- `playtest-qa` — test plans, comfort and interaction checklists

## 4. Process backbone

Superpowers is the default methodology when installed (brainstorming, writing-plans, subagent-driven-development,
systematic-debugging, verification-before-completion). Do **not** also run another plugin's parallel planning/TDD
skills for the same step — one methodology per step.

Borrowed from addyosmani/agent-skills (ideas, not the plugin): set the quality bar once as hard gates
(the budgets file), and *doubt* your own result — before declaring done, look for the reason it might be wrong.

## 5. Where things run

GPU work (TRELLIS, SAM 3D, training, autoresearch) runs on the GPU machine, see `gpu-remote`.
Never claim a generation, render or training result you did not actually run and read.
