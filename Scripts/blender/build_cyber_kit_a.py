"""Sector-01 通用建筑套件。Blender 5.3 独立后台运行，尺寸以米为单位。"""
from math import cos, radians, sin, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

OUTPUT = Path(__file__).resolve().parents[2] / "RawAssets/Environments/CyberHub/KitA"
CONCRETE, STEEL, TRIM, GLASS, CYAN, AMBER = range(6)
FINISHES = (
    ("Concrete", (.115, .145, .185), .05, .64),
    ("DarkMetal", (.044, .068, .098), .72, .33),
    ("TrimPanel", (.43, .56, .64), .58, .29),
    ("Glass", (.014, .095, .135), .38, .13),
    ("EmissiveCyan", (.005, .81, 1), .16, .27),
    ("EmissiveAmber", (1, .16, .006), .24, .31),
)
SIDES = (-1, 1)
# X、Y、最低点、最高点、凸包数。坡道高端的栏顶另加 1.10 m。
SPECS = {
    "Floor_8x8": (8, 8, -.4, 0, 1),
    "Wall_8x6": (8, .5, 0, 6, 1),
    "WallArch_8x6": (8, .6, 0, 6, 3),
    "Pillar_1x6": (1.2, 1.2, 0, 6, 1),
    "Catwalk_8x4": (8, 4, -.35, 1.1, 3),
    "Ramp_8x4x6": (8, 4, 0, 7.1, 3),
    "Railing_4m": (4, .2, 0, 1.15, 1),
    "Cover_Barrier_4m": (4, .6, 0, 1.15, 1),
}


# =============================================================================
# 【第 1 层】截面拉伸、倒角与碰撞体
# =============================================================================
def _rect(w, h, cut=0):
    x, y = w / 2, h / 2
    if not cut:
        return [(-x, -y), (x, -y), (x, y), (-x, y)]
    return [(-x+cut, -y), (x-cut, -y), (x, -y+cut), (x, y-cut),
            (x-cut, y), (-x+cut, y), (-x, y-cut), (-x, -y+cut)]


class _Module:
    def __init__(self):
        self.body = bmesh.new()
        self.hulls = []

    def prism(self, center, points, depth, mat, bevel=0, axis=1):
        # None 表示独立 UCX，和可见结构共用同一截面。
        part = bmesh.new()
        rings = []
        for sign in SIDES:
            ring = []
            for a, b in points:
                co = [a, b]
                co.insert(axis, sign * depth / 2)
                ring.append(part.verts.new(Vector(center) + Vector(co)))
            part.faces.new(ring)
            rings.append(ring)
        lo, hi = rings
        for i in range(len(points)):
            part.faces.new([lo[i-1], lo[i], hi[i], hi[i-1]])
        bmesh.ops.recalc_face_normals(part, faces=list(part.faces))
        if mat is None:
            self.hulls.append(part)
            return
        if bevel:
            bmesh.ops.bevel(part, geom=list(part.edges), offset=bevel, segments=1,
                            affect='EDGES', clamp_overlap=True)
        verts = {v: self.body.verts.new(v.co) for v in part.verts}
        for f in part.faces:
            self.body.faces.new([verts[v] for v in f.verts]).material_index = mat
        part.free()

    def box(self, center, size, mat, bevel=0, cut=0, axis=1):
        dims = list(size)
        depth = dims.pop(axis)
        self.prism(center, _rect(*dims, cut), depth, mat, bevel, axis)

    def pipe(self, center, radius, length, axis, mat):
        ring = [(radius*cos(i*tau/12), radius*sin(i*tau/12)) for i in range(12)]
        self.prism(center, ring, length, mat, axis=axis)


