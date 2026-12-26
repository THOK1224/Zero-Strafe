"""Prepare Lily MMD (.pmx) model and export clean Skeletal Mesh FBX for UE5.

Usage (Blender 5.3 headless):
    blender --background --offline-mode --python-exit-code 1 \
        --python Scripts/blender/prepare_lily_pmx.py
"""

import os
import sys

import addon_utils
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_PMX = os.path.join(REPO_ROOT, "RawAssets", "Characters", "Lily", "鸣潮_莉莉1.05.pmx")
DEFAULT_OUT = os.path.join(REPO_ROOT, "RawAssets", "Characters", "Lily", "Export", "SK_Lily.fbx")
IMPORT_SCALE = 0.085  # 19.4526 m * 0.085 ~= 1.6535 m

KEEP_MORPHS = (
    # Brows (4)
    "真面目", "怒り", "にこり", "困る",
    # Eyes / Blink (6)
    "まばたき", "笑い", "ウィンク２", "ｳｨﾝｸ２右", "びっくり", "じと目",
    # Basic mouth vowels & grin (6)
    "あ", "い", "う", "え", "お", "にやり",
)

D_BONES_REQUIRED = (
    "足D.L", "ひざD.L", "足首D.L", "足先EX.L",
    "足D.R", "ひざD.R", "足首D.R", "足先EX.R",
)

TORSO_BONES_REQUIRED = ("下半身", "上半身", "上半身2", "上半身1", "首", "頭")


def enable_mmd_tools():
    for mod_name in ("bl_ext.user_default.mmd_tools", "mmd_tools"):
        try:
            addon_utils.enable(mod_name, default_set=False, persistent=False)
            if hasattr(bpy.ops, "mmd_tools") and hasattr(bpy.ops.mmd_tools, "import_model"):
                return mod_name
        except Exception:
            continue
    raise RuntimeError("Failed to enable mmd_tools addon in Blender.")


def world_bbox(meshes):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in meshes:
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            wc = eval_obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs, maxs - mins


def remove_shape_keys_safe(mesh_obj):
    if not mesh_obj.data.shape_keys:
        return [], 0
    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj
    keep_set = {"Basis"} | set(KEEP_MORPHS)
    original_count = len(mesh_obj.data.shape_keys.key_blocks)
    to_remove = [kb.name for kb in mesh_obj.data.shape_keys.key_blocks if kb.name not in keep_set]
    for name in to_remove:
        kb = mesh_obj.data.shape_keys.key_blocks.get(name)
        if kb is not None:
            mesh_obj.shape_key_remove(kb)
    kept = [kb.name for kb in mesh_obj.data.shape_keys.key_blocks]
    return kept, original_count


def rewire_mmd_materials_to_principled(mesh_obj):
    """Replace mmd_tools shader groups with Principled BSDF so FBX exporter writes texture refs."""
    wired = 0
    for mat in mesh_obj.data.materials:
        if not mat or not mat.node_tree:
            continue
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        base_node = nodes.get("mmd_base_tex")
        if not base_node or base_node.type != "TEX_IMAGE" or not base_node.image:
            continue
        img = base_node.image
        nodes.clear()
        out_node = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        tex_node = nodes.new("ShaderNodeTexImage")
        tex_node.name = "mmd_base_tex"
        tex_node.image = img
        links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
        wired += 1
    print(f"[prepare_lily_pmx] rewired materials to Principled BSDF: {wired}/{len(mesh_obj.data.materials)}")


