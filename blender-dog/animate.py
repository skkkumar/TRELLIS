"""Nutmeg's 14-second performance, baked onto the rig as ordinary keyframes.

    python animate.py nutmeg_animated.blend
"""
import sys
import math
import bpy

import build
import pose

FPS = 24
SECONDS = 14.0
FRAMES = int(FPS * SECONDS)

# time: pose. A control keeps its value until a later key names it again.
KEYS = [
    (0.00, dict(smile=0.25, jaw=0.0, head_pitch=3, head_roll=0, head_yaw=0, gaze_x=0, gaze_y=0)),
    (0.70, dict(smile=0.25, head_roll=0, head_yaw=0, gaze_x=0, brow_L=0, brow_R=0, ear_L=0, ear_R=0)),
    (0.90, dict(gaze_x=0.85, gaze_y=0.1)),                                   # something over there
    (1.30, dict(head_yaw=24, head_pitch=-4, gaze_x=0.35, ear_L=0.7, ear_R=0.8, smile=0.05,
                brow_L=0.5, brow_R=0.5)),
    (1.90, dict(head_yaw=24, gaze_x=0.35, head_roll=0)),
    (2.10, dict(gaze_x=-0.2)),
    (2.45, dict(head_yaw=-3, head_roll=15, head_pitch=2, gaze_x=0, gaze_y=0, brow_L=1.0,
                brow_R=0.2, ear_R=1.0, ear_L=0.3, pucker=0.3, jaw=0.12, smile=0.0)),
    (3.05, dict(head_roll=15, pucker=0.3, wide_L=0.0, wide_R=0.0, lean_z=0.0, smile=0.0, jaw=0.1)),
    (3.25, dict(wide_L=1.0, wide_R=1.0, brow_L=1.2, brow_R=1.2, lean_z=0.07, head_roll=3,
                head_pitch=-5, pucker=0.8, jaw=0.45, ear_L=1.1, ear_R=1.1)),        # oh!
    (3.80, dict(wide_L=1.0, wide_R=1.0, pucker=0.8, jaw=0.45, smile=0.0, tongue_out=0.0)),
    (4.05, dict(wide_L=0.0, wide_R=0.0, pucker=0.0, jaw=1.3, smile=1.0, head_pitch=-10,
                brow_L=0.7, brow_R=0.7, tongue_out=0.5, lean_z=0.04)),              # big grin
    (5.35, dict(jaw=1.2, smile=1.0, head_pitch=-6, head_roll=-6, tongue_out=0.5, lids_L=0.0, lids_R=0.0)),
    (5.75, dict(jaw=0.12, smile=1.0, lids_L=1.0, lids_R=1.0, head_roll=-13, head_pitch=4,
                tongue_out=0.0, brow_L=0.4, brow_R=0.4, ear_L=-0.4, ear_R=-0.4, lean_z=0.0)),  # bliss
    (6.55, dict(lids_L=1.0, lids_R=1.0, smile=1.0, head_roll=-10, gaze_x=0, head_yaw=-3, jaw=0.12)),
    (7.00, dict(lids_L=0.48, lids_R=0.3, squint_L=0.75, squint_R=0.55, smile=-0.25, pucker=0.45,
                jaw=0.0, head_yaw=-25, head_roll=4, head_pitch=8, gaze_x=0.9, brow_L=-0.8,
                brow_R=0.8, brow_angle=0.55, lid_slant=0.55, ear_L=-0.2, ear_R=0.5)),  # suspicious
    (7.90, dict(head_yaw=-27, gaze_x=0.95, lids_L=0.48, lids_R=0.3, squint_L=0.75, squint_R=0.55,
                brow_angle=0.55, lid_slant=0.55, brow_L=-0.8, brow_R=0.8, pucker=0.45, smile=-0.25)),
    (8.30, dict(head_yaw=-6, head_pitch=14, head_roll=0, gaze_x=0, gaze_y=-0.8, lids_L=0.1,
                lids_R=0.1, squint_L=0, squint_R=0, brow_angle=0, lid_slant=0, brow_L=0.3,
                brow_R=0.3, smile=0.0, pucker=0.3, lean_z=-0.05)),                    # sniff
    (9.20, dict(head_pitch=12, gaze_y=-0.7, lids_L=0.1, lids_R=0.1, brow_L=0.3, brow_R=0.3,
                lid_slant=0.0, sneer=0.0, jaw=0.0, lean_z=-0.04, pucker=0.3)),
    (9.75, dict(head_pitch=-17, gaze_y=0.2, lids_L=0.9, lids_R=0.9, brow_L=1.0, brow_R=1.0,
                lid_slant=-0.8, sneer=1.0, jaw=0.65, lean_z=0.09, pucker=0.0, ear_L=-0.3,
                ear_R=-0.3)),                                                         # ah... ah...
    (9.92, dict(head_pitch=-19, jaw=0.75, lids_L=0.95, lids_R=0.95, sneer=1.0, lean_z=0.10)),
    (10.08, dict(head_pitch=23, jaw=0.2, lids_L=1.0, lids_R=1.0, squint_L=1, squint_R=1,
                 sneer=0.6, lean_z=-0.13, brow_L=-0.6, brow_R=-0.6, lid_slant=0.4)),  # CHOO
    (10.45, dict(head_pitch=14, head_yaw=-4, lids_L=1.0, lids_R=1.0, jaw=0.1, sneer=0.0,
                 lean_z=-0.05)),
    (11.55, dict(head_pitch=6, head_yaw=0, lids_L=1.0, lids_R=1.0, jaw=0.05, squint_L=0.5,
                 squint_R=0.5, lid_slant=0.0, brow_L=0, brow_R=0, lean_z=0.0)),
    (11.80, dict(lids_L=0.15, lids_R=0.15, squint_L=0, squint_R=0, gaze_y=0, gaze_x=0,
                 head_pitch=2, brow_L=0.5, brow_R=0.5, ear_L=0.2, ear_R=0.4)),
    (12.25, dict(lids_L=0.0, lids_R=0.0, smile=0.15, head_roll=0, squint_L=0, squint_R=0)),
    (12.50, dict(lids_R=1.0, lids_L=0.0, smile=0.85, head_roll=12, head_yaw=7, brow_R=-0.5,
                 brow_L=0.8, squint_L=0.1, jaw=0.25)),                                # wink
    (13.00, dict(lids_R=1.0, smile=0.85, head_roll=12, jaw=0.25, brow_R=-0.5, brow_L=0.8, tongue_out=0)),
    (13.30, dict(lids_R=0.0, smile=1.0, jaw=1.15, head_roll=8, head_yaw=0, head_pitch=-5,
                 brow_L=0.8, brow_R=0.8, squint_L=0, ear_L=0.8, ear_R=0.9, tongue_out=0.5)),
    (14.00, dict(lids_R=0.0, smile=1.0, jaw=1.15, head_roll=9, tongue_out=0.5)),
]

