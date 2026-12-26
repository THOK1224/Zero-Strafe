"""达妮娅初版表面精修。读取原始 blend，仅增加表面材质、遮罩及其投影坐标。"""
import sys
from math import sin, cos, pi
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_hero_rifle as base

OUTPUT = base.OUTPUT / "dania_detail"


# =============================================================================
# 【第 1 层】表面刻线。红通道为凹槽，绿通道为金属刻度，蓝通道为细纹。
# =============================================================================
def _engraving():
    pixels = np.zeros((2048,4096,4), np.float32)
    pixels[:,:,3] = 1

    def _stroke(points, width=.65, channel=0, weight=.8):
        for (x,z),(u,v) in zip(points,points[1:]):
            left,right = int((min(x,u)+380-width)*4)-1,int((max(x,u)+380+width)*4)+2
            low,high = int((min(z,v)+240-width)*4)-1,int((max(z,v)+240+width)*4)+2
            b,a = np.ogrid[low:high,left:right]
            dx,dz = (a+.5)/4-380-x,(b+.5)/4-240-z
            t = np.clip((dx*(u-x)+dz*(v-z))/((u-x)**2+(v-z)**2),0,1)
            dist = np.hypot(dx-t*(u-x),dz-t*(v-z))
            area = pixels[low:high,left:right,channel]
            np.maximum(area,np.clip((width/2-dist)*4+.5,0,1)*weight,out=area)

    def _arc(x,z,r,start=0,end=2*pi,width=.55,channel=0):
        _stroke([(x+r*cos(a),z+r*sin(a)) for a in np.linspace(start,end,96)],width,channel)

    # 按旧模型的面板边界分区，所有刻线均避开灯带。
    for path in [
        [(-310,6),(-299,63),(-286,73),(-261,73)],
        [(-282,61),(-248,61),(-232,71),(-163,71),(-139,62)],
        [(-286,-29),(-186,5),(-171,17),(-152,23)],
        [(-81,58),(-66,80),(-24,80),(-15,72)],
        [(-68,35),(-54,43),(-23,43),(-12,32)],
        [(-54,89),(-37,94),(102,94),(114,88)],
        [(70,56),(85,61),(143,61),(156,73)],
        [(76,17),(109,17),(128,30),(132,45),(145,49)],
        [(159,57),(168,57),(193,30),(221,30)],
        [(186,86),(267,86),(289,76),(269,71)],
        [(280,83),(314,83),(331,76),(346,76)],
        [(270,34),(315,34),(321,40),(345,47),(361,60)],
        [(335,82),(359,78),(375,56),(365,49)],
        [(-44,-7),(-30,-11),(-48,-76),(-62,-73),(-44,-7)],
        [(4,157),(4,142),(12,138),(25,142),(25,157)],
        [(4,197),(4,212),(11,216),(25,212),(25,197)],
        [(-4,132),(1,136),(31,136),(37,132)]]:
        _stroke(path,.78)
    for x,z,r in [(-104,54,20), (29,54,40.5), (29,54,16), (16,177,10),
                  (99, -50,18.5), (99,-50,8)]:
        _arc(x,z,r)
    for i in range(72):
        a = i*pi/36
        def _dial(r):
            return 29+cos(a)*r,54+sin(a)*r
        _stroke([_dial(36),_dial(39.6 if i%6 == 0 else 38)],.62,0,.94)
    for i in range(6):
        a = i*pi/3
        _arc(29,54,19,a+.06,a+.87,.72,1)
    for r in (203,211,252,261):
        _arc(322,13,r,pi+.165,pi+.76,.68)
    for i in range(23):
        a = .363+i*.016
        _stroke([(322-r*cos(a),13-r*sin(a)) for r in (242,247 if i%5 else 251)],.54,1)
    for x,z in [(-72,72),(-53,33),(125,25),(151,71),(176,29),(328,36),
                (354,71),(-38,-12),(-104,54),(16,177)]:
        _arc(x,z,4.5,width=.6)
        _stroke([(x-1,z-1),(x+1,z+1)],.46,1)
    for x,z in [(-289,37),(-211,64),(-145,53),(-57,74),(88,88),(137,56),
                (187,53),(282,79),(340,65),(11,207),(11,151)]:
        _arc(x,z,1.7,width=.8)
        _stroke([(x-.6,z),(x+.6,z)],.6)
    for x,z,n in [(-254,77,13),(-49,84,8),(93,76,9),(279,49,13),
                  (412,54,9),(153,94,6),(-26,126,9)]:
        for i in range(n):
            p = x+1.5*i
            _stroke([(p,z-1.3),(p,z+1.3)],.45+.22*(i%3),1,.68)
    # 环形瞄具侧面、握把及枪托尾板的浅交叉滚花。
    b,a = np.ogrid[-240:272:.25,-380:644:.25]
    knurl = (np.cos((a+b)*3.4)+np.cos((a-b)*3.4)+2)*.25
    areas = (((a+104)**2+(b-54)**2 < 11**2) |
             ((a>3)&(a<27)&(abs(b-177)>15)&(abs(b-177)<32)) |
             ((a-.32*b>-40)&(a-.32*b<-29)&(b<-18)&(b>-72)) |
             ((a< -324+.115*b)&(b<72)&(b>-37)))
    pixels[:,:,2] = knurl*areas
    mask = bpy.data.images.new("Dania_Surface",width=4096,height=2048,alpha=False)
    mask.colorspace_settings.name = 'Non-Color'
    mask.pixels.foreach_set(pixels.ravel())
    mask.update()
    mask.filepath_raw = str(OUTPUT / "dania_surface.png")
    mask.file_format = 'PNG'
    mask.save()
    mask.pack()
    return mask


