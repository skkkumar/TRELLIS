"""Turn a few friendly face controls into bone transforms.

Controls (all default 0): head_pitch (+ looks down), head_yaw (+ turns to screen
right), head_roll (+ tilts to screen right), lean_x, lean_z, jaw (0 closed,
1 modelled open, 1.4 wide), smile, pucker, sneer, lids_L/R (1 closed), wide_L/R,
squint_L/R, lid_slant (+ angry, - sad), brow_L/R (+ up), brow_angle (+ angry),
gaze_x, gaze_y, sniff, ear_L/R (+ perked), tongue_out, tongue_up, breath.
"""
import math
from mathutils import Matrix, Vector

from build import BONES, REST_OPEN, EYE_C

D = math.radians


def rot(ax, ang):
    return Matrix.Rotation(ang, 4, ax)


def about(pivot, m):
    p = Vector([float(v) for v in pivot])
    return Matrix.Translation(p) @ m @ Matrix.Translation(-p)


def move(x, y, z):
    return Matrix.Translation((x, y, z))


def set_delta(rig, name, delta):
    """delta is expressed in armature space, on top of the parent's motion."""
    pb = rig.pose.bones[name]
    rest = pb.bone.matrix_local
    pb.matrix_basis = rest.inverted() @ delta @ rest


def apply(rig, c):
    g = lambda k, d=0.0: c.get(k, d)
    breath = g("breath")
    set_delta(rig, "chest", move(0, 0, 0.012 * breath))
    hp, hy, hr = g("head_pitch"), g("head_yaw"), g("head_roll")
    for name, share in (("neck", 0.35), ("head", 0.65)):
        m = rot("Z", D(hy * share)) @ rot("Y", D(hr * share)) @ rot("X", D(hp * share))
        d = about(BONES[name], m)
        if name == "neck":
            d = move(g("lean_x"), 0, g("lean_z") + 0.008 * breath) @ d
        set_delta(rig, name, d)

    jaw = g("jaw")
    set_delta(rig, "jaw", about(BONES["jaw"], rot("X", REST_OPEN * (jaw - 1.0))))
    out, up = g("tongue_out"), g("tongue_up")
    set_delta(rig, "tongue", about(BONES["tongue"], rot("X", D(-6 * up))) @ move(0, -0.07 * out, 0.012 * min(1, max(0, 1 - jaw)) ))
    set_delta(rig, "tongue_tip", about(BONES["tongue_tip"], rot("X", D(-22 * up + 14 * out))) @ move(0, -0.08 * out, 0))

    smile, pucker, sneer, sniff = g("smile"), g("pucker"), g("sneer"), g("sniff")
    set_delta(rig, "muzzle", move(0, -0.012 * abs(sniff), 0.022 * sniff + 0.016 * sneer))
    for s, n in ((-1, "R"), (1, "L")):
        set_delta(rig, "mouth." + n, move(s * (0.055 * smile - 0.05 * pucker),
                                          0.055 * smile - 0.035 * pucker,
                                          0.135 * smile + 0.025 * sneer))
        set_delta(rig, "cheek." + n, move(s * 0.015 * smile, -0.012 * smile,
                                          0.055 * smile + 0.02 * sneer + 0.02 * g("squint_" + n)))

        lids, wide, sq = g("lids_" + n), g("wide_" + n), g("squint_" + n)
        # margin elevation in degrees; the two lids meet slightly below centre
        upper = 39 + 16 * wide - 6 * max(smile, 0)
        lower = -37 - 10 * wide + 22 * sq + 15 * max(smile, 0)
        meet = -8 + 10 * max(smile, 0)
        upper = upper + (meet - upper) * lids
        lower = lower + (meet - lower) * max(lids, 0.0)
        upper = min(max(upper, lower - 1.5), 90) - (3.5 if lids > 0.9 else 0)
        slant = rot("Y", D(s * g("lid_slant") * 17))
        e = EYE_C[s]
        # +rotation about X lifts the front of a lid
        set_delta(rig, "lid_up." + n, about(e, slant @ rot("X", D(-upper))))
        set_delta(rig, "lid_lo." + n, about(e, rot("Y", D(s * g("lid_slant") * 5)) @ rot("X", D(-lower))))
        set_delta(rig, "eye." + n, about(e, rot("Z", D(g("gaze_x") * 26)) @ rot("X", D(-g("gaze_y") * 20))))

        br, ba = g("brow_" + n), g("brow_angle")
        set_delta(rig, "brow." + n, about(BONES["brow." + n], rot("Y", D(-s * ba * 18))) @
                  move(-s * 0.025 * max(ba, 0), 0, 0.075 * br - 0.025 * max(ba, 0)))

        ear = g("ear_" + n)
        flop = g("flop_" + n)
        sway = g("sway_" + n)
        set_delta(rig, "ear1." + n, about(BONES["ear1." + n], rot("Y", D(-s * (13 * ear + 0.35 * flop))) @ rot("X", D(-6 * ear + 0.3 * sway))))
        set_delta(rig, "ear2." + n, about(BONES["ear2." + n], rot("Y", D(-s * (9 * ear + 0.7 * flop))) @ rot("X", D(0.6 * sway))))
        set_delta(rig, "ear3." + n, about(BONES["ear3." + n], rot("Y", D(-s * (6 * ear + 1.0 * flop))) @ rot("X", D(0.9 * sway))))
