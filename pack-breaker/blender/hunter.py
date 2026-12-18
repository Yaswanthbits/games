"""The hunter: sculpted body, dreadlocks, beard, wolf-fur mantle, hide skirt, leather wraps,
ochre war-paint on the back. Actions: idle, draw (scrubbed by throw power), throw, cheer, hurt."""
import math, random
from mathutils import Vector
import common as C

R = {  # right side (+X); the left side is mirrored
    'shoulder': (0.19, -0.01, 1.46), 'elbow': (0.37, -0.02, 1.21), 'wrist': (0.53, 0.0, 1.00),
    'hand': (0.585, 0.02, 0.91), 'hip': (0.10, 0.0, 0.95), 'knee': (0.11, 0.025, 0.52),
    'ankle': (0.11, -0.02, 0.09), 'toe': (0.11, 0.15, 0.03),
}
SKIN, HAIR, MANTLE, SKIRT, BELT = 0, 1, 2, 3, 4


def m(p, sx=1):
    return (p[0] * sx, p[1], p[2])


def masses():
    E = C.ellipsoid
    o = [C.tube('torso', [(0, 0, 0.96), (0, 0, 1.16), (0, 0.01, 1.36), (0, 0, 1.56), (0, 0.01, 1.64)],
                [(0.16, 0.11), (0.145, 0.10), (0.17, 0.115), (0.062, 0.062), (0.06, 0.06)], sides=16, part=SKIN),
         E('ribs', (0, 0.015, 1.33), (0.172, 0.115, 0.17)), E('back', (0, -0.05, 1.37), (0.15, 0.06, 0.13)),
         E('abs', (0, 0.02, 1.08), (0.135, 0.095, 0.13)),
         E('skull', (0, 0.005, 1.70), (0.088, 0.103, 0.112)), E('face', (0, 0.045, 1.635), (0.07, 0.07, 0.066)),
         E('nose', (0, 0.105, 1.672), (0.018, 0.03, 0.028), rot=(0.4, 0, 0)),
         E('brow', (0, 0.083, 1.718), (0.072, 0.03, 0.022))]
    for sx in (1, -1):
        o += [E('pec', (0.085 * sx, 0.06, 1.35), (0.085, 0.055, 0.075)),
              E('delt', (0.175 * sx, -0.005, 1.44), (0.078, 0.075, 0.082)),
              E('trap', (0.08 * sx, -0.03, 1.47), (0.09, 0.06, 0.05)),
              E('glute', (0.075 * sx, -0.045, 0.92), (0.085, 0.075, 0.09)),
              E('thigh', (0.10 * sx, 0.025, 0.74), (0.08, 0.085, 0.2)),
              E('calf', (0.11 * sx, -0.025, 0.35), (0.05, 0.056, 0.11)),
              E('foot', (0.11 * sx, 0.05, 0.035), (0.046, 0.11, 0.036)),
              E('ear', (0.088 * sx, 0.0, 1.68), (0.016, 0.03, 0.04)),
              C.tube('arm', [m(R['shoulder'], sx), m(R['elbow'], sx), m(R['wrist'], sx), m(R['hand'], sx)],
                     [0.062, 0.047, 0.036, 0.042], sides=12),
              E('bicep', (0.28 * sx, 0.0, 1.335), (0.05, 0.054, 0.10), rot=(0, -0.62 * sx, 0)),
              E('forearm', (0.43 * sx, -0.01, 1.14), (0.043, 0.045, 0.09), rot=(0, -0.65 * sx, 0)),
              E('hand', (0.565 * sx, 0.02, 0.945), (0.028, 0.043, 0.058), rot=(0, -0.55 * sx, 0)),
              C.tube('leg', [m(R['hip'], sx), m(R['knee'], sx), m(R['ankle'], sx)], [0.085, 0.055, 0.042], sides=12)]
    return o


