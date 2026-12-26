"""UE 5.9 Editor Python: Batch import V0.2 assets and build Lily/Rifle/Barrel materials.

Reads RawAssets/Data/v02_material_presets.json as single source of truth.
Targets package paths already wired into AZeroStrafeGameMode defaults:
  - /Game/ZeroStrafe/Characters/Lily/SK_Lily
  - /Game/ZeroStrafe/Characters/Bosses/SM_PhoebeChibi
  - /Game/ZeroStrafe/Characters/Bosses/SM_PhrolovaChibi
  - /Game/ZeroStrafe/Weapons/HeroRifle/SM_HeroRifle
  - /Game/ZeroStrafe/Textures/Weapons/dania_stars
  - /Game/ZeroStrafe/Props/SM_Ind_Fac_Container_Drum_Metal_Worn_02
  - /Game/ZeroStrafe/Audio/sfx_*
  - /Game/ZeroStrafe/Characters/Mixamo/*
"""

import json
import os
import re
import sys
import unreal as ue

REPO_ROOT = r"O:\VS Code Community\project\Zero-Strafe"
PRESETS_JSON = os.path.join(REPO_ROOT, "RawAssets", "Data", "v02_material_presets.json")

ASSET_TOOLS = ue.AssetToolsHelpers.get_asset_tools()
MEL = ue.MaterialEditingLibrary
EAL = ue.EditorAssetLibrary


def ensure_dir(content_path):
    if not EAL.does_directory_exist(content_path):
        EAL.make_directory(content_path)


def _run_import_task(filename, dest_path, dest_name=None, options=None, replace=True):
    ensure_dir(dest_path)
    task = ue.AssetImportTask()
    task.filename = filename
    task.destination_path = dest_path
    if dest_name:
        task.destination_name = dest_name
    task.replace_existing = replace
    task.automated = True
    task.save = True
    if options is not None:
        task.options = options
    ASSET_TOOLS.import_asset_tasks([task])
    paths = list(task.imported_object_paths)
    print(f"[import] {os.path.basename(filename)} -> {dest_path} | imported={len(paths)}: {paths[:4]}")
    return paths


