# Agent Toolkit Plan: making 5 agent repos work for TRELLIS + VR game work

Goal: when you later ask Claude Code something like *"make a low-poly sci-fi crate for our Quest game"*,
*"add a grab-and-throw mechanic"*, or *"tune TRELLIS overnight for better meshes"*, the right
methodology from these five repos kicks in automatically, without you naming it.

## 1. What each repo actually is (and how it plugs into Claude Code)

| Repo | What it really is | Plugs in as | Verdict |
|---|---|---|---|
| **obra/superpowers** | A Claude Code **plugin**: 14 skills (brainstorming, writing-plans, subagent-driven-development, TDD, systematic-debugging, verification-before-completion, worktrees, code review…) + a SessionStart hook that forces skill use | `/plugin install superpowers@claude-plugins-official` | **Install as-is.** This becomes the process backbone: brainstorm → plan → build → verify. |
| **addyosmani/agent-skills** | Also a Claude Code **plugin**: ~25 skills, 10 commands (`/spec /plan /build /test /review /ship /webperf /constraints…`), 5 subagents (code-reviewer, test-engineer, security-auditor, perf/a11y auditors), hooks | `/plugin marketplace add addyosmani/agent-skills` then `/plugin install agent-skills@addy-agent-skills` | **Install, but don't run both bootstraps blindly** (see §3). Its unique value: performance-optimization, constraint-driven-development (quality gates), doubt-driven-development, observability, the reviewer/test agents. |
| **karpathy/autoresearch** | *Not* a plugin. A pattern: one editable file + one frozen eval + fixed time budget + `results.tsv` + git keep/discard loop, driven by `program.md` ("a super lightweight skill") | **We write our own skill** generalizing `program.md` | **Port the pattern.** This is the "agent that keeps improving" — perfect for overnight TRELLIS tuning and VR frame-time tuning. |
| **crewAIInc/crewAI** | A **Python runtime framework** (Agents with role/goal, Tasks, Crews, Flows, manager process). Runs outside Claude Code, calls LLM APIs itself. | Two options: (a) mirror its roles as **Claude Code subagents** (`.claude/agents/*.md`); (b) a real crewAI **Flow** for a headless asset factory | **Use (a) now, (b) later.** Inside Claude Code, subagents *are* the crew; the main session is the manager. Use crewAI proper only when you want a pipeline running unattended on a server (e.g. batch-generating 200 props). |
| **anthropics/claude-cookbooks** | Reference notebooks: agent patterns (evaluator-optimizer, orchestrator-workers), vision best practices, custom Skills, Agent SDK, Managed Agents, tool use | A **reference skill** that points Claude at the right recipe, plus code we copy | **Mine it.** Key recipes: `patterns/agents/evaluator_optimizer.ipynb` (asset critic loop), `multimodal/best_practices_for_vision.ipynb` (Claude grading TRELLIS renders), `skills/notebooks/03_skills_custom_development.ipynb`, `claude_agent_sdk/` (hosting the asset factory later). |

## 2. The idea: a project plugin called `trellis-forge`

Two installed plugins give general engineering discipline. One in-repo plugin adds what's specific to
**3D asset generation + VR games**, and wires the other three repos' ideas into it.

```
.claude/
  settings.json              # enables superpowers + agent-skills marketplaces for everyone on the repo
  CLAUDE.md (repo root)      # routing table: "if the request is X, use skill Y"
  skills/
    trellis-asset-pipeline/  # text → image → TRELLIS → GLB → VR-ready checks
    asset-critic/            # evaluator-optimizer: render views, Claude vision scores vs rubric, retry
    vr-perf-budget/          # Quest/PCVR budgets: tris, draw calls, texture sizes, 72/90/120 fps frame time
    autoresearch-loop/       # generalized program.md: edit file, frozen eval, time budget, results.tsv, keep/discard
    cookbook-recipes/        # index: which cookbook notebook to read for which problem
  agents/                    # the "crew" (CrewAI roles as Claude Code subagents)
    game-designer.md         # turns an idea into a mechanic spec + asset list
    asset-artist.md          # runs TRELLIS, owns trellis-asset-pipeline
    asset-critic.md          # read-only, vision-grades renders, returns pass/fail + fixes
    vr-engineer.md           # Unity/Unreal/WebXR implementation
    perf-engineer.md         # profiles and enforces vr-perf-budget
    playtest-qa.md           # comfort/interaction checklist, test plans
  commands/
    forge-asset.md           # /forge-asset "<prompt>" → full asset pipeline with critic loop
    vr-feature.md            # /vr-feature "<mechanic>" → brainstorm → plan → crew build → verify
    overnight-tune.md        # /overnight-tune <target> → autoresearch loop
```

### How the five repos combine in each flow

**Flow A — "Make me an asset" (`/forge-asset`)**
1. *Superpowers brainstorming* asks 2–3 sharp questions (style, scale, poly budget, platform).
2. `asset-artist` subagent: text→image (recommended over TRELLIS-text per our README), then
   `TrellisImageTo3DPipeline` → `postprocessing_utils.to_glb(simplify=…, texture_size=…)`.
3. `asset-critic` subagent (*cookbook evaluator-optimizer + vision*): renders 4–8 turntable views
   with `render_utils`, scores silhouette / texture / prompt match / artifacts against a rubric;
   on fail, returns concrete fixes (new seed, different input image, more simplify). Max N rounds.
