"""Woolly mammoth: domed head, shoulder hump, shaggy red-brown coat, spiral tusks, 4-bone trunk."""
import math
from mathutils import Vector
import common as C
import quad as Q

J = {
    'tail2': ((0, -2.02, 1.70), 0.06), 'tail1': ((0, -1.92, 2.05), 0.11),
    'rump': ((0, -1.50, 2.20), (0.82, 0.85)), 'waist': ((0, -0.50, 2.25), (0.98, 1.0)),
    'chest': ((0, 0.42, 2.32), (0.92, 1.0)), 'withers': ((0, 0.90, 2.72), (0.72, 0.78)),
    'neck': ((0, 1.32, 2.86), (0.58, 0.62)), 'head': ((0, 1.72, 3.02), (0.58, 0.66)),
    'muzzle': ((0, 2.12, 2.52), (0.30, 0.32)),
    'trunk1': ((0, 2.30, 2.00), 0.22), 'trunk2': ((0, 2.36, 1.42), 0.16),
    'trunk3': ((0, 2.32, 0.88), 0.115), 'trunk4': ((0, 2.42, 0.50), 0.08),
    'hip': ((0.50, -1.40, 1.90), 0.45), 'stifle': ((0.52, -1.28, 1.10), 0.34),
    'hock': ((0.50, -1.44, 0.56), 0.30), 'fet': ((0.50, -1.42, 0.18), 0.30),
    'hoof': ((0.50, -1.40, 0.10), 0.31),
    'shoulder': ((0.55, 0.60, 2.0), 0.46), 'elbow': ((0.57, 0.50, 1.25), 0.35),
    'knee': ((0.55, 0.60, 0.62), 0.31), 'ffet': ((0.55, 0.62, 0.18), 0.31),
    'fhoof': ((0.55, 0.64, 0.10), 0.32),
}
HEAD = Vector(J['head'][0])
TUSK, EYE, EAR = 1, 2, 3
TRUNK = ['muzzle', 'trunk1', 'trunk2', 'trunk3', 'trunk4']

MASSES = [
    ('ell', (0, -0.45, 2.28), (1.02, 1.75, 1.08)),                  # body
    ('ell', (0, 0.72, 2.88), (0.70, 0.72, 0.62)),                   # shoulder hump
    ('ell', (0, 1.70, 3.22), (0.58, 0.62, 0.70)),                   # domed skull
    ('ell', (0.34, 1.98, 2.72), (0.28, 0.36, 0.42)),                # cheeks
    ('ell', (0.50, -1.38, 0.16), (0.31, 0.33, 0.17)),               # hind feet
    ('ell', (0.55, 0.66, 0.16), (0.32, 0.34, 0.17)),                # fore feet
    ('ell', (0.50, -1.30, 1.75), (0.42, 0.5, 0.55)),                # haunches
    ('ell', (0.56, 0.55, 1.85), (0.42, 0.5, 0.6)),                  # shoulders
    ('tube', [J[n][0] for n in TRUNK], [J[n][1] if not isinstance(J[n][1], tuple) else J[n][1] for n in TRUNK], False),
]


def tusks(body):
    out = []
    for sx in (1, -1):
        ctrl = [(0.24 * sx, 2.08, 2.52), (0.48 * sx, 2.55, 2.0), (0.86 * sx, 3.15, 1.72), (1.02 * sx, 3.75, 1.98),
                (0.80 * sx, 4.10, 2.55), (0.42 * sx, 4.05, 2.95)]
        pts = C.spline(ctrl, 30)
        out.append(C.tube('tusk', pts, [0.15 * (1 - i / 30) ** 0.8 + 0.025 for i in range(30)], sides=12, part=TUSK))
    return out


def ears(body):
    out = []
    for sx in (1, -1):
        root, n = C.surface(body, HEAD, (2.0 * sx, 1.55, 3.0))
        pts = [root - n * 0.04, root + n * 0.06 + Vector((0, -0.12, -0.05)), root + n * 0.1 + Vector((0, -0.2, -0.22))]
        out.append(C.tube('ear', pts, [0.2, 0.22, 0.04], sides=12, part=EAR, squash=0.3, up=(0, 1, 0)))
    return out


