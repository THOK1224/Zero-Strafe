"""AK-47 科幻外观第二版，复用首版导出、摄影棚与检查。单位为毫米。"""
import sys
from pathlib import Path
from math import cos, sin, pi

import bpy
import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_hero_rifle as base
from build_hero_rifle import PINK, BLUE, DARK, LIGHT, SILVER, GLASS, SIDES

ROSE, RUBBER, STEEL, INK = range(6, 10)
# 色层随 FBX 导出。镜片用顶点透明度与同槽的指示灯区分。
COATINGS = (
    (PINK, "E3B4C6"), (BLUE, "83ABCF"), (DARK, "343640"), (LIGHT, "83EEFF"),
    (DARK, "A5AAB4"), (LIGHT, "739BC1"), (PINK, "B63C62"), (DARK, "181921"),
    (DARK, "616474"), (PINK, "F3E5DE")
)


# =============================================================================
# 【第 1 层】分色、金属粗糙度与复用的硬表面细节
# =============================================================================
def _surface(materials):
    for i, mat in enumerate(materials):
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get("Principled BSDF")
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Coating"
        attr.location = (-1120, 100)
        if i == LIGHT:
            mix = next(n for n in nodes if n.type == 'MIX_SHADER')
            links.new(attr.outputs["Alpha"], mix.inputs[0])
            links.new(shader.outputs[0], mix.inputs[2])
            glass = next(n for n in nodes if n.type == 'BSDF_TRANSPARENT')
            links.new(glass.outputs[0], mix.inputs[1])
            shader.inputs["Emission Strength"].default_value = 2.4
            continue
        if i == PINK:
            shader.inputs["Coat Weight"].default_value = .12
            shader.inputs["Thin Film Thickness"].default_value = 0
        shader.inputs["Metallic"].default_value = (.25, .43, .76)[i]
        # 使用物体坐标保持不同零件的漆面颗粒尺寸一致。
        tex = nodes.new("ShaderNodeTexCoord")
        tex.location = (-1500, -320)
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-1200, -320)
        noise.inputs["Scale"].default_value = 335
        noise.inputs["Detail"].default_value = 3
        links.new(tex.outputs["Object"], noise.inputs[0])
        rough = nodes.new("ShaderNodeMapRange")
        rough.location = (-810, -200)
        rough.inputs[3].default_value = .19 if i == DARK else .28
        rough.inputs[4].default_value = .63
        links.new(noise.outputs[0], rough.inputs[0])
        links.new(rough.outputs[0], shader.inputs["Roughness"])
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-400, -360)
        bump.inputs["Strength"].default_value = .25
        bump.inputs["Distance"].default_value = .00013
        links.new(noise.outputs[0], bump.inputs["Height"])
        links.new(bump.outputs[0], shader.inputs["Normal"])
        geo = nodes.new("ShaderNodeNewGeometry")
        geo.location = (-1270, 570)
        wear = nodes.new("ShaderNodeMath")
        wear.operation = 'MULTIPLY'
        wear.location = (-920, 490)
        links.new(geo.outputs["Pointiness"], wear.inputs[0])
        links.new(noise.outputs[0], wear.inputs[1])
        chips = nodes.new("ShaderNodeMapRange")
        chips.location = (-660, 530)
        chips.inputs[1].default_value = .339
        chips.inputs[2].default_value = .391
        chips.inputs[4].default_value = .62
        links.new(wear.outputs[0], chips.inputs[0])
        paint = nodes.new("ShaderNodeMixRGB")
        paint.location = (-290, 470)
        links.new(chips.outputs[0], paint.inputs[0])
        links.new(attr.outputs[0], paint.inputs[1])
        paint.inputs[2].default_value = (.52,.49,.47,1)
        links.new(paint.outputs[0], shader.inputs["Base Color"])


