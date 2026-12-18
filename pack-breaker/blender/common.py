"""Shared helpers for building Pack Breaker's creatures in Blender (bpy 4.4+ / 5.x).

Every model is generated from code: a skin-modifier body (like ZSpheres), rigid
extra parts (horns, tusks, ears, eyes), an armature with smooth distance-based
weights, vertex-colour paint, and keyframed actions exported as glTF (.glb).

Conventions: Blender units are metres, models face +Y with Z up. After glTF
export the model faces Godot's forward (-Z). Every bone's local X axis is the
model's right (+X), so a positive rotation about X swings the bone's far end
towards its local Z (for a leg that points down, the foot swings forward).
"""
import bpy, bmesh, json, math, os
from mathutils import Vector, Matrix, Euler, Quaternion, noise

TAU = math.tau


def reset(fps=30):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = fps
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def apply_all(ob):
    """Bake an object's modifier stack into its mesh (no operator context needed)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = ob.name
    bpy.data.meshes.remove(old)
    return ob


def tag_part(ob, part):
    me = ob.data
    a = me.attributes.get('part') or me.attributes.new('part', 'INT', 'POINT')
    a.data.foreach_set('value', [part] * len(me.vertices))


# ---------------------------------------------------------------- geometry

def skin_body(name, joints, edges, root, subsurf=2, part=0, smooth_branch=1.0, rscale=1.0):
    """joints: {name: ((x, y, z), r | (rx, ry))}; edges: [(a, b), ...]. rscale compensates for
    subdivision shrinking the skin hull inward."""
    names = list(joints)
    idx = {n: i for i, n in enumerate(names)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([joints[n][0] for n in names], [(idx[a], idx[b]) for a, b in edges], [])
    ob = link(bpy.data.objects.new(name, me))
    sk = ob.modifiers.new('Skin', 'SKIN')
    sk.use_smooth_shade = True
    sk.branch_smoothing = smooth_branch
    sv = me.skin_vertices[0].data
    for n in names:
        r = joints[n][1]
        r = tuple(r) if isinstance(r, (tuple, list)) else (r, r)
        sv[idx[n]].radius = (r[0] * rscale, r[1] * rscale)
    sv[idx[root]].use_root = True
    m = ob.modifiers.new('Sub', 'SUBSURF')
    m.levels = m.render_levels = subsurf
    apply_all(ob)
    tag_part(ob, part)
    return ob


def surface(ob, toward, frm):
    """Ray-cast from `frm` towards `toward`; returns (point, normal) on ob's surface."""
    o, t = Vector(frm), Vector(toward)
    ok, loc, nrm, _ = ob.ray_cast(o, (t - o).normalized())
    if not ok:
        raise RuntimeError(f'surface miss from {frm} to {toward}')
    return loc, nrm


def sculpt(name, objs, voxel=0.022, smooth=4, tris=8000, part=0):
    """Fuse overlapping shapes into one clean organic mesh: voxel remesh, smooth, decimate."""
    ob = join(objs, name) if len(objs) > 1 else objs[0]
    r = ob.modifiers.new('Remesh', 'REMESH')
    r.mode = 'VOXEL'
    r.voxel_size = voxel
    r.use_smooth_shade = True
    sm = ob.modifiers.new('Smooth', 'LAPLACIANSMOOTH')
    sm.iterations = smooth
    sm.lambda_factor = 0.8
    apply_all(ob)
    faces = len(ob.data.polygons) * 2
    if faces > tris:
        d = ob.modifiers.new('Dec', 'DECIMATE')
        d.ratio = tris / faces
        apply_all(ob)
    for p in ob.data.polygons:
        p.use_smooth = True
    for a in list(ob.data.attributes):
        if a.name == 'part':
            ob.data.attributes.remove(a)
    tag_part(ob, part)
    return ob


def _frame(d, up_hint):
    d = d.normalized()
    side = d.cross(up_hint)
    if side.length < 1e-4:
        side = d.cross(Vector((1, 0, 0)))
    side.normalize()
    up = side.cross(d).normalized()
    return side, up


