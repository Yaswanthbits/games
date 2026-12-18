"""Props: spear shaft + four tip tiers, palisade stake, rocks, trees, hide tent, fire ring."""
import math, random
from mathutils import Vector
import common as C


def obj_paint(ob, fn):
    C.paint(ob, fn)
    ob.data.materials.append(C.vcol_material(ob.name + '_m', rough=0.85))


def spear_parts():
    rnd = random.Random(5)
    pts = [(rnd.uniform(-0.004, 0.004), -1.15 + 2.1 * i / 11, rnd.uniform(-0.004, 0.004)) for i in range(12)]
    shaft = C.tube('Shaft', pts, [0.013] + [0.017] * 10 + [0.015], sides=8, part=0)
    wrap = C.tube('wrap', [(0, 0.80, 0), (0, 0.95, 0)], [0.021, 0.021], sides=8, part=1)
    grip = C.tube('grip', [(0, -0.12, 0), (0, 0.10, 0)], [0.020, 0.020], sides=8, part=1)
    shaft = C.join([shaft, wrap, grip], 'Shaft')
    obj_paint(shaft, lambda co, n, p: ((0.28, 0.2, 0.12, 0) if p == 1 and math.sin(co.y * 300) > -0.3 else
                                        (0.2, 0.14, 0.08, 0) if p == 1 else
                                        (0.55 + 0.05 * C.fbm((co.y * 20, 0, 0)), 0.42, 0.27, 0)))
    tips = {}
    for name, length, width, sides, col, barbs in (('TipStone', 0.20, 0.04, 8, (0.46, 0.45, 0.42), 0),
                                                   ('TipFlint', 0.22, 0.042, 5, (0.33, 0.27, 0.22), 0),
                                                   ('TipBone', 0.26, 0.032, 8, (0.86, 0.82, 0.70), 3),
                                                   ('TipObsidian', 0.29, 0.036, 6, (0.04, 0.04, 0.05), 0)):
        n = 9
        pts = [(0, 0.90 + length * i / (n - 1), 0) for i in range(n)]
        radii = [width * math.sin(math.pi * (0.25 + 0.75 * i / (n - 1))) ** 0.8 + 0.003 for i in range(n)]
        radii[0] = 0.02
        radii[-1] = 0.0
        tip = C.tube(name, pts, radii, sides=sides, part=0, squash=0.38, smooth=(sides > 6))
        objs = [tip]
        for b in range(barbs):
            y = 0.93 + 0.06 * b
            for sx in (1, -1):
                objs.append(C.tube('barb', [(0.015 * sx, y + 0.02, 0), (0.05 * sx, y - 0.03, 0)], [0.008, 0.0], sides=5))
        tip = C.join(objs, name) if len(objs) > 1 else tip
        obj_paint(tip, lambda co, nn, p, col=col: (*[c * (1 + 0.12 * C.fbm(co * 30)) for c in col], 0))
        tip.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = (
            0.15 if name == 'TipObsidian' else 0.6)
        tips[name] = tip
    return shaft, tips


def stake():
    rnd = random.Random(9)
    pts = [(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 2.0 * i / 7) for i in range(8)]
    r = [0.075, 0.08, 0.078, 0.075, 0.072, 0.07, 0.04, 0.003]
    ob = C.tube('Stake', pts, r, sides=9, part=0, up=(0, 1, 0))
    obj_paint(ob, lambda co, n, p: (0.36 + 0.1 * C.fbm((co.z * 9, co.x * 30, 0)), 0.27, 0.17, 0)
              if co.z < 1.75 else (0.62, 0.5, 0.36, 0))
    return ob


def rock(name, seed, squash):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    rnd = random.Random(seed)
    off = Vector((rnd.uniform(0, 50), rnd.uniform(0, 50), rnd.uniform(0, 50)))
    for v in bm.verts:
        d = C.fbm(v.co * 1.3 + off, 4) * 0.45 + C.fbm(v.co * 4 + off, 2) * 0.08
        v.co = v.co * (1 + d)
        v.co.z *= squash
        if v.co.z < -0.25:
            v.co.z = -0.25 + (v.co.z + 0.25) * 0.2
    me = C.bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = C.link(C.bpy.data.objects.new(name, me))
    C.tag_part(ob, 0)
    obj_paint(ob, lambda co, n, p: (*C.mix((0.42, 0.40, 0.37), (0.33, 0.36, 0.22),
                                         C.smoothstep(0.3, 0.8, n.z) * C.smoothstep(-0.1, 0.3, C.fbm(co * 3, 2))), 0))
    return ob