class _Shell(base._Module):
    @staticmethod
    def _finish_id(material):
        return COATINGS[material][0], material

    def finish_object(self, materials):
        if self.name == "Receiver":
            _surface(materials)
        obj = super().finish_object(materials)
        mesh = obj.data
        colors = mesh.color_attributes.new(name="Coating", type='BYTE_COLOR', domain='CORNER')
        palette = [tuple(c/255 for c in bytes.fromhex(rgb)) + (float(i != GLASS),)
                   for i, (_, rgb) in enumerate(COATINGS)]
        ids = mesh.attributes["finish"].data
        for face in mesh.polygons:
            color = palette[int(ids[face.index].value)]
            for j in face.loop_indices:
                colors.data[j].color_srgb = color
        return obj

    def block(self, x, z, w, h, depth, mat, bevel=.65, y=0):
        self.plate([(x,z),(x+w,z),(x+w,z+h),(x,z+h)], y,depth,mat,bevel,1)

    def pin(self, x, y, z, r=3.2, mat=STEEL):
        self.lathe((x,y,z),[(-1.6,0),(-1.6,r),(.7,r),(1.25,r*.78),(1.25,0)]
                   if y > 0 else [(-1.25,0),(-1.25,r*.78),(-.7,r),(1.6,r),(1.6,0)],
                   mat,10,'Y')
        self.lathe((x,y,z),[(-1.4,0),(-1.4,.47*r),(1.4,.47*r),(1.4,0)],RUBBER,6,'Y')

    def mark(self, text, x, y, z, size, mat):
        # 用内置字体生成窄凸印，FBX 无需依赖本机字体。
        font = bpy.data.curves.new("Stamp", type='FONT')
        font.body, font.size, font.extrude = text, size, .17
        font.align_x = 'CENTER'
        font.resolution_u = 2
        font.fill_mode = "BOTH"
        obj = bpy.data.objects.new("Stamp", font)
        bpy.context.collection.objects.link(obj)
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.0001)
        bm.verts.index_update()
        direction = 1 if y < 0 else -1
        self._solid([(x+direction*v.co.x,y+v.co.z,z+v.co.y) for v in bm.verts],
                    [[v.index for v in f.verts] for f in bm.faces], mat)
        bm.free()
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.data.curves.remove(font)

    def casing(self, rows, mat, edge=.7):
        # 连续倒棱截面，避免把前后收窄的罩壳做成等宽平板。
        points, faces = [], []
        for x,w,b,t,c in rows:
            points.extend((x,y,z) for y,z in [(-w,b+c),(c-w,b),(w-c,b),(w,b+c),
                                               (w,t-c),(w-c,t),(c-w,t),(-w,t-c)])
        end = len(points)-8
        faces.extend([tuple(range(8)),tuple(range(end,end+8))])
        for k in range(0,end,8):
            for i in range(8):
                a,b = k+i,k+(i+1)%8
                faces.append((a,b,b+8,a+8))
        self._solid(points,faces,mat,edge,1)


