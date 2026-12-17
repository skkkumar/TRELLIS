#!/usr/bin/env python3
"""TRELLIS image(s) -> GLB + review renders + meta. Runs on the GPU machine, from the TRELLIS repo root
(or with TRELLIS_ROOT set).

  python forge.py --image ref.png --out out/crate --seed 1 --simplify 0.95 --texture-size 1024
  python forge.py --image a.png --image b.png --out out/chair            # multi-view conditioning
  python forge.py --image ref.png --out out/x --config sampler.json      # params from a JSON file (autoresearch)

Writes to --out:
  model.glb      textured mesh
  views.png      2x4 sheet: top row colour (Gaussians), bottom row mesh normals, 8 fixed yaws
  view_XX.png    the individual colour views (for the critic / scoring)
  meta.json      every parameter used + timings, so any result can be reproduced
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("SPCONV_ALGO", "native")
sys.path.insert(0, os.environ.get("TRELLIS_ROOT", os.getcwd()))

DEFAULTS = {
    "model": os.environ.get("TRELLIS_MODEL", "microsoft/TRELLIS-image-large"),  # may be a local path
    "seed": 1,
    "ss_steps": 12, "ss_cfg": 7.5,
    "slat_steps": 12, "slat_cfg": 3.0,
    "simplify": 0.95, "texture_size": 1024,
    "multi_mode": "stochastic",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", help="JSON file with any of: " + ", ".join(DEFAULTS))
    for k, v in DEFAULTS.items():
        ap.add_argument("--" + k.replace("_", "-"), type=type(v), default=None)
    ap.add_argument("--resolution", type=int, default=512)
    a = ap.parse_args()

    p = dict(DEFAULTS)
    if a.config:
        p.update(json.loads(Path(a.config).read_text()))
    for k in DEFAULTS:
        v = getattr(a, k)
        if v is not None:
            p[k] = v

    import numpy as np
    from PIL import Image
    from trellis.pipelines import TrellisImageTo3DPipeline
    from trellis.utils import postprocessing_utils, render_utils

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    pipe = TrellisImageTo3DPipeline.from_pretrained(p["model"])
    pipe.cuda()
    t_load = time.time() - t0

    images = [Image.open(i) for i in a.image]
    ss = {"steps": p["ss_steps"], "cfg_strength": p["ss_cfg"]}
    sl = {"steps": p["slat_steps"], "cfg_strength": p["slat_cfg"]}
    t1 = time.time()
    if len(images) == 1:
        res = pipe.run(images[0], seed=p["seed"], sparse_structure_sampler_params=ss, slat_sampler_params=sl)
    else:
        res = pipe.run_multi_image(images, seed=p["seed"], sparse_structure_sampler_params=ss,
                                   slat_sampler_params=sl, mode=p["multi_mode"])
    t_gen = time.time() - t1

    gs, mesh = res["gaussian"][0], res["mesh"][0]
    glb = postprocessing_utils.to_glb(gs, mesh, simplify=p["simplify"], texture_size=p["texture_size"])
    glb.export(out / "model.glb")

    yaws = [i * np.pi / 4 for i in range(8)]
    extr, intr = render_utils.yaw_pitch_r_fov_to_extrinsics_intrinsics(yaws, [0.35] * 8, 2, 40)
    opts = {"resolution": a.resolution, "bg_color": (1, 1, 1)}
    colour = render_utils.render_frames(gs, extr, intr, opts, verbose=False)["color"]
    normal = render_utils.render_frames(mesh, extr, intr, opts, verbose=False)["normal"]
    for i, im in enumerate(colour):
        Image.fromarray(im).save(out / f"view_{i:02d}.png")
    sheet = np.concatenate([np.concatenate(colour, 1), np.concatenate(normal, 1)], 0)
    Image.fromarray(sheet).resize((sheet.shape[1] // 2, sheet.shape[0] // 2)).save(out / "views.png")

    meta = {"params": p, "images": a.image, "seconds": {"load": round(t_load, 1), "generate": round(t_gen, 1),
            "total": round(time.time() - t0, 1)}}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({"out": str(out), **meta}))


if __name__ == "__main__":
    main()
