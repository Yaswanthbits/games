"""Sabertooth cat: tawny striped coat, bobtail, heavy forelimbs, long sabers and a hinged jaw."""
import math
from mathutils import Vector
import common as C
import quad as Q

J = {
    'tail2': ((0, -1.00, 0.74), 0.035), 'tail1': ((0, -0.88, 0.84), 0.06),
    'rump': ((0, -0.66, 0.86), (0.20, 0.22)), 'waist': ((0, -0.20, 0.84), (0.21, 0.24)),
    'chest': ((0, 0.30, 0.92), (0.26, 0.31)), 'withers': ((0, 0.52, 1.06), (0.22, 0.25)),
    'neck': ((0, 0.74, 1.10), (0.17, 0.18)), 'head': ((0, 0.92, 1.10), (0.14, 0.13)),
    'muzzle': ((0, 1.12, 1.04), (0.09, 0.08)),
    'hip': ((0.14, -0.62, 0.80), 0.15), 'stifle': ((0.16, -0.46, 0.52), 0.105),
    'hock': ((0.15, -0.72, 0.28), 0.07), 'fet': ((0.15, -0.66, 0.06), 0.06),
    'hoof': ((0.15, -0.56, 0.045), 0.065),
    'shoulder': ((0.16, 0.40, 0.82), 0.15), 'elbow': ((0.17, 0.30, 0.52), 0.115),
    'knee': ((0.16, 0.36, 0.17), 0.085), 'ffet': ((0.16, 0.40, 0.06), 0.075),
    'fhoof': ((0.16, 0.50, 0.05), 0.08),
}
HEAD = Vector(J['head'][0])
JAW, SABER, EYE, EAR, MOUTH = 1, 2, 3, 4, 5

MASSES = [
    ('ell', (0, 0.14, 0.88), (0.25, 0.46, 0.29)),                   # rib cage
    ('ell', (0, -0.34, 0.83), (0.20, 0.34, 0.21)),                  # belly / loins
    ('ell', (0.15, 0.36, 0.84), (0.11, 0.21, 0.29), (0.3, 0, 0)),  # shoulders
    ('ell', (0.12, -0.60, 0.82), (0.11, 0.20, 0.22)),               # haunches
    ('ell', (0.17, 0.33, 0.36), (0.085, 0.10, 0.19)),               # forearms
    ('ell', (0, 0.74, 1.06), (0.18, 0.2, 0.19)),                    # neck ruff
    ('ell', (0, 0.92, 1.14), (0.15, 0.16, 0.12)),                   # skull
    ('ell', (0, 1.07, 1.07), (0.10, 0.12, 0.075)),                  # upper muzzle
    ('ell', (0.085, 0.96, 1.07), (0.075, 0.09, 0.07)),              # cheeks
    ('ell', (0.15, -0.60, 0.05), (0.07, 0.10, 0.045)),              # hind paws
    ('ell', (0.16, 0.46, 0.055), (0.085, 0.11, 0.05)),              # fore paws
]


def jaw(body):
    pts = [(0, 0.86, 0.99), (0, 0.98, 0.985), (0, 1.10, 0.985), (0, 1.15, 0.995)]
    return [C.tube('jaw', pts, [(0.075, 0.045), (0.07, 0.04), (0.055, 0.035), (0.03, 0.02)], sides=12, part=JAW)]


def mouth(body):
    return [C.ellipsoid('mouth', (0, 1.0, 1.01), (0.07, 0.11, 0.04), part=MOUTH, segs=12, rings=8)]


def sabers(body):
    out = []
    for sx in (1, -1):
        root = Vector((0.045 * sx, 1.10, 1.02))
        pts = C.spline([root, root + Vector((0.004 * sx, 0.01, -0.09)), root + Vector((0.008 * sx, -0.01, -0.19)),
                        root + Vector((0.006 * sx, -0.05, -0.27))], 10)
        out.append(C.tube('saber', pts, [0.022 * (1 - i / 10) ** 0.7 + 0.002 for i in range(10)], sides=8,
                          part=SABER, squash=0.55, up=(0, 1, 0)))
    return out