4. *vr-perf-budget* gate (*addy constraint-driven-development*): triangle count, texture size,
   real-world scale (metres), pivot at base, single material where possible. Hard fail = not delivered.
5. *Superpowers verification-before-completion*: show the GLB stats + render sheet as evidence.

**Flow B — "Build a VR feature" (`/vr-feature`)**
1. Superpowers `brainstorming` → spec; `writing-plans` → small tasks.
2. Manager (main session) dispatches the crew: `game-designer` → `vr-engineer` (uses the
   Unity / Unreal skills already available) → `asset-artist` for any needed props.
3. Superpowers `subagent-driven-development` + `requesting-code-review`; addy `test-engineer`.
4. `perf-engineer` checks frame time against `vr-perf-budget`; `playtest-qa` runs the comfort checklist
   (locomotion, vignette, hand reach, text legibility).

**Flow C — "Keep improving it overnight" (`/overnight-tune`)** — autoresearch pattern
| Target | Editable file | Frozen eval (never edited) | Budget |
|---|---|---|---|
| TRELLIS output quality | `configs/forge/sampler.json` (steps, cfg_strength, seeds, simplify, texture_size) | fixed prompt set → CLIP/vision score of renders + tri count penalty | N min per trial |
| TRELLIS fine-tune | `train.py` hyperparams / a config in `configs/` | fixed val split loss | fixed wall clock |
| VR scene perf | one shader/LOD/batching config | scripted camera path, median + p99 frame time on target device | fixed run length |

Each trial: git commit → run → grep metric → append `results.tsv` → keep (advance branch) or `git reset`.
Simplicity criterion from Karpathy carries over: a tiny gain that adds ugly complexity is discarded.

## 3. Pitfalls found while reading the repos

- **Bootstrap collision.** Superpowers' `using-superpowers` says *"if there is a 1% chance a skill applies,
  you MUST invoke it"*, and addy's plugin also has a session-start hook and overlapping skills
  (both have TDD, planning, code review, brainstorming/idea-refine). Installing both raw = duplicated,
  sometimes conflicting instructions. **Decision:** Superpowers owns the process (brainstorm/plan/execute/verify);
  from addy we lean on the *specialist* skills/agents only, and our CLAUDE.md routing table says so explicitly.
- **Superpowers is heavy for tiny asks.** Our routing table exempts one-liners ("convert this PLY to GLB")
  from the brainstorm → plan ceremony.
- **autoresearch's "NEVER STOP"** is right for a sandboxed GPU box overnight, wrong for a shared machine.
  Our skill keeps the loop but adds a trial cap, a cost/time cap, and a dedicated `autoresearch/<tag>` branch.
- **crewAI duplicates what Claude Code already does** (agents, delegation, memory). Only adopt the Python
  framework if/when we need an always-on service; then the Agent SDK recipes in the cookbook are the
  alternative to compare against.
- **GPU required.** TRELLIS and autoresearch need an NVIDIA GPU; this cloud container has none. Skills that
  run models must be used from your GPU machine (or a cloud GPU session); planning/code/review work anywhere.

## 4. Build order

1. **Install** the two plugins and commit `.claude/settings.json` so they load for this repo. *(10 min)*
2. **CLAUDE.md routing table** + `cookbook-recipes` skill. *(small)*
3. **`trellis-asset-pipeline` + `vr-perf-budget`** skills with a `scripts/forge.py` CLI
   (prompt/image → GLB + stats JSON + render sheet). This is the core tool everything else calls.
4. **`asset-critic`** subagent + skill (evaluator-optimizer), then `/forge-asset`.
5. **Crew subagents** + `/vr-feature` (once we know the engine).
6. **`autoresearch-loop`** skill + `/overnight-tune`, first target: TRELLIS sampler params on a fixed prompt set.
7. *(Later)* crewAI Flow or Agent SDK service for batch asset generation.

## 5. Decisions (2026-12-17)

1. **Engine**: Unity 6 by default (only engine reaching Quest, PCVR, Vision Pro and mobile from one project);
   Godot for fast prototypes; Unreal only for PCVR-only high-fidelity work. See `skkkumar/trellis-forge` → `skills/engine-selection`.
2. **Platforms**: Quest + PCVR now, Vision Pro and mobile later. Budgets in `skkkumar/trellis-forge` → `skills/platform-budgets/budgets.json`.
3. **GPU**: Finland PC, used from India over Tailscale/SSH or Claude Remote Control; headset/phone/Mac testing stays local.
   Containerise so it can move to an Indian GPU later. See `skkkumar/trellis-forge` → `skills/gpu-remote`.
4. **Generators**: TRELLIS for invented objects, SAM 3D (Objects/Body) for real objects and people.
5. **Packaging**: personal plugin, moved to its own private repo **skkkumar/trellis-forge**, installed at user scope.
6. **Superpowers vs Agent Skills**: Superpowers is the installed process backbone; Agent Skills is not installed
   (overlaps Superpowers, web-focused); its quality-gate and doubt ideas are folded into trellis-forge.
7. **gamedev-skills/awesome-gamedev-agent-skills** (added later): installed per part (unity, godot, disciplines,
   genres, workflows) for engine and game-craft detail. It has no XR coverage and only 2D-oriented asset generation,
   so trellis-forge keeps XR (`xr-essentials`), 3D generation and platform budgets; its Game Loop is used for quick
   flat/mobile prototypes, Superpowers for real project features.
