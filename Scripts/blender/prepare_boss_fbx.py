"""Prepare chibi Boss VRM models and export clean Static Mesh FBX files for UE5.

Exports both bosses from their VRM 1.0 files via Blender 5.3's built-in glTF importer
(avoiding the broken F:\\ texture links in PhoebeJobbi/FBX/菲比啾比.fbx), removes the
stray Icosphere in Fronuo/糯糯.vrm, strips armatures, merges into single Static Meshes,
aligns feet to Z=0 and embeds textures.

Usage (Blender 5.3 headless):
    blender --background --offline-mode --python-exit-code 1 \
        --python Scripts/blender/prepare_boss_fbx.py
"""

import math
import os
import re
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "RawAssets", "Characters", "Bosses", "Export")

BOSSES = (
    {
        "name": "SM_PhoebeChibi",
        "vrm": os.path.join(REPO_ROOT, "RawAssets", "Characters", "Bosses", "PhoebeJobbi", "VRM", "菲比啾比.vrm"),
        "expected_height": (0.90, 1.12),
    },
    {
        "name": "SM_PhrolovaChibi",
        "vrm": os.path.join(REPO_ROOT, "RawAssets", "Characters", "Bosses", "Fronuo", "糯糯.vrm"),
        "expected_height": (0.90, 1.10),
    },
)


def world_bbox(meshes):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in meshes:
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs, maxs - mins


def _sanitize_filename(name):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    return cleaned or "texture"


def rebuild_materials_for_fbx(boss_name):
    """Save VRM packed images to disk and rewire unlit MToon nodes into Principled BSDF."""
    tex_dir = os.path.join(OUT_DIR, "textures", boss_name)
    os.makedirs(tex_dir, exist_ok=True)
    saved_map = {}
    for img in list(bpy.data.images):
        if img.name == "Render Result":
            continue
        stem = os.path.splitext(_sanitize_filename(img.name))[0]
        png_path = os.path.join(tex_dir, f"{stem}.png")
        img.filepath_raw = png_path
        img.file_format = "PNG"
        img.save()
        # Reload as file-backed image so FBX exporter embeds/copies cleanly
        reloaded = bpy.data.images.load(png_path, check_existing=False)
        reloaded.name = f"{stem}.png"
        saved_map[img] = reloaded
        print(f"[{boss_name}] saved texture: {png_path} ({reloaded.size[0]}x{reloaded.size[1]})")

    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        tex_nodes = [n for n in nodes if n.type == "TEX_IMAGE" and n.image]
        if not tex_nodes:
            continue
        primary_tex = tex_nodes[0]
        has_alpha = any(
            l.from_node == primary_tex and l.from_socket.name == "Alpha"
            for l in links
        )
        file_img = saved_map.get(primary_tex.image)
        if not file_img:
            continue
        nodes.clear()
        out_node = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        new_tex = nodes.new("ShaderNodeTexImage")
        new_tex.image = file_img
        links.new(new_tex.outputs["Color"], bsdf.inputs["Base Color"])
        if has_alpha:
            links.new(new_tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])


