"""Quadruped builder shared by the goat, sabertooth and mammoth.

A species supplies joint positions (right side only; the left is mirrored), radii, extra
parts, a paint function and gait settings. This module turns that into a skinned,
animated, painted mesh plus a JSON file of hit volumes for the game.
"""
import math
from mathutils import Vector
import common as C

SPINE = ['tail2', 'tail1', 'rump', 'waist', 'chest', 'withers', 'neck', 'head', 'muzzle']
HIND = ['hip', 'stifle', 'hock', 'fet', 'hoof']
FRONT = ['shoulder', 'elbow', 'knee', 'ffet', 'fhoof']
HIND_B = ['thigh', 'shin', 'cannon', 'toe']
FRONT_B = ['upper', 'fore', 'fcannon', 'ftoe']


def full_joints(spec):
    """Expand right-side joints (+X) into both sides. Returns {name: (pos, r)}."""
    J = {}
    for n in SPINE + spec.get('extra_spine', []):
        if n in spec['joints']:
            J[n] = spec['joints'][n]
    for n in HIND + FRONT:
        p, r = spec['joints'][n]
        J[n + '.R'] = ((p[0], p[1], p[2]), r)
        J[n + '.L'] = ((-p[0], p[1], p[2]), r)
    return J


def edges(spec):
    E = [(a, b) for a, b in zip(SPINE, SPINE[1:])]
    E += spec.get('extra_edges', [])
    for s in ('.R', '.L'):
        E.append(('rump', 'hip' + s))
        E += [(a + s, b + s) for a, b in zip(HIND, HIND[1:])]
        E.append((spec.get('front_root', 'chest'), 'shoulder' + s))
        E += [(a + s, b + s) for a, b in zip(FRONT, FRONT[1:])]
    return E


def bones(spec):
    J = full_joints(spec)
    P = lambda n: Vector(J[n][0])
    root_y = (P('hip.R').y + P('shoulder.R').y) / 2
    B = [('root', (0, root_y, 0), (0, root_y, 0.3), None),
         ('pelvis', P('rump'), P('waist'), 'root'),
         ('spine', P('waist'), P('chest'), 'pelvis'),
         ('chest', P('chest'), P('withers'), 'spine'),
         ('neck1', P('withers'), P('neck'), 'chest'),
         ('neck2', P('neck'), P('head'), 'neck1'),
         ('head', P('head'), P('muzzle'), 'neck2'),
         ('tail1', P('rump'), P('tail1'), 'pelvis'),
         ('tail2', P('tail1'), P('tail2'), 'tail1')]
    for s in ('.R', '.L'):
        par = 'pelvis'
        for bn, (a, b) in zip(HIND_B, zip(HIND, HIND[1:])):
            B.append((bn + s, P(a + s), P(b + s), par))
            par = bn + s
        par = spec.get('front_parent', 'chest')
        for bn, (a, b) in zip(FRONT_B, zip(FRONT, FRONT[1:])):
            B.append((bn + s, P(a + s), P(b + s), par))
            par = bn + s
    B += spec.get('extra_bones', [])
    return B


def leg_rules(spec):
    """Stop leg bones from grabbing torso skin above the leg roots or on the far side."""
    J = full_joints(spec)
    hip_z = J['hip.R'][0][2]
    sh_z = J['shoulder.R'][0][2]
    fade = spec.get('leg_fade', 0.18)

    def rules(bn, co, part=0):
        for prefix, top in (('thigh', hip_z), ('upper', sh_z)):
            if bn.startswith(prefix):
                side = 1 if bn.endswith('.R') else -1
                if co.x * side < -0.02:
                    return 0.0
                if co.z > top:
                    return max(0.0, 1 - (co.z - top) / fade)
        for prefix in ('shin', 'cannon', 'toe', 'fore', 'fcannon', 'ftoe'):
            if bn.startswith(prefix):
                side = 1 if bn.endswith('.R') else -1
                if co.x * side < -0.02:
                    return 0.0
        if bn == 'root':
            return 0.0
        return 1.0
    return rules


