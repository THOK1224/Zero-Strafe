"""Validate the exported hero rifle FBX inside Blender headless mode.

Run:
    blender --background --factory-startup --python-exit-code 1 --python Scripts/tests/check_rifle_fbx.py -- [--fbx PATH] [--require-uv]

Checks the six mesh names, the four material slots, overall length in
0.85-0.95 m, muzzle +X / top +Z orientation, identity transforms with the
pivot at (0,0,0), and reports the UV layer count of every module.
With --require-uv, any module without a UV layer fails validation.
Exit code 0 = pass, 1 = validation failure.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FBX = REPO_ROOT / "RawAssets" / "Weapons" / "HeroRifle" / "SM_HeroRifle.fbx"

EXPECTED_OBJECTS = ("Barrel", "Grip", "Magazine", "Optic", "Receiver", "Stock")
EXPECTED_MATERIALS = (
    "M_Rifle_DarkMetal",
    "M_Rifle_EmissiveCore",
    "M_Rifle_IceBlue",
    "M_Rifle_PearlPink",
)
MIN_LENGTH_M = 0.85
MAX_LENGTH_M = 0.95
EPSILON = 1e-4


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
        return ok

    @staticmethod
    def info(label, detail=""):
        suffix = f": {detail}" if detail else ""
        print(f"[info] {label}{suffix}")


def parse_args():
    # Blender owns everything before "--"; only forward script arguments.
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        prog="check_rifle_fbx.py",
        description="Validate SM_HeroRifle.fbx inside Blender headless mode.",
    )
    parser.add_argument(
        "--fbx",
        default=str(DEFAULT_FBX),
        help="FBX file to inspect (default: RawAssets/Weapons/HeroRifle/SM_HeroRifle.fbx)",
    )
    parser.add_argument(
        "--require-uv",
        action="store_true",
        help="fail when any mesh module has no UV layer",
    )
    return parser.parse_args(argv)


def import_fbx(fbx_path: Path):
    """Reset Blender to an empty scene and import the FBX."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    if "FINISHED" not in result:
        raise RuntimeError(f"FBX import did not finish: {result}")