def pine(name, seed, h):
    rnd = random.Random(seed)
    objs = [C.tube('trunk', [(0, 0, -0.3), (0, 0, h * 0.9)], [0.22 * h / 8, 0.05], sides=8, part=1)]
    layers = 6
    for i in range(layers):
        z0 = h * (0.18 + 0.78 * i / layers)
        rad = h * 0.3 * (1 - i / layers) ** 0.9 + 0.35
        cone = C.tube('layer', [(0, 0, z0), (0, 0, z0 + h * 0.13), (0, 0, z0 + h * 0.3)],
                      [rad, rad * 0.55, 0.0], sides=11, part=0)
        for v in cone.data.vertices:
            if v.co.z < z0 + 0.01:
                v.co.x *= 1 + rnd.uniform(-0.15, 0.15)
                v.co.y *= 1 + rnd.uniform(-0.15, 0.15)
                v.co.z -= rnd.uniform(0, 0.35)
        objs.append(cone)
    ob = C.join(objs, name)
    obj_paint(ob, lambda co, n, p: (0.30, 0.21, 0.14, 0) if p == 1 else
              (*C.mix((0.10, 0.20, 0.12), (0.16, 0.27, 0.15), 0.5 + 0.5 * C.fbm(co * 0.8)), 0))
    return ob


def deadtree(name, seed, h):
    rnd = random.Random(seed)
    objs = [C.tube('trunk', C.spline([(0, 0, -0.3), (0.2, 0, h * 0.5), (-0.1, 0.1, h)], 8),
                   [0.3, 0.26, 0.22, 0.19, 0.15, 0.12, 0.08, 0.02], sides=8, part=0)]
    for i in range(7):
        z = h * rnd.uniform(0.35, 0.9)
        a = rnd.uniform(0, math.tau)
        L = h * rnd.uniform(0.18, 0.35) * (1.2 - z / h)
        p0 = Vector((0.05, 0, z))
        p1 = p0 + Vector((math.cos(a) * L, math.sin(a) * L, L * rnd.uniform(0.3, 0.8)))
        objs.append(C.tube('br', C.spline([p0, (p0 + p1) / 2 + Vector((0, 0, 0.2)), p1], 5),
                           [0.09, 0.07, 0.05, 0.03, 0.005], sides=6))
    ob = C.join(objs, name)
    obj_paint(ob, lambda co, n, p: (0.36 + 0.05 * C.fbm(co * 2), 0.33, 0.30, 0))
    return ob


def tent():
    rnd = random.Random(2)
    objs = []
    hide = C.tube('hide', [(0, 0, 0), (0, 0, 1.4), (0, 0, 2.5)], [1.6, 0.85, 0.06], sides=14, part=0, cap_start=False)
    for v in hide.data.vertices:
        if v.co.z < 0.05 and abs(math.atan2(v.co.y, v.co.x) - 1.57) < 0.4:
            v.co.z += 0.9
    objs.append(hide)
    for i in range(5):
        a = math.tau * i / 5 + 0.3
        objs.append(C.tube('pole', [(math.cos(a) * 1.5, math.sin(a) * 1.5, 0), (-math.cos(a) * 0.15, -math.sin(a) * 0.15, 3.0)],
                           [0.04, 0.03], sides=6, part=1))
    ob = C.join(objs, 'Tent')
    obj_paint(ob, lambda co, n, p: (0.30, 0.22, 0.14, 0) if p == 1 else
              (*C.mix((0.55, 0.43, 0.30), (0.42, 0.31, 0.21), C.smoothstep(-0.2, 0.4, C.fbm(co * 2, 2))), 0))
    return ob


def firering():
    objs = []
    rnd = random.Random(4)
    for i in range(10):
        a = math.tau * i / 10
        objs.append(C.ellipsoid('st', (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.05),
                                (rnd.uniform(0.1, 0.15), rnd.uniform(0.1, 0.14), 0.1), segs=8, rings=5, part=0))
    for i in range(4):
        a = math.tau * i / 4 + 0.4
        objs.append(C.tube('log', [(math.cos(a) * 0.45, math.sin(a) * 0.45, 0.05), (math.cos(a) * 0.05, math.sin(a) * 0.05, 0.3)],
                           [0.06, 0.05], sides=7, part=1))
    ob = C.join(objs, 'FireRing')
    obj_paint(ob, lambda co, n, p: (0.12, 0.08, 0.06, 0) if p == 1 else (0.38, 0.37, 0.35, 0))
    return ob


def build(out_dir, blend_dir, preview_dir=None):
    C.reset()
    shaft, tips = spear_parts()
    objs = [shaft, *tips.values(), stake(), rock('Rock1', 1, 0.7), rock('Rock2', 2, 0.5), rock('Rock3', 3, 0.9),
            pine('Pine1', 1, 9), pine('Pine2', 2, 6.5), deadtree('DeadTree', 3, 6), tent(), firering()]
    C.export(f'{out_dir}/props.glb', None, f'{blend_dir}/props.blend')
    if preview_dir:
        for i, o in enumerate(objs):
            o.location.x = (i - len(objs) / 2) * 3.0
        for t in tips.values():
            t.location.x = shaft.location.x
        C.preview(f'{preview_dir}/props.png', target=(0, 0, 2.5), dist=26, yaw=20, pitch=10, res=(900, 420))