# =============================================================================
# 【第 2 层】保留原配色和发光，分别控制金属拉丝、漆面颗粒与刻痕。
# =============================================================================
def _detail(mat, slot, mask):
    tree = mat.node_tree
    link = tree.links.new
    shader = tree.nodes.get("Principled BSDF")
    if slot == base.LIGHT:
        return

    def _node(kind,x,y):
        n = tree.nodes.new("ShaderNode"+kind)
        n.location = (x,y)
        return n

    def _math(op, a, b, x, y):
        n = _node("Math",x,y)
        n.operation = op
        link(a,n.inputs[0])
        if isinstance(b,float):
            n.inputs[1].default_value = b
        else:
            link(b,n.inputs[1])
        return n.outputs[0]

    shader.inputs["Metallic"].default_value = (.45,.57,.86)[slot]
    if slot == base.PINK:
        shader.inputs["Coat Weight"].default_value = .19
    tex = _node("TexCoord",-2330,-450)
    mapping = _node("VectorMath",-2120,-450)
    mapping.operation = 'MULTIPLY'
    mapping.inputs[1].default_value = (310,850,1450) if slot == base.DARK else (620,620,620)
    link(tex.outputs["Object"],mapping.inputs[0])
    noise = _node("TexNoise",-1920,-450)
    noise.inputs["Scale"].default_value = 1
    noise.inputs["Detail"].default_value = 3
    link(mapping.outputs[0],noise.inputs[0])
    rough = _node("MapRange",-1480,-570)
    rough.inputs[3].default_value = (.18,.26,.16)[slot]
    rough.inputs[4].default_value = (.53,.61,.55)[slot]
    link(noise.outputs[0],rough.inputs[0])
    link(rough.outputs[0],shader.inputs["Roughness"])
    pattern = _node("TexImage",-2300,740)
    pattern.image = mask
    uv = _node("UVMap",-2510,720)
    uv.uv_map = "Dania_Surface"
    link(uv.outputs[0],pattern.inputs[0])
    channels = _node("SeparateColor",-1970,790)
    link(pattern.outputs[0],channels.inputs[0])
    cut = _math('ADD',channels.outputs[0],channels.outputs[2],-1740,840)
    cut = _math('MULTIPLY',cut,.88,-1550,840)
    groove = _math('SUBTRACT',channels.outputs[1],cut,-1340,890)
    micro = _math('MULTIPLY',noise.outputs[0],.16,-1470,-285)
    height = _math('ADD',groove,micro,-1140,-230)
    bump = _node('Bump',-420,-330)
    bump.inputs['Strength'].default_value = .65
    bump.inputs['Distance'].default_value = .00036
    link(height,bump.inputs['Height'])
    link(bump.outputs[0],shader.inputs['Normal'])
    recess = _node("MixRGB",-950,670)
    if slot == base.DARK:
        link(shader.inputs[0].links[0].from_socket,recess.inputs[1])
    else:
        recess.inputs[1].default_value = shader.inputs[0].default_value
    recess.inputs[2].default_value = (.009,.012,.023,1)
    link(cut,recess.inputs[0])
    geo = _node("NewGeometry",-1980,145)
    wear = _math("MULTIPLY",geo.outputs["Pointiness"],noise.outputs[0],-1700,175)
    ramp = _node("MapRange",-1460,170)
    ramp.inputs[1].default_value = .367
    ramp.inputs[2].default_value = .437
    ramp.inputs[4].default_value = .17 if slot == base.DARK else .46
    link(wear,ramp.inputs[0])
    polish = _node("MixRGB",-625,675)
    link(_math("MAXIMUM",channels.outputs[1],ramp.outputs[0],-920,410),polish.inputs[0])
    link(recess.outputs[0],polish.inputs[1])
    polish.inputs[2].default_value = (.63,.71,.82,1)
    ao = _node("AmbientOcclusion",-630,940)
    ao.inputs["Distance"].default_value = .009
    ao.samples = 4
    shade = _node("MixRGB",-300,690)
    shade.blend_type = 'MULTIPLY'
    shade.inputs[0].default_value = .72
    link(polish.outputs[0],shade.inputs[1])
    link(ao.outputs[0],shade.inputs[2])
    link(shade.outputs[0],shader.inputs[0])