def _r2(r):
    return tuple(r) if isinstance(r, (tuple, list)) else (r, r)


def masses(spec):
    """Round lofted tubes along the spine, tail and legs, plus the species' muscle masses."""
    J = full_joints(spec)
    chain = [n for n in SPINE if n in J]
    objs = [C.tube('spine', [J[n][0] for n in chain], [_r2(J[n][1]) for n in chain], sides=18, part=0)]
    for s in ('.R', '.L'):
        for ch in (HIND, FRONT):
            names = [n + s for n in ch]
            objs.append(C.tube('leg', [J[n][0] for n in names], [_r2(J[n][1]) for n in names], sides=12, part=0))
    for m in spec.get('masses', []):
        kind = m[0]
        if kind == 'ell':
            _, c, r, *rot = m
            for sx in ((1, -1) if c[0] else (1,)):
                objs.append(C.ellipsoid('m', (c[0] * sx, c[1], c[2]), r, part=0, segs=20, rings=12,
                                        rot=tuple(rot[0]) if rot else (0, 0, 0)))
        elif kind == 'tube':
            _, pts, radii, mirror = m
            for sx in ((1, -1) if mirror else (1,)):
                objs.append(C.tube('t', [(p[0] * sx, p[1], p[2]) for p in pts], [_r2(r) for r in radii], sides=14, part=0))
    return objs


def build(spec):
    J = full_joints(spec)
    body = C.sculpt(spec['name'], masses(spec), voxel=spec.get('voxel', 0.022), smooth=spec.get('smooth', 4),
                    tris=spec.get('tris', 9000))
    parts = [body]
    for mk in spec.get('parts', []):
        r = mk(body)
        parts += r if isinstance(r, (list, tuple)) else [r]
    mesh = C.join(parts, spec['name']) if len(parts) > 1 else body
    arm = C.make_armature(spec['name'] + '_rig', bones(spec))
    arm.data.bones['root'].use_deform = False
    C.skin_weights(mesh, arm, rules=spec.get('rules') or leg_rules(spec),
                   power=spec.get('weight_power', 5.0), rigid=spec.get('rigid'))
    C.paint(mesh, spec['paint'])
    C.smart_uv(mesh)
    fur = C.vcol_material(spec['name'] + '_fur', rough=0.9, spec=0.25)
    hard = C.vcol_material(spec['name'] + '_hard', rough=0.35, spec=0.5)
    C.assign_materials(mesh, [fur, hard], spec.get('hard_parts', {}))
    return mesh, arm


# ---------------------------------------------------------------- gaits

def _leg(phase, stance, A, lift):
    """Returns (swing angle, flex amount 0..1) for a leg at `phase`."""
    phase %= 1.0
    if phase < stance:
        return A * math.cos(math.pi * phase / stance), 0.0
    s = (phase - stance) / (1 - stance)
    return -A * math.cos(math.pi * s), math.sin(math.pi * s) * lift


