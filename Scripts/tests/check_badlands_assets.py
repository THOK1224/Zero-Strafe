"""Validate the V0.4 Badlands road-prop kit and original iM zombie FBX exports.

Run (Blender headless):
    blender --background --factory-startup --offline-mode --python-exit-code 1 \
        --python Scripts/tests/check_badlands_assets.py -- [--allow-missing] \
        [--kit-dir PATH] [--zombie-dir PATH]

Expected inputs:
  * RawAssets/Environments/Badlands/Kit/SM_Badlands_*.fbx (5 road props):
    pivot at (0, 0, 0), bottom at Z=0, non-empty UV, at least one valid convex
    UCX_<AssetName> hull, 300-10,000 triangles, normals not inverted.
  * RawAssets/OriginalModels/ImZombie/SM_Enemy_ImZombie_*.fbx (2 zombies):
    pivot at (0, 0, 0), height 1.55-1.95 m, bottom at Z=0, 1,000-12,000
    triangles, non-empty UV, normals not inverted.

--allow-missing tolerates not-yet-generated FBX files (they are reported and
skipped); existing files are still fully validated. Without it (default,
strict) every missing file fails. Exit code 0 = pass, 1 = fail.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_cyber_kit import (  # noqa: E402  (shared FBX/geometry helpers)
    CheckLog,
    _build_hull_planes,
    _check_normals,
    _check_uv_layers,
    _load_fbx,
    _matrix_delta,
    _mesh_bounds,
)


# ============================================================================
# 【第 1 层】常量与资产规格定义区
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KIT_DIR = REPO_ROOT / "RawAssets" / "Environments" / "Badlands" / "Kit"
DEFAULT_ZOMBIE_DIR = REPO_ROOT / "RawAssets" / "OriginalModels" / "ImZombie"

PROP_NAMES = (
    "SM_Badlands_RoadBlock_4m",
    "SM_Badlands_SolarTower",
    "SM_Badlands_RoadSign_Cyber",
    "SM_Badlands_WreckFrame",
    "SM_Badlands_OutpostCanopy",
)
ZOMBIE_NAMES = (
    "SM_Enemy_ImZombie_Melee",
    "SM_Enemy_ImZombie_Shooter",
)

PIVOT_EPSILON = 1e-3
GROUND_TOLERANCE_M = 0.02
MIN_PROP_TRIANGLES = 300
MAX_PROP_TRIANGLES = 10000
MIN_ZOMBIE_TRIANGLES = 1000
MAX_ZOMBIE_TRIANGLES = 12000
ZOMBIE_HEIGHT_RANGE = (1.55, 1.95)


# ============================================================================
# 【第 2 层】内部工具区：文件存在性与通用场景结构
# ============================================================================


def _file_gate(path: Path, log: CheckLog, allow_missing: bool) -> bool:
    if path.is_file():
        return True
    if allow_missing:
        print(f"[skip] missing file allowed by --allow-missing: {path}")
        return False
    log.check(False, "file exists", str(path))
    return False


def _open_asset(asset_name: str, path: Path, log: CheckLog):
    """Import the FBX and check mesh-only scene, main mesh name and pivot."""
    if not _load_fbx(path, log):
        return None, []
    all_objects = list(bpy.data.objects)
    non_meshes = [f"{obj.name}({obj.type})" for obj in all_objects if obj.type != "MESH"]
    log.check(
        not non_meshes and len(all_objects) > 0,
        "scene clean (meshes only, no lights/cameras/empties)",
        f"objects={len(all_objects)}"
        + (f", non_mesh={non_meshes}" if non_meshes else ""),
    )
    meshes = [obj for obj in all_objects if obj.type == "MESH"]
    ucx_objs = [obj for obj in meshes if obj.name.startswith("UCX_")]
    main_objs = [obj for obj in meshes if not obj.name.startswith("UCX_")]
    log.check(
        len(main_objs) == 1 and main_objs[0].name == asset_name,
        f"main mesh named {asset_name}",
        f"main={[obj.name for obj in main_objs]}",
    )
    if not main_objs:
        return None, ucx_objs
    main_obj = main_objs[0]
    delta = _matrix_delta(main_obj.matrix_world)
    log.check(
        delta <= PIVOT_EPSILON,
        "pivot/transform identity at (0,0,0)",
        f"max matrix delta={delta:.2e}",
    )
    return main_obj, ucx_objs


def _triangle_count(obj) -> int:
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


# ============================================================================
# 【第 3 层】单资产校验区：荒漠公路道具与原创丧尸
# ============================================================================


def validate_prop(name: str, kit_dir: Path, log: CheckLog, allow_missing: bool):
    """Validate one Badlands road prop; return 'missing' when skipped."""
    fbx_path = kit_dir / f"{name}.fbx"
    print(f"\n=== {name} ===")
    if not _file_gate(fbx_path, log, allow_missing):
        return "missing" if allow_missing else None

    main_obj, ucx_objs = _open_asset(name, fbx_path, log)
    if main_obj is None:
        return None

    ucx_prefix = f"UCX_{name}"
    mismatched = [
        obj.name for obj in ucx_objs
        if not (obj.name == ucx_prefix or obj.name.startswith(f"{ucx_prefix}_"))
    ]
    log.check(
        not mismatched,
        f"UCX prefix matches {name}",
        f"ucx={[obj.name for obj in ucx_objs]}"
        + (f", mismatched={mismatched}" if mismatched else ""),
    )

    hulls = [_build_hull_planes(obj) for obj in ucx_objs]
    bad_hulls = [
        f"{h['name']}(v={h['verts']},f={h['faces']},open={h['open_edges']},"
        f"vol={h['volume']:.4f},out={h['max_out']:.4f})"
        for h in hulls
        if not h["is_convex"]
    ]
    log.check(
        len(hulls) >= 1 and not bad_hulls,
        "UCX convex hulls (>= 1, all valid)",
        f"count={len(hulls)}" + (f", invalid={bad_hulls}" if bad_hulls else ""),
    )

    lo, hi = _mesh_bounds([main_obj])
    log.check(
        abs(lo.z) <= GROUND_TOLERANCE_M,
        "bottom at Z=0",
        f"min_z={lo.z:.4f}, max_z={hi.z:.4f}",
    )

    _check_uv_layers(main_obj.data, log)
    _check_normals(main_obj, log)

    tri_count = _triangle_count(main_obj)
    log.check(
        MIN_PROP_TRIANGLES <= tri_count <= MAX_PROP_TRIANGLES,
        f"triangle count in [{MIN_PROP_TRIANGLES}, {MAX_PROP_TRIANGLES}]",
        f"triangles={tri_count}",
    )
    return None


def validate_zombie(name: str, zombie_dir: Path, log: CheckLog, allow_missing: bool):
    """Validate one original iM zombie FBX; return 'missing' when skipped."""
    fbx_path = zombie_dir / f"{name}.fbx"
    print(f"\n=== {name} ===")
    if not _file_gate(fbx_path, log, allow_missing):
        return "missing" if allow_missing else None

    main_obj, _ucx_objs = _open_asset(name, fbx_path, log)
    if main_obj is None:
        return None

    lo, hi = _mesh_bounds([main_obj])
    height = hi.z - lo.z
    log.check(
        ZOMBIE_HEIGHT_RANGE[0] <= height <= ZOMBIE_HEIGHT_RANGE[1],
        f"height in [{ZOMBIE_HEIGHT_RANGE[0]}, {ZOMBIE_HEIGHT_RANGE[1]}] m",
        f"height={height:.4f} m (min_z={lo.z:.4f}, max_z={hi.z:.4f})",
    )
    log.check(
        abs(lo.z) <= GROUND_TOLERANCE_M,
        "foot bottom at Z=0",
        f"min_z={lo.z:.4f}",
    )

    tri_count = _triangle_count(main_obj)
    log.check(
        MIN_ZOMBIE_TRIANGLES <= tri_count <= MAX_ZOMBIE_TRIANGLES,
        f"triangle count in [{MIN_ZOMBIE_TRIANGLES}, {MAX_ZOMBIE_TRIANGLES}]",
        f"triangles={tri_count}",
    )

    _check_uv_layers(main_obj.data, log)
    _check_normals(main_obj, log)
    return None


# ============================================================================
# 【第 4 层】对外入口区：参数解析与全量门禁执行
# ============================================================================


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        prog="check_badlands_assets.py",
        description="Validate Badlands road props and original iM zombie FBX exports.",
    )
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="skip missing FBX files instead of failing (existing files are still checked)",
    )
    parser.add_argument(
        "--kit-dir",
        default=None,
        help="override the Badlands kit folder (default: RawAssets/Environments/Badlands/Kit)",
    )
    parser.add_argument(
        "--zombie-dir",
        default=None,
        help="override the ImZombie folder (default: RawAssets/OriginalModels/ImZombie)",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    kit_dir = Path(args.kit_dir) if args.kit_dir else DEFAULT_KIT_DIR
    zombie_dir = Path(args.zombie_dir) if args.zombie_dir else DEFAULT_ZOMBIE_DIR
    total = CheckLog()
    missing_allowed = 0
    expected = 0

    print(f"[check_badlands_assets] kit dir: {kit_dir}")
    print(f"[check_badlands_assets] zombie dir: {zombie_dir}")
    for name in PROP_NAMES:
        expected += 1
        log = CheckLog()
        if validate_prop(name, kit_dir, log, args.allow_missing) == "missing":
            missing_allowed += 1
        total.passed += log.passed
        total.failed += log.failed
    for name in ZOMBIE_NAMES:
        expected += 1
        log = CheckLog()
        if validate_zombie(name, zombie_dir, log, args.allow_missing) == "missing":
            missing_allowed += 1
        total.passed += log.passed
        total.failed += log.failed

    status = "PASS" if total.failed == 0 else "FAIL"
    print(
        f"\nRESULT: {status} ({total.passed} checks passed, {total.failed} failed, "
        f"{missing_allowed}/{expected} missing allowed)"
    )
    return 0 if total.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