def eyes(body):
    out = []
    for sx in (1, -1):
        p, n = C.surface(body, Vector((0, 1.95, 2.95)), (1.5 * sx, 2.2, 3.05))
        out.append(C.ellipsoid('eye', p - n * 0.02, (0.04, 0.045, 0.035), part=EYE, segs=10, rings=6))
    return out


def paint(co, n, part):
    x, y, z = co
    v = C.fbm((x * 1.5, y * 1.5, z * 1.5), 3)
    if part == TUSK:
        t = C.smoothstep(2.2, 4.0, y)
        c = C.mix((0.55, 0.47, 0.36), (0.88, 0.83, 0.70), t)
        return (*tuple(ch * (1 + 0.08 * v) for ch in c), 0.0)
    if part == EYE:
        return (0.05, 0.03, 0.02, 0.0)
    c = (0.42, 0.24, 0.13)
    c = C.mix(c, (0.26, 0.14, 0.08), C.smoothstep(2.7, 3.4, z) * 0.7)     # dark crown and hump
    c = C.mix(c, (0.52, 0.33, 0.18), C.smoothstep(-0.3, -0.8, n.z) * 0.6)  # lighter underside
    c = C.mix(c, (0.24, 0.15, 0.10), C.smoothstep(0.45, 0.2, z) * 0.7)    # darker lower legs
    if z < 0.09:
        return (0.14, 0.12, 0.10, 0.0)
    c = tuple(max(0.0, ch * (1 + 0.25 * v)) for ch in c)
    fur = 0.85
    if y > 2.0 and z < 2.6:                     # trunk: short hair
        fur = 0.3
    if z < 1.9 and abs(x) > 0.3:                # long skirt on the flanks
        fur = 1.0
    if z < 0.4:
        fur = 0.45
    if part == EAR:
        fur = 0.6
    return (*c, fur)


def trunk_extra(swing, curl=0.0):
    def extra(t, pose, loc):
        w = math.tau * t
        for i, b in enumerate(('trunk1', 'trunk2', 'trunk3', 'trunk4')):
            pose[b] = (curl * (i + 1) * 0.6 + swing * 0.4 * math.sin(w - i * 0.6), 0, swing * math.sin(w - i * 0.5))
    return extra


GAITS = {
    'walk': dict(phases=(0.0, 0.25, 0.5, 0.75), stance=0.66, A_hind=15, A_front=16, lift=40, bob=0.05,
                 sway=2.0, head_bob=1.5, neck=0, tail_swing=12, front_fold=0.8, extra=trunk_extra(7)),
    'run': dict(phases=(0.0, 0.25, 0.5, 0.75), stance=0.5, A_hind=22, A_front=24, lift=50, bob=0.09,
                sway=2.5, head_bob=3, neck=4, tail_lift=-30, tail_swing=10, front_fold=0.9, extra=trunk_extra(10, 6)),
}

BONES = [('trunk1', J['muzzle'][0], J['trunk1'][0], 'head'), ('trunk2', J['trunk1'][0], J['trunk2'][0], 'trunk1'),
         ('trunk3', J['trunk2'][0], J['trunk3'][0], 'trunk2'), ('trunk4', J['trunk3'][0], J['trunk4'][0], 'trunk3')]
SPEC = dict(name='mammoth', joints=J, masses=MASSES, voxel=0.045, tris=11000, smooth=3,
            extra_spine=['trunk1', 'trunk2', 'trunk3', 'trunk4'], extra_bones=BONES, leg_fade=0.4,
            parts=[tusks, ears, eyes], paint=paint, rigid={TUSK: 'head', EYE: 'head', EAR: 'head'},
            hard_parts={TUSK: 1, EYE: 1})


def idle(t):
    w = math.tau * t
    pose = {'chest': (0.8 * math.sin(w), 0, 0), 'neck1': (1.5 * math.sin(w + 1), 0, 3 * math.sin(w * 0.5)),
            'neck2': (0, 0, 2 * math.sin(w * 0.5)), 'tail1': (0, 0, 15 * math.sin(w * 2)), 'tail2': (0, 0, 12 * math.sin(w * 2 - 0.6))}
    for i, b in enumerate(('trunk1', 'trunk2', 'trunk3', 'trunk4')):
        pose[b] = (6 * math.sin(w - i * 0.7) + 4 * i, 0, 8 * math.sin(w * 0.5 - i * 0.5))
    return pose, {'root': (0, -0.01 + 0.01 * math.sin(w), 0)}