def ears(body):
    out = []
    for sx in (1, -1):
        root, n = C.surface(body, HEAD, (0.35 * sx, 0.88, 1.6))
        pts = [root - n * 0.01, root + n * 0.05 + Vector((0, -0.01, 0.0)), root + n * 0.08]
        out.append(C.tube('ear', pts, [0.045, 0.038, 0.005], sides=10, part=EAR, squash=0.4, up=(0, 1, 0)))
    return out


def eyes(body):
    out = []
    for sx in (1, -1):
        p, n = C.surface(body, HEAD + Vector((0, 0.08, 0.04)), (0.5 * sx, 1.15, 1.25))
        out.append(C.ellipsoid('eye', p - n * 0.01, (0.022, 0.024, 0.017), part=EYE, segs=10, rings=6))
    return out


def paint(co, n, part):
    x, y, z = co
    v = C.fbm((x * 4, y * 4, z * 4), 3)
    if part == SABER:
        return (0.86, 0.82, 0.70, 0.0)
    if part == EYE:
        return (0.55, 0.42, 0.08, 0.0)
    if part == MOUTH:
        return (0.30, 0.07, 0.07, 0.0)
    base = (0.68, 0.45, 0.22)
    pale = (0.90, 0.84, 0.70)
    c = base
    under = C.smoothstep(-0.15, -0.7, n.z) * C.smoothstep(0.95, 0.6, z)
    c = C.mix(c, pale, under)
    if part == JAW or (y > 1.0 and z < 1.06):
        c = C.mix(c, pale, 0.7)
    # stripes: bands around the body, broken up with noise; rings on the legs
    w = C.fbm((x * 2, y * 2, z * 2), 2)
    if z > 0.45:
        s = math.sin(y * 17 + w * 5 + abs(x) * 6)
        band = C.smoothstep(0.55, 0.8, s) * (1 - under) * C.smoothstep(0.98, 0.6, y if y > 0.6 else 0.6) * 0.95
    else:
        s = math.sin(z * 26 + w * 3)
        band = C.smoothstep(0.65, 0.85, s) * 0.8 * C.smoothstep(0.1, 0.25, z)
    c = C.mix(c, (0.14, 0.08, 0.045), band)
    if y > 0.85 and z > 1.08:
        c = C.mix(c, (0.2, 0.12, 0.06), C.smoothstep(0.75, 0.9, math.sin(abs(x) * 60 + z * 30)) * 0.7)
    if part == EAR:
        c = (0.25, 0.16, 0.09)
    c = tuple(max(0.0, ch * (1 + 0.18 * v)) for ch in c)
    fur = 0.35 if z > 0.3 else 0.2
    if 0.5 < y < 0.95 and z > 0.9:
        fur = 0.6
    return (*c, fur)


GAITS = {
    'walk': dict(phases=(0.0, 0.25, 0.5, 0.75), stance=0.6, A_hind=22, A_front=24, lift=58, bob=0.02,
                 sway=3.5, head_bob=2, neck=-6, tail_swing=10, tail_lift=-15, front_fold=1.2),
    'run': dict(phases=(0.0, 0.5, 0.06, 0.58), stance=0.36, A_hind=38, A_front=40, lift=80, bob=0.07,
                bob_freq=1, sway=1.0, head_bob=3, spine_flex=14, neck=-12, tail_lift=-10, tail_swing=5,
                front_fold=1.2),
}

BONES = [('jaw', (0, 0.86, 1.0), (0, 1.13, 0.98), 'head')]
SPEC = dict(name='tiger', joints=J, masses=MASSES, voxel=0.02, tris=9000, smooth=3,
            parts=[jaw, mouth, sabers, ears, eyes], paint=paint, extra_bones=BONES,
            rigid={JAW: 'jaw', SABER: 'head', EYE: 'head', EAR: 'head', MOUTH: 'head'},
            hard_parts={SABER: 1, EYE: 1, MOUTH: 1})


def jaw_rules(base):
    def rules(bn, co, part=0):
        if bn == 'jaw':
            return 0.0
        return base(bn, co, part)
    return rules