# =============================================================================
# 【第 2 层】机匣与枪管。上盖、框架及护木分别收边。
# =============================================================================
def _receiver(m):
    m.casing([(-83,17,22,58,3),(-56,18,10,58,3),(134,18,10,58,3),
              (163,18,19,58,3)],DARK)
    m.casing([(-83,14,56,63,3),(-55,18,56,81,8),(-36,18,56,84,9),
              (99,18,56,84,9),(110,17,56,80,7)],STEEL)
    for x in (-43,-27,64,77,90):
        m.casing([(x,19,57,85,9),(x+4,19,57,85,9)],DARK)
    m.block(-83,58,14,6,19,RUBBER)
    m.casing([(105,18,54,88,5),(119,20,54,88,5),(159,20,54,85,5)],DARK)
    m.plate([(94,85),(99,95),(109,95),(112,91),(153,87),(152,83)],0,19,STEEL,1)
    m.block(111,88,13,5,24,RUBBER)
    m.plate([(39,17),(44,1),(58,-3),(119,0),(134,12)],0,35,DARK,1)
    m.plate([(39,10),(37,-10),(43,-17),(48,-14),(46,11)],0,12,STEEL,1)
    for s in SIDES:
        m.block(-74,53,180,4,3,RUBBER,.55,s*18)
        m.block(-16,61,70,9,2,DARK,.8,s*18)
        for x in (-10,1,12,23,34,45):
            m.plate([(x,63),(x+5,63),(x+8,68),(x+3,68)],s*19,1,RUBBER,.3,1)
        m.plate([(105,61),(110,78),(143,78),(151,68),(150,59)],
                s*20,2,STEEL,.8,1)
        m.block(113,63,29,11,2,RUBBER,.7,s*21)
        m.mark("ZS-47",127,s*22,66,8,INK)
        m.pin(149,s*21,69,3.3)
        m.plate([(-79,52),(-79,30),(-59,16),(-26,16),(-17,27),(-17,52)],
                s*18,3,PINK,1)
        m.plate([(-78,50),(-78,31),(-64,23),(-55,50)],s*19.6,.6,ROSE,.15,1)
        m.plate([(-60,18),(-57,18),(-46,51),(-49,51)],s*19.5,.7,INK,.12,1)
        m.plate([(43,52),(55,14),(125,14),(156,29),(156,52)],s*18,3,PINK,1)
        m.plate([(54,48),(61,26),(94,26),(103,37),(100,48)],s*19.4,1.4,ROSE,.55)
        m.plate([(59,45),(64,30),(92,30),(99,37),(97,45)],s*20,1.8,DARK,.7)
        m.block(63,37,27,3,1,STEEL,.25,s*21)
        for j in range(13):
            m.block(70+j*1.9,17,.65+(j%3)*.31,5.5,.6,DARK,.06,s*19.6)
        for j in range(3):
            m.block(66+7*j,37,4.5,2.8,.8,LIGHT,.15,s*21.5)
        for x,z in [(-71,42),(-34,44),(-32,24),(112,23),(143,43),(145,31)]:
            m.pin(x,s*19.8,z,3.4)
        for x in (-13,0,16,31):
            m.pin(x,s*18,z=19,r=2.6)
        m.block(-16,24,58,3,2,STEEL,.4,s*18)
        # 小型嵌入式状态环，保留科幻识别特征。
        for radius,depth,offset,mat,hole in [(15,5,19,DARK,0),(13,3,21,STEEL,10),
                                              (10,2,21,LIGHT,8),(7.5,3,21,DARK,0)]:
            m.ring((17,s*offset,41),radius,depth,mat,hole,count=18)
        m.pin(17,s*22,41,5,SILVER)
        for x in (111,117,123):
            m.plate([(x,31),(x+3,31),(x+10,49),(x+7,49)],s*19.6,1,DARK,.2,1)
    # 两侧采用不同机械轮廓
    m.plate([(-12,46),(-1,55),(87,55),(97,49),(87,44),(40,37),(28,43)],
            22,3,STEEL,.9)
    m.block(74,47,23,6,9,DARK,.8,25)
    m.block(10,58,98,16,4,RUBBER,1,18)
    m.plate([(21,60),(28,70),(68,70),(75,61)],21,3,SILVER,.8)
    m.block(38,61,10,7,24,STEEL,.7,32)
    m.ring((43,43,65),6,14,DARK,0,'Y',12)
    for y in (38,41,44,47):
        m.ring((43,y,65),6.5,1.4,STEEL,5,'Y',10,.2)
    m.block(-48,27,48,10,4,DARK,.7,-21)
    m.block(-44,30,41,3,1,STEEL,.2,-23)
    for x in (-39,-5):
        m.pin(x,-23,32,3)


