"""导入赛博套件、CC0 表面与终端语音。原始贴图由 fetch_cc0_pbr.py 提供。"""
import sys
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from import_v02_assets import _run_import_task, get_or_create_material, MEL, EAL
from cyber_surfaces import finish_surface, hologram, rotate_core, sign_variants

DEST = "/Game/ZeroStrafe/CyberHub"
VO = "/Game/ZeroStrafe/Audio/VO"
FINISHES = {
    "Concrete": ((.14,.17,.205), .035, .48),
    "DarkMetal": ((.057,.075,.095), .74, .39),
    "TrimPanel": ((.25,.29,.34), .48, .36),
    "Glass": ((.012,.062,.115), .26, .09),
    "EmissiveCyan": ((.008,1.12,1.95), 0, .25),
    "EmissiveAmber": ((2.35,.49,.042), 0, .25),
    "HoloScreen": (None,0,0),
}


def _material(suffix, color, metallic, roughness, core=False):
    name = ("M_Core_" if core else "M_Cyber_") + suffix
    mat = get_or_create_material(DEST + "/Materials", name)
    MEL.delete_all_material_expressions(mat)
    if color:
        tint = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -1410, -520)
        tint.set_editor_property("constant", ue.LinearColor(*color, 1))
    prop = ue.MaterialProperty
    if suffix == "HoloScreen":
        hologram(mat)
    elif suffix == "Glass":
        mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        alpha = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -340, 120)
        alpha.set_editor_property("r", .27)
        MEL.connect_material_property(alpha, "", prop.MP_OPACITY)
        MEL.connect_material_property(tint, "", prop.MP_EMISSIVE_COLOR)
    elif suffix.startswith("Emissive"):
        mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        MEL.connect_material_property(tint, "", prop.MP_EMISSIVE_COLOR)
    else:
        finish_surface(mat,suffix,ROOT/"RawAssets/Environments/Textures_CC0",tint,metallic,roughness)
    if core:
        rotate_core(mat)
    # NullRHI 只保存材质图，在渲染器首次加载时编译。
    if "nullrhi" not in ue.SystemLibrary.get_command_line().lower():
        MEL.recompile_material(mat)
    assert EAL.save_loaded_asset(mat, False), name
    return mat


def import_kit():
    """保留 FBX 自带分块碰撞，不为远景生成碰撞。"""
    materials = {"M_Cyber_"+k: _material(k, *v) for k,v in FINISHES.items()}
    sign_variants(DEST+"/Materials", materials["M_Cyber_HoloScreen"])
    editor = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    source = ROOT / "RawAssets/Environments/CyberHub"
    hull_counts = {"Skyline_A":0, "Skyline_B":0, "Helipad":0, "Mast":2, "Plant":2, "Conduit":3,
                   "WallArch":3, "Catwalk":3, "Ramp":3, "ExtensionGate":3, "SkyBridge":16, "CoreTower":11}
    meshes = []
    for group, count in (("KitA",8), ("KitB",8), ("Dressing",7)):
        files = sorted((source/group).glob("SM_Cyber_*.fbx"))
        assert len(files)==count, group
        meshes.extend(files)
    for fbx in meshes:
        name = fbx.stem
        expected = next((n for key,n in hull_counts.items() if key in name),1)
        ui = ue.FbxImportUI()
        ui.set_editor_property("automated_import_should_detect_type", False)
        ui.set_editor_property("mesh_type_to_import", ue.FBXImportType.FBXIT_STATIC_MESH)
        ui.import_mesh = True
        ui.import_as_skeletal = ui.import_materials = ui.import_textures = ui.import_animations = False
        sm = ui.static_mesh_import_data
        sm.set_editor_property("combine_meshes", True)
        # UE 5.9 的 Interchange 转换器把此开关同时用于读取 FBX 内的 UCX。
        sm.set_editor_property("auto_generate_collision", expected > 0)
        sm.set_editor_property("one_convex_hull_per_ucx", True)
        sm.set_editor_property("generate_lightmap_u_vs", False)
        folder = DEST + "/" + fbx.parent.name
        paths = _run_import_task(str(fbx), folder, name, ui)
        assert len(paths) == 1, paths
        mesh = ue.load_asset(paths[0])
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            mesh.set_material(i, materials[str(slot.get_editor_property("material_slot_name"))])
        hulls = editor.get_convex_collision_count(mesh)
        bounds = mesh.get_bounding_box()
        print(f"CYBER {name} UCX={hulls} lo={bounds.min} hi={bounds.max}")
        assert hulls == expected, name
        if "HoloBillboard" in name:
            assert mesh.get_material_index("M_Cyber_HoloScreen") >= 0, name
        if name.endswith("Floor_8x8"):
            assert abs(bounds.max.x-bounds.min.x-800)<.1
        assert EAL.save_loaded_asset(mesh, False), name
    voices = sorted((ROOT / "RawAssets/Audio/VO").glob("*.wav"))
    assert len(voices) == 50
    for wav in voices:
        if not EAL.does_asset_exist(VO+"/"+wav.stem):
            assert _run_import_task(str(wav), VO, wav.stem, replace=False)
    print(f"CYBER materials={len(materials)} VO=50 import complete")


if __name__ == "__main__":
    import_kit()