def hair(body):
    rnd = random.Random(7)
    out = [C.ellipsoid('cap', (0, -0.018, 1.722), (0.096, 0.108, 0.106), part=HAIR, segs=18, rings=10),
           C.ellipsoid('beard', (0, 0.07, 1.6), (0.064, 0.05, 0.062), part=HAIR, segs=14, rings=8)]
    for i in range(13):
        a = math.radians(-115 + 230 * i / 12)          # around the back of the head
        root = Vector((math.sin(a) * 0.085, -math.cos(a) * 0.09 - 0.02, 1.70 + 0.05 * math.cos(a * 0.8)))
        drop = 0.26 + rnd.uniform(-0.04, 0.06) - 0.08 * abs(math.sin(a))
        out_dir = Vector((math.sin(a) * 0.05, -math.cos(a) * 0.05, 0))
        pts = C.spline([root, root + out_dir * 0.8 + Vector((0, 0, -drop * 0.35)),
                        root + out_dir * 1.2 + Vector((0, -0.02, -drop))], 7)
        out.append(C.tube('lock', pts, [0.02, 0.019, 0.017, 0.016, 0.014, 0.012, 0.004], sides=6, part=HAIR))
    return out


def sheet(name, rows, part, thickness=0.018):
    """rows: list of point-rows (top to bottom) -> solidified quad sheet."""
    import bmesh
    bm = bmesh.new()
    V = [[bm.verts.new(p) for p in row] for row in rows]
    for i in range(len(V) - 1):
        for k in range(len(V[i]) - 1):
            bm.faces.new((V[i][k], V[i][k + 1], V[i + 1][k + 1], V[i + 1][k]))
    me = C.bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = C.link(C.bpy.data.objects.new(name, me))
    so = ob.modifiers.new('Solid', 'SOLIDIFY')
    so.thickness = thickness
    so.offset = 1.0
    C.apply_all(ob)
    for p in ob.data.polygons:
        p.use_smooth = True
    C.tag_part(ob, part)
    return ob


def mantle(body):
    rnd = random.Random(3)
    rows = []
    for vi in range(7):
        v = vi / 6
        row = []
        for ui in range(15):
            th = math.radians(-125 + 250 * ui / 14)          # 0 = middle of the back
            edge = abs(th) / math.radians(125)
            rx = 0.12 + 0.13 * min(1, v * 1.6) + 0.01 * v
            ry = 0.085 + 0.055 * v
            z = 1.555 - v * (0.30 - 0.12 * edge ** 2) + (rnd.uniform(-0.02, 0.02) if vi == 6 else 0)
            row.append((math.sin(th) * rx * (1.0 if abs(th) < 1.6 else 0.9), -math.cos(th) * ry + 0.01, z))
        rows.append(row)
    return [sheet('mantle', rows, MANTLE, 0.025)]


def skirt(body):
    rnd = random.Random(11)
    rows = []
    for vi in range(6):
        v = vi / 5
        row = []
        for ui in range(29):
            th = math.tau * ui / 28
            rx, ry = 0.175 + 0.05 * v, 0.125 + 0.045 * v
            z = 1.0 - v * 0.31 + (rnd.uniform(-0.035, 0.02) if vi == 5 else 0) - (0.03 * v if math.cos(th) < -0.5 else 0)
            row.append((math.sin(th) * rx, -math.cos(th) * ry + 0.005, z))
        row[-1] = row[0]
        rows.append(row)
    belt = C.tube('belt', [(math.sin(a) * 0.168, -math.cos(a) * 0.121 + 0.005, 1.0) for a in
                           [math.tau * i / 24 for i in range(25)]], [0.014] * 25, sides=6, part=BELT,
                  cap_start=False, cap_end=False)
    return [sheet('skirt', rows, SKIRT, 0.02), belt]