def _barrel(m):
    m.lathe((0,0,49),[(130,4),(130,12),(339,12),(352,9),(478,9),(486,8),
                      (542,8),(542,4)],DARK,24)
    m.lathe((0,0,78),[(145,0),(145,11),(316,11),(349,9),(349,0)],STEEL,20)
    m.casing([(153,18,19,57,5),(174,22,13,57,6),(284,21,17,57,6),
              (320,17,24,57,4)],DARK)
    m.casing([(158,17,61,88,6),(176,19,61,92,7),(291,18,61,90,6),
              (310,16,61,85,5)],PINK)
    for x in (155,304):
        m.casing([(x,20,55,91,5),(x+8,20,55,91,5)],DARK)
    for s in SIDES:
        m.plate([(162,24),(178,16),(276,19),(311,29),(311,46),(162,46)],s*20,5,PINK,1)
        m.plate([(164,32),(178,21),(272,23),(301,32),(288,40),(176,40)],s*22,2.4,DARK,.9)
        for x in range(183,280,18):
            m.plate([(x,27),(x+10,27),(x+15,36),(x+5,36)],s*23.2,1.5,RUBBER,.6,1)
        # 护木中部穿透式斜撑，露出内部的金属内管。
        m.block(160,44,150,6,5,STEEL,.8,s*20)
        m.block(161,68,146,5,6,ROSE,.65,s*18)
        for x in range(162,300,23):
            m.plate([(x,48),(x+9,48),(x+20,70),(x+11,70)],s*19,5,DARK,1,1)
        for x in (187,196,205):
            m.plate([(x,73),(x+5,73),(x+12,85),(x+7,85)],s*18.6,2,ROSE,.3,1)
        m.block(231,75,58,7,3,DARK,.55,s*18)
        for x in range(185,272,18):
            m.block(x,41,10,1.5,1,STEEL,.15,s*22.6)
        m.plate([(313,35),(323,35),(323,58),(313,58)],s*19,3,DARK,1)
        m.pin(318,s*20,47,3.6)
        m.block(333,73,12,10,3,STEEL,.8,s*11)
        m.pin(339,s*12,78,3.5)
        m.block(234,77,34,2.5,1,LIGHT,.2,s*19.5)
        for x in (171,300):
            m.pin(x,s*22.8,40,3.1)
    for x in range(173,292,10):
        m.block(x,89,6,6,23,DARK,.75)
    for x in range(184,296,12):
        m.block(x,12+(x-184)*.04,8,5,28,RUBBER,.7)
    m.casing([(312,19,22,62,6),(322,19,23,62,6)],STEEL)
    m.plate([(329,82),(348,86),(384,53),(368,45),(344,68),(329,68)],0,16,DARK,1.6)
    m.plate([(342,63),(351,50),(369,49),(344,77)],0,12,STEEL,1)
    m.ring((339,0,78),12,26,DARK,axis='X',count=16)
    for x,r,w,mat in [(327,11,6,STEEL),(359,13,7,STEEL),(378,13,26,DARK),
                      (483,11,9,STEEL),(500,13,22,DARK),(518,11,5,STEEL)]:
        m.ring((x,0,49),r,w,mat,axis='X',count=16)
    m.ring((413,0,31),2.5,197,STEEL,axis='X',count=8)
    for x in (365,494):
        m.block(x,26,14,18,11,DARK,1)
    m.plate([(486,54),(494,88),(504,96),(514,91),(514,55)],0,13,DARK,1.3)
    for s in SIDES:
        m.plate([(493,84),(495,106),(506,110),(514,98),(514,82)],s*7,4,STEEL,.75)
        m.pin(503,s*7,63,3)
    m.block(501,87,4,16,4,RUBBER)
    m.lathe((0,0,49),[(521,5),(521,11),(526,13),(533,13),(536,11),
                      (562,11),(567,9),(567,6)],DARK,24)
    for x in (539,552):
        m.ring((x,0,49),12,3,STEEL,10,'X',20,.3)
    for s in SIDES:
        m.plate([(537,41),(556,41),(565,55),(565,58),(537,58)],s*9,4,DARK,.8)
        for x in (541,548,555):
            m.plate([(x,48),(x+3,48),(x+6,55),(x+3,55)],s*11,1,RUBBER,.2,1)


