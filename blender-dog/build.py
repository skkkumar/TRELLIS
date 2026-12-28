"""Build "Nutmeg", an original scruffy puppy: meshes, rig, materials, fur, studio.

    python build.py [out.blend]          (bpy from pip, or blender -b -P build.py)

The dog faces -Y, Z is up, the head is about 1.7 units wide.
"""
import sys
import math
import numpy as np
import bpy
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
from skimage import measure

RNG = np.random.default_rng(7)

EYE_R = 0.255
EYE_C = {s: np.array([s * 0.362, -0.485, 0.17]) for s in (-1, 1)}
HINGE = np.array([0.0, -0.20, -0.30])
REST_OPEN = math.radians(19)          # jaw is modelled open; closing rotates it up
NOSE_C = np.array([0.0, -1.245, -0.08])
NOSE_K = 1.2


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rotx(p, ang, pivot):
    """Rotate points about the X axis through pivot (+ang drops the muzzle)."""
    q = p - pivot
    c, s = math.cos(ang), math.sin(ang)
    out = q.copy()
    out[..., 1] = c * q[..., 1] - s * q[..., 2]
    out[..., 2] = s * q[..., 1] + c * q[..., 2]
    return out + pivot


# ---------------------------------------------------------------- SDF helpers
def ellipsoid(p, c, r):
    q = p - np.array(c)
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def cone(p, a, b, ra, rb):
    a, b = np.array(a), np.array(b)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def lip_z(x):
    return -0.335 + 0.11 * np.clip(x / 0.45, -1.3, 1.3) ** 2


def upper_sdf(p):
    d = ellipsoid(p, (0, 0.05, 0.17), (0.80, 0.74, 0.70))
    for s in (-1, 1):
        d = smin(d, ellipsoid(p, (s * 0.42, -0.20, -0.14), (0.40, 0.40, 0.34)), 0.22)
        d = smin(d, ellipsoid(p, (s * 0.355, -0.52, 0.40), (0.27, 0.19, 0.13)), 0.16)
    m = cone(p, (0, -0.45, -0.07), (0, -0.98, -0.14), 0.37, 0.215)
    for s in (-1, 1):
        m = smin(m, ellipsoid(p, (s * 0.19, -0.96, -0.245), (0.25, 0.25, 0.170)), 0.09)
    d = smin(d, m, 0.17)
    # flat underside of the upper jaw (the lip line) and palate
    below = np.maximum(np.maximum(p[..., 2] - lip_z(p[..., 0]), p[..., 1] + 0.30),
                       -(p[..., 2] + 1.2))
    d = smax(d, -below, 0.035)
    d = smax(d, -ellipsoid(p, (0, -0.66, -0.34), (0.28, 0.43, 0.10)), 0.03)
    # eye sockets
    for s in (-1, 1):
        d = smax(d, -(np.linalg.norm(p - EYE_C[s], axis=-1) - EYE_R * 1.07), 0.035)
        d = smax(d, -ellipsoid(p, EYE_C[s] + (s * 0.015, -0.24, 0.0), (0.245, 0.23, 0.215)), 0.07)
    return d


def jaw_sdf(p):
    q = rotx(p, -REST_OPEN, HINGE)            # query in the closed pose
    d = cone(q, (0, -0.26, -0.43), (0, -0.92, -0.415), 0.31, 0.15)
    d = smin(d, ellipsoid(q, (0, -0.78, -0.44), (0.27, 0.27, 0.13)), 0.08)
    d = smax(d, q[..., 2] - (lip_z(q[..., 0]) - 0.004), 0.035)
    d = smax(d, -ellipsoid(q, (0, -0.68, -0.33), (0.235, 0.36, 0.115)), 0.03)
    return d


def body_sdf(p):
    d = cone(p, (0, 0.20, -0.30), (0, 0.36, -1.55), 0.47, 0.60)
    d = smin(d, ellipsoid(p, (0, 0.34, -1.95), (0.92, 0.68, 0.72)), 0.35)
    return d


def head_sdf(p):
    d = smin(upper_sdf(p), jaw_sdf(p), 0.02)
    return smin(d, body_sdf(p), 0.20)


def mesh_from_sdf(fn, lo, hi, vox, smooth=8):
    lo, hi = np.array(lo), np.array(hi)
    n = np.ceil((hi - lo) / vox).astype(int) + 1
    axes = [lo[i] + np.arange(n[i]) * vox for i in range(3)]
    vol = np.empty(n, np.float32)
    for i, x in enumerate(axes[0]):
        yy, zz = np.meshgrid(axes[1], axes[2], indexing="ij")
        vol[i] = fn(np.stack([np.full_like(yy, x), yy, zz], -1))
    v, f, _, _ = measure.marching_cubes(vol, 0.0, spacing=(vox,) * 3)
    v = v + lo
    f = f[:, ::-1]
    # Taubin smoothing
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    deg = np.bincount(e.ravel(), minlength=len(v))[:, None]
    for _ in range(smooth):
        for lam in (0.55, -0.57):
            acc = np.zeros_like(v)
            np.add.at(acc, e[:, 0], v[e[:, 1]])
            np.add.at(acc, e[:, 1], v[e[:, 0]])
            v = v + lam * (acc / deg - v)
    # make sure normals point outwards
    vol6 = np.einsum("ij,ij->", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))
    if vol6 < 0:
        f = f[:, ::-1]
    return v, f


