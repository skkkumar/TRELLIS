---
name: engine-selection
description: Use when starting a new game/app or porting one, or when asked "Unity, Godot or Unreal?". Gives the default engine per target (Quest, PCVR, Apple Vision Pro, iOS/Android) and the reasons.
---

# Engine selection

Targets in scope: **Meta Quest** (standalone), **PC VR**, **Apple Vision Pro** (later), **mobile phones** (iOS/Android).

## Default: Unity 6 LTS — one codebase for every target

| Target | Unity route |
|---|---|
| Quest | Android build, OpenXR + Meta XR SDK, URP, XR Interaction Toolkit |
| PC VR | OpenXR (SteamVR / Meta Link), same project |
| Vision Pro | visionOS build (fully immersive mode, or PolySpatial for mixed reality). Needs a Mac + Xcode. **Check current Unity licence terms for visionOS before committing** |
| Mobile | iOS/Android, AR Foundation for AR, or plain 3D |
| Assets | GLB import via glTFast — TRELLIS/SAM 3D GLBs drop straight in |

Why Unity wins here: it is the only engine with mature, supported paths to **all four** targets from one project,
the biggest XR sample/tooling ecosystem, and light enough for Quest and phones.

## When to pick something else

| Engine | Pick it when | Avoid because |
|---|---|---|
| **Godot 4** | Fast prototypes, game jams, small mobile or Quest/PCVR titles, zero licence cost, tiny builds | No Vision Pro path; smaller XR ecosystem |
| **Unreal 5** | PC-VR-only showpiece where visual fidelity is the product | Heavy on Quest and phones; Vision Pro support limited; C++/Blueprint overhead |

Rule of thumb: **ship in Unity, prototype in Godot if speed matters, Unreal only for high-end PCVR.**

## Project conventions (Unity)

- URP, Linear colour, single-pass instanced stereo, fixed foveated rendering on Quest.
- One scene per platform profile only if needed; prefer build profiles + quality levels driven by `platform-budgets`.
- Assets: `Assets/Generated/<asset-name>/` with the GLB, `stats.json`, and the critic's `review.md` next to it.
- Interaction: XR Interaction Toolkit; comfort defaults on (snap turn, teleport + optional smooth locomotion, vignette).