# =============================================================================
# 【第 3 层】弹匣、握把、枪托与小型圆环瞄具
# =============================================================================
def _magazine(m):
    def _arc(a,b,l,r,n=10):
        def _point(t,d):
            return (345-(258-d)*cos(t),14-(258-d)*sin(t))
        return [(_point(t,l),_point(t,r)) for t in [a+(b-a)*i/n for i in range(n+1)]]

    m.band(_arc(.0,.792,-34,34),0,29,DARK,1.1)
    m.band(_arc(.025,.122,-35,35,3),0,32,STEEL,1)
    m.band(_arc(.75,.815,-37,37,2),0,35,RUBBER,1.4)
    m.band(_arc(.751,.764,-37,37,1),0,35.6,STEEL,.4)
    m.band(_arc(.12,.76,28,35),0,32,PINK,.65)
    m.band(_arc(.115,.755,-35,-29),0,33,STEEL,.65)
    m.band(_arc(.09,.77,-37,-34),0,7,DARK,.5)
    for s in SIDES:
        m.band(_arc(.128,.712,-28,27),s*14,3,STEEL,.7)
        m.band(_arc(.14,.698,-26,25),s*15,3,DARK,.65)
        for i in range(4):
            x = -23+i*12.5
            m.band(_arc(.156,.68,x,x+7),s*16.5,4,STEEL,.85)
            m.band(_arc(.18,.66,x+1.5,x+5.5),s*18.5,1.2,DARK,.4)
        m.band(_arc(.078,.099,-30,29,1),s*16,2,RUBBER,.4)
        m.band(_arc(.718,.742,-29,28,1),s*15,3,PINK,.5)
        m.band(_arc(.31,.55,17,27,5),s*18,4,RUBBER,.65)
        for k in range(5):
            t = .33+.039*k
            m.band(_arc(t,t+.022,19,25,1),s*20,1,BLUE if k>1 else LIGHT,.28)
    m.band(_arc(.145,.565,34,36),0,17,DARK,.55)
    m.band(_arc(.17,.545,35,37),0,10,STEEL,.4)
    for i in range(9):
        t = .19+i*.037
        m.band(_arc(t,t+.014,36,38,1),0,9,RUBBER,.4)
    for t,mat in [(.569,ROSE),(.627,PINK)]:
        m.band(_arc(t,t+.038,-36,36,2),0,38.5,mat,.75)


def _grip(m):
    m.casing([(-49,16,-2,16,3),(-17,16,-2,16,3)],DARK)
    m.plate([(-59,11),(-15,9),(-11,-8),(-24,-32),(-36,-85),(-34,-94),
             (-79,-87),(-72,-63),(-56,-27),(-49,-5)],0,32,RUBBER,3)
    m.plate([(-78,-82),(-34,-89),(-30,-99),(-81,-91)],0,35,STEEL,1.2)
    for s in SIDES:
        m.plate([(-49,4),(-19,-1),(-32,-31),(-46,-82),(-71,-77)],s*15,4,PINK,1.5)
        m.plate([(-47,-7),(-27,-11),(-37,-33),(-49,-78),(-68,-74)],s*17,3,DARK,1.2)
        for i in range(11):
            x,z = -47-i*1.8,-23-i*4.7
            m.plate([(x,z),(x+13,z+5),(x+13,z+3),(x,z-2)],s*18.6,1.5,RUBBER,.3,1)
        m.pin(-40,s*18,-14,3)
    for i in range(8):
        x,z = -19-i*1.55,-24-i*7
        m.plate([(x-9,z),(x-1,z),(x-3,z-3),(x-10,z-3)],0,26,DARK,.55,1)
    m.band([((-22,-14),(-21,-19)),((-4,-20),(-4,-24)),((22,-20),(24,-24)),
            ((30,-15),(34,-17)),((33,-7),(37,-7)),((33,14),(37,14))],0,12,DARK,.8)
    m.plate([(-4,12),(6,12),(0,0),(1,-6),(8,-13),(4,-13),
             (-4,-7),(-5,0)],0,7,STEEL,.6)