# =============================================================================
# 【第 2 层】八个独立模块
# =============================================================================
def _floor(m):
    m.box((0, 0, -.2), (8, 8, .4), None)
    m.box((0, 0, -.38), (8, 8, .04), STEEL)
    m.box((0, 0, -.23), (7.98, 7.98, .26), STEEL, .012)
    for s in SIDES:
        for t in SIDES:
            m.box((s*1.78, t*1.78, -.05), (3.45, 3.45, .1), CONCRETE, .012, .36, 2)
            for a, b in ((.15, .15), (3.39, 3.39), (.16, 3.39), (3.39, .16)):
                m.pipe((s*a, t*b, -.05), .078, .1, 2, TRIM)
            m.box((s*3.78, t*3.78, -.05), (.43, .43, .1), TRIM, .014, .06, 2)
        for axis in (0, 1):
            def strip(x, y, w, d, mat, height=.10):
                xy = (s*y, x) if axis else (x, s*y)
                size = (d, w) if axis else (w, d)
                m.box((*xy, -.1+height/2), (*size, height), mat)
            strip(0, 3.92, 7.1, .16, TRIM)
            strip(0, 3.61, 7.1, .085, STEEL)
            strip(0, 3.536, 6.18, .04, STEEL)
            strip(0, 1.765, .092, 2.54, TRIM, .094)
            for i in range(-14, 15):
                strip(i*.24, 3.745, .095, .17, STEEL, .089)
            for i in SIDES:
                strip(i*2.58, 3.746, 1.12, .058, CYAN, .099)
                strip(i*3.34, 3.746, .12, .058, AMBER, .099)
            for i in range(-2, 3):
                m.box((i*1.50, s*3.995, -.25) if not axis else (s*3.995, i*1.50, -.25),
                      (1.38, .01, .14) if not axis else (.01, 1.38, .14), TRIM)


def _wall(m, arch):
    depth = .60 if arch else .50
    frames = [((0, 0, 5.25), (8, depth, 1.5))]
    if arch:
        frames += [((s*3, 0, 2.25), (2, depth, 4.5)) for s in SIDES]
    else:
        m.box((0, 0, 3), (8, depth, 6), None)
        frames.append(((0, 0, 2.25), (8, depth, 4.5)))
    for pos, size in frames:
        if arch:
            m.box(pos, size, None)
        m.box(pos, (size[0], depth-.26, size[2]), STEEL, .012)
    for side in SIDES:
        y = side * (depth/2-.13)
        # 屋檐、横向冷却管和分段照明
        m.box((0, y+side*.065, 5.84), (8, .13, .32), CONCRETE, .025)
        for z in (5.36, 5.56):
            m.pipe((0, y+side*.064, z), .061, 7.94, 0, TRIM)
        for x in (-3.7, -2.44, 0, 2.44, 3.7):
            m.box((x, y+side*.068, 5.46), (.15, .124, .46), STEEL, .016)
        m.box((0, y+side*.043, 4.86), (7.98, .086, .71), STEEL, .016, .12)
        m.box((0, y+side*.10, 4.83), (4.22, .04, .42), STEEL, .009, .12)
        m.box((0, y+side*.124, 4.82), (3.63, .012, .097), CYAN, cut=.04)
        for s in SIDES:
            for i in range(4):
                m.prism((s*(2.65+i*.24), y+side*.098, 4.86),
                        [(-.16, -.19), (-.04, -.19), (.16, .19), (.04, .19)], .024,
                        AMBER if arch else STEEL)
            m.box((s*3.84, y+side*.063, 2.25), (.32, .126, 4.5), TRIM, .025)
            x, width = (2.99, 1.27) if arch else (1.94, 3.34)
            m.box((s*x, y+side*.032, 2.24), (width, .064, 4.41), CONCRETE, .015, .22)
            m.box((s*x, y+side*.077, 3.27), (width-.14, .026, 1.93), TRIM, .009, .19)
            m.box((s*x, y+side*.076, 1.1), (width-.14, .024, 1.84), STEEL, .009, .18)
            m.box((s*x, y+side*.097, 1.1), (width-.26, .018, 1.66), CONCRETE, cut=.17)
            m.box((s*x, y+side*.098, 2.94), (width-.43, .016, .94), STEEL, .004, .12)
            for i in range(5):
                m.box((s*x, y+side*.113, 2.66+i*.14),
                      (width-.62, .014, .044), CYAN if i == 4 else TRIM)
            for z in (.39, 3.96):
                for dx in SIDES:
                    m.pipe((s*x+dx*(width/2-.29), y+side*.102, z), .054, .032, 1, STEEL)
            jamb = 2.16 if arch else .12
            m.box((s*jamb, y+side*.059, 2.25), (.31 if arch else .23, .118, 4.5), STEEL, .014)
            m.box((s*jamb, y+side*.124, 2.72), (.07, .012, 3.28), CYAN)
            m.box((s*jamb, y+side*.124, .63), (.07, .012, .47), AMBER)
            if not arch:
                for dx in (-.55, .55):
                    m.prism((s*(x+dx), y+side*.115, 1.08),
                            [(s*u,v) for u,v in ((-.74,-.66),(-.44,-.66),(.74,.66),(.44,.66))],
                            .018, STEEL, .005)