def tube(name, pts, radii, sides=10, part=1, cap_start=True, cap_end=True, up=(0, 0, 1),
         squash=1.0, ridges=0, ridge_amp=0.0, smooth=True):
    """A tapered tube swept along a polyline. radii: one per point."""
    pts = [Vector(p) for p in pts]
    up = Vector(up)
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        s, u = _frame(d, up)
        r = radii[i]
        rs, ru = (r[0], r[1]) if isinstance(r, (tuple, list)) else (r, r * squash)
        if ridges:
            k_r = 1 + ridge_amp * max(0.0, math.sin(i * math.pi * 2 / ridges))
            rs, ru = rs * k_r, ru * k_r
        ring = []
        for k in range(sides):
            a = TAU * k / sides
            ring.append(bm.verts.new(p + s * (math.cos(a) * rs) + u * (math.sin(a) * ru)))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            a, b = rings[i][k], rings[i][(k + 1) % sides]
            c, d = rings[i + 1][(k + 1) % sides], rings[i + 1][k]
            bm.faces.new((a, b, c, d))
    rmax = lambda r: max(r) if isinstance(r, (tuple, list)) else r
    if cap_start and rmax(radii[0]) > 1e-5:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end and rmax(radii[-1]) > 1e-5:
        bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    tag_part(ob, part)
    return ob


def ellipsoid(name, center, radii, part=1, segs=16, rings=10, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    M = Matrix.Translation(center) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*radii, 1))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    tag_part(ob, part)
    return ob


def arc_points(start, end, bulge, n=12, curl=0.0):
    """Points from start to end bowed towards `bulge` (a vector offset at the middle)."""
    start, end, bulge = Vector(start), Vector(end), Vector(bulge)
    out = []
    for i in range(n):
        t = i / (n - 1)
        p = start.lerp(end, t) + bulge * (4 * t * (1 - t)) * (1 + curl * t)
        out.append(p)
    return out