def rear(t):
    up = C.smoothstep(0.0, 0.28, t) * C.smoothstep(1.0, 0.78, t)
    pose = {'pelvis': (26 * up, 0, 0), 'thigh.R': (-26 * up, 0, 0), 'thigh.L': (-26 * up, 0, 0),
            'shin.R': (-8 * up, 0, 0), 'shin.L': (-8 * up, 0, 0), 'cannon.R': (8 * up, 0, 0), 'cannon.L': (8 * up, 0, 0),
            'upper.R': (38 * up, 0, 0), 'fore.R': (10 * up, 0, 0), 'fcannon.R': (-55 * up, 0, 0),
            'upper.L': (30 * up + 6 * math.sin(t * 20) * up, 0, 0), 'fore.L': (10 * up, 0, 0), 'fcannon.L': (-50 * up, 0, 0),
            'neck1': (8 * up, 0, 0), 'head': (14 * up, 0, 0), 'tail1': (-10 * up, 0, 0)}
    for i, b in enumerate(('trunk1', 'trunk2', 'trunk3', 'trunk4')):
        pose[b] = ((45 - i * 4) * up, 0, 0)
    return pose, {'root': (0, 0.25 * up, 0)}


def die(t):
    k = C.smoothstep(0.0, 0.5, t)
    roll = C.smoothstep(0.25, 0.85, t)
    pose = {'root': (0, 0, 78 * roll), 'upper.R': (-15 * k + 20 * roll, 0, 0), 'fcannon.R': (-35 * k * (1 - roll), 0, 0),
            'thigh.R': (15 * k, 0, 0), 'shin.R': (-25 * k * (1 - roll), 0, 0), 'thigh.L': (15 * roll, 0, 0),
            'upper.L': (18 * roll, 0, 0), 'neck1': (-12 * k, 0, -12 * roll), 'head': (-10 * k, 0, 0)}
    for i, b in enumerate(('trunk1', 'trunk2', 'trunk3', 'trunk4')):
        pose[b] = (-8 * k + 12 * roll * i, 0, 10 * roll)
    return pose, {'root': (0, -0.5 * k * (1 - roll) + 0.55 * roll, 0)}


def build(out_dir, blend_dir, preview_dir=None):
    C.reset()
    mesh, arm = Q.build(SPEC)
    C.bake_cycle(arm, 'idle-loop', 80, idle)
    C.bake_cycle(arm, 'walk-loop', 44, lambda t: Q.gait_pose(t, GAITS['walk']))
    C.bake_cycle(arm, 'run-loop', 26, lambda t: Q.gait_pose(t, GAITS['run']))
    C.bake_cycle(arm, 'rear', 72, rear, loop=False)
    C.bake_cycle(arm, 'die', 48, die, loop=False)
    weak = [Q.weak_point('belly', 'spine', (0, -0.2, 1.22), (0, 0.4, -1), 0.42, 'Belly'),
            Q.weak_point('heart', 'chest', (0, 1.05, 1.75), (0, 1, -0.3), 0.30, 'Heart'),
            Q.weak_point('eye_r', 'head', (0.52, 2.08, 2.96), (1, 0.5, 0.1), 0.13, 'Eye'),
            Q.weak_point('eye_l', 'head', (-0.52, 2.08, 2.96), (-1, 0.5, 0.1), 0.13, 'Eye')]
    meta = Q.hit_meta(SPEC, weak=weak, anim_speed={'walk': 1.6, 'run': 4.2})
    meta['height'] = 3.7
    C.export(f'{out_dir}/mammoth.glb', meta, f'{blend_dir}/mammoth.blend')
    if preview_dir:
        tr = {t.name: t for t in arm.animation_data.nla_tracks}
        for t in tr.values():
            t.mute = True
        C.preview(f'{preview_dir}/mammoth_rest.png', target=(0, 0.6, 1.8), dist=10, yaw=40)
        tr['rear'].mute = False
        C.preview(f'{preview_dir}/mammoth_rear.png', target=(0, 0.6, 2.2), dist=10, yaw=60, frame=36)
        tr['rear'].mute = True
        tr['walk-loop'].mute = False
        C.preview(f'{preview_dir}/mammoth_walk.png', target=(0, 0.6, 1.8), dist=10, yaw=90, frame=12)
    return mesh, arm
