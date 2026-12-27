"""按米制坐标清单拼装独立 Sector-01 和 Kit A 双层试跑区。

保存后对两张图运行 ResavePackages -BuildNavigationData，命令行模式需传
-ini:Engine:[/Script/NavigationSystem.NavigationSystemV1]:bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=False
避免异步加载锁等待编辑器 Tick。
"""
import json
from math import sin, cos
import sys
from pathlib import Path

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
from import_cyber_kit import ROOT, DEST, VO, FINISHES, _material
from import_v02_assets import _run_import_task, EAL
from cyber_surfaces import badlands_surface

MAPS = "/Game/ZeroStrafe/Maps/"
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVEL = ue.EditorLoadingAndSavingUtils
FLOOR, WALL, ARCH, COLUMN = "Floor_8x8", "Wall_8x6", "WallArch_8x6", "Pillar_1x6"
RAMP, RAIL, COVER = "Ramp_8x4x6", "Railing_4m", "Cover_Barrier_4m"
BRIDGE, TOWER = "Hero_SkyBridge_16m", "Hero_CoreTower"
SIGN, PAD = "Prop_HoloBillboard", "Prop_DataTerminal"
SHORT = (1,1,5.6/6)
SIDES = (-1,1)


# =============================================================================
# 【第 1 层】UE 装配与布光
# =============================================================================
def _spawn(cls, label, point, yaw=0, tags=(), pitch=0):
    pos = ue.Vector(*(100*v for v in point))
    rotation = ue.Rotator(roll=0, pitch=pitch, yaw=yaw)
    actor = ACTORS.spawn_actor_from_class(cls, pos, rotation)
    if not actor:
        raise RuntimeError(label)
    actor.set_actor_location_and_rotation(pos, rotation, False, True)
    actor.set_actor_label(label)
    if tags:
        actor.set_editor_property("tags", [ue.Name(t) for t in tags])
    return actor


def _mesh(key, x, y, z=0, yaw=0, scale=(1,1,1), tags=()):
    kit = "Dressing" if key.startswith("Detail_") else "KitB" if key.startswith(("Hero_", "Prop_")) else "KitA"
    mesh = ue.load_asset(f"{DEST}/{kit}/SM_Cyber_{key}")
    assert mesh, key
    actor = _spawn(ue.StaticMeshActor, f"{key}_{x}_{y}_{z}", (x,y,z), yaw, tags)
    comp = actor.static_mesh_component
    if tags:
        comp.set_mobility(ue.ComponentMobility.MOVABLE)
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name("NoCollision" if "Skyline" in key or key=="Detail_Helipad" else "BlockAll")
    actor.set_actor_scale3d(ue.Vector(*scale))
    return actor


def _replace_slot(actor, slot, material):
    comp = actor.static_mesh_component
    index = comp.get_material_index("M_Cyber_"+slot)
    replacement = ue.load_asset(f"{DEST}/Materials/{material}")
    assert index>=0 and replacement, (slot,material)
    comp.set_material(index,replacement)


def _fixture(x,y,z,mast,warm,aim=None):
    # 标高取路灯底面或吸顶灯的安装面，光源置于灯罩下方并跟随灯具。
    if mast:
        fixture = _mesh("Detail_Mast",x,y,z)
        bulb = (x+.91,y,z+5.24)
    else:
        fixture = _mesh("Detail_Lamp",x,y,z-.4)
        bulb = (x,y,z-.46)
    if mast and not warm:
        _replace_slot(fixture,"EmissiveAmber","M_Cyber_EmissiveCyan")
    if not mast and warm:
        _replace_slot(fixture,"EmissiveCyan","M_Cyber_EmissiveAmber")
    actor = _spawn(ue.SpotLight, f"Luminaire_{x}_{y}_{z}", bulb, aim or 0, pitch=-90 if aim is None else -38)
    lamp = actor.get_component_by_class(ue.SpotLightComponent)
    lamp.set_mobility(ue.ComponentMobility.MOVABLE)
    lamp.set_editor_property("cast_shadows", z>=6)
    lamp.set_editor_property("specular_scale", 0. if z>=12 else .45)
    lamp.set_editor_property("attenuation_radius", 1440. if mast else 1250.)
    lamp.set_editor_property("source_radius", 25.)
    lamp.set_editor_property("inner_cone_angle", 45. if aim is None else 30.)
    lamp.set_editor_property("outer_cone_angle", 74. if aim is None else 58.)
    lamp.set_light_color(ue.LinearColor(*((1,.34,.11,1) if warm else (.09,.65,1,1))))
    lamp.set_intensity(175. if max(abs(x),abs(y))>120 else 485. if mast else 205. if z<0 else 320.)
    keep = ue.AttachmentRule.KEEP_WORLD
    actor.attach_to_actor(fixture,"None",keep,keep,keep,False)
    assert actor.get_attach_parent_actor() == fixture


