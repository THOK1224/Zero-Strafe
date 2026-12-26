"""Validate the V0.2 Lily and Boss FBX exports inside Blender headless mode.

Run:
    blender --background --factory-startup --offline-mode --python-exit-code 1 \
        --python Scripts/tests/check_v02_assets.py [-- [--assets-root PATH]]

Checks:
  * RawAssets/Characters/Lily/Export/SK_Lily.fbx: height 1.60-1.70 m, feet at
    Z=0, no rigid bodies/Joints, no exporter leaf bones (*_end), 34 material
    slots, 4 UV layers, shape keys <= 30.
  * RawAssets/Characters/Bosses/Export/SM_PhoebeChibi.fbx and
    SM_PhrolovaChibi.fbx: one armature-free static mesh, no Icosphere, height
    0.90-1.10 m, feet at Z=0.
Exit code 0 = all checks pass, 1 = at least one check failed.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ASSETS_ROOT = REPO_ROOT / "RawAssets" / "Characters"

LILY_FBX = ("Lily", "Export", "SK_Lily.fbx")
BOSS_FXBS = (
    ("SM_PhoebeChibi", ("Bosses", "Export", "SM_PhoebeChibi.fbx")),
    ("SM_PhrolovaChibi", ("Bosses", "Export", "SM_PhrolovaChibi.fbx")),
)

LILY_HEIGHT_RANGE = (1.60, 1.70)
BOSS_HEIGHT_RANGE = (0.90, 1.10)
FEET_TOLERANCE_M = 0.01
LILY_MATERIAL_SLOTS = 34
LILY_UV_LAYERS = 4
LILY_MAX_MORPHS = 30
LEAF_BONE_SUFFIX = "_end"


class CheckLog:
    """Print each check result and keep the pass/fail totals."""

    def __init__(self):
        self.passed = 0
        self.failed = 0

    def check(self, ok, label, detail=""):
        suffix = f": {detail}" if detail else ""
        if ok:
            self.passed += 1
            print(f"[ok] {label}{suffix}")
        else:
            self.failed += 1
            print(f"[FAIL] {label}{suffix}")
        return bool(ok)

    @staticmethod
    def info(label, detail=""):
        suffix = f": {detail}" if detail else ""
        print(f"[info] {label}{suffix}")


def parse_args():
    # Blender owns everything before "--"; only forward script arguments.
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        prog="check_v02_assets.py",
        description="Validate the V0.2 Lily and Boss FBX exports inside Blender headless mode.",
    )
    parser.add_argument(
        "--assets-root",
        default=str(DEFAULT_ASSETS_ROOT),
        help="root holding Lily/Export and Bosses/Export (default: RawAssets/Characters)",
    )
    return parser.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_fbx(path: Path, log: CheckLog) -> bool:
    """Reset Blender, import the FBX and report whether the import finished."""
    log.info("file", str(path))
    if not log.check(path.is_file(), "file exists", str(path)):
        return False
    reset_scene()
    try:
        result = bpy.ops.import_scene.fbx(filepath=str(path))
    except Exception as exc:  # Blender operator errors carry the useful details
        log.check(False, "FBX import", str(exc))
        return False
    return log.check("FINISHED" in result, "FBX import", f"result={sorted(result)}")


def describe_types(objects):
    counts = {}
    for obj in objects:
        counts[obj.type] = counts.get(obj.type, 0) + 1
    if not counts:
        return "none"
    return ", ".join(f"{kind}={counts[kind]}" for kind in sorted(counts))


def mesh_bounds(meshes):
    """Return (min, max) world-space bounds over the mesh objects' bound boxes."""
    if not meshes:
        return None
    lo = Vector((math.inf, math.inf, math.inf))
    hi = Vector((-math.inf, -math.inf, -math.inf))
    for obj in meshes:
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            lo.x = min(lo.x, world.x)
            lo.y = min(lo.y, world.y)
            lo.z = min(lo.z, world.z)
            hi.x = max(hi.x, world.x)
            hi.y = max(hi.y, world.y)
            hi.z = max(hi.z, world.z)
    return lo, hi