def _set_prop(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception:
        try:
            setattr(obj, name, value)
            return True
        except Exception as exc:
            print(f"[prop] skip {type(obj).__name__}.{name}: {exc}")
            return False


def import_skeletal_lily():
    fbx = os.path.join(REPO_ROOT, "RawAssets", "Characters", "Lily", "Export", "SK_Lily.fbx")
    # Clean-reimport option: remove stale SK_Lily_Skeleton (which previously baked 100x SK_Lily_Armature)
    if os.environ.get("ZS_CLEAN_LILY_SKELETON") == "1":
        for stale in (
            "/Game/ZeroStrafe/Characters/Lily/SK_Lily",
            "/Game/ZeroStrafe/Characters/Lily/SK_Lily_Skeleton",
            "/Game/ZeroStrafe/Characters/Lily/SK_Lily_PhysicsAsset",
        ):
            if EAL.does_asset_exist(stale):
                ok = EAL.delete_asset(stale)
                print(f"[import] clean delete {stale}: {ok}")
    ui = ue.FbxImportUI()
    _set_prop(ui, "import_mesh", True)
    _set_prop(ui, "import_as_skeletal", True)
    _set_prop(ui, "import_materials", True)
    _set_prop(ui, "import_textures", True)
    _set_prop(ui, "import_animations", False)
    _set_prop(ui, "mesh_type_to_import", ue.FBXImportType.FBXIT_SKELETAL_MESH)
    _set_prop(ui, "skeleton", None)
    sdata = ui.skeletal_mesh_import_data
    _set_prop(sdata, "import_morph_targets", True)
    _set_prop(sdata, "use_t0_as_ref_pose", False)
    _set_prop(sdata, "update_skeleton_reference_pose", True)
    _set_prop(sdata, "convert_scene_unit", True)
    return _run_import_task(fbx, "/Game/ZeroStrafe/Characters/Lily", "SK_Lily", ui)


def import_boss_static_meshes():
    results = {}
    for name in ("SM_PhoebeChibi", "SM_PhrolovaChibi"):
        fbx = os.path.join(REPO_ROOT, "RawAssets", "Characters", "Bosses", "Export", f"{name}.fbx")
        ui = ue.FbxImportUI()
        _set_prop(ui, "import_mesh", True)
        _set_prop(ui, "import_as_skeletal", False)
        _set_prop(ui, "import_materials", True)
        _set_prop(ui, "import_textures", True)
        _set_prop(ui, "import_animations", False)
        _set_prop(ui, "mesh_type_to_import", ue.FBXImportType.FBXIT_STATIC_MESH)
        sm = ui.static_mesh_import_data
        _set_prop(sm, "combine_meshes", True)
        _set_prop(sm, "generate_lightmap_u_vs", False)
        _set_prop(sm, "auto_generate_collision", False)
        results[name] = _run_import_task(fbx, "/Game/ZeroStrafe/Characters/Bosses", name, ui)
    return results


def import_hero_rifle_and_starmap():
    tex_path = os.path.join(REPO_ROOT, "RawAssets", "Weapons", "HeroRifle", "dania_stars.png")
    _run_import_task(tex_path, "/Game/ZeroStrafe/Textures/Weapons", "dania_stars")

    fbx = os.path.join(REPO_ROOT, "RawAssets", "Weapons", "HeroRifle", "SM_HeroRifle.fbx")
    ui = ue.FbxImportUI()
    _set_prop(ui, "import_mesh", True)
    _set_prop(ui, "import_as_skeletal", False)
    _set_prop(ui, "import_materials", True)
    _set_prop(ui, "import_textures", False)
    _set_prop(ui, "import_animations", False)
    _set_prop(ui, "mesh_type_to_import", ue.FBXImportType.FBXIT_STATIC_MESH)
    sm = ui.static_mesh_import_data
    _set_prop(sm, "combine_meshes", True)
    _set_prop(sm, "generate_lightmap_u_vs", False)
    _set_prop(sm, "auto_generate_collision", False)
    return _run_import_task(fbx, "/Game/ZeroStrafe/Weapons/HeroRifle", "SM_HeroRifle", ui)


def import_audio_wavs():
    wav_dir = os.path.join(REPO_ROOT, "RawAssets", "Audio", "Export")
    results = []
    for name in (
        "sfx_wpn_dania_fire_01.wav",
        "sfx_hit_headshot_ding.wav",
        "sfx_enemy_awp_fire.wav",
        "sfx_env_barrel_explode.wav",
    ):
        path = os.path.join(wav_dir, name)
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        stem = os.path.splitext(name)[0]
        results.extend(_run_import_task(path, "/Game/ZeroStrafe/Audio", stem))
    return results


def import_mixamo_anims():
    mixamo_dir = os.path.join(REPO_ROOT, "RawAssets", "Characters", "Mixamo")
    dest = "/Game/ZeroStrafe/Characters/Mixamo"
    # First import Rifle Idle WITH mesh/skeleton to establish Mixamo Skeleton asset
    idle_fbx = os.path.join(mixamo_dir, "Rifle Idle.fbx")
    ui_skel = ue.FbxImportUI()
    ui_skel.import_mesh = True
    ui_skel.import_as_skeletal = True
    ui_skel.import_materials = False
    ui_skel.import_textures = False
    ui_skel.import_animations = True
    ui_skel.mesh_type_to_import = ue.FBXImportType.FBXIT_SKELETAL_MESH
    _run_import_task(idle_fbx, dest, "SKM_Mixamo_RifleIdle", ui_skel)

    # Locate the imported Mixamo Skeleton
    skel = None
    for asset_path in EAL.list_assets(dest, recursive=True):
        obj = ue.load_asset(asset_path)
        if isinstance(obj, ue.Skeleton):
            skel = obj
            break
    if not skel:
        print("[import] WARNING: Mixamo skeleton not found; skipping remaining Mixamo animations")
        return

    for fn, target_name in (
        ("Death.fbx", "Anim_Mixamo_Death"),
        ("Hit Reaction.fbx", "Anim_Mixamo_HitReaction"),
        ("Reload.fbx", "Anim_Mixamo_Reload"),
    ):
        fbx = os.path.join(mixamo_dir, fn)
        ui = ue.FbxImportUI()
        ui.import_mesh = False
        ui.import_as_skeletal = True
        ui.import_materials = False
        ui.import_textures = False
        ui.import_animations = True
        ui.skeleton = skel
        ui.mesh_type_to_import = ue.FBXImportType.FBXIT_ANIMATION
        _run_import_task(fbx, dest, target_name, ui)


def get_or_create_material(pkg_path, name):
    full = f"{pkg_path}/{name}"
    if EAL.does_asset_exist(full):
        return ue.load_asset(full)
    ensure_dir(pkg_path)
    factory = ue.MaterialFactoryNew()
    return ASSET_TOOLS.create_asset(name, pkg_path, ue.Material, factory)


def get_or_create_mi(pkg_path, name, parent):
    full = f"{pkg_path}/{name}"
    if EAL.does_asset_exist(full):
        mi = ue.load_asset(full)
    else:
        ensure_dir(pkg_path)
        factory = ue.MaterialInstanceConstantFactoryNew()
        mi = ASSET_TOOLS.create_asset(name, pkg_path, ue.MaterialInstanceConstant, factory)
    MEL.set_material_instance_parent(mi, parent)
    return mi


def _safe_recompile(mat):
    try:
        MEL.recompile_material(mat)
    except Exception as exc:
        print(f"[mat] deferred compile for {mat.get_name()}: {exc}")


def build_anime_master(pkg_path, name, shading_model, blend_mode, two_sided):
    mat = get_or_create_material(pkg_path, name)
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("shading_model", shading_model)
    mat.set_editor_property("blend_mode", blend_mode)
    mat.set_editor_property("two_sided", two_sided)
    # Explicitly enable SkeletalMesh + MorphTargets usage flags so -NullRHI built
    # materials never fall back to WorldGridMaterial at runtime in PIE.
    _set_prop(mat, "used_with_skeletal_mesh", True)
    _set_prop(mat, "used_with_morph_targets", True)
    if blend_mode == ue.BlendMode.BLEND_MASKED:
        mat.set_editor_property("opacity_mask_clip_value", 0.35)

    tex = MEL.create_material_expression(mat, ue.MaterialExpressionTextureSampleParameter2D, -520, -120)
    tex.set_editor_property("parameter_name", "BaseColorTex")
    fallback = ue.load_asset("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture")
    if fallback:
        tex.set_editor_property("texture", fallback)

    boost = MEL.create_material_expression(mat, ue.MaterialExpressionScalarParameter, -520, 140)
    boost.set_editor_property("parameter_name", "EmissiveBoost")
    boost.set_editor_property("default_value", 1.0 if shading_model == ue.MaterialShadingModel.MSM_UNLIT else 0.15)

    em_mul = MEL.create_material_expression(mat, ue.MaterialExpressionMultiply, -200, -40)
    MEL.connect_material_expressions(tex, "RGB", em_mul, "A")
    MEL.connect_material_expressions(boost, "", em_mul, "B")
    MEL.connect_material_property(em_mul, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)

    if shading_model != ue.MaterialShadingModel.MSM_UNLIT:
        MEL.connect_material_property(tex, "RGB", ue.MaterialProperty.MP_BASE_COLOR)
        for pname, prop, default_val, y in (
            ("Roughness", ue.MaterialProperty.MP_ROUGHNESS, 0.65, 240),
            ("Metallic", ue.MaterialProperty.MP_METALLIC, 0.0, 340),
            ("Specular", ue.MaterialProperty.MP_SPECULAR, 0.3, 440),
        ):
            sp = MEL.create_material_expression(mat, ue.MaterialExpressionScalarParameter, -520, y)
            sp.set_editor_property("parameter_name", pname)
            sp.set_editor_property("default_value", default_val)
            MEL.connect_material_property(sp, "", prop)

    if blend_mode == ue.BlendMode.BLEND_MASKED:
        MEL.connect_material_property(tex, "A", ue.MaterialProperty.MP_OPACITY_MASK)
    elif blend_mode == ue.BlendMode.BLEND_TRANSLUCENT:
        op_mul = MEL.create_material_expression(mat, ue.MaterialExpressionMultiply, -200, 180)
        op_scale = MEL.create_material_expression(mat, ue.MaterialExpressionScalarParameter, -520, 540)
        op_scale.set_editor_property("parameter_name", "OpacityMultiplier")
        op_scale.set_editor_property("default_value", 1.0)
        MEL.connect_material_expressions(tex, "A", op_mul, "A")
        MEL.connect_material_expressions(op_scale, "", op_mul, "B")
        MEL.connect_material_property(op_mul, "", ue.MaterialProperty.MP_OPACITY)

    _safe_recompile(mat)
    EAL.save_loaded_asset(mat)
    return mat


def _extract_first_texture(mat_obj):
    if not isinstance(mat_obj, ue.MaterialInterface):
        return None
    try:
        texs = MEL.get_used_textures(mat_obj)
        for t in texs:
            if isinstance(t, ue.Texture2D):
                return t
    except Exception:
        pass
    return None


def _safe_asset_name(raw_name, index):
    ascii_part = re.sub(r"[^A-Za-z0-9_]+", "_", raw_name).strip("_")
    return f"MI_Lily_{index:02d}_{ascii_part}" if ascii_part else f"MI_Lily_{index:02d}"


def _match_lily_preset(slot_name, lily_cfg):
    for entry in lily_cfg["face_slots_exact_14"]:
        if re.search(entry["slot_pattern"], slot_name):
            return entry, True
    # Explicit alpha/glass slots present in Lily PMX that do not match generic regexes
    if re.search(r"(?i)(alpha)", slot_name):
        return {
            "shading_model": "DefaultLit",
            "blend_mode": "Masked",
            "two_sided": True,
            "cast_shadow": False,
            "roughness": 0.65,
            "metallic": 0.0,
            "specular": 0.25,
            "emissive_boost": 0.18,
        }, False
    if re.search(r"(?i)(boli|glass)", slot_name):
        return {
            "shading_model": "DefaultLit",
            "blend_mode": "Translucent",
            "two_sided": True,
            "cast_shadow": False,
            "roughness": 0.08,
            "metallic": 0.05,
            "specular": 0.9,
            "emissive_boost": 0.15,
            "opacity_multiplier": 0.55,
        }, False
    for entry in lily_cfg["body_cloth_hair_templates_20"]:
        if re.search(entry["slot_pattern"], slot_name):
            return entry, False
    return {
        "shading_model": "DefaultLit",
        "blend_mode": "Opaque",
        "two_sided": True,
        "cast_shadow": True,
        "roughness": 0.65,
        "metallic": 0.0,
        "specular": 0.3,
        "emissive_boost": 0.15,
    }, False


def configure_lily_materials(presets):
    sk = ue.load_asset("/Game/ZeroStrafe/Characters/Lily/SK_Lily.SK_Lily")
    if not isinstance(sk, ue.SkeletalMesh):
        raise RuntimeError("SK_Lily not found after import")
    lily_cfg = presets["lily"]
    master_dir = "/Game/ZeroStrafe/Materials/Master"
    mi_dir = "/Game/ZeroStrafe/Materials/Lily"

    masters = {
        ("Unlit", "Opaque", False): build_anime_master(master_dir, "M_Anime_Unlit_Master", ue.MaterialShadingModel.MSM_UNLIT, ue.BlendMode.BLEND_OPAQUE, False),
        ("Unlit", "Opaque", True): build_anime_master(master_dir, "M_Anime_Unlit_2S", ue.MaterialShadingModel.MSM_UNLIT, ue.BlendMode.BLEND_OPAQUE, True),
        ("Unlit", "Masked", True): build_anime_master(master_dir, "M_Anime_Unlit_Masked", ue.MaterialShadingModel.MSM_UNLIT, ue.BlendMode.BLEND_MASKED, True),
        ("Unlit", "Translucent", True): build_anime_master(master_dir, "M_Anime_Unlit_Trans", ue.MaterialShadingModel.MSM_UNLIT, ue.BlendMode.BLEND_TRANSLUCENT, True),
        ("DefaultLit", "Opaque", False): build_anime_master(master_dir, "M_Anime_ToonLit_Master", ue.MaterialShadingModel.MSM_DEFAULT_LIT, ue.BlendMode.BLEND_OPAQUE, False),
        ("DefaultLit", "Opaque", True): build_anime_master(master_dir, "M_Anime_ToonLit_2S", ue.MaterialShadingModel.MSM_DEFAULT_LIT, ue.BlendMode.BLEND_OPAQUE, True),
        ("DefaultLit", "Masked", True): build_anime_master(master_dir, "M_Anime_ToonLit_Masked", ue.MaterialShadingModel.MSM_DEFAULT_LIT, ue.BlendMode.BLEND_MASKED, True),
        ("DefaultLit", "Translucent", True): build_anime_master(master_dir, "M_Anime_ToonLit_Trans", ue.MaterialShadingModel.MSM_DEFAULT_LIT, ue.BlendMode.BLEND_TRANSLUCENT, True),
    }

    mats = list(sk.get_editor_property("materials"))
    new_mats = []
    face_count = 0
    for idx, smat in enumerate(mats):
        slot_name = str(smat.get_editor_property("material_slot_name"))
        orig_mat = smat.get_editor_property("material_interface")
        tex = _extract_first_texture(orig_mat)
        entry, is_face = _match_lily_preset(slot_name, lily_cfg)
        if is_face:
            face_count += 1
        key = (entry["shading_model"], entry["blend_mode"], bool(entry["two_sided"]))
        if key not in masters:
            key = (entry["shading_model"], entry["blend_mode"], True)
        if key not in masters:
            key = ("DefaultLit", "Opaque", True)
        mi_name = _safe_asset_name(slot_name, idx)
        mi = get_or_create_mi(mi_dir, mi_name, masters[key])
        if tex:
            MEL.set_material_instance_texture_parameter_value(mi, "BaseColorTex", tex)
        MEL.set_material_instance_scalar_parameter_value(mi, "EmissiveBoost", float(entry.get("emissive_boost", 0.15)))
        if entry["shading_model"] != "Unlit":
            MEL.set_material_instance_scalar_parameter_value(mi, "Roughness", float(entry.get("roughness", 0.65)))
            MEL.set_material_instance_scalar_parameter_value(mi, "Metallic", float(entry.get("metallic", 0.0)))
            MEL.set_material_instance_scalar_parameter_value(mi, "Specular", float(entry.get("specular", 0.3)))
        if entry["blend_mode"] == "Translucent":
            default_op = float(entry.get("opacity_multiplier", 1.0))
            op = 0.0 if slot_name in ("emo1", "emo43", "emo目") else (0.65 if slot_name == "Cheek" else default_op)
            MEL.set_material_instance_scalar_parameter_value(mi, "OpacityMultiplier", op)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
        smat.set_editor_property("material_interface", mi)
        new_mats.append(smat)
        print(f"[lily-mat] [{idx:02d}] {slot_name} -> {mi_name} | {key} | tex={tex.get_name() if tex else 'NONE'} | face={is_face}")

    sk.set_editor_property("materials", new_mats)
    EAL.save_loaded_asset(sk)
    print(f"[lily-mat] configured {len(new_mats)} slots ({face_count} face slots matched)")


def configure_rifle_materials(presets):
    mesh = ue.load_asset("/Game/ZeroStrafe/Weapons/HeroRifle/SM_HeroRifle.SM_HeroRifle")
    starmap = ue.load_asset("/Game/ZeroStrafe/Textures/Weapons/dania_stars.dania_stars")
    if not isinstance(mesh, ue.StaticMesh):
        raise RuntimeError("SM_HeroRifle not found after import")
    mat_dir = "/Game/ZeroStrafe/Materials/Weapons"
    slot_map = {}
    for spec in presets["hero_rifle"]["material_slots"]:
        name = spec["slot_name"]
        mat = get_or_create_material(mat_dir, name)
        MEL.delete_all_material_expressions(mat)
        shading = spec["shading_model"]
        if shading == "ClearCoat":
            mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_CLEAR_COAT)
        elif shading == "Unlit":
            mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        else:
            mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_DEFAULT_LIT)
        mat.set_editor_property("two_sided", bool(spec.get("two_sided", False)))

        base_col = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -620, -240)
        bc = spec["base_color_linear"]
        base_col.set_editor_property("constant", ue.LinearColor(bc[0], bc[1], bc[2], 1.0))

        uv_idx = int(spec.get("starmap_uv_index", 2))
        weight = float(spec.get("starmap_blend_weight", 0.0))
        uv_node = MEL.create_material_expression(mat, ue.MaterialExpressionTextureCoordinate, -920, -40)
        uv_node.set_editor_property("coordinate_index", uv_idx)

        uv_src = uv_node
        if "starmap_panner_speed" in spec:
            spd = spec["starmap_panner_speed"]
            panner = MEL.create_material_expression(mat, ue.MaterialExpressionPanner, -760, -40)
            panner.set_editor_property("speed_x", float(spd[0]))
            panner.set_editor_property("speed_y", float(spd[1]))
            MEL.connect_material_expressions(uv_node, "", panner, "Coordinate")
            uv_src = panner

        star_node = MEL.create_material_expression(mat, ue.MaterialExpressionTextureSample, -560, -40)
        if starmap:
            star_node.set_editor_property("texture", starmap)
        MEL.connect_material_expressions(uv_src, "", star_node, "UVs")

        em_col = spec.get("emissive_color_linear", bc)
        em_const = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -560, 200)
        em_const.set_editor_property("constant", ue.LinearColor(em_col[0], em_col[1], em_col[2], 1.0))

        em_mul = MEL.create_material_expression(mat, ue.MaterialExpressionMultiply, -280, 120)
        em_boost = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -560, 320)
        em_boost.set_editor_property("r", float(spec.get("emissive_boost", 1.0)))
        MEL.connect_material_expressions(em_const, "", em_mul, "A")
        MEL.connect_material_expressions(em_boost, "", em_mul, "B")

        if shading == "Unlit":
            em_star = MEL.create_material_expression(mat, ue.MaterialExpressionMultiply, -120, 40)
            MEL.connect_material_expressions(star_node, "RGB", em_star, "A")
            MEL.connect_material_expressions(em_mul, "", em_star, "B")
            MEL.connect_material_property(em_star, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
        else:
            # Blend subtle starmap tint into base color
            lerp = MEL.create_material_expression(mat, ue.MaterialExpressionLinearInterpolate, -280, -180)
            w_const = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -520, -120)
            w_const.set_editor_property("r", weight)
            MEL.connect_material_expressions(base_col, "", lerp, "A")
            MEL.connect_material_expressions(star_node, "RGB", lerp, "B")
            MEL.connect_material_expressions(w_const, "", lerp, "Alpha")
            MEL.connect_material_property(lerp, "", ue.MaterialProperty.MP_BASE_COLOR)
            MEL.connect_material_property(em_mul, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)

            for val, prop, y in (
                (spec.get("metallic", 0.0), ue.MaterialProperty.MP_METALLIC, 400),
                (spec.get("roughness", 0.3), ue.MaterialProperty.MP_ROUGHNESS, 470),
                (spec.get("specular", 0.5), ue.MaterialProperty.MP_SPECULAR, 540),
            ):
                c = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -280, y)
                c.set_editor_property("r", float(val))
                MEL.connect_material_property(c, "", prop)

            if shading == "ClearCoat":
                cc = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -280, 610)
                cc.set_editor_property("r", float(spec.get("clear_coat", 0.9)))
                ccr = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -280, 680)
                ccr.set_editor_property("r", float(spec.get("clear_coat_roughness", 0.08)))
                MEL.connect_material_property(cc, "", ue.MaterialProperty.MP_CUSTOM_DATA0)
                MEL.connect_material_property(ccr, "", ue.MaterialProperty.MP_CUSTOM_DATA1)

        _safe_recompile(mat)
        EAL.save_loaded_asset(mat)
        slot_map[name] = mat

    static_mats = list(mesh.get_editor_property("static_materials"))
    for i, sm in enumerate(static_mats):
        sname = str(sm.get_editor_property("material_slot_name"))
        if sname in slot_map:
            sm.set_editor_property("material_interface", slot_map[sname])
            print(f"[rifle-mat] [{i}] {sname} -> {slot_map[sname].get_path_name()}")
    mesh.set_editor_property("static_materials", static_mats)
    EAL.save_loaded_asset(mesh)