def _pillar(m):
    m.box((0, 0, 3), (1.2, 1.2, 6), None, cut=.21, axis=2)
    m.box((0, 0, 3), (.96, .96, 5.2), STEEL, .018, .19, 2)
    for s in SIDES:
        for z, height, size, mat in ((2.77, .46, 1.2, CONCRETE), (2.415, .17, 1.11, TRIM),
                                      (2.275, .11, 1.04, STEEL), (2.53, .06, 1.16, AMBER)):
            m.box((0, 0, 3+s*z), (size, size, height), mat, .012, .21, 2)
        for axis in (0, 1):
            for dx, d, w, t, h, mat in ((0, .50, .32, .04, 4.44, GLASS),
                                         (0, .535, .085, .03, 4.28, CYAN),
                                         (-.278, .524, .19, .088, 4.5, TRIM),
                                         (.278, .524, .19, .088, 4.5, TRIM)):
                m.box((dx, s*d, 3) if axis else (s*d, dx, 3), (w, t, h) if axis else (t, w, h),
                      mat, .006, .02, axis)


def _deck(m, ramp):
    # 在水平局部坐标建模，再统一剪切。坡脚截平至 Z=0。
    outline = [(-4, 0), (-3.56, -.33), (4, -.33), (4, 0)] if ramp else _rect(8, .35)
    center = (0, 0, 0 if ramp else -.175)
    m.prism(center, outline, 4, None)
    if ramp:
        m.prism((0, 0, 0), [(-4+.016/.75, -.016), *outline[1:3], (4, -.016)], 3.96, STEEL)
    else:
        m.box((0, 0, -.048), (8, 4, .064), STEEL)
        for s in SIDES:
            m.box((0, s*1.91, -.32), (8, .18, .06), STEEL, .009)
        for x in range(-4, 5):
            m.box((x*.98, 0, -.185), (.12, 3.64, .21), STEEL, .01)
    lip = [(-4, 0), (-4+.016/.75, -.016), (4, -.016), (4, 0)]
    if not ramp:
        lip[1] = (-4, -.016)
    m.prism((0, 0, 0), lip, .08, TRIM)
    for i in range(8):
        x = i - 3.5
        for s in SIDES:
            m.box((x, s*.79, -.008), (.94, 1.46, .016), CONCRETE, .004, .09, 2)
            m.box((x, s*1.59, -.008), (.64, .048, .016), TRIM)
            m.box((x, s*1.71, -.008), (.60, .04, .016), AMBER if i in (0, 7) else TRIM)
            if not ramp:
                sign = (-1)**i
                m.prism((x, s*1.91, -.185),
                        [(u*sign, z) for u,z in ((-.5,-.105),(-.28,-.105),(.5,.105),(.28,.105))],
                        .12, TRIM, .006)
            elif i:
                m.prism((x, s*1.99, -.17),
                        [(-.44, -.11), (-.21, -.11), (.44, .11), (.21, .11)], .02, TRIM)
    for s in SIDES:
        y = s*1.9
        m.box((0, y, .55), (8, .2, 1.1), None)
        m.box((0, y, .07), (8, .2, .14), STEEL, .012)
        m.prism((0, s*1.89, 0), lip, .18, STEEL)
        m.box((0, y, 1.035), (8, .16, .13), TRIM, axis=0, cut=.014)
        m.box((0, s*1.986, 1.024), (7.97, .012, .042), CYAN)
        m.pipe((0, y, .55), .041, 8, 0, STEEL)
        for x in (-3.9, -2, 0, 2, 3.9):
            m.box((x, y, .555), (.19, .18, .83), STEEL, .015)
            m.box((x, s*1.995, .69), (.09, .01, .32), AMBER if abs(x)>3 else TRIM)
        for x in (-3, -1, 1, 3):
            m.prism((x, y, .14), [(-.82, 0), (-.59, 0), (.82, .83), (.59, .83)],
                    .095, TRIM, .012)
    if ramp:
        for mesh in [m.body, *m.hulls]:
            for v in mesh.verts:
                v.co.z += .75 * (v.co.x + 4)


