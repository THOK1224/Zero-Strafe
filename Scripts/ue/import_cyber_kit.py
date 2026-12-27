"""导入赛博套件和终端语音，仅写入 CyberHub 与 Audio/VO。"""
import sys
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from import_v02_assets import _run_import_task, get_or_create_material, MEL, EAL

DEST = "/Game/ZeroStrafe/CyberHub"
VO = "/Game/ZeroStrafe/Audio/VO"
FINISHES = {
    "Concrete": ((.095, .13, .185), .16, .23),
    "DarkMetal": ((.032, .053, .095), .68, .29),
    "TrimPanel": ((.39, .51, .64), .53, .22),
    "Glass": ((.012, .086, .14), .26, .09),
    "EmissiveCyan": ((.015, 3.7, 6.), 0, .25),
    "EmissiveAmber": ((6., 1.15, .035), 0, .25),
}


def _material(suffix, color, metallic, roughness):
    name = "M_Cyber_" + suffix
    mat = get_or_create_material(DEST + "/Materials", name)
    MEL.delete_all_material_expressions(mat)
    tint = MEL.create_material_expression(mat, ue.MaterialExpressionConstant3Vector, -340, -80)
    tint.set_editor_property("constant", ue.LinearColor(*color, 1))
    prop = ue.MaterialProperty
    if suffix == "Glass":
        mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        alpha = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -340, 120)
        alpha.set_editor_property("r", .38)
        MEL.connect_material_property(alpha, "", prop.MP_OPACITY)
        MEL.connect_material_property(tint, "", prop.MP_EMISSIVE_COLOR)
    elif suffix.startswith("Emissive"):
        mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        MEL.connect_material_property(tint, "", prop.MP_EMISSIVE_COLOR)
    else:
        MEL.connect_material_property(tint, "", prop.MP_BASE_COLOR)
        for y, value, slot in ((100, metallic, prop.MP_METALLIC), (200, roughness, prop.MP_ROUGHNESS)):
            scalar = MEL.create_material_expression(mat, ue.MaterialExpressionConstant, -340, y)
            scalar.set_editor_property("r", value)
            MEL.connect_material_property(scalar, "", slot)
    # NullRHI 只保存材质图，在渲染器首次加载时编译。
    if "nullrhi" not in ue.SystemLibrary.get_command_line().lower():
        MEL.recompile_material(mat)
    assert EAL.save_loaded_asset(mat, False), name
    return mat


def import_kit():
    """保留 FBX 自带分块碰撞，不为远景生成碰撞。"""
    materials = {"M_Cyber_"+k: _material(k, *v) for k,v in FINISHES.items()}
    editor = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    source = ROOT / "RawAssets/Environments/CyberHub"
    for fbx in sorted(source.glob("Kit*/SM_Cyber_*.fbx")):
        name = fbx.stem
        ui = ue.FbxImportUI()
        ui.set_editor_property("automated_import_should_detect_type", False)
        ui.set_editor_property("mesh_type_to_import", ue.FBXImportType.FBXIT_STATIC_MESH)
        ui.import_mesh = True
        ui.import_as_skeletal = ui.import_materials = ui.import_textures = ui.import_animations = False
        sm = ui.static_mesh_import_data
        sm.set_editor_property("combine_meshes", True)
        # UE 5.9 的 Interchange 转换器把此开关同时用于读取 FBX 内的 UCX。
        sm.set_editor_property("auto_generate_collision", "Skyline" not in name)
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
        assert hulls == (0 if "Skyline" in name else 3 if any(k in name for k in
                         ("WallArch", "Catwalk", "Ramp", "ExtensionGate")) else
                         16 if "SkyBridge" in name else 11 if "CoreTower" in name else 1), name
        assert EAL.save_loaded_asset(mesh, False), name
    voices = sorted((ROOT / "RawAssets/Audio/VO").glob("*.wav"))
    assert len(voices) == 50
    for wav in voices:
        if not EAL.does_asset_exist(VO+"/"+wav.stem):
            assert _run_import_task(str(wav), VO, wav.stem, replace=False)
    print("CYBER materials=6 VO=50 import complete")


if __name__ == "__main__":
    import_kit()