def _lighting(street, ceiling):
    sun = _spawn(ue.DirectionalLight, "Moon", (0,0,45), 38, pitch=-33)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_intensity(3.8)
    light.set_light_color(ue.LinearColor(.36,.56,1,1))
    _spawn(ue.SkyAtmosphere, "Atmosphere", (0,0,0))
    sky = _spawn(ue.SkyLight, "Blue hour", (0,0,20)).get_component_by_class(ue.SkyLightComponent)
    sky.set_mobility(ue.ComponentMobility.MOVABLE)
    sky.set_editor_property("real_time_capture", True)
    sky.set_intensity(.8)
    fog = _spawn(ue.ExponentialHeightFog, "Mist", (0,0,-2)).get_component_by_class(ue.ExponentialHeightFogComponent)
    fog.set_editor_property("fog_density", .038)
    fog.set_editor_property("fog_height_falloff", .105)
    fog.set_editor_property("fog_inscattering_luminance", ue.LinearColor(.07,.136,.28,1))
    fog.set_editor_property("volumetric_fog_scattering_distribution", .42)
    fog.set_editor_property("enable_volumetric_fog", True)
    for i, pos in enumerate(street):
        _fixture(*pos, True, i%3!=1)
    for i, pos in enumerate(ceiling):
        _fixture(*pos, False, i%4==2)
    post = _spawn(ue.PostProcessVolume, "Wet pavement", (0,0,1))
    post.set_editor_property("unbound", True)
    settings = post.get_editor_property("settings")
    for name, value in (("auto_exposure_min_brightness",0.), ("auto_exposure_max_brightness",2.),
                        ("bloom_intensity",.33), ("motion_blur_amount",0.)):
        settings.set_editor_property("override_"+name, True)
        settings.set_editor_property(name,value)
    post.set_editor_property("settings",settings)


def _save(world, name, size):
    bounds = _spawn(ue.NavMeshBoundsVolume, "Walkable", (0,0,4))
    half = bounds.get_actor_bounds(False)[1]
    print(f"CYBER bounds {half}")
    assert min(half.x,half.y,half.z)>0, "Empty NavMesh volume"
    bounds.set_actor_scale3d(ue.Vector(size*100/half.x, size*100/half.y, 14*100/half.z))
    if not LEVEL.save_map(world, MAPS+name):
        raise RuntimeError(name)
    print(f"CYBER saved {name}, actors={len(ACTORS.get_all_level_actors())}")


# =============================================================================
# 【第 2 层】可重复拼装的街区与交互点
# =============================================================================
def _tiles(rect, holes=()):
    x0,y0,x1,y1,z = rect
    assert (x1-x0)%8 == (y1-y0)%8 == 0
    for x in range(x0+4,x1,8):
        for y in range(y0+4,y1,8):
            if (x,y) not in holes:
                _mesh(FLOOR,x,y,z)