def export_lily(pmx_path, out_fbx):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Use UE5-native centimeter scene (scale_length=0.01) so Blender FBX exporter
    # writes UnitScaleFactor=1.0 and centimeter bone translations with Lcl Scaling=(1,1,1),
    # preventing UE 5.9 Interchange from injecting a 100x root bone scale.
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    import_scale_cm = IMPORT_SCALE * 100.0

    mod_name = enable_mmd_tools()
    print(f"[prepare_lily_pmx] enabled addon: {mod_name}")

    os.makedirs(os.path.dirname(out_fbx), exist_ok=True)

    # Skip PHYSICS during import to avoid creating 782 rigid bodies and 1268 joints
    try:
        bpy.ops.mmd_tools.import_model(
            filepath=pmx_path,
            types={"MESH", "ARMATURE", "MORPHS"},
            scale=import_scale_cm,
            clean_model=False,
            fix_ik_links=False,
            remove_doubles=False,
        )
    except TypeError:
        bpy.ops.mmd_tools.import_model(
            filepath=pmx_path,
            scale=import_scale_cm,
            clean_model=False,
            fix_ik_links=False,
        )

    # Defensive removal of any MMD rigid bodies / joints / empties
    removed_physics = 0
    for obj in list(bpy.data.objects):
        mtype = getattr(obj, "mmd_type", "")
        if mtype in ("RIGID_BODY", "JOINT", "RIGID_GRP_OBJ", "JOINT_GRP_OBJ", "TEMPORARY_GRP_OBJ"):
            bpy.data.objects.remove(obj, do_unlink=True)
            removed_physics += 1
    print(f"[prepare_lily_pmx] removed physics objects: {removed_physics}")

    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if len(arms) != 1 or len(meshes) != 1:
        raise RuntimeError(f"Expected 1 armature & 1 main mesh, got arms={len(arms)}, meshes={[m.name for m in meshes]}")

    arm_obj = arms[0]
    mesh_obj = meshes[0]

    # Unparent armature from MMD root empty while keeping world transform
    arm_world = arm_obj.matrix_world.copy()
    mesh_world = mesh_obj.matrix_world.copy()
    arm_obj.parent = None
    arm_obj.matrix_world = arm_world
    mesh_obj.parent = arm_obj
    mesh_obj.matrix_world = mesh_world

    # Remove remaining empty root objects
    for obj in list(bpy.data.objects):
        if obj not in (arm_obj, mesh_obj):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Clean names for UE5: naming the armature "Armature" lets UE5 FBX importer
    # strip the outer Armature container node and bake meter->cm scale cleanly
    # into bone translations with uniform (1, 1, 1) RefPose bone scales.
    arm_obj.name = "Armature"
    mesh_obj.name = "SK_Lily"

    # Ensure a single root bone ("全ての親") so UE5 can strip the Armature root
    # without hitting a multiple-root-bones error ("操作中心" is a sibling dummy).
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = arm_obj.data.edit_bones
    master_root = ebones.get("全ての親")
    if master_root is not None:
        reparented = []
        for eb in ebones:
            if eb.parent is None and eb != master_root:
                eb.parent = master_root
                eb.use_connect = False
                reparented.append(eb.name)
        if reparented:
            print(f"[prepare_lily_pmx] reparented extra root bone(s) under 全ての親: {reparented}")
    bpy.ops.object.mode_set(mode="OBJECT")

    # Prune morphs (shape keys)
    kept_morphs, orig_morphs = remove_shape_keys_safe(mesh_obj)
    print(f"[prepare_lily_pmx] morphs: {orig_morphs} -> {len(kept_morphs)} (kept: {kept_morphs})")

    # Align feet bottom to Z=0 and center X/Y at origin
    mins, maxs, size = world_bbox([mesh_obj])
    offset_z = -mins.z
    arm_obj.location.z += offset_z
    bpy.context.view_layer.update()
    mins2, maxs2, size2 = world_bbox([mesh_obj])
    print(f"[prepare_lily_pmx] aligned bbox min={tuple(round(v,4) for v in mins2)} max={tuple(round(v,4) for v in maxs2)} size={tuple(round(v,4) for v in size2)}")

    # Verify required D-bones & torso chain exist and have vertex weights
    bone_names = {b.name for b in arm_obj.data.bones}
    vg_names = {vg.name for vg in mesh_obj.vertex_groups}
    for bn in D_BONES_REQUIRED + TORSO_BONES_REQUIRED:
        if bn not in bone_names:
            raise RuntimeError(f"Missing required bone: {bn}")
        if bn not in vg_names:
            print(f"[prepare_lily_pmx] WARNING: bone {bn} has no vertex group")
    # Print a quick D-bone vs non-D-bone mapping summary
    print(f"[prepare_lily_pmx] D-bones present: {[bn for bn in D_BONES_REQUIRED if bn in bone_names]}")
    print(f"[prepare_lily_pmx] total bones: {len(bone_names)}")

    # Rewire MMD shader nodes so FBX stores relative texture paths cleanly
    rewire_mmd_materials_to_principled(mesh_obj)

    # Select armature + mesh for export
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    bpy.ops.export_scene.fbx(
        filepath=out_fbx,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        use_mesh_modifiers=False,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        axis_forward="-Z",
        axis_up="Y",
        bake_anim=False,
        path_mode="RELATIVE",
        embed_textures=False,
    )
    print(f"[prepare_lily_pmx] exported: {out_fbx} ({os.path.getsize(out_fbx) / (1024*1024):.2f} MB)")


