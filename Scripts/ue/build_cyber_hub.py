"""按米制坐标清单拼装独立 Sector-01 和 Kit A 双层试跑区。

保存后对两张图运行 ResavePackages -BuildNavigationData，命令行模式需传
-ini:Engine:[/Script/NavigationSystem.NavigationSystemV1]:bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=False
避免异步加载锁等待编辑器 Tick。
"""
import json
import sys
from pathlib import Path

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
from import_cyber_kit import ROOT, DEST, VO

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
    kit = "KitB" if key.startswith(("Hero_", "Prop_")) else "KitA"
    mesh = ue.load_asset(f"{DEST}/{kit}/SM_Cyber_{key}")
    assert mesh, key
    actor = _spawn(ue.StaticMeshActor, f"{key}_{x}_{y}_{z}", (x,y,z), yaw, tags)
    comp = actor.static_mesh_component
    if tags:
        comp.set_mobility(ue.ComponentMobility.MOVABLE)
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name("NoCollision" if "Skyline" in key else "BlockAll")
    actor.set_actor_scale3d(ue.Vector(*scale))
    return actor


def _lighting(points):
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
    fog.set_editor_property("fog_density", .014)
    fog.set_editor_property("enable_volumetric_fog", True)
    for i, point in enumerate(points):
        lamp = _spawn(ue.PointLight, f"Neon_{i}", point).get_component_by_class(ue.PointLightComponent)
        lamp.set_mobility(ue.ComponentMobility.MOVABLE)
        lamp.set_editor_property("cast_shadows", False)
        lamp.set_editor_property("attenuation_radius", 1400.)
        lamp.set_light_color(ue.LinearColor(*((1,.18,.04,1) if i%2 else (.02,.58,1,1))))
        lamp.set_intensity(220. if point[2]<0 else 460. if point[2]>=9 else 790.)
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
        for s in SIDES:
            _mesh(RAMP,x,y+s*2,-6,angle)
            for t in SIDES:
                _mesh(RAIL,x+s*2,y+t*4.1)
    for x in range(-116,120,8):
        for y in (-40.25,-23.75):
            _mesh(WALL,x if x!=-116 else -115,y,-6,scale=(.75,1,5.6/6) if x==-116 else SHORT)
    for y in (-36,-28):
        _mesh(WALL,119.75,y,-6,90,SHORT)
    for x in range(-108,120,24):
        plan["lights"].append([x,-32,-1.4])
    _mesh(TOWER,*plan["core"])
    for name,(x,y,z,yaw) in plan["gates"].items():
        scale = SHORT if z < 0 else (1,1,1)
        _mesh("Hero_ExtensionGate",x,y,z,yaw,scale)
        _mesh("Hero_LockScreen",x,y,z,yaw,scale,("Shield",name))
    for s in SIDES:
        for t in SIDES:
            for v in range(16,120,8):
                _mesh(WALL,v*t,s*119.75)
                _mesh(WALL,s*119.75,v*t,0,90)
            _mesh(WALL,118*t,s*119.75,scale=(.5,1,1))
            _mesh(WALL,s*119.75,117.75*t,0,90,(.4375,1,1))
            for i,v in enumerate(range(12,144,24)):
                h = (.69,1.24,.88,1.56,.73,1.05)[i]
                distance = s*(152+(i*19)%38)
                _mesh("Hero_Skyline_A",v*t,distance,-10,scale=(1,1,h))
                _mesh("Hero_Skyline_B",distance,v*t,-12,90,(1,1,1.88-h*.78))
            for i,v in enumerate(range(16,208,32)):
                h = (.86,1.66,1.15,1.92,1.38,1.04)[i]
                _mesh("Hero_Skyline_B",v*t,214*s,-18,scale=(1.5,1.2,h))
                _mesh("Hero_Skyline_A",224*s,v*t,-12,90,(1.6,1.5,h))
    for x,y,height in plan["blocks"]:
        for h in range(height):
            for s in SIDES:
                for t in SIDES:
                    _mesh(WALL,x+s*4,y+t*7.75,6*h)
                    _mesh(WALL,x+s*7.75,y+t*3.75,6*h,90,(.9375,1,1))
        _tiles((x-8,y-8,x+8,y+8,height*6+.4))
        _mesh(SIGN,x,y+(-8.2 if y>0 else 8.2),height*6-5)
    for x,y in plan["plots"]:
        for s in SIDES:
            _mesh(PAD,x+s*8,y+8)
    for pos in plan["covers"]:
        _mesh(COVER,*pos)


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
            for y in range(y0+2,y1,4):
                if not 32 < y < 40 and not (z==6 and y in (26,30,46,50)):
                    _mesh(RAIL,s*(left-.1),y,z,90)
                if all(abs(y-r[1])>2 for r in plan["ramps"] if r[2]==z-6):
                    _mesh(RAIL,s*(right+.1),y,z,90)
        for x,y,z in plan["ramps"]:
            _mesh(RAMP,x*s,y,z,180 if s==1 else 0)
    # 高空通道南侧的两条检修天桥。
    for y in (28,48):
        for x in (-4,4):
            _mesh("Catwalk_8x4",x,y,6)
    x,y,z = plan["summit"]
    _label("H", (x+3.5,y,z-1.01), 7., 90)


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
    _mesh(FLOOR,12,-4,6)
    _mesh(RAMP,4,-4)
    for x in (9,15):
        _mesh(COLUMN,x,-7,0,scale=SHORT)
    _mesh(COVER,-10,-6)
    _spawn(ue.PlayerStart,"Start",(-12,-4,1.05))
    _lighting([(0,4,4),(8,-4,9)])
    _save(world,"Lvl_CyberKit_Test",18)


# =============================================================================
# 【第 3 层】命令行入口
# =============================================================================
def build_maps():
    """仅生成两张专用地图，不改工程默认地图。"""
    plan = json.loads((ROOT/"RawAssets/Data/cyber_hub_s01.json").read_text(encoding="utf-8"))
    assert plan["units"] == "m"
    _test_block()
    world = LEVEL.new_blank_map(False)
    _streets(plan)
    _elevated(plan)
    _encounters(plan)
    _spawn(ue.PlayerStart,"Start",plan["start"])
    _lighting(plan["lights"])
    _save(world,"Lvl_CyberHub_S01",121)


if __name__ == "__main__":
    build_maps()