def setup_hazard_barrel_prop():
    src = "/Game/Scene_UnfinishedBuilding/Assets/Megascans/3D_Assets/Ind_Fac_Container_Drum_Metal_Worn_02/SM_Ind_Fac_Container_Drum_Metal_Worn_02"
    dst_dir = "/Game/ZeroStrafe/Props"
    dst = f"{dst_dir}/SM_Ind_Fac_Container_Drum_Metal_Worn_02"
    ensure_dir(dst_dir)
    if not EAL.does_asset_exist(dst):
        ok = EAL.duplicate_asset(src, dst)
        if not ok:
            raise RuntimeError(f"Failed to duplicate barrel mesh: {src} -> {dst}")
    drum = ue.load_asset(dst)
    # Create high-visibility red hazard material and apply to barrel copy
    mat = get_or_create_material("/Game/ZeroStrafe/Materials/Props", "M_Barrel_HazardRed")
    MEL.delete_all_material_expressions(mat)
    _set_prop(mat, "used_with_nanite", True)
    base = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -360, -100)
    base.set_editor_property("constant", ue.LinearColor(0.72, 0.06, 0.04, 1.0))
    em = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -360, 80)
    em.set_editor_property("constant", ue.LinearColor(0.22, 0.03, 0.01, 1.0))
    rough = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -360, 220)
    rough.set_editor_property("r", 0.42)
    metal = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -360, 290)
    metal.set_editor_property("r", 0.65)
    MEL.connect_material_property(base, "", ue.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(em, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(metal, "", ue.MaterialProperty.MP_METALLIC)
    _safe_recompile(mat)
    EAL.save_loaded_asset(mat)

    static_mats = list(drum.get_editor_property("static_materials"))
    if static_mats:
        static_mats[0].set_editor_property("material_interface", mat)
        drum.set_editor_property("static_materials", static_mats)
    EAL.save_loaded_asset(drum)
    print(f"[barrel] ready: {dst} with M_Barrel_HazardRed")


def main():
    with open(PRESETS_JSON, "r", encoding="utf-8") as f:
        presets = json.load(f)

    skip_import = ("--skip-import" in sys.argv) or (os.environ.get("ZS_SKIP_IMPORT") == "1")
    lily_only = ("--lily-only" in sys.argv) or (os.environ.get("ZS_LILY_ONLY") == "1")
    if lily_only:
        if not skip_import:
            import_skeletal_lily()
        configure_lily_materials(presets)
        setup_hazard_barrel_prop()
        print("=== import_v02_assets.py (LILY+BARREL ONLY) DONE ===")
        return

    if not skip_import:
        import_skeletal_lily()
        import_boss_static_meshes()
        import_hero_rifle_and_starmap()
        import_audio_wavs()
        import_mixamo_anims()
    else:
        print("[import] skipping FBX/WAV import (assets already imported)")

    configure_lily_materials(presets)
    configure_rifle_materials(presets)
    setup_hazard_barrel_prop()

    print("=== import_v02_assets.py DONE ===")


if __name__ == "__main__":
    main()