BLINKS = [0.55, 2.02, 4.9, 7.55, 8.75, 11.62, 11.98, 13.6]

# controls that move with weight: (frequency Hz, damping ratio)
SPRINGS = {"head_yaw": (2.3, 0.72), "head_pitch": (2.6, 0.7), "head_roll": (2.1, 0.68),
           "lean_z": (2.4, 0.65), "ear_L": (2.6, 0.38), "ear_R": (2.9, 0.34),
           "brow_L": (4.5, 0.6), "brow_R": (4.5, 0.6), "smile": (4.0, 0.85), "jaw": (5.5, 0.8)}


def ease(t):
    return t * t * t * (t * (6 * t - 15) + 10)


def sample(name, t):
    pts = [(k, v[name]) for k, v in KEYS if name in v]
    if not pts:
        return 0.0
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return pts[-1][1]


def window(t, a, b, fade=0.15):
    return max(0.0, min(1.0, (t - a) / fade, (b - t) / fade))


def performance():
    names = sorted({n for _, v in KEYS for n in v})
    state = {n: [sample(n, 0.0), 0.0] for n in SPRINGS}
    sub = 8
    dt = 1.0 / (FPS * sub)
    frames = []
    prev = None
    flop = {"L": [0.0, 0.0], "R": [0.0, 0.0]}
    sway = {"L": [0.0, 0.0], "R": [0.0, 0.0]}
    for f in range(FRAMES):
        for i in range(sub):
            t = (f + i / sub) / FPS
            for n, (hz, z) in SPRINGS.items():
                x, v = state[n]
                w = 2 * math.pi * hz
                v += (w * w * (sample(n, t + 0.06) - x) - 2 * z * w * v) * dt
                state[n] = [x + v * dt, v]
        t = f / FPS
        c = {n: sample(n, t) for n in names}
        c.update({n: state[n][0] for n in SPRINGS})

        # panting while grinning
        pant = window(t, 4.2, 5.35, 0.25) + window(t, 13.45, 14.5, 0.25)
        beat = math.sin(2 * math.pi * 3.6 * t)
        c["jaw"] += 0.14 * beat * pant
        c["lean_z"] += 0.012 * beat * pant
        c["tongue_up"] = 0.35 * math.sin(2 * math.pi * 3.6 * t - 1.2) * pant
        # sniffing
        sn = window(t, 8.35, 9.2)
        c["sniff"] = sn * math.sin(2 * math.pi * 6.5 * t) * (0.6 + 0.4 * math.sin(2 * math.pi * 1.6 * t))
        c["head_pitch"] += 1.6 * sn * abs(math.sin(2 * math.pi * 3.25 * t))
        c["head_yaw"] += 4.0 * sn * math.sin(2 * math.pi * 1.1 * t)
        # the post-sneeze head shake
        sh = window(t, 10.45, 11.45, 0.2)
        wob = math.sin(2 * math.pi * 4.2 * (t - 10.45))
        c["head_yaw"] += 17 * sh * wob
        c["head_roll"] += 9 * sh * math.sin(2 * math.pi * 4.2 * (t - 10.45) - 1.0)

        for b in BLINKS:
            d = (t - b) * FPS
            k = 0.0
            if -2.5 <= d <= 0:
                k = ease(1 + d / 2.5)
            elif 0 < d <= 4.5:
                k = 1 - ease(d / 4.5)
            for s in ("L", "R"):
                c["lids_" + s] = c.get("lids_" + s, 0) + (1 - c.get("lids_" + s, 0)) * k

        # small eye darts and breathing keep the holds alive
        c["gaze_x"] = c.get("gaze_x", 0) + 0.05 * math.floor(2 * math.sin(t * 2.3) * math.sin(t * 5.1) + 0.5)
        c["gaze_y"] = c.get("gaze_y", 0) + 0.03 * math.floor(2 * math.sin(t * 3.7 + 1) + 0.5)
        c["breath"] = math.sin(2 * math.pi * 0.45 * t)
        c["head_roll"] += 0.7 * math.sin(t * 1.7)
        c["head_pitch"] += 0.5 * math.sin(t * 2.3 + 2)

        # ears lag behind the head
        now = (c["head_pitch"], c["head_yaw"] + 0.6 * c["head_roll"], c.get("lean_z", 0))
        prev = prev or (now, now)
        acc_p = now[0] - 2 * prev[0][0] + prev[1][0]
        acc_z = (now[2] - 2 * prev[0][2] + prev[1][2]) * 60
        vel_y = now[1] - prev[0][1]
        prev = (now, prev[0])
        for s, hz in (("L", 2.5), ("R", 3.0)):
            for store, force in ((flop[s], -(acc_p * 2.2 + acc_z * 2.0)), (sway[s], -vel_y * 4.5)):
                x, v = store
                w = 2 * math.pi * hz
                for _ in range(sub):
                    v += (w * w * (force - x) - 2 * 0.22 * w * v) * dt
                    x += v * dt
                store[0], store[1] = x, v
            c["flop_" + s] = max(-22, min(22, flop[s][0]))
            c["sway_" + s] = max(-28, min(28, sway[s][0]))
        frames.append(c)
    return frames


def bake(rig):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, FRAMES
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    last = {}
    for i, c in enumerate(performance()):
        pose.apply(rig, c)
        for pb in rig.pose.bones:
            q = pb.rotation_quaternion.copy()
            if pb.name in last:
                q.make_compatible(last[pb.name])
                pb.rotation_quaternion = q
            last[pb.name] = q
            pb.keyframe_insert("location", frame=i + 1)
            pb.keyframe_insert("rotation_quaternion", frame=i + 1)
    sc.frame_set(1)


if __name__ == "__main__":
    out = sys.argv[-1] if sys.argv[-1].endswith(".blend") else "nutmeg_animated.blend"
    rig = build.build()
    bake(rig)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print("saved", out)
