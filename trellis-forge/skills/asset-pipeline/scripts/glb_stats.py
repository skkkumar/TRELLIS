#!/usr/bin/env python3
"""Measure a GLB and check it against platform-budgets/budgets.json.

Usage:
  glb_stats.py model.glb [--platform quest3 [--platform mobile ...]] [--class prop] [--fix-scale 0.5] [--out stats.json]

Prints JSON. Exit 0 = within budget (or no platform given), 1 = over budget, 2 = error.
--fix-scale H rescales the model so its height is H metres, puts the pivot at bottom centre,
and writes <name>.scaled.glb next to the input.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

BUDGETS = Path(__file__).resolve().parents[2] / "platform-budgets" / "budgets.json"


def texture_sizes(scene):
    sizes = []
    for geom in scene.geometry.values():
        mat = getattr(getattr(geom, "visual", None), "material", None)
        if mat is None:
            continue
        for attr in ("baseColorTexture", "metallicRoughnessTexture", "normalTexture", "emissiveTexture", "image"):
            img = getattr(mat, attr, None)
            if img is not None and hasattr(img, "size"):
                sizes.append(max(img.size))
    return sizes


def measure(path):
    scene = trimesh.load(path, force="scene")
    tris = sum(len(g.faces) for g in scene.geometry.values() if hasattr(g, "faces"))
    verts = sum(len(g.vertices) for g in scene.geometry.values() if hasattr(g, "vertices"))
    materials = {id(getattr(getattr(g, "visual", None), "material", None)) for g in scene.geometry.values()}
    materials.discard(id(None))
    lo, hi = scene.bounds
    size = (hi - lo).tolist()
    tex = texture_sizes(scene)
    return scene, {
        "file": str(path),
        "triangles": int(tris),
        "vertices": int(verts),
        "meshes": len(scene.geometry),
        "materials": len(materials),
        "max_texture": max(tex) if tex else 0,
        "bounds_min": lo.tolist(),
        "bounds_max": hi.tolist(),
        "size_m": size,
        "watertight": all(getattr(g, "is_watertight", False) for g in scene.geometry.values()),
    }


def check(stats, platforms, cls):
    budgets = json.loads(BUDGETS.read_text())["platforms"]
    failures = []
    for p in platforms:
        if p not in budgets:
            raise SystemExit(f"unknown platform {p!r}; known: {', '.join(budgets)}")
        b = budgets[p]["classes"][cls]
        if stats["triangles"] > b["tris"]:
            failures.append(f"{p}/{cls}: {stats['triangles']} tris > {b['tris']}")
        if stats["max_texture"] > b["texture"]:
            failures.append(f"{p}/{cls}: texture {stats['max_texture']}px > {b['texture']}px")
        if stats["materials"] > b["materials"]:
            failures.append(f"{p}/{cls}: {stats['materials']} materials > {b['materials']}")
    return failures


def fix_scale(scene, path, height):
    lo, hi = scene.bounds
    cur_h = hi[1] - lo[1]  # glTF is Y-up
    if cur_h <= 0:
        raise SystemExit("model has zero height; cannot rescale")
    s = height / cur_h
    centre = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    m = np.eye(4)
    m[:3, :3] *= s
    m[:3, 3] = -centre * s
    scene.apply_transform(m)
    out = Path(path).with_suffix(".scaled.glb")
    scene.export(out)
    return str(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("--platform", action="append", default=[])
    ap.add_argument("--class", dest="cls", default="prop", choices=["hero", "prop", "background"])
    ap.add_argument("--fix-scale", type=float, help="target height in metres; writes <name>.scaled.glb")
    ap.add_argument("--out", help="also write the JSON here")
    a = ap.parse_args()

    try:
        scene, stats = measure(a.glb)
    except Exception as e:  # unreadable file
        print(json.dumps({"error": str(e)}))
        return 2
    if a.fix_scale:
        stats["scaled_file"] = fix_scale(scene, a.glb, a.fix_scale)
        stats["size_m"] = (scene.bounds[1] - scene.bounds[0]).tolist()
    failures = check(stats, a.platform, a.cls) if a.platform else []
    stats.update({"platforms": a.platform, "class": a.cls, "pass": not failures, "failures": failures})
    text = json.dumps(stats, indent=2)
    print(text)
    if a.out:
        Path(a.out).write_text(text)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