def idle(t):
    w = math.tau * t
    pose = {'chest': (1.5 * math.sin(w), 0, 0), 'neck1': (-6, 0, 5 * math.sin(w * 0.5)),
            'neck2': (2 * math.sin(w), 0, 8 * math.sin(w * 0.5 + 0.5)), 'head': (-3, 0, 0),
            'tail1': (-20, 0, 12 * math.sin(w)), 'tail2': (-10, 0, 15 * math.sin(w - 0.7))}
    return pose, {'root': (0, -0.006 + 0.006 * math.sin(w), 0)}


def roar(t):
    k = C.smoothstep(0.0, 0.25, t) * C.smoothstep(1.0, 0.8, t)
    shake = math.sin(t * 70) * 1.5 * k
    pose = {'neck1': (10 * k, 0, 0), 'neck2': (8 * k + shake, 0, 0), 'head': (-14 * k, 0, shake),
            'jaw': (-32 * k, 0, 0), 'chest': (4 * k, 0, 0), 'upper.R': (6 * k, 0, 0), 'upper.L': (6 * k, 0, 0),
            'tail1': (-25, 0, 0)}
    return pose, {'root': (0, 0.03 * k, 0)}


def die(t):
    k = C.smoothstep(0.0, 0.5, t)
    roll = C.smoothstep(0.2, 0.8, t)
    pose = {'root': (0, 0, 82 * roll),
            'upper.R': (-20 * k + 30 * roll, 0, 0), 'fcannon.R': (-40 * k * (1 - roll), 0, 0),
            'upper.L': (25 * roll, 0, 0), 'thigh.R': (20 * k, 0, 0), 'thigh.L': (25 * roll, 0, 0),
            'neck1': (-20 * k, 0, -25 * roll), 'neck2': (-10 * k, 0, -10 * roll), 'jaw': (-14 * roll, 0, 0),
            'tail1': (-30 * k, 0, 0)}
    return pose, {'root': (0, -0.25 * k * (1 - roll) + 0.2 * roll, 0)}


def build(out_dir, blend_dir, preview_dir=None):
    C.reset()
    SPEC['rules'] = jaw_rules(Q.leg_rules(SPEC))
    mesh, arm = Q.build(SPEC)
    C.bake_cycle(arm, 'idle-loop', 60, idle)
    C.bake_cycle(arm, 'walk-loop', 28, lambda t: Q.gait_pose(t, GAITS['walk']))
    C.bake_cycle(arm, 'run-loop', 16, lambda t: Q.gait_pose(t, GAITS['run']))
    C.bake_cycle(arm, 'roar', 48, roar, loop=False)
    C.bake_cycle(arm, 'die', 36, die, loop=False)
    weak = [Q.weak_point('throat', 'neck2', (0, 0.88, 0.94), (0, 0.8, -0.6), 0.11, 'Throat'),
            Q.weak_point('heart', 'spine', (0, 0.56, 0.78), (0, 1, -0.15), 0.13, 'Heart'),
            Q.weak_point('spine', 'chest', (0, 0.40, 1.20), (0, 0, 1), 0.11, 'Spine')]
    meta = Q.hit_meta(SPEC, weak=weak, anim_speed={'walk': 1.35, 'run': 7.0})
    meta['height'] = 1.3
    C.export(f'{out_dir}/tiger.glb', meta, f'{blend_dir}/tiger.blend')
    if preview_dir:
        tr = {t.name: t for t in arm.animation_data.nla_tracks}
        for t in tr.values():
            t.mute = True
        C.preview(f'{preview_dir}/tiger_rest.png', target=(0, 0.1, 0.7), dist=3.6, yaw=40)
        tr['roar'].mute = False
        C.preview(f'{preview_dir}/tiger_roar.png', target=(0, 0.6, 0.9), dist=2.4, yaw=55, frame=24)
        tr['roar'].mute = True
        tr['run-loop'].mute = False
        C.preview(f'{preview_dir}/tiger_run.png', target=(0, 0.1, 0.7), dist=3.6, yaw=90, frame=5)
    return mesh, arm