def verify_fbx(fbx_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    empties = [o for o in bpy.data.objects if o.type == "EMPTY"]
    print("\n=== VERIFY SK_Lily.fbx ===")
    print(f"objects: armatures={len(arms)}, meshes={len(meshes)}, empties={len(empties)}")
    assert len(arms) == 1, f"Expected 1 armature, got {len(arms)}"
    assert len(meshes) == 1, f"Expected 1 mesh, got {len(meshes)}"
    assert len(empties) == 0, f"Unexpected empties: {[e.name for e in empties]}"

    arm = arms[0]
    mesh = meshes[0]
    tris = sum(max(0, len(p.vertices) - 2) for p in mesh.data.polygons)
    uvs = [uv.name for uv in mesh.data.uv_layers]
    mats = [m.name if m else None for m in mesh.data.materials]
    morphs = [kb.name for kb in (mesh.data.shape_keys.key_blocks if mesh.data.shape_keys else [])]
    mins, maxs, size = world_bbox([mesh])
    bone_names = {b.name for b in arm.data.bones}
    leaf_bones = [b.name for b in arm.data.bones if b.name.endswith("_end")]

    # Check texture image paths
    tex_missing = []
    tex_total = 0
    for mat in mesh.data.materials:
        if not mat or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                base = os.path.basename(node.image.filepath or node.image.name).lower()
                if base.startswith("toon") and base.endswith(".bmp"):
                    continue
                tex_total += 1
                resolved = bpy.path.abspath(node.image.filepath)
                if not node.image.packed_file and not os.path.exists(resolved):
                    tex_missing.append((mat.name, node.image.filepath, resolved))

    print(f"tris={tris} | uvs={len(uvs)} {uvs} | mats={len(mats)} | bones={len(arm.data.bones)} | leaf_end_bones={len(leaf_bones)}")
    print(f"morphs={len(morphs)} {morphs}")
    print(f"bbox_min={tuple(round(v,4) for v in mins)} bbox_max={tuple(round(v,4) for v in maxs)} size={tuple(round(v,4) for v in size)}")
    print(f"textures_ref={tex_total}, missing={len(tex_missing)}")
    for item in tex_missing[:10]:
        print("  MISSING TEX:", item)

    assert tris == 223515, f"Triangle count mismatch: {tris}"
    assert 1.60 <= size.z <= 1.70, f"Height out of range [1.60, 1.70]: {size.z:.4f}"
    assert abs(mins.z) < 0.01, f"Feet Z not near 0: {mins.z:.4f}"
    assert len(uvs) == 4, f"Expected 4 UVs, got {len(uvs)}"
    assert len(mats) == 34, f"Expected 34 materials, got {len(mats)}"
    assert len(morphs) <= 30, f"Too many morphs: {len(morphs)}"
    assert len(leaf_bones) == 0, f"Found leaf bones: {leaf_bones[:10]}"
    for bn in D_BONES_REQUIRED + TORSO_BONES_REQUIRED:
        assert bn in bone_names, f"Missing bone in exported FBX: {bn}"
    assert len(tex_missing) == 0, f"Missing textures after reimport: {tex_missing[:5]}"
    assert tex_total >= 30, f"Expected >=30 texture references in SK_Lily.fbx, got {tex_total}"
    print("VERIFY SK_Lily.fbx: PASS")


def main():
    pmx_path = DEFAULT_PMX
    out_fbx = DEFAULT_OUT
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        i = 0
        while i < len(args):
            if args[i] == "--pmx" and i + 1 < len(args):
                pmx_path = os.path.abspath(args[i + 1])
                i += 2
            elif args[i] == "--out" and i + 1 < len(args):
                out_fbx = os.path.abspath(args[i + 1])
                i += 2
            else:
                i += 1
    export_lily(pmx_path, out_fbx)
    verify_fbx(out_fbx)


if __name__ == "__main__":
    main()