def _rail(m):
    m.box((0, 0, .575), (4, .2, 1.15), None)
    m.box((0, 0, 1.09), (4, .184, .12), STEEL, .012)
    for s in SIDES:
        m.box((0, .096*s, 1.106), (3.94, .008, .038), CYAN)
        m.box((s*.965, 0, .587), (1.82, .056, .874), GLASS, .009, .07)
        m.box((s*.965, 0, .126), (1.83, .121, .095), TRIM, .011)
    for x in (-1.92, 0, 1.92):
        m.box((x, 0, .615), (.16, .16, .83), STEEL, .014)
        m.box((x, 0, .109), (.16, .2, .218), TRIM, .01)
        for s in SIDES:
            m.box((x, s*.088, .91), (.078, .016, .14), AMBER, .005)


def _barrier(m):
    m.box((0, 0, .575), (4, .6, 1.15), None, cut=.11)
    m.box((0, 0, .575), (4, .42, 1.12), STEEL, .025, .11)
    for s in SIDES:
        m.box((s*1.54, 0, .112), (.68, .6, .224), STEEL, .017, .064)
        m.box((s*1.54, 0, 1.03), (.58, .54, .24), TRIM, .018, .054)
        m.box((0, s*.243, .62), (3.82, .066, .75), CONCRETE, .012, .15)
        m.box((0, s*.285, .77), (3.49, .018, .279), STEEL, .006, .07)
        m.box((0, s*.297, .77), (1.64, .006, .132), AMBER, cut=.042)
        for t in SIDES:
            for i in range(3):
                m.prism((t*(1.02+i*.223), s*.297, .77),
                        [(t*x, z) for x, z in ((-.12,-.096),(.008,-.096),(.12,.096),(-.008,.096))],
                        .006, AMBER)
            m.box((t*1.56, s*.285, .43), (.32, .018, .27), STEEL, .008, .036)
            m.pipe((t*1.56, s*.297, .43), .076, .006, 1, TRIM)


# =============================================================================
# 【第 3 层】创建资产、导出并校验
# =============================================================================
def _materials():
    materials = []
    for idx, (suffix, rgb, metal, rough) in enumerate(FINISHES):
        mat = bpy.data.materials.new("M_Cyber_" + suffix)
        mat.diffuse_color = (*rgb, 1)
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = mat.diffuse_color
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        if idx in (CYAN, AMBER):
            shader.inputs["Emission Color"].default_value = mat.diffuse_color
            shader.inputs["Emission Strength"].default_value = 3 if idx == CYAN else 2
        materials.append(mat)
    return materials