def mesh_report(obj):
    """Return world-space bounds, UV layer names and triangle count for a mesh."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lo = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    hi = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    slots = [slot.material.name if slot.material else None for slot in obj.material_slots]
    return {
        "min": lo,
        "max": hi,
        "center": (lo + hi) / 2.0,
        "slots": slots,
        "uv_names": [layer.name for layer in mesh.uv_layers],
        "triangles": len(mesh.loop_triangles),
        "matrix_delta": _matrix_delta(obj.matrix_world),
    }


def _matrix_delta(matrix):
    """Largest absolute difference between a world matrix and identity."""
    return max(
        abs(matrix[row][col] - (1.0 if row == col else 0.0))
        for row in range(4)
        for col in range(4)
    )


def vec_text(vector, digits=4):
    return "({})".format(", ".join(f"{value:.{digits}f}" for value in vector))


def validate(fbx_path: Path, require_uv: bool):
    log = CheckLog()
    log.info("file", str(fbx_path))
    if not log.check(fbx_path.is_file(), "file exists", str(fbx_path)):
        return log

    try:
        import_fbx(fbx_path)
    except Exception as exc:  # Blender operator errors carry the useful details
        log.check(False, "FBX import", str(exc))
        return log
    log.check(True, "FBX import", "finished")

    all_objects = list(bpy.data.objects)
    object_names = sorted(obj.name for obj in all_objects)
    expected_sorted = sorted(EXPECTED_OBJECTS)
    wrong_types = sorted(obj.name for obj in all_objects if obj.type != "MESH")
    missing = sorted(set(expected_sorted) - set(object_names))
    extra = sorted(set(object_names) - set(expected_sorted))
    log.check(
        object_names == expected_sorted and not wrong_types,
        "objects: 6 expected mesh names",
        f"found={object_names}"
        + (f", missing={missing}" if missing else "")
        + (f", extra={extra}" if extra else "")
        + (f", non_mesh={wrong_types}" if wrong_types else ""),
    )
    if not object_names:
        return log

    modules = {obj.name: obj for obj in all_objects if obj.type == "MESH"}
    stats = {name: mesh_report(obj) for name, obj in modules.items()}
    known = [name for name in EXPECTED_OBJECTS if name in stats]
    if not known:
        log.check(False, "modules present", "none of the expected mesh objects were imported")
        return log

    # Material slots: asset-wide four names, and every module exposes those four.
    slot_ok = True
    for name in known:
        slots = stats[name]["slots"]
        if len(slots) != len(EXPECTED_MATERIALS) or set(slots) != set(EXPECTED_MATERIALS) or None in slots:
            slot_ok = False
            log.check(False, f"material slots: {name}", f"slots={slots}")
    union_names = sorted({slot for name in known for slot in stats[name]["slots"]})
    if slot_ok:
        log.check(
            True,
            "material slots: 4 expected names on every module",
            ", ".join(union_names),
        )
    else:
        log.check(
            False,
            "material slots: asset uses the 4 expected names",
            f"union={union_names}, expected={list(EXPECTED_MATERIALS)}",
        )
    for name in known:
        log.info(f"slots {name}", ", ".join(str(slot) for slot in stats[name]["slots"]))

    # Overall length along X must stay inside the accepted range.
    lo = Vector((min(stats[n]["min"].x for n in known), min(stats[n]["min"].y for n in known), min(stats[n]["min"].z for n in known)))
    hi = Vector((max(stats[n]["max"].x for n in known), max(stats[n]["max"].y for n in known), max(stats[n]["max"].z for n in known)))
    size = hi - lo
    in_range = MIN_LENGTH_M <= size.x <= MAX_LENGTH_M
    log.check(
        in_range,
        "length X in 0.85-0.95 m",
        f"size={size.x:.4f} x {size.y:.4f} x {size.z:.4f} m "
        f"(X range {MIN_LENGTH_M:.2f}-{MAX_LENGTH_M:.2f})",
    )
    log.info("bbox", f"min={vec_text(lo)}, max={vec_text(hi)}")

    # Orientation heuristics: muzzle on +X, optic/top on +Z.
    if "Barrel" in stats and "Stock" in stats:
        barrel = stats["Barrel"]
        stock = stats["Stock"]
        muzzle_ok = (
            abs(barrel["max"].x - hi.x) <= EPSILON
            and barrel["center"].x > EPSILON
            and stock["center"].x < -EPSILON
            and hi.x > abs(lo.x)
        )
        log.check(
            muzzle_ok,
            "orientation: muzzle +X",
            f"Barrel max X={barrel['max'].x:.4f} (global max X={hi.x:.4f}), "
            f"Barrel center X={barrel['center'].x:.4f}, "
            f"Stock center X={stock['center'].x:.4f}, global |min X|={abs(lo.x):.4f}",
        )
    else:
        log.check(False, "orientation: muzzle +X", "Barrel/Stock module missing")

    if "Optic" in stats:
        optic = stats["Optic"]
        highest = max(known, key=lambda name: stats[name]["center"].z)
        top_ok = (
            abs(optic["max"].z - hi.z) <= EPSILON
            and optic["center"].z > EPSILON
            and highest == "Optic"
        )
        log.check(
            top_ok,
            "orientation: optic/top +Z",
            f"Optic max Z={optic['max'].z:.4f} (global max Z={hi.z:.4f}), "
            f"Optic center Z={optic['center'].z:.4f}, "
            f"highest module center={highest} at Z={stats[highest]['center'].z:.4f}",
        )
    else:
        log.check(False, "orientation: optic/top +Z", "Optic module missing")

    # Pivot: every module keeps an identity world transform at (0,0,0).
    bad_transforms = [name for name in known if stats[name]["matrix_delta"] > EPSILON]
    worst_delta = max(stats[name]["matrix_delta"] for name in known)
    log.check(
        not bad_transforms,
        "pivot/transforms: world origin (0,0,0), rotation 0, scale 1",
        f"{len(known)} modules checked, max matrix delta={worst_delta:.2e}"
        + (f", off={bad_transforms}" if bad_transforms else ""),
    )
    if "Grip" in stats:
        grip = stats["Grip"]
        origin_in_grip = (
            grip["min"].x <= 0.0 <= grip["max"].x
            and grip["min"].z <= 0.0 <= grip["max"].z
        )
        log.info(
            "pivot region",
            f"origin inside Grip X/Z bounds: {origin_in_grip} "
            f"(Grip min={vec_text(grip['min'], 4)}, max={vec_text(grip['max'], 4)})",
        )

    # UV layers: always reported; only mandatory with --require-uv.
    uv_counts = {name: len(stats[name]["uv_names"]) for name in known}
    uv_detail = ", ".join(
        f"{name}={uv_counts[name]}"
        + (f" ({'/'.join(stats[name]['uv_names'])})" if stats[name]["uv_names"] else "")
        for name in known
    )
    if require_uv:
        log.check(
            all(count >= 1 for count in uv_counts.values()),
            "UV layers (required: every module >= 1)",
            uv_detail,
        )
    else:
        log.info("UV layers (reported, not required)", uv_detail)
        log.info("UV requirement", "off; pass --require-uv to make UV layers mandatory")

    total_tris = sum(stats[name]["triangles"] for name in known)
    log.info("triangles", str(total_tris))
    return log


def main():
    args = parse_args()
    log = validate(Path(args.fbx), args.require_uv)
    if log.failed == 0:
        print(f"RESULT: PASS ({log.passed} checks passed, 0 failed)")
        return 0
    print(f"RESULT: FAIL ({log.passed} checks passed, {log.failed} failed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