def _stock(m):
    m.casing([(-122,17,15,59,5),(-78,18,19,62,4)],DARK)
    m.casing([(-325,21,-66,35,6),(-292,20,-53,44,5),(-275,18,-39,43,6)],DARK)
    m.casing([(-337,22,-69,37,6),(-323,22,-67,38,6)],RUBBER,1.5)
    m.casing([(-321,21,-6,38,6),(-286,20,1,47,7),(-201,19,12,50,6),
              (-171,18,13,41,5),(-110,16,17,55,4)],PINK,1.4)
    m.plate([(-321,-61),(-298,-59),(-133,3),(-96,26),(-123,34),
             (-170,6),(-276,-29),(-314,-17)],0,32,DARK,2)
    m.plate([(-290,-32),(-251,10),(-273,16),(-302,-24)],0,27,STEEL,1)
    m.plate([(-164,15),(-155,-2),(-122,10),(-111,24),(-130,34)],0,30,STEEL,1)
    m.plate([(-317,38),(-286,53),(-192,57),(-165,44),(-217,44),(-285,41)],
            0,37,RUBBER,2)
    for i in range(10):
        m.block(-339,-62+10*i,5,5,38,DARK,.65)
    for s in SIDES:
        m.plate([(-320,31),(-288,40),(-206,43),(-184,33),(-204,22),
                 (-271,16),(-292,7),(-319,2)],s*19,4,ROSE,1)
        m.plate([(-310,26),(-287,34),(-223,37),(-203,32),(-220,26),
                 (-276,22),(-294,14),(-310,13)],s*21,2.5,DARK,.8)
        m.plate([(-282,27),(-242,30),(-236,33),(-278,31)],s*22,1.5,BLUE,.3,1)
        m.plate([(-320,-55),(-319,-11),(-306,-9),(-283,-34),(-252,-28),
                 (-273,-44)],s*19,4,PINK,1.3)
        m.plate([(-269,-38),(-182,-6),(-168,4),(-260,-27)],s*16,2,STEEL,.75)
        m.mark("47",-288,s*21,-35,12,DARK)
        m.plate([(-171,36),(-145,42),(-116,46),(-116,27),(-142,26),(-151,20),
                 (-183,18)],s*16,4,STEEL,.8)
        for x in (-166,-158,-150):
            m.plate([(x,24),(x+4,24),(x+10,35),(x+6,35)],s*18,1.6,RUBBER,.35,1)
        for x,z in [(-308,-35),(-301,22),(-217,32)]:
            m.pin(x,s*21,z,3.4)
        m.ring((-101,s*18,39),15,6,STEEL,count=16)
        m.ring((-101,s*21,39),12,3,RUBBER,7,count=16)
        m.pin(-101,s*22,39,6,SILVER)
        # 双斜线涂装延伸至托腮板下缘
        for x in (-248,-235):
            m.plate([(x,20),(x+6,21),(x+18,42),(x+12,42)],s*22,2,INK,.3,1)


def _optic(m):
    m.block(-38,81,103,6,29,DARK)
    for x in (-35,29):
        m.plate([(x,85),(x+5,96),(x+31,96),(x+22,85)],0,25,STEEL,.85)
    m.block(-34,94,99,5,32,DARK)
    for x in (-26,40):
        for s in SIDES:
            m.pin(x,s*13,90,3)
    m.casing([(-20,18,97,104,2),(-13,19,97,112,4),(30,19,97,112,4),
              (38,17,97,104,2)],DARK)
    center = (9,0,128)
    m.ring(center,24,46,DARK,17,'X',40,1.1)
    m.ring(center,26,26,PINK,23,'X',36,1)
    for s in SIDES:
        m.ring((9+s*17,0,128),25,4,STEEL,22,'X',36)
        m.ring((9+s*22,0,128),20,2,BLUE,18,'X',32)
        m.ring((9,s*25,128),9,9,DARK,count=20)
        m.ring((9,s*29,128),7,4,STEEL,4,count=16)
        m.pin(9,s*30,128,3.5)
        m.block(-5,100,30,6,3,ROSE,.5,s*18)
        m.block(-4,113,26,4,3,DARK,.5,s*22)
        for x in range(-1,21,5):
            m.block(x,113,2,3,1,SILVER,.2,s*23.5)
    m.block(2,152,14,5,12,DARK,1)
    m.block(0,156,18,4,15,STEEL,.8)
    for x in range(1,18,3):
        m.block(x,156,1.5,3,16,RUBBER,.3)
    m.ring(center,17.3,1,GLASS,0,'X',36,.2)
    m.ring((8.5,0,128),.7,.6,LIGHT,0,'X',10,.1)


def build_ak47():
    """仅在第二版子目录中输出模型和四视图。"""
    base.build_hero_rifle((_receiver,_barrel,_magazine,_grip,_stock,_optic),
                          _Shell, base.OUTPUT / "ak47_v2", "hero_rifle_ak47_v2")


if __name__ == "__main__":
    build_ak47()