def process_boss(spec):
    name = spec["name"]
    vrm_path = spec["vrm"]
    out_fbx = os.path.join(OUT_DIR, f"{name}.fbx")
    print(f"\n=== PROCESS {name} ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=vrm_path)

    # Remove stray Icosphere (present in Fronuo/糯糯.vrm) and non-mesh helpers
    removed = []
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and obj.name.startswith("Icosphere"):
            removed.append(obj.name)
            bpy.data.objects.remove(obj, do_unlink=True)
    if removed:
        print(f"[{name}] removed stray meshes: {removed}")

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No valid meshes found in {vrm_path}")

    # Strip armature modifiers, shape keys, and unparent while preserving world transform
    for obj in meshes:
        wmat = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = wmat
        for mod in list(obj.modifiers):
            if mod.type == "ARMATURE":
                obj.modifiers.remove(mod)
        if obj.data.shape_keys:
            obj.shape_key_clear()
        # Normalize primary UV layer name so join() keeps all UVs merged on layer 0
        if obj.data.uv_layers:
            obj.data.uv_layers[0].name = "UVMap"

    # Remove armatures & empties so output is strictly Static Mesh
    for obj in list(bpy.data.objects):
        if obj not in meshes:
            bpy.data.objects.remove(obj, do_unlink=True)

    # Apply transforms and join into one Static Mesh
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    merged.name = name
    merged.data.name = name

    # Check forward axis via glTF convention (Blender front is -Y; rotate +90 deg Z so front faces +X for UE5)
    merged.rotation_euler = (0.0, 0.0, math.pi * 0.5)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Shift vertices so feet sit at Z=0 and XY center sits at (0, 0)
    mins, maxs, _ = world_bbox([merged])
    shift = Vector((-(mins.x + maxs.x) * 0.5, -(mins.y + maxs.y) * 0.5, -mins.z))
    merged.location += shift
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Save embedded VRM images to disk & convert unlit nodes to Principled BSDF for FBX export
    rebuild_materials_for_fbx(name)

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    merged.select_set(True)
    bpy.context.view_layer.objects.active = merged
    bpy.ops.export_scene.fbx(
        filepath=out_fbx,
        use_selection=True,
        object_types={"MESH"},
        use_mesh_modifiers=False,
        mesh_smooth_type="FACE",
        axis_forward="X",
        axis_up="Z",
        bake_anim=False,
        path_mode="COPY",
        embed_textures=True,
    )
    print(f"[{name}] exported: {out_fbx} ({os.path.getsize(out_fbx) / (1024*1024):.2f} MB)")
    return out_fbx


def verify_boss(spec, fbx_path):
    name = spec["name"]
    h_min, h_max = spec["expected_height"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    empties = [o for o in bpy.data.objects if o.type == "EMPTY"]
    print(f"=== VERIFY {name}.fbx ===")
    print(f"objects: meshes={len(meshes)}, armatures={len(arms)}, empties={len(empties)}")
    assert len(arms) == 0, f"{name}: expected 0 armatures, got {len(arms)}"
    assert len(meshes) == 1, f"{name}: expected 1 merged mesh, got {[m.name for m in meshes]}"
    assert len(empties) == 0, f"{name}: expected 0 empties, got {[e.name for e in empties]}"

    obj = meshes[0]
    assert not obj.name.startswith("Icosphere"), f"{name}: Icosphere leaked!"
    tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    uvs = [uv.name for uv in obj.data.uv_layers]
    mats = [m.name if m else None for m in obj.data.materials]
    mins, maxs, size = world_bbox([obj])
    packed_imgs = sum(1 for img in bpy.data.images if img.packed_file)
    total_imgs = len([img for img in bpy.data.images if img.name != "Render Result"])
    disk_imgs = sum(1 for img in bpy.data.images if img.name != "Render Result" and (img.packed_file or os.path.exists(bpy.path.abspath(img.filepath))))
    print(f"mesh={obj.name} | tris={tris} | uvs={len(uvs)} {uvs} | mats={len(mats)} {mats}")
    print(f"loc={tuple(round(v,4) for v in obj.location)} scale={tuple(round(v,4) for v in obj.scale)}")
    print(f"bbox_min={tuple(round(v,4) for v in mins)} bbox_max={tuple(round(v,4) for v in maxs)} size={tuple(round(v,4) for v in size)}")
    print(f"images_total={total_imgs} packed={packed_imgs} valid_on_disk_or_packed={disk_imgs}")

    assert h_min <= size.z <= h_max, f"{name}: height {size.z:.4f} out of [{h_min}, {h_max}]"
    assert abs(mins.z) < 0.01, f"{name}: feet Z not near 0: {mins.z:.4f}"
    assert len(uvs) >= 1, f"{name}: missing UV layer"
    assert len(mats) >= 1, f"{name}: missing materials"
    assert total_imgs >= 1 and disk_imgs == total_imgs, f"{name}: missing textures after reimport ({disk_imgs}/{total_imgs})"
    print(f"VERIFY {name}.fbx: PASS")


def main():
    for spec in BOSSES:
        out_fbx = process_boss(spec)
        verify_boss(spec, out_fbx)


if __name__ == "__main__":
    main()