def gait_pose(t, g):
    """g: dict with phases (hR, fR, hL, fL), stance, A, lift, bob, sway, head, tail..."""
    pose, loc = {}, {}
    ph = g['phases']
    for side, hp, fp in (('.R', ph[0], ph[1]), ('.L', ph[2], ph[3])):
        u, f = _leg(t + hp, g['stance'], g['A_hind'], 1.0)
        L = g['lift']
        pose['thigh' + side] = (u + 0.15 * f * L, 0, 0)
        pose['shin' + side] = (-0.8 * f * L, 0, 0)
        pose['cannon' + side] = (0.95 * f * L, 0, 0)
        pose['toe' + side] = (-0.45 * f * L + g.get('toe_push', 0) * max(0, -u) / max(g['A_hind'], 1), 0, 0)
        u, f = _leg(t + fp, g['stance'], g['A_front'], 1.0)
        pose['upper' + side] = (u - 0.1 * f * L, 0, 0)
        pose['fore' + side] = (0.25 * f * L, 0, 0)
        pose['fcannon' + side] = (-1.0 * f * L * g.get('front_fold', 1.0), 0, 0)
        pose['ftoe' + side] = (-0.5 * f * L, 0, 0)
    w = math.tau * t
    sway = g.get('sway', 2.0)
    flex = g.get('spine_flex', 0.0)
    pose['pelvis'] = (flex * math.cos(w), 0, sway * math.sin(w))
    pose['spine'] = (-flex * 0.6 * math.cos(w), 0, -sway * 0.5 * math.sin(w))
    pose['chest'] = (-flex * 0.4 * math.cos(w), 0, -sway * 0.5 * math.sin(w))
    hb = g.get('head_bob', 3.0)
    pose['neck1'] = (g.get('neck', 0) + hb * math.sin(2 * w + 0.6), 0, 0)
    pose['neck2'] = (g.get('neck2', 0) - hb * 0.6 * math.sin(2 * w + 0.6), 0, 0)
    pose['head'] = (g.get('head', 0), 0, 0)
    pose['tail1'] = (g.get('tail_lift', 0), 0, g.get('tail_swing', 8) * math.sin(w))
    pose['tail2'] = (g.get('tail_lift2', 0), 0, g.get('tail_swing', 8) * 1.3 * math.sin(w - 0.8))
    bob = g.get('bob', 0.02)
    bob_freq = g.get('bob_freq', 2)
    loc['root'] = (0, -bob * 0.5 + bob * math.cos(bob_freq * w), 0)
    if g.get('extra'):
        g['extra'](t, pose, loc)
    return pose, loc


def capsule(bone, a, b, r, kind='body'):
    return {'bone': bone, 'a': C.to_godot(a), 'b': C.to_godot(b), 'r': round(r, 3), 'kind': kind}


def hit_meta(spec, extra_capsules=(), weak=(), anim_speed=None):
    """Hit volumes in Godot model space, each tied to the bone that carries it."""
    J = full_joints(spec)
    P = lambda n: J[n][0]
    R = lambda n: J[n][1] if not isinstance(J[n][1], (tuple, list)) else max(J[n][1])
    caps = [capsule('pelvis', P('rump'), P('waist'), (R('rump') + R('waist')) / 2),
            capsule('spine', P('waist'), P('chest'), (R('waist') + R('chest')) / 2),
            capsule('chest', P('chest'), P('withers'), (R('chest') + R('withers')) / 2 * 0.95),
            capsule('neck1', P('withers'), P('neck'), (R('withers') + R('neck')) / 2),
            capsule('neck2', P('neck'), P('head'), (R('neck') + R('head')) / 2, 'head'),
            capsule('head', P('head'), P('muzzle'), (R('head') + R('muzzle')) / 2, 'head')]
    for s in ('.R', '.L'):
        for bn, (a, b) in zip(HIND_B, zip(HIND, HIND[1:])):
            caps.append(capsule(bn + s, P(a + s), P(b + s), (R(a + s) + R(b + s)) / 2 * 1.1, 'leg'))
        for bn, (a, b) in zip(FRONT_B, zip(FRONT, FRONT[1:])):
            caps.append(capsule(bn + s, P(a + s), P(b + s), (R(a + s) + R(b + s)) / 2 * 1.1, 'leg'))
    caps += list(extra_capsules)
    return {'capsules': caps, 'weak': list(weak), 'anim_speed': anim_speed or {}}


def weak_point(wid, bone, pos, normal, r, label):
    n = Vector(normal).normalized()
    return {'id': wid, 'bone': bone, 'p': C.to_godot(pos), 'n': C.to_godot(n), 'r': r, 'label': label}