def _streets(plan):
    openings = plan["tunnel_openings"]
    _tiles(plan["ground"], {(x,y) for x,y,_ in openings})
    _tiles(plan["tunnel"])
    for x,y,angle in openings:
        # 高端下方是斜板背面，承重墙补齐 5.6 m 净高并给引导灯提供受光面。
        side = 1 if angle==0 else -1
        _mesh(WALL,x+4.25*side,y,-6,90,SHORT)
        _fixture(x+8*side,y,-.4,False,False,(angle+180)%360)
        for s in SIDES:
            _mesh(RAMP,x,y+s*2,-6,angle)
            for t in SIDES:
                _mesh(RAIL,x+s*2,y+t*4.1)
    for x in range(-116,120,8):
        for y in (-40.25,-23.75):
            _mesh(WALL,x if x!=-116 else -115,y,-6,scale=(.75,1,5.6/6) if x==-116 else SHORT)
    for y in (-36,-28):
        _mesh(WALL,119.75,y,-6,90,SHORT)
    # 风管止于西门内沿和东墙内表面，灯槽避开坡道洞口和返回门过梁。
    for x in range(-118,119,8):
        length = min(8,119.5-x)
        _mesh("Detail_Duct",x+length/2,-25.6,-1.2,scale=(length/8,1,1))
    for x in range(-102,115,24):
        if not 38<abs(x)<50:
            _fixture(x,-36,-.4,False,False,-90)
            _fixture(x,-28,-.4,False,True,90)
    for x in range(-110,118,12):
        if not 39<abs(x)<49:
            for y in (-28,-36):
                _mesh("Detail_Beam",x,y,-1.84,90)
        near_gate = abs(x+2-plan["shortcuts"]["Underpass"][0][0]) < 5.5
        _fixture(x+2,-30 if near_gate or 38<abs(x+2)<50 else -32,-.4,False,(x+110)//12%4==1)
    for s in SIDES:
        for t in SIDES:
            _mesh("Detail_Conduit",s*3,t*8.7)
            _mesh("Detail_Conduit",s*8.7,t*3,0,90)
    core = _mesh(TOWER,*plan["core"])
    for slot in ("TrimPanel","EmissiveCyan","EmissiveAmber"):
        _material(slot,*FINISHES[slot],core=True)
        _replace_slot(core,slot,"M_Core_"+slot)
    for name,(x,y,z,yaw) in plan["gates"].items():
        scale = SHORT if z < 0 else (1,1,1)
        _mesh("Hero_ExtensionGate",x,y,z,yaw,scale)
        shield = _mesh("Hero_LockScreen",x,y,z,yaw,scale,("Shield",name))
        if z==0:
            shield.set_actor_hidden_in_game(True)
            shield.set_actor_enable_collision(False)
            shield.static_mesh_component.set_visibility(False)
    for s in SIDES:
        for t in SIDES:
            for v in range(16,120,8):
                _mesh(WALL,v*t,s*119.75)
                _mesh(WALL,s*119.75,v*t,0,90)
            _mesh(WALL,118*t,s*119.75,scale=(.5,1,1))
            _mesh(WALL,s*119.75,117.75*t,0,90,(.4375,1,1))
            for i,v in enumerate(range(36,480,72)):
                h = .65+(i*13%7)*.18
                _mesh("Hero_Skyline_B",v*t,540*s,-18,scale=(1.5,1.2,h))
                _mesh("Hero_Skyline_A",544*s,v*t,-12,90,(1.6,1.5,h))
    for i,(x,y,height) in enumerate(plan["blocks"]):
        for h in range(height):
            for s in SIDES:
                for t in SIDES:
                    _mesh(WALL,x+s*4,y+t*7.75,6*h)
                    _mesh(WALL,x+s*7.75,y+t*3.75,6*h,90,(.9375,1,1))
        _tiles((x-8,y-8,x+8,y+8,height*6+.4))
        _mesh("Detail_Plant",x+(i%3-1)*3,y,height*6+.4,90*(i%4))
        sign = _mesh(SIGN,x,y+(-8.2 if y>0 else 8.2),height*6-5)
        _replace_slot(sign,"HoloScreen",f"MI_Cyber_Holo_{i%4+1}")
    for pos in plan["covers"]:
        _mesh(COVER,*pos)


def _rail_run(x,z,start,end,openings):
    # 护栏只在桥面和坡道宽度内断开，短于一节的余量按实际长度收口。
    for low,high in sorted(openings)+[(end,end)]:
        assert start<=low<=high<=end
        while start<low:
            length = min(4,low-start)
            _mesh(RAIL,x,start+length/2,z,90,(length/4,1,1))
            start += length
        start = high


def _elevated(plan):
    _mesh(BRIDGE,*plan["bridge"])
    for s in SIDES:
        for left,y0,right,y1,z in plan["wings"]:
            x0,x1 = sorted((s*left,s*right))
            _tiles((x0,y0,x1,y1,z))
            for x in range(x0+4,x1,8):
                for y in (y0+1,y1-1):
                    _mesh(COLUMN,x,y,z-6,scale=SHORT)
            for x in range(x0+2,x1,4):
                for y in (y0+.1,y1-.1):
                    _mesh(RAIL,x,y,z)
            inner = [(32,40)] + ([(26,30),(46,50)] if z==6 else [])
            _rail_run(s*(left-.1),z,y0,y1,inner)
            _rail_run(s*(right+.1),z,y0,y1,[(y-2,y+2) for _,y,h in plan["ramps"] if h+6==z])
        for x,y,z in plan["ramps"]:
            _mesh(RAMP,x*s,y,z,180 if s==1 else 0)
    for y in (32.8,39.2):
        for s in SIDES:
            _mesh("Detail_Beam",4*s,y,4.96)
            _mesh(COLUMN,7.2*s,y,scale=(1,1,4.96/6))
    for y in (28,48):
        for x in (-4,4):
            _mesh("Catwalk_8x4",x,y,6)
            _mesh("Detail_Beam",x,y,5.01)
    x,y,z = plan["summit"]
    paint = _mesh("Detail_Helipad",x,y,plan["bridge"][2]+6+.012)
    _replace_slot(paint,"TrimPanel","M_Cyber_EmissiveCyan")


def _label(text, pos, size, pitch=0, yaw=-90):
    actor = _spawn(ue.TextRenderActor, text, pos, yaw, pitch=pitch)
    comp = actor.get_component_by_class(ue.TextRenderComponent)
    comp.set_text(text)
    comp.set_world_size(size*100)
    comp.set_horizontal_alignment(ue.HorizTextAligment.EHTA_CENTER)
    comp.set_text_render_color(ue.Color(90,225,255,255))


def _encounters(plan):
    manager = _spawn(ue.load_class(None,"/Script/ZeroStrafe.ZeroStrafeHubManager"),"Sector 01",(0,0,0))
    voices = [ue.load_asset(VO+"/"+wav.stem) for wav in sorted((ROOT/"RawAssets/Audio/VO").glob("*.wav"))]
    assert len(voices)==50 and all(voices)
    manager.set_editor_property("voices", voices)

    def point(kind, zone, pos):
        _spawn(ue.TargetPoint, kind+"_"+zone, pos, tags=(kind,zone))

    for (x,y), kind in zip(plan["plots"], ("Supply","Range")):
        _mesh(PAD,x,y)
        _label("OVERCHARGE" if kind=="Supply" else "TIME TRIAL",(x,y,2.8),.62)
        point(kind, "Armory" if kind=="Supply" else "Trial",(x,y-1.6,1.05))
        for side in SIDES:
            _mesh(COVER,x+side*5,y-2,0,90)
        if kind=="Range":
            for dx in (-7,0,7):
                point("Spawn","Trial",(x+dx,y+13,1.05))
                _mesh(COVER,x+dx,y+16)
    for zone, (pad,*spawns) in plan["beacons"].items():
        x,y,z = pad
        _mesh(PAD,x,y,z)
        _label(zone.upper(), (x,y,z+2.7), .75)
        _label(zone.upper(), (x,y+.02,z+2.7), .75, yaw=90)
        point("Beacon",zone,(x,y-1.4,z+1.04))
        for sx,sy in spawns:
            point("Spawn",zone,(sx,sy,z+1.06))
    for i,(x,y,z) in enumerate(plan["supplies"]):
        _mesh(PAD,x,y,z)
        point("Supply",f"Cache_{i}",(x,y-1.4,z+1.04))
    for zone, ((x,y,z),dest) in plan["shortcuts"].items():
        _mesh(ARCH,x,y,z,scale=SHORT)
        _mesh("Hero_LockScreen",x,y,z,scale=(.25,1,.84),tags=("Return",zone))
        _label("RETURN", (x,y-.4,z+3.25), .48)
        point("Shortcut",zone,(x,y-1.5,z+1.04))
        point("Exit",zone,dest)
    point("Summit","Roof",plan["summit"])
    for pos in plan["roof_spawns"]:
        point("Spawn","Roof",pos)


def _badlands():
    # 中心地形沉到地下通道以下，四门外接平路，最外 25 米连续抬升为陡壁。
    def height(x,y):
        r,s = sorted((abs(x),abs(y)),reverse=True)
        if r<119:
            return -950 if s>14 or r<113 else -6
        shoulder = min(s,abs(r-390))
        fade = min(1,max(0,(shoulder-10)/24),max(0,(r-122)/18))
        fade *= min(1,max(0,abs(r-260)-25,s-30)/14)
        dunes = 255+180*sin(x*.039+y*.04)+170*cos(y*.084)+60*sin(x*.19-y*.11)
        ridge = .13*sin(.068*x+.043*y)+.1*cos(.11*y-.09*x)+.045*sin(.41*x+.32*y)
        wall = max(0,r-474+ridge*18)*1.53*(1+ridge)
        return fade*dunes+100*wall

    landscape = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
    material = badlands_surface(ROOT/"RawAssets/Environments/Textures_CC0")
    step = 100000/504
    land = landscape.create_landscape(ue.Vector(),ue.Rotator(),ue.Vector(step,step,32),
                                      ue.IntPoint(8,8),1,63,material)
    axis = [i*step*.01 for i in range(-252,253)]
    landscape.set_heightmap_data(land,"Layer",[height(x,y) for y in axis for x in axis])
    merged = landscape.get_heightmap_data(land,"")
    assert len(merged)==505**2 and min(merged)<-900 and max(merged)>3000
    print(f"CYBER terrain {len(merged)} vertices {min(merged)}..{max(merged)} cm")

    rubble = "Ind_Rub_Pile_Concrete_M_05"
    debris = ue.load_asset(f"/Game/Scene_UnfinishedBuilding/Assets/Megascans/3D_Assets/{rubble}/SM_{rubble}")
    assert debris
    # 用现有碎石堆沿沙丘生成岩簇，避开车道与补给点平地。
    for i in range(140):
        x,y = 466*sin(i*9.71),466*cos(i*4.17)
        if max(abs(x),abs(y))<153 or min(abs(x),abs(y),abs(max(abs(x),abs(y))-390))<36:
            continue
        scale = 1.6+1.2*sin(i*3.82)
        pile = _spawn(ue.StaticMeshActor,f"Rock_{i}",(x,y,height(x,y)*.01-.24*scale),i*47)
        pile.static_mesh_component.set_static_mesh(debris)
        pile.static_mesh_component.set_collision_profile_name("BlockAll")
        pile.set_actor_scale3d(ue.Vector(scale,scale,scale*(1.45+.6*cos(i))))
    for i,(a,b) in enumerate(((1,0),(0,1),(-1,0),(0,-1))):
        def pos(u,v,z=0):
            return (a*u-b*v,b*u+a*v,z)

        for j,d in enumerate((185,260,340,390)):
            _spawn(ue.TargetPoint,f"Road_{i}_{j}",pos(d,0,1.05),90*i,("Patrol",f"P{i}_{j}"))
        for j,d in enumerate((-300,-200,-100,100,200,300)):
            _spawn(ue.TargetPoint,f"Ring_{i}_{j}",pos(390,d,1.05),90*i+90,("Patrol",f"R{i}_{j}"))
        _mesh(PAD,*pos(260,13),90*i)
        _label("SUPPLY",pos(260,13,2.8),.66,yaw=90*i-90)
        _spawn(ue.TargetPoint,f"Depot_{i}",pos(260,11.4,1.05),tags=("Supply",f"Depot_{i}"))
        _fixture(*pos(265,10),True,True)
        for dx in (-11,11):
            _mesh(WALL,*pos(260+dx,19),90*i+90,scale=(1,1,.7))
            _mesh(WALL,*pos(260+dx*.65,23),90*i,scale=(1,1,.55))
            pile = _spawn(ue.StaticMeshActor,"Rubble",pos(260+dx,13,-.12),90*i+dx)
            pile.static_mesh_component.set_static_mesh(debris)
            pile.static_mesh_component.set_collision_profile_name("BlockAll")
            pile.set_actor_scale3d(ue.Vector(2,2,2))
        for key,u,v,yaw in (("RoadBlock_4m",254,9,0),("RoadSign_Cyber",241,9,90),
                            ("SolarTower",268,25,0),("WreckFrame",274,10,15),("OutpostCanopy",260,19,0)):
            path = "/Game/ZeroStrafe/Badlands/Kit/SM_Badlands_"+key
            if EAL.does_asset_exist(path):
                obj = _spawn(ue.StaticMeshActor,key,pos(u,v),90*i+yaw)
                obj.static_mesh_component.set_static_mesh(ue.load_asset(path))
                obj.static_mesh_component.set_collision_profile_name("BlockAll")
            elif key=="RoadBlock_4m":
                _mesh(COVER,*pos(u,v),90*i)
            elif key=="SolarTower":
                _mesh(COLUMN,*pos(u,v),scale=(1,1,2))
            elif key=="OutpostCanopy":
                for dx in (-3,3):
                    for dy in (-3,3):
                        _mesh(COLUMN,*pos(u+dx,v+dy),scale=SHORT)
                _mesh(FLOOR,*pos(u,v,6))


def _test_block():
    world = LEVEL.new_blank_map(False)
    _tiles((-16,-8,16,8,0))
    for s in SIDES:
        _mesh(FLOOR,s*12,4,6)
        _mesh("Catwalk_8x4",s*4,4,6)
        for t in SIDES:
            _mesh(COLUMN,s*12+t*3,1,0,scale=SHORT)
        _mesh(WALL,s*12,7.75,0,scale=SHORT)
        _mesh(ARCH,s*12,7.7,6)
        _mesh(RAIL,-12+s*2,.1,6)
        _mesh(RAIL,12+s*2,-7.9,6)
        _mesh("Detail_Beam",s*4,2.5,5.01)
        _mesh("Detail_Beam",s*4,5.5,5.01)
    _rail_run(7.9,6,-8,8,[(-6,-2),(2,6)])
    _rail_run(-7.9,6,0,8,[(2,6)])
    _rail_run(16.1,6,-8,8,[])
    _rail_run(-16.1,6,0,8,[])
    _mesh(FLOOR,12,-4,6)
    _mesh(RAMP,4,-4)
    for x in (9,15):
        _mesh(COLUMN,x,-7,0,scale=SHORT)
    _mesh(COVER,-10,-6)
    _spawn(ue.PlayerStart,"Start",(-12,-4,1.05))
    _lighting([(12,6,6)],[])
    _save(world,"Lvl_CyberKit_Test",18)


# =============================================================================
# 【第 3 层】命令行入口
# =============================================================================
def build_maps():
    """仅生成两张专用地图，不改工程默认地图。"""
    plan = json.loads((ROOT/"RawAssets/Data/cyber_hub_s01.json").read_text(encoding="utf-8"))
    assert plan["units"] == "m"
    for wav in (ROOT/"RawAssets/Audio/Export").glob("sfx_zombie_*.wav"):
        if not EAL.does_asset_exist("/Game/ZeroStrafe/Audio/"+wav.stem):
            assert _run_import_task(str(wav),"/Game/ZeroStrafe/Audio",wav.stem,replace=False)
    _test_block()
    world = LEVEL.new_blank_map(False)
    _badlands()
    _streets(plan)
    _elevated(plan)
    _encounters(plan)
    _spawn(ue.PlayerStart,"Start",plan["start"])
    _lighting(plan["streetlights"],plan["ceiling_lights"])
    _save(world,"Lvl_CyberHub_S01",500)


if __name__ == "__main__":
    build_maps()