def _export(key, build, materials, output=OUTPUT):
    name = "SM_Cyber_" + key
    m = _Module()
    build(m)
    bpy.ops.object.select_all(action='DESELECT')
    objects = []
    for index, bm in enumerate([m.body, *m.hulls]):
        label = f"UCX_{name}_{index:02}" if index else name
        mesh = bpy.data.meshes.new("Geo_" + label)
        if not index:
            slots = sorted({f.material_index for f in bm.faces})
            for slot in slots:
                mesh.materials.append(materials[slot])
            for face in bm.faces:
                face.material_index = slots.index(face.material_index)
        assert all(e.is_manifold for e in bm.edges), label
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(label, mesh)
        bpy.context.collection.objects.link(obj)
        objects.append(obj)
    main = objects[0]
    bpy.context.view_layer.objects.active = main
    main.select_set(True)
    main.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=radians(35), island_margin=.001, margin_method='ADD')
    bpy.ops.object.mode_set(mode='OBJECT')
    for obj in objects:
        obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(output / (name+".fbx")), use_selection=True,
                             object_types={'MESH'}, axis_forward='-Y', axis_up='Z',
                             apply_scale_options='FBX_SCALE_UNITS', bake_anim=False, use_triangles=True,
                             mesh_smooth_type='FACE')
    for obj in objects[1:]:
        obj.hide_render = True
        obj.display_type = 'WIRE'
        obj.hide_set(True)
    return main


def _check(key, output=OUTPUT, specs=SPECS):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    name = "SM_Cyber_" + key
    bpy.ops.import_scene.fbx(filepath=str(output / (name+".fbx")))
    objects = bpy.context.scene.objects
    w, d, low, high, count = specs[key]
    labels = [name] + [f"UCX_{name}_{i:02}" for i in range(1, count+1)]
    assert sorted(objects.keys()) == labels and all(o.type == 'MESH' for o in objects), name
    mesh = objects[name].data
    allowed = {"M_Cyber_"+f[0] for f in FINISHES}
    if key == "Prop_HoloBillboard":
        allowed.add("M_Cyber_HoloScreen")
        assert mesh.materials.get("M_Cyber_HoloScreen"), name
    assert mesh.materials and all(m and m.name in allowed for m in mesh.materials), name
    tris = mesh.loop_triangles
    assert (300 <= len(tris) <= 8000 if count else 0 < len(tris) < 800), (name, len(tris))
    uv = mesh.uv_layers.active.data
    for tri in tris:
        assert tri.area > 1e-10, (name, tri.index, "area")
        a, b, c = (uv[i].uv for i in tri.loops)
        assert abs((b-a).cross(c-a)) > 1e-14, (name, tri.index, "UV")
    for index, label in enumerate(labels):
        obj = objects[label]
        assert obj.location.length < .0001, label
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.normal_update()
        assert all(e.is_contiguous for e in bm.edges), label
        if label != name:
            assert all((v.co-f.verts[0].co).dot(f.normal) < .0001
                       for f in bm.faces for v in bm.verts), label
        else:
            for axis, limits in enumerate(((-w/2, w/2), (-d/2, d/2), (low, high))):
                values = [v.co[axis] for v in bm.verts]
                assert max(abs(a-b) for a,b in zip((min(values), max(values)), limits)) < .001, (
                    label, axis, min(values), max(values))
            normals = [f.normal.copy() for f in bm.faces]
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.normal_update()
            assert all(n.dot(f.normal) > .99 for n, f in zip(normals, bm.faces)), label
        if key.startswith("WallArch"):
            for f in bm.faces:
                assert (min(v.co.z for v in f.verts) >= 4.4999 or
                        min(v.co.x for v in f.verts) >= 1.9999 or
                        max(v.co.x for v in f.verts) <= -1.9999), label
        if key.startswith(("Ramp", "Catwalk")):
            tree = BVHTree.FromBMesh(bm)
            for i in range(-16, 17):
                x = i * .24999
                z = .75*(x+4) if key.startswith("Ramp") else 0
                for y in (0, -1.79, 1.79):
                    hit = tree.ray_cast((x, y, 8), (0, 0, -1))[0]
                    if index >= 2:
                        assert hit is None, (label, x, y)
                    elif index or not y:
                        assert hit and abs(hit.z-z) < .0001, (label, x, y, hit)
                    elif hit:
                        assert hit.z <= z+.0001, (label, x, y, hit)
        bm.free()
    print(f"PASS {name}  triangles={len(tris)} UCX={count} slots={len(mesh.materials)}")