def spline(ctrl, n=24):
    """Catmull-Rom curve through control points, n samples."""
    P = [Vector(c) for c in ctrl]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    segs = len(P) - 3
    out = []
    for i in range(n):
        u = i / (n - 1) * segs
        k = min(int(u), segs - 1)
        t = u - k
        p0, p1, p2, p3 = P[k:k + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    return out


def mirror_x(ob, name=None):
    me = ob.data.copy()
    for v in me.vertices:
        v.co.x = -v.co.x
    me.flip_normals()
    o2 = link(bpy.data.objects.new(name or ob.name + '.R', me))
    return o2


def join(objs, name):
    """Join objects into objs[0] (keeps 'part' attributes and vertex groups)."""
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = objs[0]
    ob.name = ob.data.name = name
    return ob


# ---------------------------------------------------------------- rig

def make_armature(name, bones):
    """bones: [(name, head, tail, parent | None)]. Rolls are set so local X = model right."""
    arm = bpy.data.armatures.new(name)
    ob = link(bpy.data.objects.new(name, arm))
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for bn, h, t, p in bones:
        eb = arm.edit_bones.new(bn)
        eb.head, eb.tail = Vector(h), Vector(t)
        d = (eb.tail - eb.head).normalized()
        z = Vector((1, 0, 0)).cross(d)
        if z.length < 1e-3:
            z = Vector((0, 1, 0))
        eb.align_roll(z.normalized())
        if p:
            eb.parent = arm.edit_bones[p]
            eb.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length


def skin_weights(mesh_ob, arm_ob, rules=None, power=5.0, keep=3, rigid=None):
    """Smooth distance-to-bone weights.

    rules(bone_name, co) -> multiplier (0 forbids a bone for that vertex), used to stop a
    leg from pulling the belly, etc. rigid: {part_id: bone_name} binds a whole part to one bone.
    """
    me = mesh_ob.data
    bones = [(b.name, b.head_local.copy(), b.tail_local.copy()) for b in arm_ob.data.bones
             if b.use_deform]
    groups = {n: mesh_ob.vertex_groups.new(name=n) for n, _, _ in bones}
    parts = [0] * len(me.vertices)
    if 'part' in me.attributes:
        me.attributes['part'].data.foreach_get('value', parts)
    for v in me.vertices:
        co = v.co
        if rigid and parts[v.index] in rigid:
            groups[rigid[parts[v.index]]].add([v.index], 1.0, 'REPLACE')
            continue
        ws = []
        for n, a, b in bones:
            m = rules(n, co, parts[v.index]) if rules else 1.0
            if m <= 0:
                continue
            d = _seg_dist(co, a, b) + 0.01
            ws.append((m / d ** power, n))
        ws.sort(reverse=True)
        ws = ws[:keep]
        tot = sum(w for w, _ in ws) or 1.0
        for w, n in ws:
            if w / tot > 0.01:
                groups[n].add([v.index], w / tot, 'REPLACE')
    mod = mesh_ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm_ob
    mesh_ob.parent = arm_ob


# ---------------------------------------------------------------- paint & materials

def paint(mesh_ob, fn):
    """fn(co, normal, part) -> (r, g, b, a). Writes the point-domain colour 'Col'."""
    me = mesh_ob.data
    parts = [0] * len(me.vertices)
    if 'part' in me.attributes:
        me.attributes['part'].data.foreach_get('value', parts)
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for v in me.vertices:
        r, g, b, a = fn(v.co, v.normal, parts[v.index])
        ca.data[v.index].color = (max(r, 0) ** 2.2, max(g, 0) ** 2.2, max(b, 0) ** 2.2, a)  # sRGB -> linear
    me.color_attributes.active_color = ca
    me.attributes.default_color_name = 'Col'


def vcol_material(name, rough=0.8, spec=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    ca = nt.nodes.new('ShaderNodeVertexColor')
    ca.layer_name = 'Col'
    nt.links.new(ca.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = spec
    return m


def assign_materials(mesh_ob, mats, part_to_slot):
    """mats: list of materials; part_to_slot: {part_id: slot index}, default slot 0."""
    me = mesh_ob.data
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    parts = [0] * len(me.vertices)
    if 'part' in me.attributes:
        me.attributes['part'].data.foreach_get('value', parts)
    for p in me.polygons:
        slots = [part_to_slot.get(parts[i], 0) for i in p.vertices]
        p.material_index = max(set(slots), key=slots.count)


def smart_uv(mesh_ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    mesh_ob.select_set(True)
    bpy.context.view_layer.objects.active = mesh_ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT')


def fbm(p, octaves=3, scale=1.0):
    p = Vector(p) * scale
    s, a, tot = 0.0, 1.0, 0.0
    for _ in range(octaves):
        s += a * noise.noise(p)
        tot += a
        p *= 2.03
        a *= 0.5
    return s / tot


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- animation

def new_action(arm_ob, name):
    """Start a fresh action on the armature and return it. Keys go in via key_pose()."""
    if arm_ob.animation_data is None:
        arm_ob.animation_data_create()
    act = bpy.data.actions.new(name)
    arm_ob.animation_data.action = act
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = 'XYZ'
    return act


def key_pose(arm_ob, frame, pose, loc=None):
    """pose: {bone: (rx, ry, rz) degrees}; loc: {bone: (x, y, z)} in bone space. Unlisted bones
    are keyed at rest so every action fully defines the pose."""
    for pb in arm_ob.pose.bones:
        r = pose.get(pb.name, (0, 0, 0))
        pb.rotation_euler = Euler([math.radians(x) for x in r], 'XYZ')
        pb.keyframe_insert('rotation_euler', frame=frame)
        l = (loc or {}).get(pb.name)
        pb.location = Vector(l) if l else Vector((0, 0, 0))
        if l is not None or pb.parent is None:
            pb.keyframe_insert('location', frame=frame)


def push_track(arm_ob, act, track_name):
    ad = arm_ob.animation_data
    tr = ad.nla_tracks.new()
    tr.name = track_name
    st = tr.strips.new(track_name, int(act.frame_range[0]), act)
    st.name = track_name
    ad.action = None


def bake_cycle(arm_ob, name, frames, fn, loop=True):
    """fn(t in [0,1)) -> (pose, loc). Keys every 2 frames (+ the closing key for loops)."""
    act = new_action(arm_ob, name)
    for f in range(0, frames + (1 if loop else 1), 2):
        t = f / frames
        pose, loc = fn(t % 1.0 if (loop and f < frames) else (0.0 if loop else min(t, 1.0)))
        key_pose(arm_ob, f + 1, pose, loc)
    if frames % 2 and loop:
        pose, loc = fn(0.0)
        key_pose(arm_ob, frames + 1, pose, loc)
    push_track(arm_ob, act, name)
    return act


# ---------------------------------------------------------------- export

def to_godot(v):
    """Blender (x, y, z) -> glTF/Godot (x, z, -y)."""
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def export(path_glb, meta=None, blend_path=None):
    os.makedirs(os.path.dirname(path_glb), exist_ok=True)
    if blend_path:
        os.makedirs(os.path.dirname(blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
    bpy.ops.export_scene.gltf(
        filepath=path_glb, export_format='GLB', export_apply=True, export_animations=True,
        export_animation_mode='NLA_TRACKS', export_skins=True, export_yup=True,
        export_vertex_color='ACTIVE', export_materials='EXPORT', export_force_sampling=True,
        export_frame_step=1, export_optimize_animation_size=True)
    if meta is not None:
        with open(path_glb[:-4] + '.json', 'w') as f:
            json.dump(meta, f, indent=1)


def preview(path, target=(0, 0, 0.8), dist=4.0, yaw=35, pitch=12, res=(560, 400), frame=None,
            samples=24, lens=50):
    """Quick Cycles render for checking a model."""
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    cam = bpy.data.objects.get('_cam') or link(bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')))
    cam.data.lens = lens
    t = Vector(target)
    y, p = math.radians(yaw), math.radians(pitch)
    cam.location = t + Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    if not bpy.data.objects.get('_sun'):
        sun = link(bpy.data.objects.new('_sun', bpy.data.lights.new('_sun', 'SUN')))
        sun.data.energy = 3.5
        sun.rotation_euler = (math.radians(50), 0, math.radians(140))
        ground = bpy.data.meshes.new('_ground')
        ground.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
        g = link(bpy.data.objects.new('_ground', ground))
        gm = bpy.data.materials.new('_gm')
        gm.use_nodes = True
        gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.36, 0.24, 1)
        ground.materials.append(gm)
        w = bpy.data.worlds.new('_w')
        w.use_nodes = True
        w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.65, 0.8, 1)
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
        sc.world = w
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.device = 'CPU'
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- pose by targets (hunter)

def two_bone(S, W, a, b, pole):
    """Elbow position for a shoulder S reaching wrist W with bone lengths a, b, bending towards pole."""
    S, W, pole = Vector(S), Vector(W), Vector(pole)
    d = W - S
    L = min(d.length, a + b - 1e-3)
    dn = d.normalized()
    W = S + dn * L
    ca = (a * a + L * L - b * b) / (2 * a * L)
    ca = max(-1.0, min(1.0, ca))
    perp = pole - dn * pole.dot(dn)
    if perp.length < 1e-6:
        perp = Vector((0, 0, -1)) - dn * (-dn.z)
    perp.normalize()
    return S + dn * (a * ca) + perp * (a * math.sqrt(1 - ca * ca)), W


def aim_bone(arm_ob, name, direction):
    """Point a pose bone along `direction` (armature space) with minimal twist."""
    pb = arm_ob.pose.bones[name]
    M = pb.matrix.copy()
    y = Vector(direction).normalized()
    x = M.col[0].xyz
    x = (x - y * x.dot(y))
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) - y * y.x
    x.normalize()
    z = x.cross(y)
    R = Matrix((x, y, z)).transposed().to_4x4()
    R.translation = M.translation
    pb.matrix = R
    bpy.context.view_layer.update()


def key_pose_targets(arm_ob, frame, angles=None, chains=None, loc=None):
    """angles: {bone: (rx, ry, rz)} degrees; chains: [(upper, fore, hand, wrist_target, pole, hand_dir)].
    Keys every bone as quaternions (sign-continuous for smooth interpolation)."""
    for pb in arm_ob.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    for n, r in (angles or {}).items():
        arm_ob.pose.bones[n].rotation_quaternion = Euler([math.radians(v) for v in r], 'XYZ').to_quaternion()
    for n, l in (loc or {}).items():
        arm_ob.pose.bones[n].location = l
    bpy.context.view_layer.update()
    for upper, fore, hand, W, pole, hand_dir in (chains or []):
        pu, pf = arm_ob.pose.bones[upper], arm_ob.pose.bones[fore]
        S = pu.matrix.translation.copy()
        E, W2 = two_bone(S, W, pu.bone.length, pf.bone.length, pole)
        aim_bone(arm_ob, upper, E - S)
        aim_bone(arm_ob, fore, W2 - E)
        if hand_dir is not None:
            aim_bone(arm_ob, hand, hand_dir)
    for pb in arm_ob.pose.bones:
        q = pb.rotation_quaternion
        prev = pb.get('_q')
        if prev is not None and q.dot(Quaternion(prev)) < 0:
            pb.rotation_quaternion = -q
        pb['_q'] = list(pb.rotation_quaternion)
        pb.keyframe_insert('rotation_quaternion', frame=frame)
        pb.keyframe_insert('location', frame=frame)
