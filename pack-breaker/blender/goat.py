"""Giant mountain goat: shaggy grey-brown coat, black legs and huge ridged horns."""
import math
import common as C
import quad as Q
from mathutils import Vector

J = {
    'tail2': ((0, -0.93, 1.40), 0.03), 'tail1': ((0, -0.82, 1.30), 0.055),
    'rump': ((0, -0.58, 1.10), (0.24, 0.26)), 'waist': ((0, -0.12, 1.02), (0.30, 0.34)),
    'chest': ((0, 0.30, 1.04), (0.28, 0.36)), 'withers': ((0, 0.50, 1.22), (0.20, 0.25)),
    'neck': ((0, 0.66, 1.40), (0.14, 0.16)), 'head': ((0, 0.80, 1.52), (0.12, 0.13)),
    'muzzle': ((0, 1.04, 1.40), (0.065, 0.075)),
    'hip': ((0.16, -0.55, 0.98), 0.15), 'stifle': ((0.18, -0.42, 0.66), 0.105),
    'hock': ((0.17, -0.62, 0.38), 0.068), 'fet': ((0.17, -0.58, 0.09), 0.055),
    'hoof': ((0.17, -0.54, 0.03), 0.055),
    'shoulder': ((0.17, 0.36, 0.96), 0.14), 'elbow': ((0.18, 0.30, 0.66), 0.09),
    'knee': ((0.17, 0.33, 0.36), 0.07), 'ffet': ((0.17, 0.35, 0.09), 0.055),
    'fhoof': ((0.17, 0.38, 0.03), 0.055),
}

HORN, EYE, EAR, BEARD = 1, 2, 3, 4
HEAD = Vector(J['head'][0])


def horns(body):
    out = []
    for sx in (1, -1):
        base, n = C.surface(body, HEAD, (0.05 * sx, 0.82, 2.3))
        base = base - n * 0.03
        pts = C.arc_points(base, base + Vector((0.16 * sx, -0.56, -0.04)), (0.05 * sx, 0.0, 0.33), n=26, curl=0.25)
        radii = [0.06 * (1 - i / 26) ** 0.85 + 0.006 for i in range(26)]
        out.append(C.tube('horn', pts, radii, sides=10, part=HORN, ridges=3, ridge_amp=0.16, squash=0.85))
    return out


def ears(body):
    out = []
    for sx in (1, -1):
        root, n = C.surface(body, HEAD, (0.6 * sx, 0.74, 1.6))
        root = root - n * 0.015
        pts = [root, root + Vector((0.08 * sx, -0.04, 0.02)), root + Vector((0.16 * sx, -0.08, 0.0))]
        out.append(C.tube('ear', pts, [0.03, 0.038, 0.004], sides=8, part=EAR, squash=0.35))
    return out


def eyes(body):
    out = []
    for sx in (1, -1):
        p, n = C.surface(body, HEAD + Vector((0, 0.07, 0.03)), (0.6 * sx, 0.90, 1.58))
        out.append(C.ellipsoid('eye', p - n * 0.012, (0.024, 0.026, 0.022), part=EYE, segs=10, rings=6))
    return out


def beard(body):
    p, n = C.surface(body, (0, 0.97, 1.40), (0, 0.97, 0.9))
    return [C.tube('beard', [p + Vector((0, 0, 0.03)), p + Vector((0, -0.02, -0.08)), p + Vector((0, -0.05, -0.2))],
                   [0.04, 0.032, 0.002], sides=8, part=BEARD)]


