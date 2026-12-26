"""生成 Zero-Strafe 原创能量步枪。几何参数用毫米，输出以米为单位。
在独立 Blender 后台进程执行。-- 后可传 --draft 或 --check-only。
"""
import math
import sys
from math import sin, cos, pi, radians
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

OUTPUT = Path(__file__).resolve().parents[2] / "RawAssets/Weapons/HeroRifle"
MODULES = ("Receiver", "Barrel", "Magazine", "Grip", "Stock", "Optic")
SLOTS = ("PearlPink", "IceBlue", "DarkMetal", "EmissiveCore")
PINK, BLUE, DARK, LIGHT, SILVER, GLASS = range(6)
SIDES = (-1, 1)
TAU = 2 * pi


# =============================================================================
# 【第 1 层】网格工具。先在局部坐标构造截面，倒角后合并为模块。
# =============================================================================
class _Module:
    def __init__(self, name):
        self.name = name
        self.mesh = bmesh.new()
        self.finish = self.mesh.faces.layers.float.new("finish")

    def _solid(self, coords, faces, material, bevel=0, segments=2):
        bm = bmesh.new()
        verts = [bm.verts.new(v) for v in coords]
        for face in faces:
            bm.faces.new([verts[i] for i in face])
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if bevel:
            edges = [e for e in bm.edges if e.calc_face_angle(0) > radians(28)]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segments,
                            affect='EDGES', clamp_overlap=True)
        bm.verts.index_update()
        out = [self.mesh.verts.new(v.co * .001) for v in bm.verts]
        for f in bm.faces:
            face = self.mesh.faces.new([out[v.index] for v in f.verts])
            face.material_index, face[self.finish] = self._finish_id(material)
            face.smooth = True
        bm.free()

    @staticmethod
    def _finish_id(material):
        return {SILVER: DARK, GLASS: LIGHT}.get(material, material), float(material in (SILVER, GLASS))

    def plate(self, points, y, width, material, bevel=0, segments=2):
        """按侧视轮廓沿 Y 拉伸。"""
        n = len(points)
        coords = [(x, y + s * width / 2, z) for s in SIDES for x, z in points]
        faces = [list(range(n)), list(range(n, 2*n))]
        faces += [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
        self._solid(coords, faces, material, bevel, segments)

    def band(self, path, y, width, material, bevel=0):
        # 两条边界形成连续四边形，适用于弧形弹匣、护圈和窄饰条。
        coords = [(x, y + s * width / 2, z) for row in path
                  for s in SIDES for x, z in (row if s < 0 else row[::-1])]
        end = len(coords)-4
        faces = [(0, 1, 2, 3), (end, end+1, end+2, end+3)]
        for i in range(0, end, 4):
            for j in range(4):
                u, v = i+j, i+(j+1)%4
                faces.append((u, v, v+4, u+4))
        self._solid(coords, faces, material, bevel, 1)

    def lathe(self, center, profile, material, count=32, axis='X', sweep=TAU, start=0):
        """旋转闭合截面。截面坐标为轴向距离和半径。"""
        cx, cy, cz = center
        closed = sweep == TAU
        coords, faces = [], []
        rings = []
        for d, r in profile:
            indices = []
            for i in range(1 if r == 0 else count + int(not closed)):
                a = start + sweep*i/count
                u, v = r*cos(a), r*sin(a)
                indices.append(len(coords))
                coords.append((cx+d, cy+u, cz+v) if axis == 'X' else (cx+u, cy+d, cz+v))
            rings.append(indices if r else indices * (count + int(not closed)))
        for j, ring in enumerate(rings):
            other = rings[j-1]
            for i in range(count):
                k = (i+1)%len(ring)
                face = tuple(dict.fromkeys((ring[i], ring[k], other[k], other[i])))
                if len(face) > 2:
                    faces.append(face)
        if not closed:
            faces.extend(tuple(r[i] for r in rings) for i in (0, -1))
        self._solid(coords, faces, material)

    def ring(self, pos, radius, depth, material, hole=0, axis='Y', count=32, edge=.5):
        d = depth/2
        b = min(edge, d*.8, (radius-hole)*.42)
        profile = [(-d, hole), (-d, radius-b), (b-d, radius),
                   (d-b, radius), (d, radius-b), (d, hole)]
        if radius < 8:
            count = min(count, 12)
        elif radius < 24:
            count = min(count, 20)
        self.lathe(pos, profile, material, min(count,48), axis)

    def finish_object(self, materials):
        mesh = bpy.data.meshes.new(self.name)
        for e in self.mesh.edges:
            e.smooth = e.calc_face_angle(0) < radians(52)
        self.mesh.to_mesh(mesh)
        self.mesh.free()
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        for mat in materials:
            mesh.materials.append(mat)
        bpy.context.view_layer.objects.active = obj
        normal = obj.modifiers.new("Panel normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
        normal.weight = 40
        bpy.ops.object.modifier_apply(modifier=normal.name)
        return obj


# =============================================================================
# 【第 2 层】模块造型。零点对应扳机指位，枪管中心线 Z=54。
# =============================================================================
def _receiver(m, core=None):
    m.plate([(-94,36),(-81,15),(-31,8),(11,10),(58,4),(133,6),(172,35),
             (169,75),(134,90),(-63,90),(-94,72)],0,47,DARK,4)
    m.plate([(-91,67),(-69,95),(-52,100),(118,100),(160,83),(149,72)],
            0,44,PINK,5,3)
    m.plate([(45,17),(59,-3),(128,-3),(145,18)],0,49,DARK,2)
    for s in SIDES:
        m.plate([(-92,61),(-74,87),(20,87),(-8,61),(-42,54),(-74,35)],
                s*23,10,PINK,3)
        m.plate([(-85,40),(-76,30),(-32,17),(52,14),(46,42),(-44,46)],
                s*22,9,BLUE,2)
        m.plate([(-77,50),(-55,68),(-7,68),(12,49),(-38,48)],
                s*26,4,DARK,1)
        m.plate([(-65,54),(-52,63),(-20,63),(-29,59)],s*28,1.5,LIGHT,.4)
        # 前侧斜切护板与排热格栅
        m.plate([(36,84),(65,94),(127,94),(165,75),(142,46),(78,41)],
                s*23,10,PINK,3)
        m.plate([(56,11),(76,49),(153,55),(135,19),(115,9)],s*23,9,PINK,2)
        m.plate([(65,15),(80,43),(128,45),(116,34),(81,15)],s*27,3,DARK,1)
        for i in range(5):
            x = 77 + 7*i
            z = 19 + i*3.6
            m.plate([(x,z),(x+3,z),(x+11,41),(x+7,41)],s*29,2,SILVER,.45)
        m.plate([(72,66),(88,82),(135,82),(146,73),(132,66)],s*28,2,DARK,.8)
        m.plate([(87,69),(94,73),(134,73),(130,69)],s*29,1,BLUE,.3)
        for x,z in [(-72,72),(-53,33),(125,25),(151,71)]:
            m.ring((x,s*27,z),3.3,4,SILVER, count=12)
            m.ring((x,s*29,z),1.6,1,DARK,count=6)
        if core is not None:
            core(m, s)
            continue
        # 双侧涡轮，外缘分段，叶片呈旋转偏角
        x,z = 29,54
        m.ring((x,s*25,z),45,12,DARK,count=56,edge=2)
        m.ring((x,s*30,z),42,9,SILVER,35,count=64,edge=1.5)
        m.ring((x,s*31,z),35,3,BLUE,30,count=64)
        m.ring((x,s*32,z),32,2,LIGHT,30,count=64)
        for j in range(3):
            m.lathe((x,s*34,z),[(-2,38),(-2,43),(1,43),(2,41),(2,38)],
                    PINK,16,'Y',1.55,j*TAU/3+.27)
            m.lathe((x,s*34,z),[(-1,38),(-1,41),(1,41),(1,38)],
                    LIGHT,4,'Y',.31,j*TAU/3+1.90)
        for j in range(14):
            a = TAU*j/14
            vane = [(x+r*cos(a+b),z+r*sin(a+b)) for r,b in
                    [(16,0),(28,.22),(30,.48),(22,.4),(16,.21)]]
            m.plate(vane,s*32,2.8,SILVER if j%2 else BLUE,.45,1)
        m.ring((x,s*32,z),18,6,SILVER,13,count=48,edge=1)
        m.ring((x,s*32,z),13,5,LIGHT,count=48)
        m.ring((x,s*35,z),8,1.6,BLUE,6,count=32)
    m.ring((115,35,76),8,17,SILVER)
    m.ring((115,48,76),12,18,PINK,edge=2)
    m.ring((115,57,76),7,2,DARK,3)
    for i in range(18):
        a = i*TAU/18
        m.ring((115+12*cos(a),48,76+12*sin(a)),1,13,PINK,count=6)


def _barrel(m):
    m.lathe((0,0,54),[(128,5),(128,14),(357,14),(377,11),(521,11),
                      (525,9),(525,5)],DARK,36)
    m.ring((263,0,80),10,245,DARK,axis='X')
    m.plate([(135,42),(161,25),(341,27),(377,46),(367,79),(176,89)],
            0,39,DARK,4)
    m.plate([(145,43),(163,22),(260,22),(349,29),(370,46),(264,39)],
            0,45,BLUE,3)
    m.plate([(143,84),(158,97),(311,97),(367,83),(373,70),(204,66)],
            0,43,PINK,4)
    for s in SIDES:
        m.plate([(146,35),(169,29),(306,36),(367,53),(355,72),(171,73)],
                s*20,8,DARK,2)
        m.plate([(147,42),(161,21),(205,19),(266,26),(211,36),(180,63),
                 (155,66)],s*22,9,PINK,2)
        m.plate([(169,80),(186,90),(267,88),(306,74),(247,66),(197,64)],
                s*21,10,PINK,2.5)
        m.plate([(197,58),(216,43),(314,47),(348,63),(313,60)],
                s*24,3,BLUE,1)
        m.plate([(205,56),(221,51),(312,53),(329,57)],s*26,1.4,LIGHT,.4)
        m.plate([(233,36),(290,27),(343,30),(383,52),(366,78),(316,87),
                 (276,86),(313,70),(359,62),(327,44)],s*21,10,PINK,2)
        for i in range(5):
            x = 194+i*14
            m.plate([(x,82),(x+8,82),(x+16,71),(x+8,71)],s*26,1.5,DARK,.5)
        for i in range(3):
            x = 153+8*i
            m.plate([(x,48),(x+4,48),(x+17,33),(x+13,33)],s*26,2,BLUE,.4)
        for x,z in [(176,29),(328,36),(354,71)]:
            m.ring((x,s*26,z),3,2,SILVER,1,count=12)
    for i in range(15):
        x = 158+11*i
        m.plate([(x,96),(x+1,101),(x+8,101),(x+8,96)],0,28,DARK,.8,1)
    m.plate([(355,72),(361,89),(386,88),(416,60),(391,48)],0,22,DARK,3)
    for x,r,d,mat in [(382,17,19,SILVER),(396,15,9,BLUE),(406,14,6,DARK),
                      (466,14,29,DARK),(483,14,5,SILVER),(502,13,10,BLUE)]:
        m.ring((x,0,54),r,d,mat,axis='X')
    m.plate([(449,63),(458,91),(471,91),(477,63)],0,15,DARK,2)
    for s in SIDES:
        m.plate([(454,82),(455,105),(465,109),(473,82)],s*8,5,PINK,1.5)
    m.plate([(461,88),(462,101),(465,101),(466,88)],0,3,LIGHT,.5)
    # 中空喷口及上下分叉的护翼
    m.lathe((0,0,54),[(506,6),(506,16),(515,20),(530,20),(534,15),
                      (557,15),(563,12),(563,7),(554,6)],DARK)
    for x,r,mat in [(519,21,SILVER),(536,16,BLUE),(552,16,LIGHT)]:
        m.ring((x,0,54),r,4,mat,12,'X')
    for s in SIDES:
        wing = [(x,54+s*z) for x,z in [(509,13),(518,23),(548,23),(570,14),
                                         (570,10),(531,16)]]
        m.plate(wing,0,26,PINK,1.6)
        m.plate([(516,44),(531,46),(548,54),(531,62),(516,64)],s*16,7,DARK,1.2)


def _magazine(m):
    # 绕前方圆心扫掠，使所有嵌板沿同一弧度收口。
    def _point(t, offset):
        return (322-(232-offset)*cos(t), 13-(232-offset)*sin(t))

    def _arc(a,b,left,right,n=9):
        return [(_point(t,left),_point(t,right))
                for t in [a+(b-a)*i/n for i in range(n+1)]]

    m.band(_arc(0,.87,-34,34),0,32,DARK,1.6)
    m.band(_arc(.09,.84,-35,35),0,35,PINK,2)
    for edge in (-35,35):
        m.band(_arc(.135,.8,edge-1.3,edge+1.3),0,16,DARK,.5)
        m.band(_arc(.17,.54,edge-1.9,edge+1.9),0,6,BLUE,.5)
        for t in (.59,.64,.69,.74):
            m.band(_arc(t,t+.017,edge-2,edge+2,1),0,9,SILVER,.4)
    m.band(_arc(.825,.88,-38,37,3),0,41,DARK,1)
    m.band(_arc(.815,.837,-37,37,2),0,40,SILVER,.7)
    for s in SIDES:
        m.band(_arc(.14,.78,-25,26),s*17,3,DARK,.7)
        m.band(_arc(.155,.765,-22,24),s*18,2.8,BLUE,.7)
        for l,r in [(-34,-25),(26,34)]:
            m.band(_arc(.105,.815,l,r),s*17,7,PINK,1.5)
        m.band(_arc(.345,.75,-17,-13),s*19,1.5,LIGHT,.4)
        m.band(_arc(.42,.75,12,16),s*19,2,SILVER,.4)
        for t in [.48,.54,.6,.66,.72]:
            m.band(_arc(t,t+.013,-7,7,1),s*19,1.6,DARK,.45)
        x,z = _point(.275,0)
        for r,h,mat in [(21,17,PINK),(16,14,DARK),(12,10,LIGHT),(6,0,SILVER)]:
            m.ring((x,s*19,z),r,3,mat,h)
        m.plate([_point(t,w) for t,w in [(.31,1),(.38,-6),(.45,0),(.38,6)]],
                s*19,2.5,PINK,.5)


def _grip(m):
    m.plate([(-54,24),(-5,16),(-11,-7),(-28,-51),(-36,-89),(-31,-101),
             (-79,-94),(-72,-74),(-56,-27),(-44,-4)],0,32,DARK,4)
    m.plate([(-51,7),(-12,1),(-24,-39),(-34,-70),(-35,-91),(-78,-89),
             (-69,-66),(-49,-12)],0,38,PINK,4,3)
    m.plate([(-77,-83),(-34,-88),(-29,-102),(-77,-99),(-83,-93)],0,39,DARK,2)
    for s in SIDES:
        m.plate([(-47,-4),(-25,-9),(-43,-68),(-42,-82),(-68,-78)],
                s*18,5,BLUE,2)
        for i in range(6):
            x,z = -46-3*i,-23-9*i
            m.plate([(x,z),(x+15,z+5),(x+14,z+1),(x-1,z-4)],s*20,1.8,DARK,.5,1)
        m.ring((-38,s*21,-12),3,2,SILVER,1,count=12)
    m.band([((-26,-15),(-26,-21)),((-6,-20),(-6,-26)),((22,-20),(23,-26)),
            ((32,-16),(36,-21)),((37,-9),(42,-11)),((39,13),(44,13))],0,14,DARK,1.4)
    m.plate([(-5,12),(7,12),(2,3),(0,0),(1,-6),(8,-13),(3,-13),
             (-4,-7),(-6,0)],0,7,SILVER,.6)


def _stock(m):
    m.ring((-95,0,54),26,44,DARK)
    m.plate([(-135,30),(-132,79),(-81,72),(-87,29)],0,39,DARK,3)
    m.plate([(-332,-41),(-318,77),(-295,78),(-291,46),(-302,-37)],0,48,DARK,5)
    for i in range(9):
        x,z = -330+i*1.45,-29+i*12
        m.plate([(x-2,z),(x+3,z),(x+4,z+6),(x-1,z+6)],0,42,DARK,1,1)
    m.plate([(-319,-36),(-309,75),(-281,79),(-274,58),(-291,-19)],0,42,PINK,4)
    m.plate([(-307,55),(-290,85),(-226,92),(-151,89),(-109,73),
             (-108,48),(-128,40),(-192,55),(-267,53),(-294,23)],0,41,PINK,4)
    m.plate([(-311,-36),(-287,-34),(-148,14),(-110,42),(-132,49),
             (-184,22),(-287,-8),(-304,4)],0,32,PINK,3)
    m.plate([(-190,59),(-140,21),(-117,33),(-148,63)],0,30,DARK,2)
    for s in SIDES:
        m.plate([(-313,-13),(-303,57),(-285,70),(-243,69),(-269,54),
                 (-290,32),(-301,-21)],s*20,5,BLUE,1.5)
        m.plate([(-287,71),(-256,86),(-170,86),(-147,78),(-204,73)],
                s*20,5,DARK,1.4)
        m.plate([(-265,76),(-248,81),(-197,81),(-207,77)],s*22,2,LIGHT,.45)
        m.plate([(-293,-25),(-279,-13),(-188,14),(-161,18),(-189,5)],
                s*16,4,BLUE,1)
        m.plate([(-183,59),(-147,33),(-124,36),(-136,58)],s*18,7,BLUE,1.4)
        for r,h,mat in [(23,0,SILVER),(19,0,DARK),(14,9,BLUE),(6,0,SILVER)]:
            m.ring((-104,s*(24+(23-r)*.12),54),r,5,mat,h,count=24)
        for i in range(3):
            x=-235+i*11
            m.plate([(x,67),(x+5,67),(x+12,59),(x+7,59)],s*20,2,BLUE,.4)


def _optic(m):
    m.plate([(-51,94),(-42,106),(99,106),(113,94)],0,35,DARK,2)
    for x in [-43,24,89]:
        m.plate([(x-4,101),(x+12,122),(x+25,122),(x+16,102)],0,26,SILVER,1.5)
    m.plate([(-35,119),(111,119),(118,130),(-43,130)],0,36,DARK,2)
    for s in SIDES:
        for x in [-38,28]:
            m.plate([(x,103),(x+11,122),(x+76,122),(x+73,103),(x+66,103),
                     (x+64,112),(x+58,116),(x+24,116),(x+17,113),(x+12,103)],
                    s*14,6,PINK,1)
        m.plate([(-39,123),(114,123),(109,127),(-32,127)],s*18,2,BLUE,.55)
    m.plate([(-13,126),(-7,146),(38,146),(49,126)],0,41,BLUE,3)
    c = (16,0,177)
    m.ring(c,40,44,DARK,31,'X',64,1.5)
    m.ring(c,44,33,PINK,39,'X',64,2)
    for s in SIDES:
        m.ring((16+s*18,0,177),41,4,BLUE,38,'X',64)
        m.ring((16+s*21,0,177),35,2,LIGHT,33,'X',64)
        for k in (-1,1):
            m.plate([(x,177+k*z) for x,z in [(4,14),(15,30),(28,14),(16,21)]],
                    s*37,6,BLUE,.7)
        m.ring((16,s*42,177),12,9,DARK,0,count=24)
        m.ring((16,s*47,177),9,4,SILVER,4,count=24)
        m.ring((16,s*48,177),4,3,LIGHT,count=16)
    m.ring(c,31.3,1,GLASS,0,'X',64,.15)
    m.ring((15.5,0,177),1.15,.5,LIGHT,0,'X',12,.1)


# =============================================================================
# 【第 3 层】四槽材质。以面属性区分银色切边和淡蓝镜片。
# =============================================================================
def _materials():
    materials = []
    for i, (name, rgb) in enumerate(zip(SLOTS, ("F2CDE6","8FB4EC","23262E","98EEFF"))):
        mat = bpy.data.materials.new("M_Rifle_" + name)
        color = tuple((c/255/12.92 if c <= 10 else ((c/255+.055)/1.055)**2.4)
                      for c in bytes.fromhex(rgb)) + (1,)
        mat.diffuse_color = color
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = color
        shader.inputs["Metallic"].default_value = (.24,.33,.78,.16)[i]
        shader.inputs["Roughness"].default_value = (.28,.32,.34,.22)[i]
        if i == PINK:
            shader.inputs["Coat Weight"].default_value = .38
            shader.inputs["Thin Film Thickness"].default_value = 315
        if i in (DARK,LIGHT):
            attr = nodes.new('ShaderNodeAttribute')
            attr.attribute_name = "finish"
            attr.location = (-660,300)
            if i == DARK:
                mix = nodes.new('ShaderNodeMixRGB')
                mix.location = (-380,300)
                mix.inputs[1].default_value = color
                mix.inputs[2].default_value = (.47,.53,.65,1)
                links.new(attr.outputs['Fac'],mix.inputs[0])
                links.new(mix.outputs[0],shader.inputs['Base Color'])
            else:
                shader.inputs['Emission Color'].default_value = (.24,.83,1,1)
                shader.inputs['Emission Strength'].default_value = 3.2
                glass = nodes.new('ShaderNodeBsdfTransparent')
                glass.inputs[0].default_value = (.73,.89,1,1)
                glass.location = (0,440)
                mix = nodes.new('ShaderNodeMixShader')
                mix.location = (350,360)
                links.new(attr.outputs['Fac'],mix.inputs[0])
                links.new(shader.outputs[0],mix.inputs[1])
                links.new(glass.outputs[0],mix.inputs[2])
                links.new(mix.outputs[0],nodes.get("Material Output").inputs[0])
        materials.append(mat)
    return materials


# =============================================================================
# 【第 4 层】检查与独立摄影棚。仅导出六个网格。
# =============================================================================
def _validate(objects):
    assert tuple(o.name for o in objects) == MODULES
    total = 0
    for o in objects:
        assert o.location.length == 0 and tuple(o.scale) == (1,1,1)
        assert tuple(o.rotation_euler) == (0,0,0)
        assert [m.name for m in o.data.materials] == ["M_Rifle_"+n for n in SLOTS]
        mesh = bmesh.new()
        mesh.from_mesh(o.data)
        assert all(e.is_manifold for e in mesh.edges), o.name
        mesh.free()
        tris = len(o.data.loop_triangles)
        total += tris
        print(o.name, "tris", tris, "mm", tuple(round(v*1000,2) for v in o.dimensions))
    points = [v.co for obj in objects for v in obj.data.vertices]
    lo,hi = [Vector(f(values) for values in zip(*points)) for f in (min,max)]
    print("bbox",tuple(lo),tuple(hi),"LWH",tuple(hi-lo),"tris",total)
    print("slots", [m.name for m in objects[0].data.materials])
    assert .85 <= hi.x-lo.x <= .95
    assert max(v.co.x for v in objects[1].data.vertices) == hi.x
    assert max(v.co.z for v in objects[5].data.vertices) == hi.z
    assert min(v.co.length for v in objects[3].data.vertices) <= .004
    print("Pivot=(0,0,0) Scale=(1,1,1) muzzle=+X up=+Z")
    assert 15000 <= total <= 40000, total


def _unwrap(objects):
    # 六个模块共用一张白模贴图，合并导入时也能保留岛间距。
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
        obj.data.uv_layers.new(name="Rifle_UV")
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=radians(55), island_margin=.002,
                             margin_method='ADD', scale_to_bounds=False)
    # 倒角内侧可能投影到相邻面上，先分开重叠面再统一打包。
    bpy.ops.uv.select_all(action='DESELECT')
    bpy.ops.uv.select_overlap(extend=False)
    for obj in objects:
        mesh = bmesh.from_edit_mesh(obj.data)
        uv = mesh.loops.layers.uv.active
        for face in mesh.faces:
            if all(loop.uv_select_vert for loop in face.loops):
                for loop in face.loops:
                    loop[uv].uv.x += 2 + face.index % 31
                    loop[uv].uv.y += 2 + face.index // 31
        bmesh.update_edit_mesh(obj.data)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=.002, margin_method='ADD', shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    for obj in objects:
        coords = obj.data.uv_layers.active.data
        assert all(-1e-6 <= v <= 1.000001 for loop in coords for v in loop.uv), obj.name
        assert all(abs((coords[b].uv - coords[a].uv).cross(coords[c].uv - coords[a].uv)) > 1e-14
                   for a,b,c in (tri.loops for tri in obj.data.loop_triangles)), obj.name


def _render(scene,objects,draft,output=OUTPUT):
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4 if draft else 16
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 1024 if draft else 2400
    scene.render.resolution_y = 512 if draft else 1200
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    world = scene.world
    if world is None:
        world = scene.world = bpy.data.worlds.new("Studio")
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes.get("Background")
    bg.inputs[0].default_value = (.42,.49,.65,1)
    bg.inputs[1].default_value = .55
    coords = nodes.new('ShaderNodeTexCoord')
    split = nodes.new('ShaderNodeSeparateXYZ')
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (.022,.029,.055,1)
    ramp.color_ramp.elements[1].color = (.135,.172,.26,1)
    ray = nodes.new('ShaderNodeLightPath')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(coords.outputs['Window'],split.inputs[0])
    links.new(split.outputs[1],ramp.inputs[0])
    links.new(ray.outputs['Is Camera Ray'],mix.inputs[0])
    links.new(bg.outputs[0],mix.inputs[1])
    links.new(ramp.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes.get('World Output').inputs[0])
    for pos,power,size,color in [((-.4,-.6,1),18,.8,(1,.86,.9)),
                                 ((.45,.7,.65),24,.72,(.7,.84,1)),
                                 ((.75,-.3,.18),6,.5,(.9,.94,1)),
                                 ((-.5,.4,-.42),8,.6,(.84,.75,1))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size, lamp.data.color = power,size,color
        lamp.rotation_euler = (-lamp.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.type = 'ORTHO'
    for name,direction in [('left',(0,-1,0)),('right',(0,1,0)),
                           ('front',(1.05,-1,.44)),('rear',(-1,.95,.42))]:
        axis = Vector(direction).normalized()
        rotation = (-axis).to_track_quat('-Z','Y')
        camera.rotation_euler = rotation.to_euler()
        inv = rotation.inverted()
        points = [inv @ v.co for o in objects for v in o.data.vertices]
        lo,hi = [Vector(f(values) for values in zip(*points)) for f in (min,max)]
        camera.location = rotation @ ((lo+hi)*.5) + axis*2
        camera.data.ortho_scale = max((hi-lo).x,(hi-lo).y*2)*1.12
        scene.render.filepath = str(output / ("preview_"+name+".png"))
        bpy.ops.render.render(write_still=True)


def build_hero_rifle(builders=(_receiver,_barrel,_magazine,_grip,_stock,_optic),
                     module_type=_Module, output=OUTPUT, source="hero_rifle_dania_akm"):
    """在全新后台场景中生成资产并校验。草稿模式只写预览。"""
    if not bpy.app.background:
        raise RuntimeError("Use Blender --background")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.use_file_extension = True
    scene.render.image_settings.file_format = "PNG"
    output.mkdir(parents=True,exist_ok=True)
    materials = _materials()
    objects = []
    for name,build in zip(MODULES,builders):
        part = module_type(name)
        build(part)
        objects.append(part.finish_object(materials))
    bpy.context.view_layer.update()
    _validate(objects)
    if source == "hero_rifle_dania_akm":
        _unwrap(objects)
    if '--check-only' in sys.argv:
        return
    draft = '--draft' in sys.argv
    if not draft:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    space = area.spaces.active
                    space.shading.color_type = 'VERTEX' if objects[0].data.color_attributes else 'MATERIAL'
                    space.overlay.show_overlays = False
                    view = space.region_3d
                    view.view_distance = .83
                    view.view_location = (.12,0,.015)
                    view.view_rotation = Vector((-.38,1,-.26)).to_track_quat('-Z','Y')
                    view.view_perspective = 'ORTHO'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output / (source+".blend")))
        bpy.ops.export_scene.fbx(filepath=str(output / "SM_HeroRifle.fbx"),
                                 object_types={'MESH'},axis_forward='-Y',axis_up='Z',
                                 apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
                                 bake_anim=False,use_triangles=True)
    _render(scene,objects,draft,output)


if __name__ == "__main__":
    build_hero_rifle()
