"""达妮娅星盘版。以原版六模块为底，双侧星盘与静态水晶龙共用机匣原点。"""
import sys
from math import cos, sin, pi, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_hero_rifle as base
import refine_dania as detail
from build_hero_rifle import BLUE, DARK, GLASS, LIGHT, PINK, SIDES, SILVER

OUTPUT = base.OUTPUT / "dania_astral"
GOLD, AQUA, VIOLET, ROSE, MOON, DIAL = range(6, 12)
TINTS = ("efcce6","697ecc","27253f","8eefff","c0c8ec","6898ef",
         "ffd98e","38e6ff","6363ec","ff89dc","ffefd7","27236e")


# =============================================================================
# 【第 1 层】共用几何与星图。尺寸沿用原版毫米坐标。
# =============================================================================
class _Astral(base._Module):
    @staticmethod
    def _finish_id(material):
        return (PINK,BLUE,DARK,LIGHT,DARK,LIGHT,DARK,BLUE,BLUE,BLUE,LIGHT,BLUE)[material], material

    def _solid(self, coords, faces, material, bevel=0, segments=2):
        # 小紧固件用单段倒角，将面数留给挂件与星盘。
        super()._solid(coords, faces, material, bevel, 1 if bevel < 1.6 else segments)

    def ring(self, pos, radius, depth, material, hole=0, axis='Y', count=32, edge=.5):
        if radius <= 10:
            d = depth/2
            self.lathe(pos,[(-d,hole),(-d,radius),(d,radius),(d,hole)],
                       material,min(count,12),axis)
        else:
            super().ring(pos,radius,depth,material,hole,axis,count,edge)

    def rod(self, path, material, sides=6):
        """变截面短链、晶体棱线与卷尾。末端保留小截面以封口。"""
        points, faces = [], []
        centers = [Vector(p[:3]) for p in path]
        for i, center in enumerate(centers):
            axis = (centers[min(i+1,len(path)-1)]-centers[max(i-1,0)]).normalized()
            u = axis.cross(Vector((0,1,0)) if abs(axis.y)<.94 else Vector((1,0,0))).normalized()
            v = axis.cross(u)
            for j in range(sides):
                a = tau*j/sides
                points.append(center+path[i][3]*(u*cos(a)+v*sin(a)))
                if i:
                    k,l = i*sides+j,i*sides+(j+1)%sides
                    faces.extend([(k,l,k-sides),(l,l-sides,k-sides)])
        faces += [tuple(range(sides)),tuple(range(len(points)-sides,len(points)))]
        self._solid(points,faces,material)

    def star(self,x,y,z,r,mat):
        self.plate([(x+cos(j*pi/4)*a,z+sin(j*pi/4)*a)
                    for j,a in enumerate([r*.7,r*.22,r,r*.22]*2)],y,.85,mat)