def paint(co, n, part):
    x, y, z = co
    v = C.fbm((x * 3, y * 3, z * 3), 3)
    if part == HORN:
        ring = 0.5 + 0.5 * math.sin(z * 55 + y * 20)
        c = C.mix((0.42, 0.38, 0.31), (0.25, 0.22, 0.18), ring * 0.4 + v * 0.3)
        return (*c, 0.0)
    if part == EYE:
        return (0.035, 0.022, 0.012, 0.0)
    base = (0.33, 0.27, 0.21)
    belly = (0.70, 0.63, 0.52)
    dark = (0.10, 0.085, 0.075)
    c = base
    c = C.mix(c, belly, C.smoothstep(-0.2, -0.75, n.z) * C.smoothstep(0.95, 0.8, z) * C.smoothstep(0.5, 0.68, z))
    c = C.mix(c, (0.16, 0.12, 0.09), C.smoothstep(0.08, 0.02, abs(x)) * C.smoothstep(1.2, 1.3, z) * C.smoothstep(0.55, 0.3, y))
    c = C.mix(c, dark, C.smoothstep(0.58, 0.44, z))
    c = C.mix(c, (0.62, 0.58, 0.50), C.smoothstep(0.16, 0.10, z) * C.smoothstep(0.06, 0.09, z))
    if y > 0.6 and z > 1.2:
        c = C.mix(c, (0.20, 0.16, 0.13), C.smoothstep(0.03, 0.0, abs(abs(x) - 0.05)) * 0.6)
        c = C.mix(c, (0.55, 0.50, 0.44), C.smoothstep(0.95, 1.03, y))
    if part == BEARD:
        c = (0.24, 0.20, 0.16)
    if z < 0.07:
        return (0.05, 0.045, 0.04, 0.0)
    c = tuple(max(0.0, ch * (1 + 0.22 * v)) for ch in c)
    fur = 0.55
    fur = max(fur, C.smoothstep(1.1, 1.35, z) * C.smoothstep(0.2, 0.55, y) * 1.0)
    if part == BEARD:
        fur = 0.9
    if z < 0.55:
        fur = 0.25
    if y > 0.75 and z > 1.32:
        fur = 0.22
    return (*c, fur)


def walk_extra(t, pose, loc):
    pose['head'] = (pose['head'][0] - 4 * math.sin(math.tau * t * 2), 0, 0)


GAITS = {
    'walk': dict(phases=(0.0, 0.25, 0.5, 0.75), stance=0.62, A_hind=21, A_front=19, lift=52, bob=0.025,
                 sway=2.5, head_bob=2.5, neck=-4, tail_swing=6, extra=walk_extra),
    'run': dict(phases=(0.0, 0.55, 0.08, 0.62), stance=0.38, A_hind=34, A_front=34, lift=78, bob=0.09,
                bob_freq=1, sway=1.0, head_bob=4, spine_flex=7, neck=-8, tail_lift=-20, tail_swing=4),
    'charge': dict(phases=(0.0, 0.55, 0.08, 0.62), stance=0.38, A_hind=36, A_front=36, lift=80, bob=0.08,
                   bob_freq=1, sway=1.0, head_bob=3, spine_flex=7, neck=-34, neck2=-18, head=-38,
                   tail_lift=-25, tail_swing=4),
}

MASSES = [
    ('ell', (0, -0.02, 1.0), (0.29, 0.52, 0.33)),                  # barrel
    ('ell', (0.13, -0.50, 1.0), (0.12, 0.22, 0.25)),               # haunches
    ('ell', (0.14, 0.33, 0.98), (0.10, 0.17, 0.25), (0.25, 0, 0)), # shoulders
    ('ell', (0, 0.88, 1.47), (0.092, 0.19, 0.105), (-0.6, 0, 0)),  # long face
    ('ell', (0.17, -0.53, 0.04), (0.052, 0.068, 0.045)),           # hind hooves
    ('ell', (0.17, 0.39, 0.04), (0.052, 0.068, 0.045)),            # front hooves
]

SPEC = dict(name='goat', joints=J, masses=MASSES, voxel=0.02, tris=9000, smooth=3,
            parts=[horns, ears, eyes, beard], paint=paint,
            rigid={HORN: 'head', EYE: 'head', EAR: 'head', BEARD: 'head'}, hard_parts={HORN: 1, EYE: 1})