def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, f[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- blender glue
def make_object(name, v, f, mat=None, col=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, t)) for t in f])
    me.update()
    if smooth:
        me.shade_smooth()
    if col is not None:
        a = me.attributes.new("col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    return ob


def srgb(*c):
    c = np.array(c) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def material(name, color=(0.5, 0.5, 0.5), rough=0.5, attr=False, coat=0.0,
             sss=0.0, bump=0.0, bump_scale=30.0, emit=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    if attr:
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "col"
        nt.links.new(a.outputs["Color"], bsdf.inputs["Base Color"])
    if bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = bump_scale
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.02
        nt.links.new(vor.outputs["Distance"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def hair_material():
    m = bpy.data.materials.new("fur")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.model = "CHIANG"
    h.parametrization = "COLOR"
    h.inputs["Roughness"].default_value = 0.36
    h.inputs["Radial Roughness"].default_value = 0.6
    h.inputs["Random Roughness"].default_value = 0.2
    h.inputs["Coat"].default_value = 0.1
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], h.inputs["Color"])
    nt.links.new(h.outputs["BSDF"], nt.nodes["Material Output"].inputs["Surface"])
    return m


# ---------------------------------------------------------------- coat colours
CREAM = srgb(247, 232, 208)
WHITE = srgb(252, 246, 236)
APRICOT = srgb(202, 156, 108)
COCOA = srgb(98, 64, 46)
CARAMEL = srgb(162, 112, 74)


def coat_colour(p, part="head"):
    """Nutmeg's markings: cocoa patch over one eye, white blaze, cream muzzle."""
    n = len(p)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    wob = 0.06 * (np.sin(11 * x + 5 * z) + np.sin(13 * z - 7 * y) + np.sin(9 * y + 8 * x))
    c = np.tile(APRICOT, (n, 1))

    def paint(colour, mask):
        nonlocal c
        m = np.clip(mask, 0, 1)[:, None]
        c = c * (1 - m) + colour * m

    if part in ("head", "lid"):
        patch = np.linalg.norm((p - np.array([0.46, -0.45, 0.30])) / np.array([0.40, 0.60, 0.44]), axis=1)
        paint(COCOA, smoothstep(1.25, 0.75, patch + wob * 2))
        paint(CARAMEL, smoothstep(1.2, 0.8, np.linalg.norm((p - np.array([-0.55, -0.2, 0.55])) / 0.42, axis=1) + wob * 2) * 0.6)
        muzzle = np.linalg.norm((p - np.array([0, -1.02, -0.30])) / np.array([0.50, 0.55, 0.40]), axis=1)
        paint(CREAM, smoothstep(1.3, 0.75, muzzle + wob))
        blaze_w = 0.075 + 0.05 * smoothstep(0.5, -0.1, z)
        paint(WHITE, smoothstep(blaze_w + 0.07, blaze_w - 0.02, np.abs(x + 0.02 + wob * 0.5))
              * smoothstep(0.1, -0.4, y) * smoothstep(-0.25, -0.05, z))
        # chin and bib
        paint(CREAM, smoothstep(-0.35, -0.6, z) * smoothstep(0.1, -0.2, y))
        bib = np.abs(x) - 0.30 - 0.12 * smoothstep(-0.8, -1.8, z)
        paint(WHITE, smoothstep(0.14, -0.08, bib + wob) * smoothstep(-0.55, -0.85, z) * smoothstep(0.25, -0.1, y))
    elif part == "ear_patch":
        paint(COCOA, np.full(n, 0.85))
    elif part == "ear":
        paint(CARAMEL, np.full(n, 0.75))
    if part == "head":
        for s in (-1, 1):       # soft eyebrow dots
            b = np.linalg.norm((p - np.array([s * 0.33, -0.66, 0.50])) / np.array([0.15, 0.22, 0.075]), axis=1)
            paint(CARAMEL if s < 0 else CREAM, smoothstep(1.35, 0.7, b + wob * 2) * 0.85)
    return np.clip(c, 0, 1)


# ---------------------------------------------------------------- ears
EAR_PATHS = {
    # s=-1: folded-over ear; s=+1: perkier ear with a floppy tip
    -1: [(-0.52, 0.02, 0.56), (-1.08, 0.00, 0.98), (-1.14, -0.24, 0.52), (-1.08, -0.42, -0.02)],
    1: [(0.50, 0.02, 0.54), (0.76, 0.06, 1.02), (1.08, 0.00, 1.18), (1.20, -0.55, 0.66)],
}


def bezier(P, t):
    P = np.array(P)
    t = np.asarray(t)[..., None]
    u = 1 - t
    return u**3 * P[0] + 3 * u * u * t * P[1] + 3 * u * t * t * P[2] + t**3 * P[3]


def ear_mesh(side, nu=44, nv=26):
    P = EAR_PATHS[side]
    ts = np.linspace(0, 1, nu)
    c = bezier(P, ts)
    tang = np.gradient(c, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    front = np.array([side * 0.15, -1.0, 0.15])
    across = np.cross(tang, front)
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    nrm = np.cross(across, tang)
    nrm *= np.where(nrm @ front < 0, -1, 1)[:, None]
    width = 0.37 * np.clip(1 - ts**1.7, 0, 1)**0.8 * (0.90 + 0.45 * np.sin(np.pi * np.clip(ts * 1.1, 0, 1))) + 0.02
    V, S, INNER = [], [], []
    vs = np.linspace(-1, 1, nv)
    for layer in (1, -1):
        for i in range(nu):
            for v in vs:
                cup = 0.10 * (v * v - 0.4) * (1 - ts[i] * 0.5)
                thick = 0.055 * (1 - 0.6 * ts[i]) * math.sqrt(max(1 - v * v, 0)) + 0.004
                V.append(c[i] + across[i] * v * width[i] + nrm[i] * (cup + layer * thick))
                S.append(ts[i])
                INNER.append((layer > 0) * max(0.0, 1 - abs(v) * 1.25) * float(smoothstep(0.95, 0.5, ts[i])))
    F = []
    for l in range(2):
        o = l * nu * nv
        for i in range(nu - 1):
            for j in range(nv - 1):
                a, b, cc, d = o + i * nv + j, o + (i + 1) * nv + j, o + (i + 1) * nv + j + 1, o + i * nv + j + 1
                q = [(a, b, cc), (a, cc, d)]
                if l == 1:
                    q = [t[::-1] for t in q]
                F += q
    V, F = np.array(V), np.array(F)
    # weld the two layers along the rim
    remap = np.arange(len(V))
    for i in range(nu):
        for j in (0, nv - 1):
            remap[nu * nv + i * nv + j] = i * nv + j
    for j in range(nv):
        remap[nu * nv + (nu - 1) * nv + j] = (nu - 1) * nv + j
    F = remap[F]
    used = np.unique(F)
    new = -np.ones(len(V), int)
    new[used] = np.arange(len(used))
    V, F, S, INNER = V[used], new[F], np.array(S)[used], np.array(INNER)[used]
    tri_n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = vertex_normals(V, F)
    # orient: the front layer must face forwards
    front_faces = INNER[F].mean(1) > 0.3
    if (tri_n[front_faces] @ front).sum() < 0:
        F = F[:, ::-1]
    return V, F, S, INNER


# ---------------------------------------------------------------- rig
BONES = {}


def build_rig():
    arm = bpy.data.armatures.new("NutmegRig")
    ob = bpy.data.objects.new("NutmegRig", arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, head, parent=None, tail=None, length=0.18):
        b = arm.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail) if tail is not None else Vector(head) + Vector((0, 0, length))
        if parent:
            b.parent = arm.edit_bones[parent]
        BONES[name] = np.array(head, float)

    bone("chest", (0, 0.35, -2.1), length=0.5)
    bone("neck", (0, 0.30, -1.0), "chest", length=0.4)
    bone("head", (0, 0.20, -0.30), "neck", length=0.6)
    bone("jaw", HINGE, "head", tail=HINGE + (0, -0.6, -0.2))
    bone("tongue", (0, -0.55, -0.52), "jaw", tail=(0, -0.9, -0.62))
    bone("tongue_tip", (0, -0.82, -0.60), "tongue", tail=(0, -1.05, -0.66))
    bone("muzzle", (0, -0.95, -0.10), "head", tail=(0, -1.3, -0.10))
    for s, n in ((-1, "R"), (1, "L")):
        e = EYE_C[s]
        bone("eye." + n, e, "head", tail=e + (0, -0.35, 0))
        bone("lid_up." + n, e, "head", tail=e + (s * 0.3, 0, 0))
        bone("lid_lo." + n, e, "head", tail=e + (s * 0.3, 0, -0.04))
        bone("brow." + n, (s * 0.35, -0.66, 0.46), "head", length=0.14)
        bone("mouth." + n, (s * 0.33, -0.66, -0.27), "head", length=0.1)
        bone("cheek." + n, (s * 0.46, -0.55, -0.12), "head", length=0.12)
        P = EAR_PATHS[s]
        prev = "head"
        for k, t in enumerate((0.0, 0.34, 0.66)):
            nm = f"ear{k + 1}.{n}"
            bone(nm, bezier(P, t), prev, tail=bezier(P, t + 0.33))
            prev = nm
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def skin(ob, rig, weights):
    """weights: {bone: array}; rows are normalised to 1."""
    names = list(weights)
    W = np.stack([weights[n] for n in names], 1)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    for k, n in enumerate(names):
        g = ob.vertex_groups.new(name=n)
        idx = np.nonzero(W[:, k] > 0.002)[0]
        q = np.round(W[idx, k] * 200) / 200
        for val in np.unique(q):
            g.add(idx[q == val].tolist(), float(val), "REPLACE")
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    ob.parent = rig


def parent_bone(ob, rig, bone):
    ob.parent = rig
    ob.parent_type = "BONE"
    ob.parent_bone = bone
    b = rig.data.bones[bone]
    rest = rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ob.matrix_parent_inverse = rest.inverted()


def jaw_weight(v):
    du, dj = upper_sdf(v), jaw_sdf(v)
    q = rotx(v, -REST_OPEN, HINGE)
    # sharp split at the lips, soft stretch towards the cheeks and throat
    soft = 0.035 + 0.30 * smoothstep(-0.75, -0.25, v[:, 1])
    w = smoothstep(-1, 1, (du - dj) / soft)
    w *= smoothstep(-0.12, -0.34, v[:, 1]) * smoothstep(-1.05, -0.75, q[:, 2])
    return w


def head_weights(v):
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    headw = smoothstep(-1.0, -0.35, z - 0.35 * np.clip(y, -0.3, 0.6))
    neckw = smoothstep(-2.0, -1.2, z) * (1 - headw)
    chest = 1 - headw - neckw

    def g(c, r):
        return np.exp(-np.sum(((v - np.array(c)) / np.array(r)) ** 2, 1))

    jw = jaw_weight(v)
    face = {}
    lipmask = 1 - 0.8 * jw
    for s, n in ((-1, "R"), (1, "L")):
        face["brow." + n] = 0.95 * g((s * 0.34, -0.62, 0.45), (0.22, 0.28, 0.13))
        face["mouth." + n] = 0.9 * g((s * 0.33, -0.66, -0.30), (0.17, 0.30, 0.13))
        face["cheek." + n] = 0.75 * g((s * 0.45, -0.52, -0.08), (0.22, 0.30, 0.15)) * lipmask
    face["muzzle"] = 0.9 * g((0, -1.17, -0.08), (0.26, 0.24, 0.17)) * (1 - jw)
    total = sum(face.values())
    scale = np.minimum(1, (1 - jw) / np.maximum(total, 1e-9))
    for k in face:
        face[k] = face[k] * scale * headw
    used = sum(face.values())
    w = {"chest": chest, "neck": neckw, "jaw": jw * headw,
         "head": np.clip(headw - jw * headw - used, 0, 1)}
    w.update(face)
    return w


# ---------------------------------------------------------------- fur
def uv_atlas(ob):
    """One private UV cell per triangle, so hair roots can follow the skin."""
    me = ob.data
    nf = len(me.polygons)
    g = int(math.ceil(math.sqrt(nf)))
    cell = np.stack([np.arange(nf) % g, np.arange(nf) // g], 1).astype(float)
    corners = np.array([[0.1, 0.1], [0.9, 0.1], [0.1, 0.9]])
    uv = (cell[:, None, :] + corners[None]) / g
    lay = me.uv_layers.new(name="fur_uv")
    lay.data.foreach_set("uv", uv.astype(np.float32).ravel())
    return uv


def deform_group():
    ng = bpy.data.node_groups.get("fur_follow")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("fur_follow", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    i, o = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    d = ng.nodes.new("GeometryNodeDeformCurvesOnSurface")
    ng.links.new(i.outputs[0], d.inputs[0])
    ng.links.new(d.outputs[0], o.inputs[0])
    return ng


def curves_object(name, pts, radius, col, mat):
    n, k, _ = pts.shape
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([k] * n)
    cu.points.foreach_set("position", pts.astype(np.float32).ravel())
    r = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", radius.astype(np.float32).ravel())
    a = cu.attributes.new("col", "FLOAT_COLOR", "CURVE")
    a.data.foreach_set("color", np.c_[col, np.ones(n)].astype(np.float32).ravel())
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sample_surface(v, f, density):
    """Scatter roots: density is strands per unit area, per vertex."""
    area = 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    lam = area * density[f].mean(1)
    cnt = RNG.poisson(lam)
    tri = np.repeat(np.arange(len(f)), cnt)
    r1, r2 = np.sqrt(RNG.random(len(tri))), RNG.random(len(tri))
    bary = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    return tri, bary


def groom(root, nrm, flow, length, lift, droop, curl, clump, clump_amt, k=6, frizz=0.14):
    n = len(root)
    t = flow - np.sum(flow * nrm, 1, keepdims=True) * nrm
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    d = t * np.cos(lift)[:, None] + nrm * np.sin(lift)[:, None]
    d += RNG.normal(0, frizz, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    L = length * RNG.uniform(0.7, 1.2, n)
    s = np.linspace(0, 1, k)[None, :, None]
    pts = root[:, None, :] + d[:, None, :] * (L[:, None, None] * s)
    pts = pts + np.array([0, 0, -1.0]) * (droop * L)[:, None, None] * s**2
    ph = RNG.uniform(0, 6.28, (n, 1, 1))
    side = np.cross(d, nrm)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    pts = pts + side[:, None, :] * (np.sin(s * 5.0 + ph) * s) * (curl * L)[:, None, None]
    # clumping: pull tips towards a neighbouring guide strand
    if clump:
        ng = max(1, n // clump)
        gi = RNG.choice(n, ng, replace=False)
        _, near = cKDTree(root[gi]).query(root)
        g = pts[gi][near]
        a = clump_amt[:, None, None] * s**1.4 if np.ndim(clump_amt) else clump_amt * s**1.4
        pts = pts * (1 - a) + g * a
    return pts


def fur_on(ob, v, f, cols_fn, style, mat, name, rig_bone=None, rig=None):
    """style(p, n) -> dict(density, length, lift, droop, curl, clump, radius, flow)."""
    vn = vertex_normals(v, f)
    dens = style(v, vn)["density"]
    tri, bary = sample_surface(v, f, dens)
    if not len(tri):
        return
    root = np.einsum("ij,ijk->ik", bary, v[f[tri]])
    nrm = np.einsum("ij,ijk->ik", bary, vn[f[tri]])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    st = style(root, nrm)
    pts = groom(root, nrm, st["flow"], st["length"], st["lift"], st["droop"],
                st["curl"], 14, st["clump"])
    col = cols_fn(root)
    col = col * RNG.uniform(0.82, 1.16, (len(root), 1))
    light = RNG.random(len(root)) < 0.07
    col[light] = col[light] * 0.5 + 0.5 * WHITE
    col = np.clip(col, 0, 1)
    rad = st["radius"][:, None] * np.linspace(1.0, 0.12, pts.shape[1])[None, :]
    cu = curves_object(name, pts, rad, col, mat)
    if rig_bone:
        parent_bone(cu, rig, rig_bone)
    else:
        uvs = uv_atlas(ob) if "fur_uv" not in ob.data.uv_layers else None
        ruv = np.einsum("ij,ijk->ik", bary, uvs[tri])
        a = cu.data.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE")
        a.data.foreach_set("vector", ruv.astype(np.float32).ravel())
        cu.data.surface = ob
        cu.data.surface_uv_map = "fur_uv"
        ob.add_rest_position_attribute = True
        m = cu.modifiers.new("follow", "NODES")
        m.node_group = deform_group()
        cu.parent = ob.parent
    print(name, len(root), "strands")
    return cu


def nose_dist(p):
    return ellipsoid(p, NOSE_C, (0.225, 0.165, 0.158))


def head_style(p, n):
    N = len(p)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    ax = np.abs(x)
    side = np.where(x >= 0, 1.0, -1.0)

    def g(c, r, mirror=True):
        q = p.copy()
        if mirror:
            q[:, 0] = ax
        return np.exp(-np.sum(((q - np.array(c)) / np.array(r)) ** 2, 1))

    # flow: away from the nose over the face, down on the neck
    flow = p - np.array([0, -1.30, -0.05])
    flow /= np.linalg.norm(flow, axis=1, keepdims=True)
    neck = smoothstep(-0.45, -0.9, z)[:, None]
    flow = flow * (1 - neck) + np.array([0, 0.1, -1.0]) * neck + neck * np.stack([side * 0.15, 0 * z, 0 * z], 1)

    def blend(m, vec):
        nonlocal flow
        m = m[:, None]
        flow = flow * (1 - m) + vec * m

    mous = g((0.22, -1.02, -0.24), (0.22, 0.28, 0.16))
    blend(mous, np.stack([side * 0.9, 0.35 + 0 * z, -0.55 + 0 * z], 1))
    brow = g((0.34, -0.60, 0.47), (0.22, 0.24, 0.10))
    blend(brow, np.stack([side * 0.75, -0.05 + 0 * z, 0.62 + 0 * z], 1))
    crown = g((0, -0.25, 0.85), (0.35, 0.45, 0.25), False)
    blend(crown, np.stack([x * 0.8 - 0.1, -0.1 + 0 * z, 1.0 + 0 * z], 1))
    chin = smoothstep(-0.45, -0.6, z) * smoothstep(-0.3, -0.6, y)
    blend(chin, np.stack([side * 0.15, -0.15 + 0 * z, -1.0 + 0 * z], 1))

    length = np.full(N, 0.125)
    length += 0.05 * smoothstep(-0.2, 0.3, y)                       # back of head
    length -= 0.085 * g((0, -1.05, -0.02), (0.28, 0.30, 0.17), False)  # bridge
    length -= 0.065 * g((0.33, -0.66, 0.17), (0.30, 0.30, 0.27))       # eye area
    length += 0.11 * mous + 0.10 * brow + 0.14 * crown + 0.07 * chin
    length += 0.19 * g((0.66, -0.20, -0.22), (0.24, 0.45, 0.28))       # cheek ruff
    length += 0.10 * smoothstep(-0.7, -1.3, z) + 0.05 * g((0, -0.2, -1.2), (0.45, 0.6, 0.5), False)
    length = np.clip(length, 0.028, 0.34)

    lift = np.full(N, 0.42) + 0.25 * crown + 0.1 * brow - 0.15 * mous - 0.2 * neck[:, 0]
    droop = 0.10 + 0.20 * mous + 0.12 * neck[:, 0] - 0.08 * crown - 0.05 * brow
    curl = np.full(N, 0.07) + 0.05 * neck[:, 0]
    clump = np.clip(0.45 + 0.35 * mous + 0.2 * neck[:, 0] + 0.2 * crown, 0, 0.85)

    dens = np.full(N, 9500.0) + 3500 * g((0, -0.9, -0.1), (0.55, 0.5, 0.45), False)
    dens *= smoothstep(-0.005, 0.045, nose_dist(p))
    for s in (-1, 1):
        dist = np.linalg.norm((p - (EYE_C[s] + (s * 0.012, -0.215, 0))) / np.array([0.232, 0.19, 0.195]), axis=1)
        dens *= smoothstep(0.95, 1.2, dist)
        dens *= smoothstep(1.06, 1.16, np.linalg.norm(p - EYE_C[s], axis=1) / EYE_R)
    dens *= mouth_clear(p)
    dens *= smoothstep(-2.45, -2.1, z)
    near_mouth = np.exp(-((z - lip_z(x) + 0.03) / 0.12) ** 2) * smoothstep(-0.3, -0.6, y)
    length *= 1 - 0.68 * near_mouth * (1 - 0.6 * smoothstep(0.25, 0.4, ax))
    radius = np.full(N, 0.00265) * (1 - 0.3 * g((0, -0.9, 0.0), (0.45, 0.45, 0.45), False))
    return dict(density=dens, length=length, lift=lift, droop=droop, curl=curl,
                clump=clump, radius=radius, flow=flow)


def mouth_clear(p):
    """0 inside the mouth and on the lips, 1 elsewhere."""
    a = ellipsoid(p, (0, -0.66, -0.34), (0.30, 0.45, 0.12))
    q = rotx(p, -REST_OPEN, HINGE)
    b = ellipsoid(q, (0, -0.68, -0.33), (0.255, 0.38, 0.13))
    gap = ((q[:, 2] > lip_z(q[:, 0]) - 0.035) & (p[:, 2] < lip_z(p[:, 0]) + 0.012) & (p[:, 1] < -0.45) & (np.minimum(a, b) < 0.07))
    return smoothstep(0.0, 0.035, np.minimum(a, b)) * np.where(gap, 0.0, 1.0)


def ear_style(side, V, S, INNER):
    P = EAR_PATHS[side]
    tree = cKDTree(V)

    def style(p, n):
        _, i = tree.query(p)
        s, inner = S[i], INNER[i]
        ts = np.clip(s + 0.05, 0, 1)
        flow = bezier(P, ts) - bezier(P, ts - 0.05)
        flow /= np.linalg.norm(flow, axis=1, keepdims=True)
        out = p - bezier(P, s)
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
        flow = flow + out * 0.35
        length = 0.10 + 0.16 * smoothstep(0.35, 1.0, s) - 0.055 * inner
        dens = 10500 - 4500 * inner
        return dict(density=dens, length=length, lift=np.full(len(p), 0.30), droop=np.full(len(p), 0.16),
                    curl=np.full(len(p), 0.09), clump=np.full(len(p), 0.55),
                    radius=np.full(len(p), 0.0026), flow=flow)
    return style


# ---------------------------------------------------------------- face parts
def build_eye(side, rig, mats):
    n_lat, n_lon = 72, 96
    V, C, F = [], [], []
    e = EYE_C[side]
    toe = side * math.radians(5)
    iris, dark, amber = srgb(62, 33, 17), srgb(16, 9, 6), srgb(128, 72, 30)
    sclera = srgb(240, 236, 232)
    for i in range(n_lat + 1):
        th = math.pi * i / n_lat                    # 0 = straight ahead
        for j in range(n_lon):
            ph = 2 * math.pi * j / n_lon
            d = np.array([math.sin(th) * math.cos(ph), -math.cos(th), math.sin(th) * math.sin(ph)])
            r = EYE_R * (1 + 0.035 * math.exp(-(th / 0.38) ** 2))
            V.append(d * r)
            deg = math.degrees(th)
            if deg < 24:
                c = np.array([0.002, 0.0015, 0.001])
            elif deg < 45:
                t = (deg - 24) / 21
                c = amber * (1 - t) + iris * t
                c = c * (0.85 + 0.3 * RNG.random())
                if deg > 39:
                    c = dark
                if d[2] < 0 and 27 < deg < 39:
                    c = c * 1.5
            else:
                c = sclera * (1 - 0.22 * smoothstep(55, 95, deg))
            C.append(c)
    for i in range(n_lat):
        for j in range(n_lon):
            a, b = i * n_lon + j, i * n_lon + (j + 1) % n_lon
            c, d = b + n_lon, a + n_lon
            F += [(a, b, c), (a, c, d)]
    V = np.array(V)
    F = np.array(F)
    if np.einsum("ij,ij->", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])) < 0:
        F = F[:, ::-1]
    R = np.array([[math.cos(toe), -math.sin(toe), 0], [math.sin(toe), math.cos(toe), 0], [0, 0, 1]])
    n = "L" if side > 0 else "R"
    ob = make_object("eye." + n, V @ R.T + e, F, mats["eye"], np.array(C))
    parent_bone(ob, rig, "eye." + n)


def build_lid(side, upper, rig, mats, fur_mat):
    n = "L" if side > 0 else "R"
    e = EYE_C[side]
    Rl = EYE_R * 1.085
    na, nb = 48, 30
    sgn = 1 if upper else -1
    V, F, rim = [], [], []
    for i in range(na):
        a = math.radians(-88 + 176 * i / (na - 1))
        for j in range(nb):
            b = sgn * math.radians(135) * (j / (nb - 1))
            # a rounded, slightly thicker lid margin
            r = Rl * (1.0 + 0.018 * math.exp(-((j - 1.0) / 1.6) ** 2) - (0.045 if j == 0 else 0))
            V.append(e + r * np.array([math.sin(a), -math.cos(a) * math.cos(b), math.cos(a) * math.sin(b)]))
    for i in range(na - 1):
        for j in range(nb - 1):
            a, b, c, d = i * nb + j, (i + 1) * nb + j, (i + 1) * nb + j + 1, i * nb + j + 1
            F += [(a, b, c), (a, c, d)]
    V, F = np.array(V), np.array(F)
    mid = F[len(F) // 2]
    fnrm = np.cross(V[mid[1]] - V[mid[0]], V[mid[2]] - V[mid[0]])
    if fnrm @ (V[mid].mean(0) - e) < 0:
        F = F[:, ::-1]
    jj = np.tile(np.arange(nb), na)
    col = coat_colour(V, "lid") * 0.78
    col[jj <= 1] = srgb(62, 36, 28)
    name = ("lid_up." if upper else "lid_lo.") + n
    ob = make_object(name, V, F, mats["skin"], col)
    parent_bone(ob, rig, name)

    def style(p, nn):
        rel = p - e
        elev = np.abs(np.arctan2(rel[:, 2], -rel[:, 1]))
        dens = 9000 * smoothstep(0.14, 0.34, elev) * smoothstep(0.02, 0.07, -(nose_dist(p)) + 1)
        flow = np.stack([side * 0.8 + 0 * elev, 0.35 + 0 * elev, sgn * 0.45 + 0 * elev], 1)
        return dict(density=dens, length=np.full(len(p), 0.042), lift=np.full(len(p), 0.12),
                    droop=np.full(len(p), 0.0), curl=np.full(len(p), 0.03), clump=np.full(len(p), 0.3),
                    radius=np.full(len(p), 0.0017), flow=flow)

    fur_on(ob, V, F, lambda p: coat_colour(p, "lid"), style, fur_mat, "fur_" + name, name, rig)
    if upper:     # short dark lashes along the margin
        m = 70
        a = np.radians(RNG.uniform(-72, 72, m))
        root = e + Rl * 1.015 * np.stack([np.sin(a), -np.cos(a), 0.02 * np.cos(a)], 1)
        out = (root - e) / np.linalg.norm(root - e, axis=1, keepdims=True)
        flow = out + np.stack([side * 0.5 * np.ones(m), np.zeros(m), 0.25 * np.ones(m)], 1)
        flow /= np.linalg.norm(flow, axis=1, keepdims=True)
        s = np.linspace(0, 1, 5)[None, :, None]
        L = (0.028 + 0.028 * smoothstep(-0.2, 1.0, side * np.sin(a)))[:, None, None]
        pts = root[:, None] + flow[:, None] * L * s + np.array([0, 0, 0.5]) * L * s**2
        rad = 0.0026 * np.linspace(1, 0.1, 5)[None].repeat(m, 0)
        cu = curves_object("lash." + n, pts, rad, np.tile(srgb(40, 24, 18), (m, 1)), fur_mat)
        parent_bone(cu, rig, name)


def build_nose(rig, mats):
    def sdf(p):
        d = ellipsoid(p, NOSE_C, (0.185, 0.125, 0.115))
        d = smin(d, ellipsoid(p, NOSE_C + (0, 0.015, -0.055), (0.11, 0.105, 0.10)), 0.07)
        for s in (-1, 1):
            d = smax(d, -ellipsoid(p, NOSE_C + (s * 0.098, -0.100, -0.012), (0.052, 0.075, 0.038)), 0.028)
        d = smax(d, -cone(p, NOSE_C + (0, -0.128, -0.04), NOSE_C + (0, -0.09, -0.19), 0.006, 0.012), 0.018)
        return d
    v, f = mesh_from_sdf(sdf, NOSE_C - 0.26, NOSE_C + 0.26, 0.0065, 6)
    v = NOSE_C + (v - NOSE_C) * NOSE_K
    col = np.tile(srgb(58, 36, 33), (len(v), 1))
    ob = make_object("nose", v, f, mats["nose"], col)
    parent_bone(ob, rig, "muzzle")


def tooth(base, direction, length, radius):
    d = np.array(direction, float)
    d /= np.linalg.norm(d)
    u = np.cross(d, [0, 1, 0] if abs(d[1]) < 0.9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    V, F = [], []
    k, m = 7, 10
    for i in range(k):
        t = i / (k - 1)
        r = radius * math.sqrt(max(1 - t ** 2.2, 0.02))
        for j in range(m):
            a = 2 * math.pi * j / m
            V.append(np.array(base) + d * length * t + (u * math.cos(a) + w * math.sin(a)) * r)
    for i in range(k - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            F += [(a, b, b + m), (a, b + m, a + m)]
    tip = len(V)
    V.append(np.array(base) + d * length)
    F += [((k - 1) * m + j, (k - 1) * m + (j + 1) % m, tip) for j in range(m)]
    return np.array(V), np.array(F)


def join(parts):
    V, F, o = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + o)
        o += len(v)
    return np.concatenate(V), np.concatenate(F)


def build_mouth(rig, mats):
    up, lo = [], []
    for s in (-1, 1):
        # small front teeth, one soft fang, a few molars
        for x, y, ln, r in [(0.027, -1.150, 0.030, 0.022), (0.078, -1.135, 0.030, 0.022),
                            (0.150, -1.085, 0.046, 0.024), (0.190, -0.99, 0.030, 0.024),
                            (0.208, -0.91, 0.034, 0.026), (0.222, -0.83, 0.032, 0.026)]:
            z = float(lip_z(s * x)) + 0.014
            up.append(tooth((s * x, y, z), (0, 0, -1), ln, r))
            if x < 0.1:
                lo.append(tooth((s * x * 0.9, y + 0.09, z - 0.068), (0, 0, 1), ln * 0.5, r * 0.7))
            else:
                lo.append(tooth((s * x * 0.86, y + 0.07, z - 0.064), (0, 0, 1), ln * (0.85 if 0.14 < x < 0.16 else 0.45), r * 0.7))
    v, f = join(up)
    v = v * [0.93, 1, 1] + [0, 0.028, 0.006]
    ob = make_object("teeth_upper", v, f, mats["teeth"])
    parent_bone(ob, rig, "head")
    v, f = join(lo)
    v = v * [0.93, 1, 1] + [0, 0.028, -0.004]
    ob = make_object("teeth_lower", rotx(v, REST_OPEN, HINGE), f, mats["teeth"])
    parent_bone(ob, rig, "jaw")

    # gums
    for name, z_off, bone_name in (("gum_up", 0.024, "head"), ("gum_lo", -0.066, "jaw")):
        def arc(t):
            a = (t - 0.5) * math.pi * 1.15
            x = 0.215 * math.sin(a)
            y = -0.80 - 0.33 * math.cos(a) + (0.07 if name == "gum_lo" else 0)
            return np.array([x, y, float(lip_z(x)) + z_off])
        P = np.array([arc(t) for t in np.linspace(0, 1, 40)])
        if name == "gum_lo":
            P = rotx(P, REST_OPEN, HINGE)
        v, f = join([tube_segment(P[i], P[i + 1], 0.022) for i in range(len(P) - 1)])
        ob = make_object(name, v, f, mats["gum"])
        parent_bone(ob, rig, bone_name)

    # tongue: a lofted, grooved, rounded blade
    nu, nv = 40, 32
    V, F, S = [], [], []
    for i in range(nu):
        t = i / (nu - 1)
        y = -0.42 - 0.63 * t
        z = -0.452 + 0.040 * math.sin(math.pi * t) - 0.012 * t
        w = 0.180 * math.sqrt(max(1 - max(t - 0.55, 0) ** 2 / 0.2025, 0.015))
        h = 0.040 * math.sqrt(max(1 - max(t - 0.7, 0) ** 2 / 0.09, 0.05))
        for j in range(nv):
            a = 2 * math.pi * j / nv
            groove = 0.016 * math.exp(-(math.cos(a) / 0.22) ** 2) * (1 if math.sin(a) > 0 else 0)
            V.append((w * math.cos(a), y, z + h * math.sin(a) - groove))
            S.append(t)
    for i in range(nu - 1):
        for j in range(nv):
            a, b = i * nv + j, i * nv + (j + 1) % nv
            F += [(a, b, b + nv), (a, b + nv, a + nv)]
    tip = len(V)
    V.append((0, -1.055, -0.464))
    S.append(1.0)
    F += [((nu - 1) * nv + j, (nu - 1) * nv + (j + 1) % nv, tip) for j in range(nv)]
    V, F, S = rotx(np.array(V), REST_OPEN, HINGE), np.array(F), np.array(S)
    c = V - V.mean(0)
    if np.einsum("ij,ij->", c[F[:, 0]], np.cross(c[F[:, 1]], c[F[:, 2]])) < 0:
        F = F[:, ::-1]
    ob = make_object("tongue", V, F, mats["tongue"])
    skin(ob, rig, {"jaw": 1 - smoothstep(0.2, 0.5, S),
                   "tongue": smoothstep(0.2, 0.5, S) * (1 - smoothstep(0.55, 0.85, S)),
                   "tongue_tip": smoothstep(0.55, 0.85, S)})


def tube_segment(a, b, r, m=10):
    d = b - a
    d = d / np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    ring = [u * math.cos(2 * math.pi * j / m) * r + w * math.sin(2 * math.pi * j / m) * r for j in range(m)]
    V = np.array([a - d * r * 0.4 + q for q in ring] + [b + d * r * 0.4 + q for q in ring])
    F = []
    for j in range(m):
        k = (j + 1) % m
        F += [(j, k, k + m), (j, k + m, j + m)]
    return V, np.array(F)


def build_whiskers(rig, fur_mat, hv, hn):
    pts_all = []
    tree = cKDTree(hv)
    for s in (-1, 1):
        for row, z in enumerate((-0.19, -0.245, -0.30)):
            for k in range(4):
                target = np.array([s * (0.27 + 0.012 * row), -1.14 + 0.095 * k, z])
                _, i = tree.query(target)
                p, n = hv[i], hn[i]
                d = n * 0.55 + np.array([s * 0.75, 0.18 * k - 0.15, -0.1 - 0.08 * row])
                d /= np.linalg.norm(d)
                t = np.linspace(0, 1, 9)[:, None]
                L = RNG.uniform(0.28, 0.52)
                pts_all.append(p + d * L * t + np.array([0, 0.08, -0.45]) * L * t**2)
    pts = np.array(pts_all)
    rad = 0.0008 * np.linspace(1, 0.08, 9)[None].repeat(len(pts), 0)
    cu = curves_object("whiskers", pts, rad, np.tile(srgb(232, 218, 196), (len(pts), 1)), fur_mat)
    parent_bone(cu, rig, "head")


def build_collar(rig, mats):
    # ray-march the neck to find where the bandana sits (just outside the fur)
    m, k = 120, 14
    V, F = [], []
    for i in range(m):
        a = 2 * math.pi * i / m
        front = max(0.0, -math.sin(a))             # -Y is the front
        for j in range(k):
            t = j / (k - 1)
            zc = -1.05 - 0.10 * front - t * (0.10 + 0.50 * front ** 6)
            o = np.array([0.0, 0.28, zc])
            d = np.array([math.cos(a), math.sin(a), 0.0])
            rr = np.linspace(0.2, 1.5, 260)
            vals = head_sdf(o + d[None] * rr[:, None])
            hit = rr[np.argmax(vals > 0.0)]
            fold = 0.012 * math.sin(a * 23 + t * 7) * t
            V.append(o + d * (hit + 0.105 + fold + 0.015 * math.sin(math.pi * min(t * 3, 1))))
    for i in range(m):
        for j in range(k - 1):
            a, b = i * k + j, ((i + 1) % m) * k + j
            F += [(a, a + 1, b + 1), (a, b + 1, b)]
    V, F = np.array(V), np.array(F)
    mid = F[len(F) * 3 // 4]
    fn = np.cross(V[mid[1]] - V[mid[0]], V[mid[2]] - V[mid[0]])
    if fn @ (V[mid].mean(0) - np.array([0, 0.28, V[mid].mean(0)[2]])) < 0:
        F = F[:, ::-1]
    low = V[np.argmin(V[:, 2])]
    tag = []
    for i in range(48):
        for j in range(24):
            a, b = 2 * math.pi * i / 48, math.pi * j / 23
            tag.append((math.cos(a) * math.sin(b) * 0.105, math.sin(a) * math.sin(b) * 0.026, math.cos(b) * 0.105))
    tf = []
    for i in range(48):
        for j in range(23):
            q, r_ = i * 24 + j, ((i + 1) % 48) * 24 + j
            tf += [(q, q + 1, r_ + 1), (q, r_ + 1, r_)]
    t = make_object("tag", np.array(tag) + low + (0, -0.05, -0.11), np.array(tf), mats["brass"])
    skin(t, rig, {"chest": np.ones(len(tag))})
    ob = make_object("bandana", V, F, mats["cloth"])
    skin(ob, rig, {k_: w for k_, w in head_weights(V).items() if k_ in ("head", "neck", "chest")})
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.022
    sol.offset = 0


# ---------------------------------------------------------------- studio
def build_studio():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("studio")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.45
    mr.inputs["From Max"].default_value = 0.45
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], ramp.inputs[0])
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.36, 0.33, 0.31, 1)
    els[1].position, els[1].color = 1.0, (0.13, 0.135, 0.145, 1)
    el = els.new(0.5)
    el.color = (0.30, 0.30, 0.305, 1)
    nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0

    def area(name, loc, power, size, color, target=(0, -0.3, -0.1)):
        l = bpy.data.lights.new(name, "AREA")
        l.energy, l.size, l.color = power, size, color
        o = bpy.data.objects.new(name, l)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)

    area("key", (2.6, -3.4, 2.3), 190, 2.0, (1.0, 0.91, 0.80))
    area("fill", (-3.6, -2.8, 0.2), 55, 3.5, (0.85, 0.90, 1.0))
    area("rim_r", (2.6, 2.2, 1.9), 230, 1.2, (1.0, 0.86, 0.68))
    area("rim_l", (-2.8, 1.8, 1.0), 120, 1.2, (0.92, 0.94, 1.0))
    area("top", (0.0, -0.4, 3.6), 45, 2.0, (1.0, 0.95, 0.9))

    cam = bpy.data.cameras.new("cam")
    cam.lens = 114
    cam.sensor_fit = "VERTICAL"
    cam.sensor_height = 36
    co = bpy.data.objects.new("cam", cam)
    co.location = (0.0, -12.6, 0.12)
    co.rotation_euler = (math.radians(89.0), 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    cam.dof.use_dof = True
    cam.dof.focus_distance = 11.9
    cam.dof.aperture_fstop = 0.55

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.use_fast_gi = False
    sc.cycles_curves.shape = "RIBBONS"
    sc.render.resolution_x, sc.render.resolution_y = 720, 900
    sc.render.fps = 24
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.15


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = dict(
        skin=material("skin", attr=True, rough=0.65, sss=0.3, spec=0.25),
        eye=material("eye", attr=True, rough=0.04, coat=1.0, spec=0.6),
        nose=material("nose_leather", attr=True, rough=0.40, bump=0.30, bump_scale=38, coat=0.2),
        teeth=material("teeth", tuple(srgb(236, 224, 200)), rough=0.3, sss=0.5),
        gum=material("gum", tuple(srgb(150, 76, 82)), rough=0.35, sss=0.4),
        tongue=material("tongue", tuple(srgb(214, 108, 118)), rough=0.42, sss=0.5, bump=0.25, bump_scale=60),
        brass=material("brass", tuple(srgb(214, 168, 84)), rough=0.28, spec=0.5),
        cloth=material("bandana_cloth", tuple(srgb(30, 118, 122)), rough=0.85, bump=0.2, bump_scale=70, spec=0.2),
    )
    mats["brass"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    fur = hair_material()
    rig = build_rig()

    # head, neck and chest
    v, f = mesh_from_sdf(head_sdf, (-1.3, -1.45, -2.65), (1.3, 1.15, 1.05), 0.021)
    col = coat_colour(v) * 0.82
    inside = 1 - mouth_clear(v)
    mouthcol = srgb(108, 42, 48)
    col = col * (1 - inside[:, None]) + mouthcol * inside[:, None]
    lips = np.clip(1.4 * np.exp(-((mouth_clear(v) - 0.5) / 0.55) ** 2), 0, 1) * (v[:, 1] < -0.45)
    col = col * (1 - lips[:, None]) + srgb(70, 40, 36) * lips[:, None]
    for s in (-1, 1):
        rim = smoothstep(1.35, 1.05, np.linalg.norm((v - (EYE_C[s] + (0, -0.215, 0))) / np.array([0.245, 0.20, 0.21]), axis=1))
        col = col * (1 - rim[:, None]) + srgb(96, 58, 40) * rim[:, None]
    head = make_object("dog_body", v, f, mats["skin"], col)
    skin(head, rig, head_weights(v))
    fur_on(head, v, f, lambda p: coat_colour(p), head_style, fur, "fur_body")

    for s, n in ((-1, "R"), (1, "L")):
        V, F, S, INNER = ear_mesh(s)
        part = "ear_patch" if s > 0 else "ear"
        col = coat_colour(V, part) * 0.8
        col = col * (1 - INNER[:, None] * 0.7) + srgb(150, 96, 80) * INNER[:, None] * 0.7
        ear = make_object("ear." + n, V, F, mats["skin"], col)
        w1 = smoothstep(0.0, 0.14, S)
        w2 = smoothstep(0.25, 0.48, S)
        w3 = smoothstep(0.55, 0.80, S)
        skin(ear, rig, {"head": 1 - w1, "ear1." + n: w1 * (1 - w2), "ear2." + n: w2 * (1 - w3), "ear3." + n: w3})
        fur_on(ear, V, F, lambda p, part=part: coat_colour(p, part), ear_style(s, V, S, INNER), fur, "fur_ear." + n)

        build_eye(s, rig, mats)
        for upper in (True, False):
            build_lid(s, upper, rig, mats, fur)

    build_nose(rig, mats)
    build_mouth(rig, mats)
    build_whiskers(rig, fur, v, vertex_normals(v, f))
    build_collar(rig, mats)
    build_studio()
    return rig


if __name__ == "__main__":
    out = sys.argv[-1] if sys.argv[-1].endswith(".blend") else "nutmeg.blend"
    build()
    bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(out) if out.startswith("//") else out, compress=True)
    print("saved", out)
