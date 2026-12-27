"""Create pure-shader Unlit Additive materials for ZeroStrafe stardust bullet tracers and micro-star glints.

Generates:
  * /Game/ZeroStrafe/Materials/VFX/M_Stardust_Beam
  * /Game/ZeroStrafe/Materials/VFX/M_Stardust_Star

Both materials use UV math only (zero transient textures) so they render crisply
in DX12 GPU PIE and degrade cleanly under -NullRHI without usage-flag warnings.
"""
import unreal as ue

ASSET_TOOLS = ue.AssetToolsHelpers.get_asset_tools()
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary

VFX_MAT_DIR = "/Game/ZeroStrafe/Materials/VFX"


def ensure_dir(path):
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def get_or_create_material(pkg_dir, name):
    ensure_dir(pkg_dir)
    full = f"{pkg_dir}/{name}"
    if EAL.does_asset_exist(full):
        mat = ue.load_asset(full)
        if isinstance(mat, ue.Material):
            return mat
    factory = ue.MaterialFactoryNew()
    return ASSET_TOOLS.create_asset(name, pkg_dir, ue.Material, factory)


def _node(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def _const(mat, val, x, y):
    n = _node(mat, ue.MaterialExpressionConstant, x, y)
    n.set_editor_property("r", float(val))
    return n


def _scalar_param(mat, name, default_val, x, y):
    n = _node(mat, ue.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", float(default_val))
    return n


def _vector_param(mat, name, rgba, x, y):
    n = _node(mat, ue.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", ue.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3]))
    return n


def _build_beam_material():
    mat = get_or_create_material(VFX_MAT_DIR, "M_Stardust_Beam")
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("two_sided", True)

    uv = _node(mat, ue.MaterialExpressionTextureCoordinate, -1100, -100)
    # Custom HLSL node keeps the radial + tapered-tail beam formula exact and minimal
    custom = _node(mat, ue.MaterialExpressionCustom, -520, -80)
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT1)
    custom.set_editor_property("description", "StardustBeamMask")
    custom.set_editor_property(
        "code",
        "float dx = abs(UV.x * 2.0 - 1.0);\n"
        "float core = exp(-dx * dx * 9.0);\n"
        "float halo = exp(-dx * dx * 2.6) * 0.45;\n"
        "float head = 1.0 - smoothstep(0.88, 1.0, UV.y);\n"
        "float tail = pow(saturate(UV.y / 0.88), 1.35);\n"
        "return saturate((core + halo) * head * tail);\n",
    )
    inp = ue.CustomInput()
    inp.set_editor_property("input_name", "UV")
    custom.set_editor_property("inputs", [inp])
    MEL.connect_material_expressions(uv, "", custom, "UV")

    color = _vector_param(mat, "TintColor", (0.36, 0.88, 1.0, 1.0), -620, -340)
    boost = _scalar_param(mat, "EmissiveBoost", 7.5, -620, 140)
    opacity = _scalar_param(mat, "OpacityMultiplier", 1.0, -620, 260)

    mul_col = _node(mat, ue.MaterialExpressionMultiply, -280, -200)
    MEL.connect_material_expressions(color, "", mul_col, "A")
    MEL.connect_material_expressions(custom, "", mul_col, "B")

    mul_boost = _node(mat, ue.MaterialExpressionMultiply, -120, -120)
    MEL.connect_material_expressions(mul_col, "", mul_boost, "A")
    MEL.connect_material_expressions(boost, "", mul_boost, "B")

    mul_op = _node(mat, ue.MaterialExpressionMultiply, 40, -80)
    MEL.connect_material_expressions(mul_boost, "", mul_op, "A")
    MEL.connect_material_expressions(opacity, "", mul_op, "B")

    MEL.connect_material_property(mul_op, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(custom, "", ue.MaterialProperty.MP_OPACITY)

    try:
        MEL.recompile_material(mat)
    except Exception as exc:
        print(f"[vfx] deferred compile M_Stardust_Beam: {exc}")
    EAL.save_loaded_asset(mat)
    print(f"[vfx] built & saved {VFX_MAT_DIR}/M_Stardust_Beam")


def _build_star_material():
    mat = get_or_create_material(VFX_MAT_DIR, "M_Stardust_Star")
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("two_sided", True)

    uv = _node(mat, ue.MaterialExpressionTextureCoordinate, -1100, -100)
    custom = _node(mat, ue.MaterialExpressionCustom, -520, -80)
    custom.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT1)
    custom.set_editor_property("description", "StardustStarMask")
    custom.set_editor_property(
        "code",
        "float2 p = UV * 2.0 - 1.0;\n"
        "float ax = abs(p.x);\n"
        "float ay = abs(p.y);\n"
        "float r = length(p);\n"
        "float spikeH = exp(-ay * 11.0 - ax * 2.6);\n"
        "float spikeV = exp(-ax * 11.0 - ay * 2.6);\n"
        "float core = exp(-dot(p, p) * 14.0);\n"
        "float edge = 1.0 - smoothstep(0.68, 1.0, r);\n"
        "return saturate((core + (spikeH + spikeV) * 0.78) * edge);\n",
    )
    inp = ue.CustomInput()
    inp.set_editor_property("input_name", "UV")
    custom.set_editor_property("inputs", [inp])
    MEL.connect_material_expressions(uv, "", custom, "UV")

    color = _vector_param(mat, "TintColor", (0.52, 0.90, 1.0, 1.0), -620, -340)
    boost = _scalar_param(mat, "EmissiveBoost", 8.0, -620, 140)
    opacity = _scalar_param(mat, "OpacityMultiplier", 1.0, -620, 260)

    mul_col = _node(mat, ue.MaterialExpressionMultiply, -280, -200)
    MEL.connect_material_expressions(color, "", mul_col, "A")
    MEL.connect_material_expressions(custom, "", mul_col, "B")

    mul_boost = _node(mat, ue.MaterialExpressionMultiply, -120, -120)
    MEL.connect_material_expressions(mul_col, "", mul_boost, "A")
    MEL.connect_material_expressions(boost, "", mul_boost, "B")

    mul_op = _node(mat, ue.MaterialExpressionMultiply, 40, -80)
    MEL.connect_material_expressions(mul_boost, "", mul_op, "A")
    MEL.connect_material_expressions(opacity, "", mul_op, "B")

    MEL.connect_material_property(mul_op, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(custom, "", ue.MaterialProperty.MP_OPACITY)

    try:
        MEL.recompile_material(mat)
    except Exception as exc:
        print(f"[vfx] deferred compile M_Stardust_Star: {exc}")
    EAL.save_loaded_asset(mat)
    print(f"[vfx] built & saved {VFX_MAT_DIR}/M_Stardust_Star")


def main():
    _build_beam_material()
    _build_star_material()


main()