def paint(co, n, part):
    x, y, z = co
    v = C.fbm((x * 8, y * 8, z * 8), 3)
    if part == HAIR:
        return (0.075 + 0.02 * v, 0.055 + 0.015 * v, 0.045, 0.55)
    if part == MANTLE:
        c = C.mix((0.50, 0.47, 0.42), (0.22, 0.20, 0.18), C.smoothstep(-0.1, 0.4, C.fbm((x * 6, y * 6, z * 6), 2)))
        return (*c, 1.0)
    if part == SKIRT:
        spots = C.smoothstep(0.25, 0.45, C.fbm((x * 9, y * 9, z * 9), 2))
        c = C.mix((0.46, 0.36, 0.26), (0.20, 0.15, 0.11), spots)
        return (*c, 0.45)
    if part == BELT:
        return (0.24, 0.16, 0.10, 0.0)
    c = (0.56, 0.37, 0.26)
    c = tuple(ch * (1 + 0.08 * v) for ch in c)
    ax = abs(x)
    if 0.43 < math.hypot(ax, z - 1.0) * 0 + ax < 0.53 and z < 1.15:           # forearm wraps
        c = (0.33, 0.24, 0.16)
    if z < 0.30:                                                               # leg wraps and moccasins
        c = (0.30, 0.22, 0.15) if z < 0.12 else (0.34, 0.25, 0.17)
        if 0.12 < z < 0.30 and math.sin(z * 120) > 0.6:
            c = (0.2, 0.14, 0.1)
    if y < -0.05 and 1.12 < z < 1.30 and ax < 0.15:                            # ochre stripes on the back
        if math.sin(z * 95) > 0.35:
            c = C.mix(c, (0.62, 0.20, 0.10), 0.85)
    return (*c, 0.0)


BONES = [('root', (0, 0, 0), (0, 0, 0.25), None), ('hips', (0, 0, 0.96), (0, 0, 1.16), 'root'),
         ('spine', (0, 0, 1.16), (0, 0.005, 1.36), 'hips'), ('chest', (0, 0.005, 1.36), (0, 0, 1.53), 'spine'),
         ('neck', (0, 0, 1.53), (0, 0.01, 1.64), 'chest'), ('head', (0, 0.01, 1.64), (0, 0.01, 1.84), 'neck')]
for s, sx in (('.R', 1), ('.L', -1)):
    BONES += [('clav' + s, (0.03 * sx, 0, 1.48), m(R['shoulder'], sx), 'chest'),
              ('upperarm' + s, m(R['shoulder'], sx), m(R['elbow'], sx), 'clav' + s),
              ('forearm' + s, m(R['elbow'], sx), m(R['wrist'], sx), 'upperarm' + s),
              ('hand' + s, m(R['wrist'], sx), m(R['hand'], sx), 'forearm' + s),
              ('thigh' + s, m(R['hip'], sx), m(R['knee'], sx), 'hips'),
              ('shin' + s, m(R['knee'], sx), m(R['ankle'], sx), 'thigh' + s),
              ('foot' + s, m(R['ankle'], sx), m(R['toe'], sx), 'shin' + s)]


def rules(bn, co, part):
    if bn == 'root':
        return 0.0
    side = 1 if bn.endswith('.R') else (-1 if bn.endswith('.L') else 0)
    if side and co.x * side < -0.02:
        return 0.0
    ax = abs(co.x)
    if part == SKIRT:
        return 1.0 if bn in ('hips', 'thigh.R', 'thigh.L') else 0.0
    if bn.startswith(('upperarm', 'forearm', 'hand')):
        return C.smoothstep(0.13, 0.2, ax)
    if bn.startswith('thigh') and co.z > 0.98:
        return 0.0
    if bn == 'head' and co.z < 1.58:
        return 0.0
    if bn.startswith('clav') and co.z < 1.3:
        return 0.0
    return 1.0


# ---------------------------------------------------------------- poses

def P(angles=None, Rh=None, Lh=None, loc=None):
    return {'a': angles or {}, 'R': Rh, 'L': Lh, 'loc': loc or {}}


READY = P({'spine': (0, -6, 0), 'chest': (0, -4, 0), 'neck': (0, 8, 0), 'thigh.L': (8, 0, 0), 'shin.L': (-6, 0, 0),
           'thigh.R': (-6, 0, 3), 'foot.L': (-2, 0, 0)},
          ((0.27, 0.14, 1.13), (0.4, -1, -0.6), (0.1, 1, 0.9)), ((-0.30, 0.08, 0.96), (0, -1, -0.2), (0, 0.2, -1)))