# =============================================================================
# 【第 4 层】试拼与预览。只对链接副本排布，原件始终保留在原点。
# =============================================================================
def _assembly(modules, collection):
    def place(index, x, y, z=0):
        obj = bpy.data.objects.new(modules[index].name[9:], modules[index].data)
        collection.objects.link(obj)
        obj.location = (x, y, z)

    # 0 m 广场与 -0.4 m 柱基分区，6 m 整柱刚好承托上层楼板底面。
    for x, y in ((-8, -4), (0, -4), (0, 4)):
        place(0, x, y)
    for x, y in ((-8, 4), (8, 4), (8, -4)):
        place(0, x, y, -.4)
        place(0, x, y, 6)
        for s in SIDES:
            place(3, x+s*3.25, y-3.25, -.4)
        if y > 0:
            place(1, x, 7.75, -.4)
            place(2 if x < 0 else 1, x, 7.7 if x < 0 else 7.75, 6)
        else:
            for s in SIDES:
                place(3, x+s*3.25, y+3.25, -.4)
    place(2, 0, 7.7)
    place(4, 0, 4, 6)
    place(5, 0, -4)
    for x in (-10, -6):
        place(6, x, .1, 6)
    for x in (6, 10):
        place(6, x, -7.9, 6)
    place(7, -8, -6.45)
    place(7, 8, -.65, 6)
    place(7, -1.4, 1.04)