def _sky():
    # 同一张线性数据图编码星云、星点和星轨，刻线使用上一版的独立遮罩。
    rng = np.random.default_rng(47)
    pixels = np.zeros((2048,4096,4),dtype=np.float32)
    pixels[:,:,3] = 1
    x = np.arange(4096)/4-380
    z = np.arange(2048)/4-240
    for step,amp in [(380,.44),(155,.24),(77,.14),(32,.09),(13,.06),(5,.03)]:
        grid = rng.random((2048//step+2,4096//step+2),dtype=np.float32)
        values = np.array([np.interp(x*4+1520,np.arange(len(g))*step,g) for g in grid])
        for j in range(2048):
            n,t = divmod(j,step)
            pixels[j,:,0] += amp*(values[n]+(values[n+1]-values[n])*t/step)
    pixels[:,:,0] = np.clip((pixels[:,:,0]-.19)*1.68,0,1)

    def _glint(x,z,r):
        i,j = round(4*(x+380)),round(4*(z+240))
        w = int(r*6+3)
        b,a = np.ogrid[-w:w+1,-w:w+1]
        dist = np.hypot(a,b)/r
        value = np.exp(-dist**2*.66)+.095*np.exp(-dist*.83)
        if r>2.7:
            value += np.exp(-(abs(a*b)*.48+dist*.45))
        area = pixels[j-w:j+w+1,i-w:i+w+1,1]
        np.maximum(area,value,out=area)

    for _ in range(6900):
        _glint(rng.uniform(-346,584),rng.uniform(-211,233),rng.uniform(.42,1.34))
    for _ in range(235):
        _glint(rng.uniform(-343,570),rng.uniform(-194,225),rng.uniform(1.6,4))
    # 白色月心周围的多层星历环。所有细分刻度都沿圆周排列。
    b,a = np.ogrid[-164:165,-164:165]
    angle = np.arctan2(b,a)
    r = np.hypot(a,b)/4
    dial = pixels[1012:1341,1472:1801]
    dial[:,:,0] = np.clip(.1+np.exp(-((r-30)/4)**2)*.89+.15*np.sin(angle*3+r*.45)
                          +dial[:,:,0]*.24,0,1)
    dial[:,:,1] *= .42
    for radius in (13,16,23,27,30,33):
        dial[:,:,2] += np.exp(-((r-radius)/.25)**2)
    dial[:,:,2] += ((r>28)&(r<32)&(np.cos(angle*96)>.1))*.92
    for j in range(12):
        theta = j*tau/12
        d = np.hypot(a/4-20*cos(theta),b/4-20*sin(theta))
        dial[:,:,2] += np.exp(-((d-1.8)/.24)**2)
        _glint(29+20*cos(theta),54+20*sin(theta),2.25)
    for x,z,r in [(-239,83,5),(-164,48,6),(287,49,5),(28,77,4),(47,39,5),
                  (132,-123,6),(106,-89,4),(78,29,5),(-58,32,4),(16,202,5)]:
        _glint(x,z,r)
    dial[:,:,2] *= .38
    dial[:,:,2] += .54*np.exp(-((r-31)/2.15)**2)
    # 星座连线随两侧面板铺开。
    for path in [[(-282,54),(-266,62),(-253,56),(-239,62),(-217,60)],
                 [(89,-37),(84,-56),(98,-62),(105,-78),(118,-85)],
                 [(64,84),(76,88),(88,83),(103,88),(118,84)],
                 [(212,36),(231,33),(250,35),(268,30)]]:
        for (x,z),(u,v) in zip(path,path[1:]):
            for t in np.linspace(0,1,140):
                i,j = round((380+x+t*(u-x))*4),round((240+z+t*(v-z))*4)
                pixels[j,i,2] = .52
        for x,z in path:
            _glint(x,z,3.4)
    sky = bpy.data.images.new("Dania_Stars", width=4096,height=2048,alpha=False)
    sky.colorspace_settings.name = 'Non-Color'
    sky.pixels.foreach_set(pixels.ravel())
    sky.update()
    sky.filepath_raw = str(OUTPUT/"dania_stars.png")
    sky.file_format = "PNG"
    sky.save()
    sky.pack()
    return sky


# =============================================================================
# 【第 2 层】星盘、光针与水晶龙。挂件位于左侧机匣前端。
# =============================================================================
def _dial(m,s):
    for y,r,h,d,mat in [(25,45,0,10,DARK),(29,44,38,7,PINK),(32,42,40,3,LIGHT),
                        (32,40,35,5,PINK),(33,36,34,3,SILVER)]:
        m.ring((29,s*y,54),r,d,mat,h,count=44)
    m.lathe((29,s*32,54),[(-2,0),(-2,35),(2,35),(2,0)],DIAL,56,'Y')
    m.lathe((29,s*34,54),[(s*d,r) for d,r in [(-1,0),(-1,12),(1,12),(2.5,9),(3,0)]],
            MOON,32,'Y')
    # 横穿月心的渐尖光针，以及外壳两端的分叉。
    for k in SIDES:
        m.plate([(29+k*x,54+k*z) for x,z in [(0,0),(14,4),(79,2),(86,0),(16,-4)]],
                s*36,3.2,PINK,.45)
        m.plate([(29+k*x,54+k*z) for x,z in [(0,0),(15,1.6),(79,0),(15,-1.6)]],
                s*37.6,1,LIGHT)
        m.plate([(29+k*x,54+z) for x,z in [(25,30),(38,16),(57,6),(79,3),
                                              (55,2),(37,8),(26,21)]],s*32,6,PINK,.75)
        m.plate([(29+k*x,54-z) for x,z in [(28,27),(41,11),(72,3),(48,4),(35,10)]],
                s*32,6,PINK,.55)
    m.star(29,s*38,54,6,MOON)
    m.rod([(-102,s*26,56,1.6),(-82,s*29,59,1.65),(-53,s*36,54,1.6)],SILVER)
    m.rod([(111,s*36,54,1.65),(147,s*31,55,1.6),(159,s*22,57,1.6)],SILVER)


def _dragon(m):
    # 吊环与龙背相扣，龙头向后，翼尖向前上方伸展。
    m.ring((131,-35,32),5,18,GOLD,1.6,count=14)
    m.ring((131,-44,27),6,2.5,GOLD,4,count=16)
    m.ring((131,-44,19),5,2,GOLD,3.5,'X',16)
    m.ring((131,-44,12),5,2,GOLD,3.3,count=16)
    m.rod([(126,-44,5,4),(131,-44,6,4),(137,-44,0,4)],GOLD)
    # 腹部与尾巴用连续截面，尾端镶一颗菱形晶石。
    m.rod([(125,-44,3,4),(127,-44,-6,7),(134,-44,-14,10),(142,-44,-21,8),
           (152,-44,-24,5),(163,-44,-22,4),(169,-44,-15,3),(170,-44,-7,2),
           (167,-44,-2,1.2)],AQUA,8)
    m.rod([(167,-44,-3,1),(165,-44,0,3.3),(160,-44,4,.15)],MOON)
    for x,z,r in [(152,-24,5.3),(160,-23,4.6)]:
        m.ring((x,-44,z),r,1.7,GOLD,r-2,'X',12)
    m.rod([(114,-44,-1,2),(117,-44,-3,2.7),(122,-44,-3,3)],VIOLET)
    m.rod([(115,-44,3,1),(118,-44,6,2),(120,-44,12,.1)],ROSE)
    m.rod([(113,-44,1,3),(118,-44,1,5),(122,-44,5,9),(128,-44,6,8),
           (132,-44,4,4)],AQUA,8)
    for s in SIDES:
        y = -44+s*6
        m.rod([(124,y,10,2.8),(129,y+s*2,16,1.8),(135,y+s*3,20,.15)],VIOLET)
        m.rod([(126,y,5,3),(132,y+s*3,7,3),(137,y+s*4,10,.15)],ROSE)
        m.ring((120,y+s*2,6),2.45,2.1,GOLD,count=12)
        m.ring((120,y+s*2.6,6),2,2,DARK,count=10)
        m.ring((119.6,y+s*3.7,6.5),.88,1,MOON,count=8)
        # 以折面连接各翼骨，膜片有真实厚度。
        root = (136,y,-10)
        joints = [(139,y+5*s,10),(148,y+8*s,22),(157,y+10*s,25),
                  (156,y+11*s,13),(164,y+12*s,12),(159,y+12*s,3),
                  (165,y+11*s,-2),(152,y+9*s,-5),(150,y+6*s,-13)]
        for i,(a,b) in enumerate(zip(joints,joints[1:])):
            face = [root,a,b]
            m._solid(face+[(x,v+s*1.15,z) for x,v,z in face],
                     [(0,1,2),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],
                     ROSE if i in (2,4,6) else VIOLET)
        for j in (2,4,6,8):
            x,v,z = joints[j]
            m.rod([(136,y+1.2*s,-10,1.2),(x,v+1.1*s,z,.45)],AQUA,5)
        m.ring((136,y+s*4,-11),3,4,GOLD,count=12)
        m.star(136,y+s*6,-11,2.4,MOON)
        for i in range(3):
            m.rod([(124+i*3,y,-6-i*4,1.4),(131+i*3,y+s*4.8,-8-i*4,.3)],ROSE,5)
        m.rod([(131,y,-9,3),(123,y+s*2,-10,2),(119,y+s*2,-6,.5)],VIOLET)
        m.rod([(142,y,-20,4),(138,y+s*2,-27,2.3),(132,y+s*2,-29,.5)],VIOLET)
    for x,z in [(144,-28),(151,-29),(159,-28),(166,-25)]:
        m.rod([(x,-44,z+4,2.4),(x+2,-44,z-3,.18)],ROSE,5)


def _receiver(m):
    base._receiver(m,core=_dial)
    _dragon(m)


def _barrel(m):
    base._barrel(m)
    for s in SIDES:
        # 连续拱纹覆盖护木上沿，保留原有通风口和下方光带。
        for j in range(6):
            x = 178+27*j
            z = 86 if j < 5 else 82
            m.band([((x+27*t,z-17*t*t),(x+27*t,z+2-17*t*t))
                    for t in (0,.25,.5,.75,1)],s*26,2.6,SILVER)
            m.band([((x+27*t,z-17*(1-t)**2),(x+27*t,z+2-17*(1-t)**2))
                    for t in (0,.25,.5,.75,1)],s*26,2.6,PINK)
            m.plate([(x+4,z-4),(x+13.5,z-2),(x+23,z-4),
                     (x+13.5,z-17)],s*24,6,BLUE,.45,1)
            m.star(x+13.5,s*27.2,z-9,3.9,MOON)
        m.plate([(175,89),(313,89),(338,84),(338,81),(311,86),(175,86)],s*23,6,BLUE,.5)
        m.plate([(186,41),(277,37),(341,45),(313,40),(273,34),(204,37)],
                s*23,4,SILVER,.45)


def _stock(m):
    base._stock(m)
    for s in SIDES:
        m.lathe((-104,s*27.2,54),[(-.7,12),(-.7,14),(.7,14),(.7,12)],GOLD,24,'Y')
        m.star(-104,s*28.2,54,10,MOON)
        m.plate([(-313,69),(-293,83),(-212,89),(-147,85),(-135,78),
                 (-209,84),(-291,79)],s*20,4,BLUE,.6)


def _magazine(m):
    base._magazine(m)
    for s in SIDES:
        m.star(99,s*20.7,-50,8,MOON)
        for x,z in ((83,-32),(117,-66),(144,-153)):
            m.ring((x,s*19,z),2.5,4,GOLD,count=10)


def _optic(m):
    base._optic(m)
    for s in SIDES:
        m.lathe((16,s*48.5,177),[(-.7,7),(-.7,8),(.7,8),(.7,7)],GOLD,24,'Y')
        m.plate([(-1,174),(34,179),(33,181),(-1,176)],s*49,1,SILVER)


# =============================================================================
# 【第 3 层】材质与导出。顶点色供引擎区分新增装饰，玻璃沿用原槽。
# =============================================================================
def _coat(mat, slot, sky):
    tree = mat.node_tree
    link = tree.links.new
    shader = tree.nodes.get("Principled BSDF")
    def _node(kind,x,y):
        node = tree.nodes.new("ShaderNode"+kind)
        node.location = (x,y)
        return node

    tint = _node("VertexColor",-390,1510)
    tint.layer_name = "AstralTint"
    if slot == LIGHT:
        link(tint.outputs[0],shader.inputs["Emission Color"])
        return

    uv = _node("UVMap",-2000,1750)
    uv.uv_map = "Starmap"
    tex = _node("TexImage",-1800,1750)
    tex.image = sky
    link(uv.outputs[0],tex.inputs[0])
    channels = _node("SeparateColor",-1460,1750)
    link(tex.outputs[0],channels.inputs[0])
    cloud, stars, orbits = channels.outputs[:3]
    power = _node("Math",-890,1760)
    power.operation = 'MAXIMUM'
    link(stars,power.inputs[0])
    link(orbits,power.inputs[1])
    base_color = shader.inputs[0].links[0].from_socket
    nebula = _node("ValToRGB",-1150,1360)
    ramp = nebula.color_ramp
    ramp.elements[0].color = (.012,.009,.11,1)
    ramp.elements[1].color = (.17,.59,1,1)
    ramp.elements.new(.44).color = (.054,.074,.47,1)
    ramp.elements.new(.72).color = (.25,.19,.75,1)
    link(cloud,nebula.inputs[0])
    mix = _node("MixRGB",-500,1100)
    mix.inputs[0].default_value = (.11,.92,.115)[slot]
    link(base_color,mix.inputs[1])
    link(nebula.outputs[0],mix.inputs[2])
    color = _node("MixRGB",-120,1140)
    link(tint.outputs["Alpha"],color.inputs[0])
    link(mix.outputs[0],color.inputs[1])
    link(tint.outputs[0],color.inputs[2])
    link(color.outputs[0],shader.inputs[0])
    shader.inputs["Emission Color"].default_value = (.50,.78,1,1)
    strength = _node("Math",-330,1830)
    strength.operation = 'MULTIPLY'
    strength.inputs[1].default_value = (1.6,2.5,.55)[slot]
    link(power.outputs[0],strength.inputs[0])
    link(strength.outputs[0],shader.inputs["Emission Strength"])
    if slot == BLUE:
        # 晶体与蓝色嵌板共槽，按面属性区分折射材质。
        crystal = _node("BsdfPrincipled",390,-580)
        link(tint.outputs[0],crystal.inputs[0])
        link(tint.outputs[0],crystal.inputs["Emission Color"])
        crystal.inputs["Emission Strength"].default_value = .10
        crystal.inputs["Roughness"].default_value = .103
        crystal.inputs["Transmission Weight"].default_value = .61
        crystal.inputs["Coat Weight"].default_value = .52
        blend = _node("MixShader",760,130)
        link(tint.outputs["Alpha"],blend.inputs[0])
        link(shader.outputs[0],blend.inputs[1])
        link(crystal.outputs[0],blend.inputs[2])
        out = tree.nodes.get("Material Output")
        out.location = (980,130)
        link(blend.outputs[0],out.inputs[0])


def _paint(obj):
    mesh = obj.data
    lines = mesh.uv_layers.new(name="Dania_Surface",do_init=False)
    sky = mesh.uv_layers.new(name="Starmap",do_init=False)
    lines = mesh.uv_layers["Dania_Surface"]
    tint = mesh.color_attributes.new(name="AstralTint",type='BYTE_COLOR',domain='CORNER')
    ids = mesh.attributes["finish"].data
    palette = [tuple(c/255 for c in bytes.fromhex(rgb)) for rgb in TINTS]
    for face in mesh.polygons:
        tag = int(ids[face.index].value)
        # 玻璃与银边仍由初版节点读取 finish。
        ids[face.index].value = float(tag in (SILVER,GLASS))
        custom = tag in (AQUA,VIOLET,ROSE,GOLD)
        if custom:
            face.use_smooth = False
        side = face.normal.y*face.center.y>0 and abs(face.normal.y)>.78
        rgb = palette[tag]
        if tag in (AQUA,VIOLET,ROSE):
            f = (face.index*73%101)/100
            rgb = tuple(min(1,c*(.57+.53*f)+.17*f**3) for c in rgb)
        for j in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[j].vertex_index].co*1000
            tint.data[j].color_srgb = (*rgb,float(custom))
            if custom or tag in (LIGHT,GLASS,MOON):
                continue
            uv = ((x+380)/1024,(z+240)/512)
            if side and tag != DIAL and (obj.name != "Grip" or abs(y)>18):
                lines.data[j].uv = uv
            if tag == DIAL or (side and (face.center.x*1000-29)**2+(face.center.z*1000-54)**2 > 37**2):
                sky.data[j].uv = uv
            elif not side and abs(face.normal.z)>.65:
                sky.data[j].uv = ((x+380)/1024,(y+432)/512)
            else:
                sky.data[j].uv = (.025,.1)


def build_astral():
    """按 T6 六模块规范生成星盘版，并另存核心与挂件特写。"""
    if not bpy.app.background:
        raise RuntimeError("Use Blender --background")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUTPUT.mkdir(exist_ok=True)
    scene = bpy.context.scene
    objects = []
    materials = base._materials()
    for name,build in zip(base.MODULES,(_receiver,_barrel,_magazine,base._grip,_stock,_optic)):
        part = _Astral(name)
        build(part)
        objects.append(part.finish_object(materials))
    bpy.context.view_layer.update()
    base._validate(objects)
    if '--check-only' in sys.argv:
        return
    draft = '--draft' in sys.argv
    if not draft:
        base._unwrap(objects)
    mask = bpy.data.images.load(str(detail.OUTPUT/"dania_surface.png"))
    mask.colorspace_settings.name = 'Non-Color'
    mask.pack()
    sky = _sky()
    for slot,mat in enumerate(materials):
        detail._detail(mat,slot,mask)
        _coat(mat,slot,sky)
    for obj in objects:
        _paint(obj)
    if not draft:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    space = area.spaces.active
                    space.overlay.show_overlays = False
                    space.shading.type = 'MATERIAL'
                    view = space.region_3d
                    view.view_distance = .83
                    view.view_location = (.12,0,.015)
                    view.view_rotation = Vector((-.35,1,-.22)).to_track_quat('-Z','Y')
                    view.view_perspective = 'ORTHO'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/"hero_rifle_dania_astral.blend"))
        bpy.ops.export_scene.fbx(filepath=str(OUTPUT/"SM_HeroRifle.fbx"),object_types={'MESH'},
                                 axis_forward='-Y',axis_up='Z',apply_scale_options='FBX_SCALE_UNITS',
                                 bake_anim=False,use_triangles=True)
    base._render(scene,objects,draft,OUTPUT)
    camera = scene.camera
    scene.render.resolution_x = 900 if draft else 1800
    scene.render.resolution_y = 620 if draft else 1240
    for name,center,width in [('core',(.072,-.032,.03),.267),('dragon',(.143,-.045,-.001),.111)]:
        axis = Vector((.16,-1,.12)).normalized()
        camera.location = Vector(center)+axis*2
        camera.rotation_euler = (-axis).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale = width
        scene.render.filepath = str(OUTPUT/("preview_"+name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    build_astral()