DRAW = P({'spine': (6, -14, 0), 'chest': (4, -12, 0), 'neck': (-4, 20, 0), 'head': (-4, 6, 0),
          'thigh.L': (22, 0, -4), 'shin.L': (-14, 0, 0), 'foot.L': (-6, 0, 0), 'thigh.R': (-16, 0, 6),
          'shin.R': (-8, 0, 0), 'foot.R': (14, 0, 0)},
         ((0.33, -0.44, 1.52), (0.35, 0.0, -1.0), (0.1, 0.6, 0.8)), ((-0.12, 0.52, 1.42), (-1, -0.3, -0.6), (0, 1, 0.1)),
         {'root': (0, -0.04, 0)})
OVER = P({'spine': (0, -4, 0), 'chest': (-2, 0, 0), 'neck': (-2, 6, 0), 'thigh.L': (24, 0, -4), 'shin.L': (-16, 0, 0),
          'thigh.R': (-14, 0, 6), 'shin.R': (-10, 0, 0), 'foot.R': (16, 0, 0)},
         ((0.27, 0.02, 1.80), (0.8, 0, -0.6), (0, 0.8, 0.6)), ((-0.20, 0.30, 1.30), (-1, -0.5, -0.6), (0, 1, -0.3)))
RELEASE = P({'spine': (-8, 10, 0), 'chest': (-8, 10, 0), 'neck': (6, -8, 0), 'thigh.L': (24, 0, -4), 'shin.L': (-20, 0, 0),
             'thigh.R': (-18, 0, 6), 'shin.R': (-16, 0, 0), 'foot.R': (20, 0, 0)},
            ((0.22, 0.42, 1.62), (0.6, -0.4, -1), (0, 1, 0.1)), ((-0.26, 0.02, 1.12), (-1, -1, 0), (0, 0, -1)),
            {'root': (0, 0.02, 0)})
FOLLOW = P({'spine': (-16, 20, 0), 'chest': (-10, 16, 0), 'neck': (10, -14, 0), 'thigh.L': (26, 0, -4), 'shin.L': (-26, 0, 0),
            'thigh.R': (-10, 0, 6), 'shin.R': (-30, 0, 0), 'foot.R': (24, 0, 0)},
           ((-0.06, 0.40, 1.02), (0.5, -0.3, -1), (-0.5, 0.5, -0.6)), ((-0.30, -0.06, 1.08), (-1, -1, 0), (0, 0, -1)),
           {'root': (0, 0.06, 0)})
CHEER = P({'spine': (6, 0, 0), 'chest': (6, 0, 0), 'neck': (-14, 0, 0), 'head': (-10, 0, 0)},
          ((0.22, 0.06, 2.06), (1, 0, -0.2), (0, 0.2, 1)), ((-0.22, 0.06, 2.06), (-1, 0, -0.2), (0, 0.2, 1)))
HURT = P({'spine': (-18, 0, 6), 'chest': (-12, 0, 0), 'neck': (14, 0, 0), 'thigh.L': (10, 0, 0), 'thigh.R': (-20, 0, 0),
          'shin.R': (-20, 0, 0)},
         ((0.28, 0.10, 1.05), (0.4, -1, -0.6), (0.1, 1, 0.9)), ((-0.22, 0.18, 1.18), (-1, -0.5, -0.5), (0, 0.4, 0.6)),
         {'root': (0, -0.06, 0)})


