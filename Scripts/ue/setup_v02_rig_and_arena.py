"""UE 5.9 Editor Python: Configure IKRig/Retargeter, Lily WeaponSocket, and skin Lvl_MVPArena.

Reads RawAssets/Data/v02_arena_skinning.json as single source of truth.
Keeps original graybox BlockAll colliders hidden-in-game for guaranteed collision parity
with ZeroStrafe.Arena.Playthrough, while layering real Scene_UnfinishedBuilding visuals,
30 decorative props/decals, and golden-dusk Lumen/Fog/PPV lighting.
"""

import json
import math
import os
import unreal as ue

REPO_ROOT = r"O:\VS Code Community\project\Zero-Strafe"
SKIN_JSON = os.path.join(REPO_ROOT, "RawAssets", "Data", "v02_arena_skinning.json")
LEVEL_PATH = "/Game/ZeroStrafe/Maps/Lvl_MVPArena"
V02_TAG = "V02Skin"

ASSET_TOOLS = ue.AssetToolsHelpers.get_asset_tools()
EAL = ue.EditorAssetLibrary
EAS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def ensure_dir(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def _find_bone_name(sk_mesh, candidates):
    ref_skel = sk_mesh.get_editor_property("skeleton")
    if not ref_skel:
        return None
    # Query bone names via IKRig helper or pose evaluation fallback
    try:
        names = [str(n) for n in ue.AnimationLibrary.get_bone_names(sk_mesh)] if hasattr(ue.AnimationLibrary, "get_bone_names") else []
    except Exception:
        names = []
    if not names:
        try:
            comp = ue.SkeletalMeshComponent()
            comp.set_skeletal_mesh_asset(sk_mesh)
            names = [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
        except Exception:
            names = []
    for c in candidates:
        if c in names:
            return c
    for n in names:
        for c in candidates:
            if c.lower() in n.lower():
                return n
    return None


def _create_or_load_ikrig(pkg_dir, name, sk_mesh):
    full = f"{pkg_dir}/{name}"
    if EAL.does_asset_exist(full):
        rig = ue.load_asset(full)
    else:
        ensure_dir(pkg_dir)
        factory = ue.IKRigDefinitionFactory()
        rig = ASSET_TOOLS.create_asset(name, pkg_dir, ue.IKRigDefinition, factory)
    ctrl = ue.IKRigController.get_controller(rig)
    ctrl.set_skeletal_mesh(sk_mesh)
    return rig, ctrl


def _bone_variants(name):
    out = [name]
    for v in (
        name.replace(".", "_"),
        name.replace(":", "_"),
        name.replace("mixamorig:", ""),
        name.replace("mixamorig:", "mixamorig_"),
    ):
        if v not in out:
            out.append(v)
    return out


def _safe_add_chain(ctrl, chain_name, start_bone, end_bone):
    try:
        existing = [str(c.chain_name) for c in ctrl.get_retarget_chains()]
        if chain_name in existing:
            return True
    except Exception:
        pass
    for s in _bone_variants(start_bone):
        for e in _bone_variants(end_bone):
            try:
                ok = ctrl.add_retarget_chain(chain_name, s, e, "")
                if ok:
                    print(f"[ikrig] chain {chain_name}: {s} -> {e} (ok={ok})")
                    return True
            except Exception:
                continue
    print(f"[ikrig] chain {chain_name} failed ({start_bone}->{end_bone})")
    return False


def _safe_set_root(ctrl, root_bone):
    for r in _bone_variants(root_bone):
        try:
            if ctrl.set_retarget_root(r):
                print(f"[ikrig] root set: {r}")
                return True
        except Exception:
            continue
    print(f"[ikrig] root failed: {root_bone}")
    return False


def fix_lily_material_textures():
    """Bind exact PMX->UE texture assets to all 34 MI_Lily_* instances and fix eye_hi2."""
    mel = ue.MaterialEditingLibrary
    lily_dir = "/Game/ZeroStrafe/Characters/Lily"
    mi_dir = "/Game/ZeroStrafe/Materials/Lily"
    # Build lookup of imported Texture2D assets by lower-case asset name
    tex_map = {}
    for p in EAL.list_assets(lily_dir, recursive=False):
        obj = ue.load_asset(p)
        if isinstance(obj, ue.Texture2D):
            tex_map[obj.get_name().lower()] = obj
    print(f"[lily-tex] found {len(tex_map)} textures in {lily_dir}")

    slot_tex_pairs = [
        (0, "T_R2T1LiliMd10011Eye_D_noalpha"),
        (1, "T_R2T1LiliMd10011Eye_D_noalpha"),
        (2, "hi li"),
        (3, "T_R2T1LiliMd10011Eye_D_noalpha"),
        (4, "T_R2T1LiliMd10011Face_D_noalpha"),
        (5, "T_R2T1LiliMd10011Face_D_noalpha"),
        (6, "T_R2T1LiliMd10011Face_D_noalpha"),
        (7, "T_R2T1LiliMd10011Face_D_noalpha"),
        (8, "T_R2T1LiliMd10011Face_D_noalpha"),
        (9, "T_R2T1LiliMd10011Face_D_noalpha"),
        (10, "T_S_NH_FemaleMS_009_Down_D_noalpha"),
        (11, "T_R2T1LiliMd10011Cloth_D_noalpha"),
        (12, "T_R2T1LiliMd10011Cloth_D_noalpha"),
        (13, "T_R2T1LiliMd10011Cloth_D_noalpha"),
        (14, "T_R2T1LiliMd10011Cloth_D_noalpha"),
        (15, "T_R2T1LiliMd10011Down_D_noalpha"),
        (16, "xing 5"),
        (17, "T_R2T1LiliMd10011Up_D_noalpha"),
        (18, "T_R2T1LiliMd10011Up_D_noalpha"),
        (19, "T_R2T1LiliMd10011Up_D_noalpha"),
        (20, "T_R2T1LiliMd10011Up_D_noalpha"),
        (21, "T_S_NH_FemaleMS_009_Bangs_D_noalpha2"),
        (22, "T_S_NH_FemaleMS_009_Bangs_D_hi"),
        (23, "T_S_NH_FemaleMS_009_Hair_D_hi"),
        (24, "T_S_NH_FemaleMS_009_Hair_D_hihi"),
        (25, "T_ELiliPingziMd10011Jinshu_D_noalpha"),
        (26, "yeti"),
        (27, "yeti"),
        (28, "T_ELiliPingziMd10011Boli_D"),
        (29, "T_R2T1LiliMd10011Alpha_D2"),
        (30, "eye set emo"),
        (31, "cheek_00"),
        (32, "emo43"),
        (33, "emo43"),
    ]
    unlit_trans = ue.load_asset("/Game/ZeroStrafe/Materials/Master/M_Anime_Unlit_Trans")
    mi_assets = {}
    for p in EAL.list_assets(mi_dir, recursive=False):
        obj = ue.load_asset(p)
        if isinstance(obj, ue.MaterialInstanceConstant):
            mi_assets[obj.get_name()] = obj

    bound = 0
    for idx, tex_raw in slot_tex_pairs:
        prefix = f"MI_Lily_{idx:02d}"
        mi = next((v for k, v in mi_assets.items() if k == prefix or k.startswith(prefix + "_")), None)
        if not mi:
            print(f"[lily-tex] missing MI for slot {idx}")
            continue
        if idx == 2 and unlit_trans:
            mel.set_material_instance_parent(mi, unlit_trans)
            mel.set_material_instance_scalar_parameter_value(mi, "EmissiveBoost", 1.6)
            mel.set_material_instance_scalar_parameter_value(mi, "OpacityMultiplier", 1.0)
        key = tex_raw.replace(" ", "_").lower()
        tex = tex_map.get(key) or tex_map.get(tex_raw.lower())
        if tex:
            mel.set_material_instance_texture_parameter_value(mi, "BaseColorTex", tex)
            bound += 1
        else:
            print(f"[lily-tex] slot {idx} texture not found: {tex_raw}")
        mel.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
    print(f"[lily-tex] bound {bound}/34 material instance textures (eye_hi2 fixed to Unlit Translucent)")


def setup_ikrigs_and_retargeters():
    rig_dir = "/Game/ZeroStrafe/Characters/Rigs"
    manny = ue.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple")
    lily = ue.load_asset("/Game/ZeroStrafe/Characters/Lily/SK_Lily.SK_Lily")
    mixamo = ue.load_asset("/Game/ZeroStrafe/Characters/Mixamo/SKM_Mixamo_RifleIdle.SKM_Mixamo_RifleIdle")

    if not isinstance(manny, ue.SkeletalMesh):
        print("[ikrig] WARNING: SKM_Manny_Simple missing")
        return

    # 1) Manny IKRig
    rig_manny, c_manny = _create_or_load_ikrig(rig_dir, "IKRig_Manny", manny)
    try:
        c_manny.set_retarget_root("pelvis")
    except Exception as exc:
        print(f"[ikrig] manny root failed: {exc}")
    for cname, s, e in (
        ("Spine", "spine_01", "spine_05"),
        ("Head", "neck_01", "head"),
        ("LeftClavicle", "clavicle_l", "clavicle_l"),
        ("RightClavicle", "clavicle_r", "clavicle_r"),
        ("LeftArm", "upperarm_l", "hand_l"),
        ("RightArm", "upperarm_r", "hand_r"),
        ("LeftLeg", "thigh_l", "ball_l"),
        ("RightLeg", "thigh_r", "ball_r"),
    ):
        _safe_add_chain(c_manny, cname, s, e)
    EAL.save_loaded_asset(rig_manny)

    # 2) Lily IKRig: 腰 is the Lowest Common Ancestor of BOTH 上半身 and 下半身
    # (下半身 and 上半身 are siblings under 腰; using 下半身 caused legs to detach 3m above head).
    rig_lily = None
    if isinstance(lily, ue.SkeletalMesh):
        rig_lily, c_lily = _create_or_load_ikrig(rig_dir, "IKRig_Lily", lily)
        try:
            c_lily.set_retarget_root("腰")
            print("[ikrig] lily root set: 腰")
        except Exception as exc:
            print(f"[ikrig] lily root failed: {exc}")
        for cname, s, e in (
            ("Spine", "上半身", "上半身1"),
            ("Head", "首", "頭"),
            ("LeftClavicle", "肩.L", "肩.L"),
            ("RightClavicle", "肩.R", "肩.R"),
            ("LeftArm", "腕.L", "手首.L"),
            ("RightArm", "腕.R", "手首.R"),
            ("LeftLeg", "足D.L", "足先EX.L"),
            ("RightLeg", "足D.R", "足先EX.R"),
        ):
            _safe_add_chain(c_lily, cname, s, e)
        EAL.save_loaded_asset(rig_lily)
        # Ensure WeaponSocket on Lily Skeleton
        setup_lily_weapon_socket(lily)
    else:
        print("[ikrig] WARNING: SK_Lily missing; skipped IKRig_Lily")

    # 3) Mixamo IKRig
    rig_mix = None
    if isinstance(mixamo, ue.SkeletalMesh):
        rig_mix, c_mix = _create_or_load_ikrig(rig_dir, "IKRig_Mixamo", mixamo)
        _safe_set_root(c_mix, "mixamorig:Hips")
        for cname, s, e in (
            ("Spine", "mixamorig:Spine", "mixamorig:Spine2"),
            ("Head", "mixamorig:Neck", "mixamorig:Head"),
            ("LeftClavicle", "mixamorig:LeftShoulder", "mixamorig:LeftShoulder"),
            ("RightClavicle", "mixamorig:RightShoulder", "mixamorig:RightShoulder"),
            ("LeftArm", "mixamorig:LeftArm", "mixamorig:LeftHand"),
            ("RightArm", "mixamorig:RightArm", "mixamorig:RightHand"),
            ("LeftLeg", "mixamorig:LeftUpLeg", "mixamorig:LeftToeBase"),
            ("RightLeg", "mixamorig:RightUpLeg", "mixamorig:RightToeBase"),
        ):
            _safe_add_chain(c_mix, cname, s, e)
        EAL.save_loaded_asset(rig_mix)
    else:
        print("[ikrig] WARNING: SKM_Mixamo_RifleIdle missing; skipped IKRig_Mixamo")

    # 4) Retargeters
    for rname, src_rig, dst_rig in (
        ("RTG_MannyToLily", rig_manny, rig_lily),
        ("RTG_MixamoToManny", rig_mix, rig_manny),
    ):
        if not (src_rig and dst_rig):
            continue
        full = f"{rig_dir}/{rname}"
        if EAL.does_asset_exist(full):
            rtg = ue.load_asset(full)
        else:
            factory = ue.IKRetargetFactory()
            rtg = ASSET_TOOLS.create_asset(rname, rig_dir, ue.IKRetargeter, factory)
        try:
            rc = ue.IKRetargeterController.get_controller(rtg)
            rc.set_ik_rig(ue.RetargetSourceOrTarget.SOURCE, src_rig)
            rc.set_ik_rig(ue.RetargetSourceOrTarget.TARGET, dst_rig)
            # Clear stale ops before adding defaults to prevent duplicate PelvisMotion/FKChains stacking
            if hasattr(rc, "remove_all_ops"):
                rc.remove_all_ops()
            elif hasattr(rc, "get_num_retarget_ops") and hasattr(rc, "remove_retarget_op"):
                while rc.get_num_retarget_ops() > 0:
                    rc.remove_retarget_op(0)
            if hasattr(rc, "add_default_ops"):
                rc.add_default_ops()
            rc.auto_map_chains(ue.AutoMapChainType.EXACT, True)
            op_cnt = rc.get_num_retarget_ops() if hasattr(rc, "get_num_retarget_ops") else -1
            print(f"[rtg] configured {rname} (ops={op_cnt})")
        except Exception as exc:
            print(f"[rtg] {rname} config note: {exc}")
        EAL.save_loaded_asset(rtg)


def setup_lily_weapon_socket(lily_sk):
    skel = lily_sk.get_editor_property("skeleton")
    if not skel:
        return
    try:
        if skel.find_socket("WeaponSocket"):
            print("[socket] WeaponSocket already exists on Lily Skeleton")
            return
    except Exception:
        pass
    bone_name = "手首_R"
    try:
        sock = ue.SkeletalMeshSocket(outer=skel)
        sock.set_editor_property("socket_name", ue.Name("WeaponSocket"))
        sock.set_editor_property("bone_name", ue.Name(bone_name))
        sock.set_editor_property("relative_location", ue.Vector(4.0, 2.0, 0.0))
        sock.set_editor_property("relative_rotation", ue.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        skel.add_socket(sock) if hasattr(skel, "add_socket") else None
        EAL.save_loaded_asset(skel)
        print(f"[socket] attempted WeaponSocket creation on bone={bone_name}")
    except Exception as exc:
        print(f"[socket] NOTE: add WeaponSocket in Skeleton Editor on bone '{bone_name}' ({exc})")


def create_empty_abp_lily():
    abp_dir = "/Game/ZeroStrafe/Characters/Lily"
    abp_name = "ABP_Lily"
    full = f"{abp_dir}/{abp_name}"
    if EAL.does_asset_exist(full):
        print(f"[abp] {full} already exists")
        return
    lily = ue.load_asset("/Game/ZeroStrafe/Characters/Lily/SK_Lily.SK_Lily")
    if not isinstance(lily, ue.SkeletalMesh):
        return
    skel = lily.get_editor_property("skeleton")
    factory = ue.AnimBlueprintFactory()
    try:
        factory.set_editor_property("target_skeleton", skel)
    except Exception as exc:
        print(f"[abp] target_skeleton note: {exc}")
    abp = ASSET_TOOLS.create_asset(abp_name, abp_dir, ue.AnimBlueprint, factory)
    if abp:
        EAL.save_loaded_asset(abp)
        print(f"[abp] created shell {full} (wire LayeredBlendPerBone + KawaiiPhysics nodes in Editor)")


def _spawn_visual_mesh(mesh_asset, label, pos, rot, scale, material_override=None):
    actor = EAS.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(*pos), ue.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    if not actor:
        return None
    actor.set_actor_label(label)
    actor.set_editor_property("tags", [ue.Name(V02_TAG)])
    actor.set_actor_scale3d(ue.Vector(*scale))
    smc = actor.static_mesh_component
    smc.set_static_mesh(mesh_asset)
    if material_override is not None:
        smc.set_material(0, material_override)
    smc.set_collision_profile_name("NoCollision")
    smc.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    return actor


def _fit_visual_over_box(mesh_asset, label, box_center, box_size, yaw=0.0, material_override=None):
    b = mesh_asset.get_bounding_box()
    bsz = b.max - b.min
    sx = box_size[0] / max(bsz.x, 1.0)
    sy = box_size[1] / max(bsz.y, 1.0)
    sz = box_size[2] / max(bsz.z, 1.0) if bsz.z > 1.0 else 1.0
    # Compute local center offset rotated by yaw
    lc_x = (b.min.x + b.max.x) * 0.5 * sx
    lc_y = (b.min.y + b.max.y) * 0.5 * sy
    lc_z = (b.min.z + b.max.z) * 0.5 * sz
    rad = math.radians(yaw)
    rx = lc_x * math.cos(rad) - lc_y * math.sin(rad)
    ry = lc_x * math.sin(rad) + lc_y * math.cos(rad)
    pos = (box_center[0] - rx, box_center[1] - ry, box_center[2] - lc_z)
    return _spawn_visual_mesh(mesh_asset, label, pos, (0.0, 0.0, yaw), (sx, sy, sz), material_override=material_override)


def skin_arena(skin_cfg):
    world = ue.EditorLoadingAndSavingUtils.load_map(LEVEL_PATH)
    if not world:
        raise RuntimeError(f"Cannot load map: {LEVEL_PATH}")

    # Idempotency: delete previously spawned V02 actors
    removed = 0
    for act in list(EAS.get_all_level_actors()):
        tags = [str(t) for t in act.get_editor_property("tags")]
        if V02_TAG in tags:
            EAS.destroy_actor(act)
            removed += 1
    if removed:
        print(f"[arena] cleaned {removed} previous V02 visual actors")

    # Map existing graybox actors by label
    by_label = {act.get_actor_label(): act for act in EAS.get_all_level_actors()}
    rep_map = {item["graybox_name"]: item for item in skin_cfg["replacements"]["graybox_replacements"]}

    # Hide graybox BlockAll primitives in-game (and editor preview) while KEEPING exact collision
    # Explicitly disable shadow & distance field contribution on hidden colliders.
    hide_prefixes = ("Floor", "Wall_", "LM_", "C_", "PlazaStep", "Gas_", "Deck_", "Pier_", "Ramp_")
    hidden_count = 0
    for label, act in by_label.items():
        if isinstance(act, ue.StaticMeshActor) and label.startswith(hide_prefixes):
            act.set_actor_hidden_in_game(True)
            smc = act.static_mesh_component
            smc.set_visibility(False, True)
            smc.set_cast_shadow(False)
            try:
                smc.set_editor_property("affect_distance_field_lighting", False)
            except Exception:
                pass
            hidden_count += 1
    print(f"[arena] hid {hidden_count} graybox colliders while preserving BlockAll")

    # Load key visual meshes & Megascans concrete surface materials (avoid WorldGridMaterial / NONE / M_Basic)
    floor1 = ue.load_asset(rep_map["Floor"]["mesh_package_path"])
    floor2 = ue.load_asset(rep_map["LM_BrokenOverpass"]["mesh_package_path"])
    wall1 = ue.load_asset(rep_map["Wall_X1"]["mesh_package_path"])
    wall3 = ue.load_asset(rep_map["Wall_X-1"]["mesh_package_path"])
    pillar1 = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Custom/Ind_Unf__Pillar_01/SM_Ind_Unf_Pillar_01")
    beam1 = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/3D_Assets/Ind_Con_Beams_Ceiling_Concrete_Worn_01/SM_Ind_Con_Beams_Ceiling_Concrete_Worn_01")
    stairs1 = ue.load_asset(rep_map["Ramp_N"]["mesh_package_path"])
    rubble5 = ue.load_asset(rep_map["LM_CentralPlaza"]["mesh_package_path"])
    block2 = ue.load_asset(rep_map["C_South_M"]["mesh_package_path"])

    mat_floor_a = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/Floor_Concrete_Dusty_01/MI_Floor_Concrete_Dusty_01")
    mat_floor_b = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/Floor_Concrete_Dusty_02/MI_Floor_Concrete_Dusty_02")
    mat_wall_a = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/Wall_Concrete_Rough_01/MI_Wall_Concrete_Rough_01_A")
    mat_wall_b = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/Wall_Concrete_Damaged_01/MI_Wall_Concrete_Damaged_01_A")
    mat_pillar = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/Ceiling_Concrete_Worn_01/MI_Ceiling_Concrete_Worn_01_A")
    mat_canopy = ue.load_asset("/Game/Scene_UnfinishedBuilding/Assets/Megascans/Surfaces/Ceiling_Concrete_Raw_01/MI_Ceiling_Concrete_Raw_01")

    # 1) 10x10 Ground grid (each tile 1000x1000 cm using FloorPlane_01 with Megascans concrete)
    tile_count = 0
    for ix in range(10):
        for iy in range(10):
            x = -5000.0 + ix * 1000.0
            y = -5000.0 + iy * 1000.0
            fmat = mat_floor_a if ((ix + iy) % 2 == 0) else (mat_floor_b or mat_floor_a)
            _spawn_visual_mesh(floor1, f"V02_Floor_{ix}_{iy}", (x, y, 0.2), (0.0, 0.0, 0.0), (2.5, 2.5, 1.0), material_override=fmat)
            tile_count += 1
    print(f"[arena] spawned {tile_count} concrete floor tiles")

    # 2) Perimeter visual walls (height 480cm via Z=1.2 to avoid 40m shadow curtain while hidden BlockAll walls remain 10m)
    for i in range(10):
        offset = -5000.0 + i * 1000.0
        wmat = mat_wall_a if (i % 2 == 0) else (mat_wall_b or mat_wall_a)
        _spawn_visual_mesh(wall1, f"V02_Wall_X1_{i}", (5010.0, offset, 0.0), (0.0, 0.0, 90.0), (2.5, 1.5, 1.2), material_override=wmat)
        _spawn_visual_mesh(wall1, f"V02_Wall_X-1_{i}", (-5010.0, offset, 0.0), (0.0, 0.0, 90.0), (2.5, 1.5, 1.2), material_override=wmat)
        _spawn_visual_mesh(wall1, f"V02_Wall_Y1_{i}", (offset, 5010.0, 0.0), (0.0, 0.0, 0.0), (2.5, 1.5, 1.2), material_override=wmat)
        _spawn_visual_mesh(wall1, f"V02_Wall_Y-1_{i}", (offset, -5010.0, 0.0), (0.0, 0.0, 0.0), (2.5, 1.5, 1.2), material_override=wmat)

    # 3) Overpass deck (3600x1200 top Z=420), piers, and ramps
    if floor2:
        _fit_visual_over_box(floor2, "V02_OverpassDeck", (0.0, -3200.0, 420.2), (3600.0, 1200.0, 1.0), 0.0, material_override=mat_floor_b or mat_floor_a)
    if beam1:
        for side_y in (-3780.0, -2620.0):
            _fit_visual_over_box(beam1, f"V02_OverpassBeam_{int(side_y)}", (0.0, side_y, 390.0), (3600.0, 40.0, 60.0), 0.0)
    if pillar1:
        for sx in (-1200.0, 1200.0):
            for sy in (-3650.0, -2750.0):
                _fit_visual_over_box(pillar1, f"V02_Pier_{int(sx)}_{int(sy)}", (sx, sy, 180.0), (225.0, 200.0, 360.0), 0.0, material_override=mat_pillar)
    if stairs1:
        _fit_visual_over_box(stairs1, "V02_Ramp_N", (2100.0, -3200.0, 210.0), (900.0, 600.0, 420.0), 180.0)
        _fit_visual_over_box(stairs1, "V02_Ramp_W", (-2100.0, -3200.0, 210.0), (900.0, 600.0, 420.0), 0.0)

    # 4) Gas station canopy (use FloorPlane_02 + 2 normal beams instead of 53x beam stretch) + pillars, CentralPlaza, BossPlaza
    if floor2:
        _fit_visual_over_box(floor2, "V02_GasCanopy", (0.0, 3400.0, 525.0), (2400.0, 1600.0, 1.0), -90.0, material_override=mat_canopy or mat_floor_a)
    if beam1:
        for gx in (-760.0, 760.0):
            _fit_visual_over_box(beam1, f"V02_GasBeam_{int(gx)}", (gx, 3400.0, 510.0), (2400.0, 60.0, 50.0), -90.0)
    if pillar1:
        for gx in (-650.0, 650.0):
            for gy in (2350.0, 4450.0):
                _fit_visual_over_box(pillar1, f"V02_GasPillar_{int(gx)}_{int(gy)}", (gx, gy, 250.0), (90.0, 90.0, 500.0), 0.0, material_override=mat_pillar)
    if rubble5:
        _fit_visual_over_box(rubble5, "V02_CentralPlaza", (0.0, 0.0, 140.0), (1400.0, 1200.0, 280.0), 30.0)
    if floor2:
        _fit_visual_over_box(floor2, "V02_BossPlaza", (2800.0, 0.0, 50.2), (2000.0, 3200.0, 1.0), 0.0, material_override=mat_floor_b or mat_floor_a)

    # 5) 6 tactical covers wrapped accurately over original Cube bounds (use concrete wall meshes to avoid 12x brick distortion)
    covers = (
        ("C_South_M", wall3 or block2, (-2500, -200, 67.5), (500, 120, 135), 10, None),
        ("C_South_E", wall3, (-2400, 1800, 87.5), (480, 210, 175), -35, None),
        ("C_Mid_W", wall1, (-1200, -1600, 130), (600, 240, 260), 20, mat_wall_b),
        ("C_Mid_E", wall3 or block2, (-1100, 1700, 65), (450, 150, 130), -15, None),
        ("C_North_L", wall1, (1500, -1400, 120), (400, 180, 240), -25, mat_wall_b),
        ("C_North_R", wall3 or block2, (1500, 1400, 77.5), (460, 195, 155), 40, None),
    )
    for cname, mesh, pos, size, yaw, mat_ov in covers:
        if mesh:
            _fit_visual_over_box(mesh, f"V02_{cname}", pos, size, yaw, material_override=mat_ov)

    # 6) 30 decorative props & decals from v02_arena_skinning.json
    prop_ok = 0
    for item in skin_cfg["decorative_props"]["props"]:
        asset = ue.load_asset(item["asset_package_path"])
        if not asset:
            print(f"[arena] WARNING missing decorative asset: {item['asset_package_path']}")
            continue
        loc = item["location"]
        rot = item["rotation"]
        scl = item["scale"]
        if item["type"] == "Mesh" and isinstance(asset, ue.StaticMesh):
            _spawn_visual_mesh(asset, f"V02_{item['id']}", loc, rot, scl)
            prop_ok += 1
        elif item["type"] == "Decal" and isinstance(asset, ue.MaterialInterface):
            dec = EAS.spawn_actor_from_class(ue.DecalActor, ue.Vector(*loc), ue.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
            if dec:
                dec.set_actor_label(f"V02_{item['id']}")
                dec.set_editor_property("tags", [ue.Name(V02_TAG)])
                dc = dec.decal
                dc.set_decal_material(asset)
                # Default DecalSize is (128, 256, 256) and DecalSize property is read-only in Python
                dec.set_actor_scale3d(ue.Vector(max(0.05, scl[0] / 128.0), max(0.05, scl[1] / 256.0), max(0.05, scl[2] / 256.0)))
                prop_ok += 1
    print(f"[arena] placed {prop_ok}/{len(skin_cfg['decorative_props']['props'])} decorative props & decals")

    # 7) Lighting: Sun, SkyLight, SkyAtmosphere, ExponentialHeightFog, PostProcessVolume
    lcfg = skin_cfg["lighting"]
    sun = by_label.get("Sun")
    if sun:
        d = lcfg["DirectionalLight"]
        r = d["Rotation_Pitch_Yaw_Roll"]
        sun.set_actor_rotation(ue.Rotator(pitch=r[0], yaw=r[1], roll=r[2]), False)
        lc = sun.get_component_by_class(ue.DirectionalLightComponent)
        lc.set_mobility(ue.ComponentMobility.MOVABLE)
        lc.set_intensity(float(d["Intensity_Lux"]))
        col = d["LightColor_Linear"]
        lc.set_light_color(ue.LinearColor(col[0], col[1], col[2], 1.0))
        for k, v in (
            ("use_temperature", bool(d["UseTemperature"])),
            ("temperature", float(d["Temperature_Kelvin"])),
            ("atmosphere_sun_light", bool(d["AtmosphereSunLight"])),
            ("light_source_angle", float(d["LightSourceAngle"])),
            ("volumetric_scattering_intensity", float(d["VolumetricScatteringIntensity"])),
            ("indirect_lighting_intensity", float(d.get("IndirectLightingIntensity", 1.5))),
            ("dynamic_shadow_distance_movable_light", float(d.get("DynamicShadowDistanceMovableLight", 16000.0))),
        ):
            try:
                lc.set_editor_property(k, v)
            except Exception as exc:
                print(f"[light] skip sun.{k}: {exc}")

    fill = by_label.get("Fill")
    if fill:
        scfg = lcfg["SkyLight"]
        slc = fill.get_component_by_class(ue.SkyLightComponent)
        slc.set_mobility(ue.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", bool(scfg["RealTimeCapture"]))
        slc.set_intensity(float(scfg["IntensityScale"]))
        scol = scfg["LightColor_Linear"]
        slc.set_light_color(ue.LinearColor(scol[0], scol[1], scol[2], 1.0))
        lcol = scfg.get("LowerHemisphereColor_Linear", [0.14, 0.12, 0.11, 1.0])
        for k, v in (
            ("lower_hemisphere_is_solid_color", bool(scfg.get("LowerHemisphereIsSolidColor", True))),
            ("lower_hemisphere_color", ue.LinearColor(lcol[0], lcol[1], lcol[2], 1.0)),
            ("indirect_lighting_intensity", float(scfg.get("IndirectLightingIntensity", 1.5))),
        ):
            try:
                slc.set_editor_property(k, v)
            except Exception as exc:
                print(f"[light] skip skylight.{k}: {exc}")

    sky = by_label.get("Sky")
    if sky and "SkyAtmosphere" in lcfg:
        acfg = lcfg["SkyAtmosphere"]
        sac = sky.get_component_by_class(ue.SkyAtmosphereComponent)
        if sac:
            ga = acfg.get("GroundAlbedo_Linear", [0.24, 0.2, 0.17, 1.0])
            ga_color = ue.Color(int(ga[0] * 255), int(ga[1] * 255), int(ga[2] * 255), 255)
            for k, v in (
                ("ground_albedo", ga_color),
                ("multi_scattering_factor", float(acfg.get("MultiScatteringFactor", 1.25))),
                ("rayleigh_scattering_scale", float(acfg.get("RayleighScatteringScale", 0.036))),
                ("mie_scattering_scale", float(acfg.get("MieScatteringScale", 0.006))),
                ("mie_anisotropy", float(acfg.get("MieAnisotropy", 0.8))),
            ):
                try:
                    sac.set_editor_property(k, v)
                except Exception as exc:
                    print(f"[light] skip sky.{k}: {exc}")

    fcfg = lcfg["ExponentialHeightFog"]
    fog = EAS.spawn_actor_from_class(ue.ExponentialHeightFog, ue.Vector(0.0, 0.0, float(fcfg["Location_Z"])), ue.Rotator())
    if fog:
        fog.set_actor_label("V02_DuskFog")
        fog.set_editor_property("tags", [ue.Name(V02_TAG)])
        fc = fog.get_component_by_class(ue.ExponentialHeightFogComponent)
        fcol = fcfg["FogInscatteringColor_Linear"]
        for k, v in (
            ("fog_density", float(fcfg["FogDensity"])),
            ("fog_height_falloff", float(fcfg["FogHeightFalloff"])),
            ("fog_max_opacity", float(fcfg["FogMaxOpacity"])),
            ("start_distance", float(fcfg["StartDistance"])),
            ("enable_volumetric_fog", bool(fcfg["VolumetricFog_Enabled"])),
            ("fog_inscattering_luminance", ue.LinearColor(fcol[0], fcol[1], fcol[2], 1.0)),
        ):
            try:
                fc.set_editor_property(k, v)
            except Exception as exc:
                print(f"[fog] skip fog.{k}: {exc}")

    pcfg = lcfg["PostProcessVolume"]
    ppv = EAS.spawn_actor_from_class(ue.PostProcessVolume, ue.Vector(0.0, 0.0, 500.0), ue.Rotator())
    if ppv:
        ppv.set_actor_label("V02_DuskPPV")
        ppv.set_editor_property("tags", [ue.Name(V02_TAG)])
        ppv.set_editor_property("unbound", True)
        ppv.set_editor_property("priority", float(pcfg["Priority"]))
        s = ppv.get_editor_property("settings")
        for flag, attr, val in (
            ("override_bloom_intensity", "bloom_intensity", float(pcfg["BloomIntensity"])),
            ("override_bloom_threshold", "bloom_threshold", float(pcfg["BloomThreshold"])),
            ("override_auto_exposure_min_brightness", "auto_exposure_min_brightness", float(pcfg["AutoExposureMinBrightness"])),
            ("override_auto_exposure_max_brightness", "auto_exposure_max_brightness", float(pcfg["AutoExposureMaxBrightness"])),
            ("override_auto_exposure_bias", "auto_exposure_bias", float(pcfg["AutoExposureBias"])),
            ("override_vignette_intensity", "vignette_intensity", float(pcfg["VignetteIntensity"])),
            ("override_film_slope", "film_slope", float(pcfg["FilmSlope"])),
            ("override_film_toe", "film_toe", float(pcfg["FilmToe"])),
            ("override_film_shoulder", "film_shoulder", float(pcfg["FilmShoulder"])),
            ("override_motion_blur_amount", "motion_blur_amount", float(pcfg["MotionBlurAmount"])),
        ):
            try:
                s.set_editor_property(flag, True)
                s.set_editor_property(attr, val)
            except Exception as exc:
                print(f"[ppv] skip {attr}: {exc}")
        try:
            s.set_editor_property("override_auto_exposure_method", True)
            s.set_editor_property("auto_exposure_method", ue.AutoExposureMethod.AEM_HISTOGRAM)
        except Exception as exc:
            print(f"[ppv] skip auto_exposure_method: {exc}")
        ppv.set_editor_property("settings", s)

    if not ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL_PATH):
        raise RuntimeError(f"Failed to save {LEVEL_PATH}")
    print(f"[arena] saved skinned map: {LEVEL_PATH}")


def main():
    with open(SKIN_JSON, "r", encoding="utf-8") as f:
        skin_cfg = json.load(f)
    if os.environ.get("ZS_ARENA_ONLY") != "1":
        fix_lily_material_textures()
        setup_ikrigs_and_retargeters()
        create_empty_abp_lily()
    skin_arena(skin_cfg)
    print("=== setup_v02_rig_and_arena.py DONE ===")


if __name__ == "__main__":
    main()
