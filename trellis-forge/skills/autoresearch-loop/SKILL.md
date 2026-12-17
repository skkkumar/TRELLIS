---
name: autoresearch-loop
description: Use when asked to improve something measurable autonomously or overnight - TRELLIS sampler/post-process params, fine-tuning hyperparameters, XR frame time, build size. Karpathy's autoresearch pattern - one editable file, frozen eval, fixed time budget, results.tsv, git keep/discard - with safety caps.
---

# Autoresearch loop

Generalised from `karpathy/autoresearch/program.md`. The human edits *this* program; the agent edits only the target.

## Setup (with the user, once)
Agree and write down in `autoresearch/<tag>/program.md`:
1. **Editable file** — exactly one (e.g. `configs/forge/sampler.json`, a training config, one shader/LOD config).
2. **Frozen eval** — a command that prints one metric line, e.g. `score: 0.8123`. The agent never edits it,
   nor its data. State whether higher or lower is better.
3. **Time budget per trial** and a **kill timeout** (2× budget).
4. **Caps**: max trials (default 40) and max wall-clock hours (default 8). Karpathy's version never stops;
   ours stops at the caps because the GPU machine may be shared.
5. Branch `autoresearch/<tag>` from the current branch; `results.tsv` untracked with header
   `commit	metric	cost	status	description`.

Run the baseline first, unmodified.

## Loop
1. Change the editable file with one idea. 2. `git commit`. 3. Run: `<eval> > run.log 2>&1` (never stream logs
into context). 4. `grep '^score:' run.log`; empty → crash, `tail -n 50 run.log`, fix trivial bugs, else log crash.
5. Append to `results.tsv`. 6. Better → keep (branch advances). Equal/worse → `git reset --hard HEAD~1`.
7. Repeat until a cap. Do not ask "should I continue?" between trials.

**Simplicity criterion** (kept from the original): a tiny gain that adds ugly complexity is a discard; equal
score with simpler config is a keep.

## Ready-made targets

### A. TRELLIS output quality (GPU machine)
- Editable: `configs/forge/sampler.json` (seed list, ss/slat steps & cfg, simplify, texture_size).
- Eval: `python ${CLAUDE_PLUGIN_ROOT}/skills/autoresearch-loop/score_trellis.py --prompts autoresearch/prompts/ --config configs/forge/sampler.json`
  — a fixed set of 8–12 reference images; for each it runs forge.py and scores (image similarity of the
  renders to the reference, from CLIP) minus a triangle-budget penalty. Prints `score:`.
- Budget: ~1–2 min per image.

### B. XR frame time (Unity, device attached)
- Editable: one URP asset / quality settings / LOD config.
- Eval: scripted camera path in a benchmark scene; print median and p99 frame ms; `score: -p99_ms`.
- Needs a headset plugged into the machine running the loop.

### C. Fine-tuning (TRELLIS `train.py` + a config in `configs/`)
- Editable: the config. Eval: fixed val-split loss after a fixed wall-clock budget.

## Morning report
Summarise: baseline vs best, the 3 changes that mattered, crashes, and the `git diff` of the best config.
