# trellis-forge (personal Claude Code plugin)

AI 3D assets (TRELLIS, SAM 3D) → game-ready GLBs, and XR/mobile game work (Unity-first; Quest, PC VR,
Vision Pro, iOS/Android). Built from ideas in five repos: obra/superpowers, addyosmani/agent-skills,
karpathy/autoresearch, crewAIInc/crewAI, anthropics/claude-cookbooks.

## Install (on each machine you use Claude Code on: Finland GPU PC, laptop)

```bash
# 1. Process backbone
/plugin install superpowers@claude-plugins-official

# 2. This plugin, from a local clone of this repo/branch
/plugin marketplace add /path/to/TRELLIS/trellis-forge
/plugin install trellis-forge@trellis-forge-local
```
Installed at user scope, so it works in every project (Unity game repos too), not just TRELLIS.

On the GPU PC also set `TRELLIS_ROOT=/path/to/TRELLIS` and `TRELLIS_MODEL=/path/to/local/TRELLIS-image-large`,
and put your SAM 3D run commands in `~/.config/trellis-forge/config.json` (see `skills/asset-pipeline/SKILL.md`).

## What's inside

| Kind | Name | Comes from |
|---|---|---|
| Skill | `forge-router` — sizes each request and picks the route | superpowers' "use the right skill" idea, made lighter |
| Skill | `engine-selection` — Unity default, Godot for prototypes, Unreal for PCVR showpieces | — |
| Skill | `platform-budgets` + `budgets.json` — hard limits per platform/class | agent-skills' constraint-driven quality gates |
| Skill | `asset-pipeline` + `forge.py`, `glb_stats.py` — TRELLIS / SAM 3D → GLB → scale → budget | — |
| Skill | `asset-critic` — rubric, PASS/FAIL, one top fix | cookbook evaluator-optimizer + vision |
| Skill | `autoresearch-loop` + `score_trellis.py` — overnight keep/discard tuning | karpathy/autoresearch |
| Skill | `gpu-remote` — Finland GPU PC from India, what must stay local | — |
| Skill | `cookbook-recipes` — which notebook for which problem; crewAI vs Agent SDK | claude-cookbooks, crewAI |
| Agents | game-designer, asset-artist, asset-critic, xr-engineer, perf-engineer, playtest-qa | crewAI roles, as Claude Code sub-agents |
| Commands | `/forge-asset`, `/xr-feature`, `/overnight-tune` | agent-skills' lifecycle commands |

## Tested / not tested

- `glb_stats.py`: tested (pass, over-budget, texture size, rescale + pivot, bad file).
- `forge.py`, `score_trellis.py`: written against this repo's TRELLIS API, syntax-checked, **not yet run on a GPU**.
  First thing to do on the Finland PC: `python trellis-forge/skills/asset-pipeline/scripts/forge.py --image assets/example_image/T.png --out out/T`.
- SAM 3D: adapter by configured command only; needs your install path.