def vec_text(vector, digits=4):
    return "({})".format(", ".join(f"{value:.{digits}f}" for value in vector))


def check_height_and_feet(meshes, height_range, log: CheckLog):
    bounds = mesh_bounds(meshes)
    if bounds is None:
        log.check(False, "height", "no mesh object imported")
        log.check(False, "feet at Z=0", "no mesh object imported")
        return
    lo, hi = bounds
    height = hi.z - lo.z
    low, high = height_range
    log.check(
        low <= height <= high,
        f"height in {low:.2f}-{high:.2f} m",
        f"height={height:.4f} m, bbox min={vec_text(lo)}, max={vec_text(hi)}",
    )
    log.check(
        abs(lo.z) <= FEET_TOLERANCE_M,
        f"feet at Z=0 (tolerance {FEET_TOLERANCE_M:.2f} m)",
        f"bbox min Z={lo.z:.4f} ({lo.z * 1000:.2f} mm)",
    )


def check_lily(path: Path, log: CheckLog):
    print(f"\n=== Lily: {path.name} ===")
    if not load_fbx(path, log):
        return

    objects = list(bpy.data.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    armatures = [obj for obj in objects if obj.type == "ARMATURE"]
    others = [obj for obj in objects if obj.type not in {"MESH", "ARMATURE"}]
    log.check(
        len(meshes) == 1 and len(armatures) == 1 and not others,
        "structure: 1 mesh + 1 armature, no extra objects",
        f"types: {describe_types(objects)}; meshes={sorted(o.name for o in meshes)}, "
        f"armatures={sorted(o.name for o in armatures)}",
    )

    # Rigid bodies / Joints from MMD would show up as extra objects, rigidbody
    # entries or constraints. The FBX carries none of them.
    rigid_objects = [obj.name for obj in objects if getattr(obj, "rigid_body", None) is not None]
    object_constraints = sum(len(obj.constraints) for obj in objects)
    pose_constraints = sum(
        len(pose_bone.constraints)
        for armature in armatures
        for pose_bone in armature.pose.bones
    )
    rigidbody_world = bpy.context.scene.rigidbody_world
    log.check(
        rigidbody_world is None
        and not rigid_objects
        and object_constraints == 0
        and pose_constraints == 0
        and not others,
        "physics: no rigid bodies / Joints",
        f"rigidbody_world={'present' if rigidbody_world is not None else 'None'}, "
        f"rigid_body_objects={len(rigid_objects)}, "
        f"object_constraints={object_constraints}, pose_constraints={pose_constraints}, "
        f"other_objects={len(others)}",
    )

    if not meshes:
        log.check(False, "mesh properties", "no mesh object imported")
        return
    mesh_obj = meshes[0]
    mesh = mesh_obj.data

    slots = list(mesh_obj.material_slots)
    empty_slots = sum(1 for slot in slots if slot.material is None)
    log.check(
        len(slots) == LILY_MATERIAL_SLOTS and empty_slots == 0,
        f"material slots: {LILY_MATERIAL_SLOTS}",
        f"slots={len(slots)}, data_materials={len(mesh.materials)}, empty_slots={empty_slots}",
    )

    uv_names = [layer.name for layer in mesh.uv_layers]
    log.check(
        len(uv_names) == LILY_UV_LAYERS,
        f"UV layers: {LILY_UV_LAYERS}",
        f"{len(uv_names)} layers: {uv_names}",
    )

    key_blocks = list(mesh.shape_keys.key_blocks) if mesh.shape_keys else []
    morph_names = [block.name for block in key_blocks]
    log.check(
        len(key_blocks) <= LILY_MAX_MORPHS,
        f"morphs <= {LILY_MAX_MORPHS}",
        f"{len(key_blocks)} shape-key blocks incl. Basis: {morph_names}",
    )

    if armatures:
        armature = armatures[0]
        bones = list(armature.data.bones)
        log.check(len(bones) > 0, "skeleton: armature carries bones", f"{len(bones)} bones")
        end_bones = sorted(bone.name for bone in bones if bone.name.endswith(LEAF_BONE_SUFFIX))
        log.check(
            not end_bones,
            f"no exporter leaf bones (*{LEAF_BONE_SUFFIX})",
            f"found={len(end_bones)}"
            + (f": {end_bones[:10]}" if end_bones else ""),
        )
        log.info(
            "leaf bones without children (informational)",
            str(sum(1 for bone in bones if not bone.children)),
        )
    else:
        log.check(False, "skeleton: armature carries bones", "no armature object imported")
        log.check(False, f"no exporter leaf bones (*{LEAF_BONE_SUFFIX})", "no armature object imported")

    check_height_and_feet(meshes, LILY_HEIGHT_RANGE, log)

    mesh.calc_loop_triangles()
    log.info("triangles", str(len(mesh.loop_triangles)))
    log.info("vertex groups", str(len(mesh_obj.vertex_groups)))
    log.info("modifiers", ", ".join(modifier.type for modifier in mesh_obj.modifiers) or "none")


def check_boss(name: str, path: Path, log: CheckLog):
    print(f"\n=== Boss: {path.name} ===")
    if not load_fbx(path, log):
        return

    objects = list(bpy.data.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    armatures = [obj for obj in objects if obj.type == "ARMATURE"]
    others = [obj for obj in objects if obj.type not in {"MESH", "ARMATURE"}]
    log.check(
        len(meshes) == 1 and not armatures and not others,
        "structure: 1 mesh, no armature or other objects",
        f"types: {describe_types(objects)}; meshes={sorted(o.name for o in meshes)}; "
        f"expected name={name}",
    )

    bones_total = sum(len(armature.data.bones) for armature in armatures)
    armature_modifiers = [
        f"{obj.name}:{modifier.name}"
        for obj in meshes
        for modifier in obj.modifiers
        if modifier.type == "ARMATURE"
    ]
    log.check(
        len(armatures) == 0
        and len(bpy.data.armatures) == 0
        and bones_total == 0
        and not armature_modifiers,
        "static mesh: no skeleton or armature modifier",
        f"armature_objects={len(armatures)}, armature_data={len(bpy.data.armatures)}, "
        f"bones={bones_total}, armature_modifiers={armature_modifiers}",
    )

    icosphere_hits = []
    for collection_name in ("objects", "meshes", "materials", "images", "armatures"):
        for datablock in getattr(bpy.data, collection_name):
            if "icosphere" in datablock.name.lower():
                icosphere_hits.append(f"{collection_name}:{datablock.name}")
    log.check(
        not icosphere_hits,
        "no Icosphere object or mesh",
        f"references={len(icosphere_hits)}" + (f": {icosphere_hits}" if icosphere_hits else ""),
    )

    check_height_and_feet(meshes, BOSS_HEIGHT_RANGE, log)

    for obj in meshes:
        mesh = obj.data
        mesh.calc_loop_triangles()
        log.info(
            f"mesh {obj.name}",
            f"triangles={len(mesh.loop_triangles)}, material_slots={len(obj.material_slots)}, "
            f"uv_layers={len(mesh.uv_layers)}, vertex_groups={len(obj.vertex_groups)}, "
            f"shape_keys={len(mesh.shape_keys.key_blocks) if mesh.shape_keys else 0}",
        )


def main():
    args = parse_args()
    assets_root = Path(args.assets_root)
    print(f"[check_v02_assets] assets root: {assets_root}")

    log = CheckLog()
    check_lily(assets_root.joinpath(*LILY_FBX), log)
    for boss_name, relative_parts in BOSS_FXBS:
        check_boss(boss_name, assets_root.joinpath(*relative_parts), log)

    if log.failed == 0:
        print(f"\nRESULT: PASS ({log.passed} checks passed, 0 failed)")
        return 0
    print(f"\nRESULT: FAIL ({log.passed} checks passed, {log.failed} failed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
