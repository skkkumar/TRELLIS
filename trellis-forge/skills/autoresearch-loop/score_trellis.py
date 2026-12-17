#!/usr/bin/env python3
"""Frozen eval for autoresearch target A. DO NOT EDIT during a run.

For each reference image in --prompts: run forge.py with --config, then score
  CLIP image similarity (mean over the 8 colour views vs the reference)  - tri penalty.
Prints `score: X` (higher is better) and `cost_s: Y`.

Needs the TRELLIS env (transformers is already in its setup.sh). Run from the TRELLIS repo root.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORGE = HERE.parent / "asset-pipeline" / "scripts" / "forge.py"
STATS = HERE.parent / "asset-pipeline" / "scripts" / "glb_stats.py"
CLIP = "openai/clip-vit-large-patch14"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True, help="folder of reference .png/.jpg")
    ap.add_argument("--config", required=True)
    ap.add_argument("--work", default="autoresearch/_work")
    ap.add_argument("--platform", default="quest3")
    ap.add_argument("--cls", default="prop")
    ap.add_argument("--tri-penalty", type=float, default=0.1, help="score lost when at 2x the tri budget")
    a = ap.parse_args()

    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor

    budgets = json.loads((HERE.parent / "platform-budgets" / "budgets.json").read_text())
    tri_budget = budgets["platforms"][a.platform]["classes"][a.cls]["tris"]
    model = CLIPModel.from_pretrained(CLIP).cuda().eval()
    proc = CLIPProcessor.from_pretrained(CLIP)

    def embed(imgs):
        with torch.no_grad():
            x = proc(images=imgs, return_tensors="pt").to("cuda")
            e = model.get_image_features(**x)
        return torch.nn.functional.normalize(e, dim=-1)

    refs = sorted(p for p in Path(a.prompts).iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"})
    if not refs:
        sys.exit("no reference images found")
    t0, scores = time.time(), []
    for ref in refs:
        out = Path(a.work) / ref.stem
        subprocess.run([sys.executable, str(FORGE), "--image", str(ref), "--out", str(out), "--config", a.config],
                       check=True, stdout=subprocess.DEVNULL)
        views = [Image.open(p).convert("RGB") for p in sorted(out.glob("view_*.png"))]
        sim = (embed(views) @ embed([Image.open(ref).convert("RGB")]).T).mean().item()
        stats = json.loads(subprocess.run([sys.executable, str(STATS), str(out / "model.glb")],
                                          capture_output=True, text=True).stdout)
        over = max(0.0, stats["triangles"] / tri_budget - 1.0)
        s = sim - a.tri_penalty * min(over, 1.0)
        scores.append(s)
        print(f"{ref.name}\tsim={sim:.4f}\ttris={stats['triangles']}\tscore={s:.4f}", file=sys.stderr)
    print(f"score: {sum(scores) / len(scores):.6f}")
    print(f"cost_s: {time.time() - t0:.1f}")


if __name__ == "__main__":
    main()