def lerp_pose(a, b, t):
    out = {'a': {}, 'loc': {}}
    for k in set(a['a']) | set(b['a']):
        va, vb = a['a'].get(k, (0, 0, 0)), b['a'].get(k, (0, 0, 0))
        out['a'][k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
    for k in set(a['loc']) | set(b['loc']):
        va, vb = a['loc'].get(k, (0, 0, 0)), b['loc'].get(k, (0, 0, 0))
        out['loc'][k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
    for s in ('R', 'L'):
        out[s] = tuple(Vector(x).lerp(Vector(y), t) for x, y in zip(a[s], b[s]))
    return out


def key(arm, f, p, extra=None):
    ang = dict(p['a'])
    if extra:
        for k, v in extra.items():
            ang[k] = tuple(x + y for x, y in zip(ang.get(k, (0, 0, 0)), v))
    chains = [('upperarm.R', 'forearm.R', 'hand.R', *p['R']), ('upperarm.L', 'forearm.L', 'hand.L', *p['L'])]
    C.key_pose_targets(arm, f, ang, chains, p['loc'])


def sequence(arm, name, keys, frames, loop=False, extra=None):
    """keys: [(t, pose)] with t in [0, 1]; eased interpolation, keyed every 2 frames."""
    act = C.new_action(arm, name)
    for f in range(0, frames + 1, 2):
        t = f / frames
        for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                u = C.smoothstep(0, 1, (t - t0) / max(t1 - t0, 1e-6))
                key(arm, f + 1, lerp_pose(p0, p1, u), extra(t) if extra else None)
                break
    C.push_track(arm, act, name)


def build(out_dir, blend_dir, preview_dir=None):
    C.reset()
    body = C.sculpt('hunter', masses(), voxel=0.011, smooth=3, tris=11000, part=SKIN)
    parts = [body]
    for mk in (hair, mantle, skirt):
        parts += mk(body)
    mesh = C.join(parts, 'hunter')
    arm = C.make_armature('hunter_rig', BONES)
    arm.data.bones['root'].use_deform = False
    C.skin_weights(mesh, arm, rules=rules, power=5.0,
                   rigid={HAIR: 'head', MANTLE: 'chest', BELT: 'hips'})
    C.paint(mesh, paint)
    C.smart_uv(mesh)
    fur = C.vcol_material('hunter_fur', rough=0.95, spec=0.2)
    skin = C.vcol_material('hunter_skin', rough=0.55, spec=0.45)
    C.assign_materials(mesh, [fur, skin], {SKIN: 1, BELT: 1})

    breathe = lambda t: {'chest': (1.6 * math.sin(math.tau * t), 0, 0), 'neck': (-1 * math.sin(math.tau * t), 0, 0)}
    sequence(arm, 'idle-loop', [(0, READY), (1, READY)], 80, extra=breathe)
    sequence(arm, 'draw', [(0, READY), (1, DRAW)], 24)
    sequence(arm, 'throw', [(0, DRAW), (0.22, OVER), (0.38, RELEASE), (0.7, FOLLOW), (1, READY)], 24)
    sequence(arm, 'cheer', [(0, READY), (0.25, CHEER), (0.75, CHEER), (1, READY)], 48,
             extra=lambda t: {'spine': (0, 0, 4 * math.sin(t * 30))})
    sequence(arm, 'hurt', [(0, READY), (0.3, HURT), (1, READY)], 30)
    meta = {'height': 1.84, 'hand_bone': 'hand.R', 'release_time': 0.38 * 24 / 30}
    C.export(f'{out_dir}/hunter.glb', meta, f'{blend_dir}/hunter.blend')
    if preview_dir:
        tr = {t.name: t for t in arm.animation_data.nla_tracks}
        shots = [('idle-loop', 1, 180, 'hunter_back_idle'), ('draw', 25, 200, 'hunter_back_draw'),
                 ('draw', 25, 110, 'hunter_side_draw'), ('throw', 11, 110, 'hunter_side_release'),
                 ('idle-loop', 1, 30, 'hunter_front')]
        for track, frame, yaw, fname in shots:
            for t in tr.values():
                t.mute = t.name != track
            C.preview(f'{preview_dir}/{fname}.png', target=(0, 0, 1.15), dist=3.3, yaw=yaw, pitch=8, frame=frame,
                      res=(360, 440))
    return mesh, arm