def _preview(modules):
    scene = bpy.context.scene
    source, demo, board = [bpy.data.collections.new(label) for label in
                           ("Kit A | FBX", "Sector 01 | Assembly", "Preview | Studio")]
    for group in (source, demo, board):
        scene.collection.children.link(group)
    for obj in list(scene.collection.objects):
        source.objects.link(obj)
        scene.collection.objects.unlink(obj)
    source.hide_render = source.hide_viewport = True
    _assembly(modules, demo)
    bpy.context.view_layer.update()
    # 试拼只平移原件，轴对齐包围盒即可排除体积相交。
    bounds = []
    for obj in demo.objects:
        low, high = (obj.matrix_world @ Vector(obj.bound_box[i]) for i in (0, 6))
        for other, a, b in bounds:
            assert any(high[i] <= a[i]+.0001 or low[i] >= b[i]-.0001
                       for i in range(3)), (obj.name, other)
        bounds.append((obj.name, low, high))
    print(f"PASS assembly: {len(bounds)} instances, no bounding box intersections")
    view = Vector((.36, -1, .66)).to_track_quat('Z', 'Y')
    origin = Vector((0, 0, 5.1)) + view @ Vector((11.45, .86, 0))

    def studio(data, x, y, z):
        obj = bpy.data.objects.new(data.name, data)
        board.objects.link(obj)
        obj.location = origin + view @ Vector((x, y, z))
        return obj

    camera = scene.camera = studio(bpy.data.cameras.new("Kit A"), 0, 0, 65)
    camera.rotation_euler = view.to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 54
    camera.data.clip_end = 150
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 2700
    scene.render.resolution_y = 1700
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new("Softbox")
    scene.world.color = (.19, .26, .42)
    for pos, energy, size, color in [
            ((-12,-16,26), 9200, 16, (1,.84,.68)),
            ((9,12,21), 18800, 12, (.32,.72,1)),
            ((19,-14,10), 8100, 14, (.58,.78,1)),
            ((-14,6,6), 3600, 9, (1,.34,.13)),
            ((28,-4,23), 7200, 14, (1,.91,.76))]:
        data = bpy.data.lights.new("Softbox", 'AREA')
        data.energy, data.size, data.color = energy, size, color
        lamp = bpy.data.objects.new(data.name, data)
        board.objects.link(lamp)
        lamp.location = pos
        lamp.rotation_euler = (Vector((pos[0]*.6, 0, 3))-lamp.location).to_track_quat('-Z','Y').to_euler()

    inks = []
    for rgb in ((.014,.022,.037), (.028,.044,.066), (.72,.89,1), (.02,.81,1), (1,.34,.04)):
        mat = bpy.data.materials.new("Studio ink")
        nodes = mat.node_tree.nodes
        emission = nodes.new("ShaderNodeEmission")
        emission.inputs[0].default_value = (*rgb, 1)
        mat.node_tree.links.new(emission.outputs[0], nodes.get("Material Output").inputs[0])
        inks.append(mat)

    def mark(x, y, width, height, index, text=None):
        if text:
            data = bpy.data.curves.new(text, 'FONT')
            data.body, data.size = text, height
            data.space_character = 1.085
        else:
            data = bpy.data.meshes.new("Panel")
            data.from_pydata([(u, v, 0) for u, v in ((0,0),(width,0),(width,height),(0,height))],
                             [], [(0,1,2,3)])
        data.materials.append(inks[index])
        obj = studio(data, x, y, 24 if text else -30+index)
        obj.rotation_euler = view.to_euler()
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False

    mark(-28, -18, 56, 36, 0)
    mark(-25.8, 15.35, .82, .14, 4)
    mark(-24.6, 15.21, 0, .57, 3, "ZERO STRAFE    /    CYBER HUB")
    mark(-25.9, 12.8, 0, 2.35, 2, "SECTOR  01")
    mark(-25.8, 11.95, 28.5, .032, 1)
    mark(-25.8, -14.38, 28.5, .032, 1)
    mark(-25.8, -15.51, 0, .62, 2, "TWO-LEVEL ASSEMBLY")
    mark(-11.2, -15.51, 0, .56, 3, "GRID   4 / 8 M       RISE   6 M")
    mark(4.0, 14.90, 0, .93, 2, "KIT   A    /    MODULES")
    mark(22.55, 14.95, 0, .62, 3, "08   PCS")
    names = ("FLOOR", "WALL", "GATE", "COLUMN", "CATWALK", "RAMP", "RAIL", "BARRIER")
    for i, (main, name) in enumerate(zip(modules, names)):
        x, y = 4 + (i%2)*11.1, 6.95 - (i//2)*7.58
        mark(x, y, 10.72, 7.23, 1)
        mark(x+.42, y+.39, 0, .51, 3, f"0{i+1}")
        mark(x+1.4, y+.39, 0, .51, 2, name)
        yaw = radians(42) if name == "RAMP" else 0
        projection = view.inverted().to_matrix() @ Matrix.Rotation(yaw, 3, 'Z')
        points = [projection @ v.co for v in main.data.vertices]
        left, bottom = (min(v[j] for v in points) for j in (0, 1))
        right, top = (max(v[j] for v in points) for j in (0, 1))
        scale = min(9.1/(right-left), 5.62/(top-bottom), 1.82)
        obj = studio(main.data, x+5.36-scale*(left+right)/2, y+4-scale*(bottom+top)/2, 0)
        obj.rotation_euler.z = yaw
        obj.scale = (scale,)*3
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = None
    board.hide_viewport = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.color_type = 'MATERIAL'
                space.overlay.show_overlays = False
                space.region_3d.view_distance = 29
                space.region_3d.view_location = (0, 0, 4)
                space.region_3d.view_rotation = view
                space.region_3d.view_perspective = 'ORTHO'
    scene.render.filepath = str(OUTPUT / "preview_kit_a.png")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "cyber_kit_a.blend"))
    bpy.ops.render.render(write_still=True)


# =============================================================================
# 【第 5 层】后台生成入口
# =============================================================================
def build_kit():
    """生成源文件、独立 FBX 与试拼图，并在空场景中逐个回读。"""
    assert bpy.app.background, "请在独立 Blender 后台进程运行"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    materials = _materials()
    builders = (_floor, lambda m: _wall(m, False), lambda m: _wall(m, True),
                _pillar, lambda m: _deck(m, False), lambda m: _deck(m, True), _rail, _barrier)
    modules = [_export(key, builder, materials) for key, builder in zip(SPECS, builders, strict=True)]
    _preview(modules)
    for key in SPECS:
        _check(key)
    print("RESULT: PASS (8 FBX)")


if __name__ == "__main__":
    build_kit()
