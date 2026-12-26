"""在 UE Editor Python 中新建独立白模战区。已有地图或未保存的工作区不会被覆盖。"""
import math

LEVEL = "/Game/ZeroStrafe/Maps/Lvl_MVPArena"
GROUPS = {
    "SG_NorthGate": (180, [(4200, y, 100) for y in (-800, 0, 800)]),
    "SG_EastGasStation": (-90, [(x, 3600, 100) for x in (-2000, -1400, -800)]),
    "SG_WestOverpass": (45, [(-2200, y, 100) for y in (-3800, -3000)]),
    "SG_HighBridge": (90, [(0, -3200, 520)]),
    "SG_BossPlaza": (180, [(2800, y, 180) for y in (-450, 450)]),
}
BARRELS = [(-2600, -1900), (0, -1100), (100, 1250), (-350, 3100),
           (1750, -1000), (1750, 1000), (3850, -900), (3850, 900)]
COVER = [
    ("C_South_M", -2500, -200, 500, 120, 135, 10),
    ("C_South_E", -2400, 1800, 480, 210, 175, -35),
    ("C_Mid_W", -1200, -1600, 600, 240, 260, 20),
    ("C_Mid_E", -1100, 1700, 450, 150, 130, -15),
    ("C_North_L", 1500, -1400, 400, 180, 240, -25),
    ("C_North_R", 1500, 1400, 460, 195, 155, 40),
    ("LM_CentralPlaza", 0, 0, 1400, 1200, 280, 30),
    ("LM_BossPlaza", 2800, 0, 2000, 3200, 50, 0),
]


def _blocks():
    yield "Floor", (0, 0, -25), (10000, 10000, 50), 0, 0
    for side in (-1, 1):
        yield f"Wall_X{side}", (5050 * side, 0, 500), (100, 10200, 1000), 0, 0
        yield f"Wall_Y{side}", (0, 5050 * side, 500), (10000, 100, 1000), 0, 0
    for name, x, y, length, width, height, yaw in COVER:
        yield name, (x, y, height / 2), (length, width, height), yaw, 0
    yield "PlazaStep", (2800, 0, 12.5), (2130, 3330, 25), 0, 0
    yield "LM_GasStation", (0, 3400, 525), (2400, 1600, 50), -90, 0
    for x in (-650, 650):
        for y in (2350, 4450):
            yield f"Gas_{x}_{y}", (x, y, 250), (90, 90, 500), 0, 0

    # 桥两端的中间 600 cm 留给斜坡。以斜坡上表面中点定位，再补偿板厚。
    yield "LM_BrokenOverpass", (0, -3200, 390), (3300, 1200, 60), 0, 0
    angle = math.atan2(420, 900)
    for side in (-1, 1):
        for y in (-3650, -2750):
            yield f"Deck_{side}_{y}", (1725 * side, y, 390), (150, 300, 60), 0, 0
            yield f"Pier_{side}_{y}", (1200 * side, y, 180), (225, 200, 360), 0, 0
        center = (side * (2100 - 15 * math.sin(angle)), -3200, 210 - 15 * math.cos(angle))
        yield ("Ramp_N" if side > 0 else "Ramp_W"), center, (math.hypot(900, 420), 600, 30), (
            180 if side > 0 else 0), math.degrees(angle)


def setup_mvp_arena():
    """生成并保存关卡。沿用工程默认 ThirdPerson GameMode 和输入资产。"""
    import unreal as ue

    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    if ue.EditorAssetLibrary.does_asset_exist(LEVEL):
        raise FileExistsError(LEVEL)
    if ue.EditorLoadingAndSavingUtils.get_dirty_map_packages() or ue.EditorLoadingAndSavingUtils.get_dirty_content_packages():
        raise RuntimeError("Save pending editor changes before creating the arena")
    manager = ue.load_class(None, "/Script/ZeroStrafe.ZeroStrafeWaveManager")
    barrel = ue.load_class(None, "/Script/ZeroStrafe.ZeroStrafeExplosiveBarrel")
    cube = ue.load_asset("/Engine/BasicShapes/Cube.Cube")
    if not (manager and barrel and cube):
        raise RuntimeError("Build ZeroStrafeEditor and verify BasicShapes first")

    def spawn(cls, name, pos, yaw=0, pitch=0, tag=None):
        location = ue.Vector(*pos)
        rotation = ue.Rotator(roll=0, pitch=pitch, yaw=yaw)
        actor = actors.spawn_actor_from_class(cls, location, rotation)
        if not actor:
            raise RuntimeError(f"Spawn failed: {name}")
        actor.set_actor_label(name)
        actor.set_actor_location_and_rotation(location, rotation, False, True)
        if tag:
            actor.set_editor_property("tags", [ue.Name(tag)])
        return actor

    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if not world:
        raise RuntimeError(f"Cannot create {LEVEL}")
    for name, pos, size, yaw, pitch in _blocks():
        block = spawn(ue.StaticMeshActor, name, pos, yaw, pitch)
        mesh = block.static_mesh_component
        mesh.set_static_mesh(cube)
        mesh.set_collision_profile_name("BlockAll")
        block.set_actor_scale3d(ue.Vector(*(v / 100 for v in size)))
    spawn(ue.PlayerStart, "P_Spawn", (-3800, 0, 100))
    for tag, (yaw, points) in GROUPS.items():
        for index, pos in enumerate(points):
            spawn(ue.TargetPoint, f"{tag}_{index}", pos, yaw, tag=tag)
    for index, (x, y) in enumerate(BARRELS, 1):
        drum = spawn(barrel, f"B{index}", (x, y, 60))
        drum.set_actor_scale3d(ue.Vector(.8, .8, 1.2))
    spawn(manager, "WaveManager", (0, 0, 0))
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 2000), 38, -38)
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_intensity(6)
    spawn(ue.SkyAtmosphere, "Sky", (0, 0, 0))
    sky = spawn(ue.SkyLight, "Fill", (0, 0, 1200))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_editor_property("real_time_capture", True)
    if not ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL):
        raise RuntimeError(f"Cannot save {LEVEL}")
    ue.log(f"ZeroStrafe arena saved: {LEVEL} | 5 groups, 11 points, 8 barrels")


if __name__ == "__main__":
    setup_mvp_arena()