# =============================================================================
# 【第 3 层】读取初版并校验原网格。侧向投影仅用于表面遮罩。
# =============================================================================
def _shape(obj):
    return (tuple(v.co[:] for v in obj.data.vertices),
            tuple(p.vertices[:] for p in obj.data.polygons),
            tuple(p.material_index for p in obj.data.polygons))


def refine_dania():
    """输出独立精修版本，保留初版的网格、变换及材质槽。"""
    if not bpy.app.background:
        raise RuntimeError("Use Blender --background")
    bpy.ops.wm.open_mainfile(filepath=str(base.OUTPUT / "hero_rifle_dania_akm.blend"))
    objects = [bpy.data.objects[name] for name in base.MODULES]
    OUTPUT.mkdir(exist_ok=True)
    mask = _engraving()
    for i, mat in enumerate(objects[0].data.materials):
        _detail(mat,i,mask)
    for obj in objects:
        mesh = obj.data
        original = _shape(obj)
        layer = mesh.uv_layers.new(name="Dania_Surface", do_init=False)
        for poly in mesh.polygons:
            # 仅在外侧喷涂。镜筒内壁和嵌板背面不能重复投射刻线。
            if abs(poly.normal.y) < .78 or poly.normal.y * poly.center.y <= 0:
                continue
            if obj.name == "Grip" and abs(poly.center.y) < .018:
                continue
            for j in poly.loop_indices:
                x,_,z = mesh.vertices[mesh.loops[j].vertex_index].co
                layer.data[j].uv = ((x*1000+380)/1024,(z*1000+240)/512)
        assert all(layer.data[j].uv.length == 0 for p in mesh.polygons
                   if p.center.y*p.normal.y < 0 for j in p.loop_indices)
        assert _shape(obj) == original, obj.name
    base._validate(objects)
    print("Original positions, polygon indices and face slots unchanged")
    draft = '--draft' in sys.argv
    if not draft:
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces.active.shading.type = 'MATERIAL'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "hero_rifle_dania_detail.blend"))
        bpy.ops.export_scene.fbx(filepath=str(OUTPUT / "SM_HeroRifle.fbx"),object_types={'MESH'},
                                 axis_forward='-Y',axis_up='Z',apply_scale_options='FBX_SCALE_UNITS',
                                 bake_anim=False,use_triangles=True)
    base._render(bpy.context.scene,objects,draft,OUTPUT)


if __name__ == "__main__":
    refine_dania()