def idle(t):
    w = math.tau * t
    pose = {'chest': (1.2 * math.sin(w), 0, 0), 'neck1': (-6 + 2 * math.sin(w + 1), 0, 4 * math.sin(w * 0.5)),
            'neck2': (3 * math.sin(w), 0, 6 * math.sin(w * 0.5 + 0.4)), 'head': (-4, 0, 0),
            'tail1': (-10, 0, 14 * math.sin(w * 3) * max(0, math.sin(w))), 'tail2': (0, 0, 10 * math.sin(w * 3))}
    return pose, {'root': (0, -0.008 + 0.008 * math.sin(w), 0)}


def die(t):
    k = C.smoothstep(0.0, 0.55, t)
    roll = C.smoothstep(0.25, 0.85, t)
    pose = {'root': (0, 0, 84 * roll),
            'upper.R': (-30 * k + 25 * roll, 0, 0), 'fore.R': (60 * k * (1 - roll), 0, 0), 'fcannon.R': (-80 * k * (1 - roll), 0, 0),
            'upper.L': (-30 * k + 35 * roll, 0, 0), 'fore.L': (60 * k * (1 - roll), 0, 0), 'fcannon.L': (-70 * k * (1 - roll), 0, 0),
            'thigh.R': (25 * k, 0, 0), 'shin.R': (-40 * k * (1 - roll), 0, 0), 'thigh.L': (30 * roll, 0, 0),
            'neck1': (-25 * k + 10 * roll, 0, -20 * roll), 'neck2': (-10 * k, 0, -15 * roll), 'head': (-15 * k, 0, 0),
            'tail1': (-20 * k, 0, 0)}
    loc = {'root': (0, -0.3 * k * (1 - roll) + 0.26 * roll, 0)}
    return pose, loc


def build(out_dir, blend_dir, preview_dir=None):
    C.reset()
    mesh, arm = Q.build(SPEC)
    C.bake_cycle(arm, 'idle-loop', 60, idle)
    C.bake_cycle(arm, 'walk-loop', 30, lambda t: Q.gait_pose(t, GAITS['walk']))
    C.bake_cycle(arm, 'run-loop', 16, lambda t: Q.gait_pose(t, GAITS['run']))
    C.bake_cycle(arm, 'charge-loop', 16, lambda t: Q.gait_pose(t, GAITS['charge']))
    C.bake_cycle(arm, 'die', 36, die, loop=False)
    weak = [Q.weak_point('heart', 'spine', (0, 0.52, 0.95), (0, 1, -0.12), 0.14, 'Heart'),
            Q.weak_point('skull', 'head', (0, 0.88, 1.62), (0, 0.6, 1), 0.085, 'Skull'),
            Q.weak_point('spine', 'chest', (0, 0.30, 1.40), (0, 0, 1), 0.12, 'Spine')]
    meta = Q.hit_meta(SPEC, weak=weak, anim_speed={'walk': 1.2, 'run': 6.0, 'charge': 6.0})
    meta['height'] = 1.9
    C.export(f'{out_dir}/goat.glb', meta, f'{blend_dir}/goat.blend')
    if preview_dir:
        anim = {t.name: t for t in arm.animation_data.nla_tracks}
        for tr in anim.values():
            tr.mute = True
        C.preview(f'{preview_dir}/goat_rest.png', target=(0, 0.1, 1.0), dist=4.6, yaw=40)
        anim['walk-loop'].mute = False
        C.preview(f'{preview_dir}/goat_walk.png', target=(0, 0.1, 0.9), dist=4.2, yaw=90, frame=9)
        anim['walk-loop'].mute = True
        anim['die'].mute = False
        C.preview(f'{preview_dir}/goat_die.png', target=(0, 0.1, 0.5), dist=4.2, yaw=10, frame=36)
    return mesh, arm
