"""Validate V0.3 CyberHub Kit A FBX exports inside Blender headless mode.

Run:
    blender --background --factory-startup --offline-mode --python-exit-code 1 \
        --python Scripts/tests/check_cyber_kit.py [-- [--kit-dir PATH]]

Checks all 8 Kit A modular FBX files against docs/SPEC.md and docs/PLAN.md:
  * File existence, clean FBX import, mesh-only scene (no lights/cameras/empties).
  * Main mesh identity pivot at (0, 0, 0), exact dimensions (<= 0.02 m tolerance),
    and Z alignment (Floor/Catwalk walkable top at Z=0; others bottom at Z=0).
  * Co-generated convex UCX_<AssetName>* collision hulls with per-asset piece
    counts and passability checks (WallArch doorway clearance at (0, 0, 2.0),
    Catwalk open corridor, Ramp smooth 36.87 deg slope without stair steps).
  * 6 shared material slot whitelist, >= 1 non-empty UV layer, no inverted
    normals, and 300-8,000 triangles on each main mesh.
Exit code 0 = all checks pass, 1 = at least one check failed.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


# ============================================================================
# 【第 1 层】常量与资产规格定义区：Kit A 8 模块标准尺寸、碰撞与材质白名单
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KIT_DIR = REPO_ROOT / "RawAssets" / "Environments" / "CyberHub" / "KitA"

SIZE_TOLERANCE_M = 0.02
PIVOT_EPSILON = 1e-3
CONVEX_EPSILON = 2e-3
MIN_TRIANGLES = 300
MAX_TRIANGLES = 8000
MIN_UV_SPAN = 1e-4
MIN_UV_AREA = 1e-4

RAMP_SLOPE_RATIO = 6.0 / 8.0
RAMP_EXPECTED_NORMAL = Vector((-RAMP_SLOPE_RATIO, 0.0, 1.0)).normalized()

ALLOWED_MATERIALS = frozenset(
    {
        "M_Cyber_Concrete",
        "M_Cyber_DarkMetal",
        "M_Cyber_TrimPanel",
        "M_Cyber_Glass",
        "M_Cyber_EmissiveCyan",
        "M_Cyber_EmissiveAmber",
    }
)


@dataclass(frozen=True)
class AssetSpec:
    name: str
    size_x: float
    size_y: float
    min_z: float
    max_z: float
    z_mode: str  # "top_zero", "tread_zero_railed", "bottom_zero", "ramp_railed"
    min_ucx: int
    max_z_upper: float | None = None


KIT_A_SPECS = (
    AssetSpec("SM_Cyber_Floor_8x8", 8.0, 8.0, -0.40, 0.0, "top_zero", 1),
    AssetSpec("SM_Cyber_Wall_8x6", 8.0, 0.50, 0.0, 6.0, "bottom_zero", 1),
    AssetSpec("SM_Cyber_WallArch_8x6", 8.0, 0.60, 0.0, 6.0, "bottom_zero", 3),
    AssetSpec("SM_Cyber_Pillar_1x6", 1.2, 1.2, 0.0, 6.0, "bottom_zero", 1),
    AssetSpec("SM_Cyber_Catwalk_8x4", 8.0, 4.0, -0.35, 1.10, "tread_zero_railed", 3),
    AssetSpec("SM_Cyber_Ramp_8x4x6", 8.0, 4.0, 0.0, 6.0, "ramp_railed", 3, max_z_upper=7.30),
    AssetSpec("SM_Cyber_Railing_4m", 4.0, 0.20, 0.0, 1.15, "bottom_zero", 1),
    AssetSpec("SM_Cyber_Cover_Barrier_4m", 4.0, 0.60, 0.0, 1.15, "bottom_zero", 1),
)


class CheckLog:
    """Record pass/fail counts and print structured validation lines."""

    def __init__(self):
        self.passed = 0
        self.failed = 0

    def check(self, ok: bool, label: str, detail: str = "") -> bool:
        suffix = f": {detail}" if detail else ""
        if ok:
            self.passed += 1
            print(f"[ok] {label}{suffix}")
        else:
            self.failed += 1
            print(f"[FAIL] {label}{suffix}")
        return bool(ok)

    @staticmethod
    def info(label: str, detail: str = "") -> None:
        suffix = f": {detail}" if detail else ""
        print(f"[info] {label}{suffix}")


# ============================================================================
# 【第 2 层】内部工具函数区：场景加载、几何变换、凸包与射线工具
# ============================================================================


def _reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_fbx(path: Path, log: CheckLog) -> bool:
    log.info("file", str(path))
    if not log.check(path.is_file(), "file exists", str(path)):
        return False
    _reset_scene()
    try:
        result = bpy.ops.import_scene.fbx(filepath=str(path))
    except Exception as exc:
        log.check(False, "FBX import", str(exc))
        return False
    return log.check("FINISHED" in result, "FBX import", f"result={sorted(result)}")


def _vec_text(vec: Vector, digits: int = 4) -> str:
    return "({})".format(", ".join(f"{value:.{digits}f}" for value in vec))


def _matrix_delta(matrix) -> float:
    return max(
        abs(matrix[row][col] - (1.0 if row == col else 0.0))
        for row in range(4)
        for col in range(4)
    )


def _world_bmesh(obj) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    return bm


def _mesh_bounds(objects) -> tuple[Vector, Vector]:
    lo = Vector((math.inf, math.inf, math.inf))
    hi = Vector((-math.inf, -math.inf, -math.inf))
    for obj in objects:
        mat = obj.matrix_world
        for vert in obj.data.vertices:
            world = mat @ vert.co
            lo.x = min(lo.x, world.x)
            lo.y = min(lo.y, world.y)
            lo.z = min(lo.z, world.z)
            hi.x = max(hi.x, world.x)
            hi.y = max(hi.y, world.y)
            hi.z = max(hi.z, world.z)
    return lo, hi


def _build_hull_planes(obj) -> dict:
    bm = _world_bmesh(obj)
    try:
        vert_cos = [v.co.copy() for v in bm.verts]
        face_count = len(bm.faces)
        open_edges = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        volume = bm.calc_volume(signed=True)
        planes = []
        max_out = -math.inf
        for face in bm.faces:
            if face.calc_area() <= 1e-8:
                continue
            normal = face.normal.copy()
            origin = face.verts[0].co.copy()
            planes.append((origin, normal))
            for co in vert_cos:
                dist = (co - origin).dot(normal)
                if dist > max_out:
                    max_out = dist
        lo = Vector((min(v.x for v in vert_cos), min(v.y for v in vert_cos), min(v.z for v in vert_cos))) if vert_cos else Vector((0, 0, 0))
        hi = Vector((max(v.x for v in vert_cos), max(v.y for v in vert_cos), max(v.z for v in vert_cos))) if vert_cos else Vector((0, 0, 0))
        bvh = BVHTree.FromBMesh(bm)
        return {
            "name": obj.name,
            "verts": len(vert_cos),
            "faces": face_count,
            "open_edges": open_edges,
            "volume": volume,
            "max_out": max_out,
            "planes": planes,
            "min": lo,
            "max": hi,
            "bvh": bvh,
            "is_convex": (
                len(vert_cos) >= 4
                and face_count >= 4
                and open_edges == 0
                and volume > 1e-5
                and max_out <= CONVEX_EPSILON
            ),
        }
    finally:
        bm.free()


def _point_in_hull(point: Vector, hull: dict, margin: float = 0.0) -> bool:
    planes = hull["planes"]
    if not planes:
        return False
    return all((point - origin).dot(normal) <= margin for origin, normal in planes)


def _point_in_any_hull(point: Vector, hulls: list[dict], margin: float = 0.0) -> str | None:
    for hull in hulls:
        if _point_in_hull(point, hull, margin=margin):
            return hull["name"]
    return None


def _raycast_down(bvh_list: list[BVHTree], x: float, y: float, start_z: float, max_dist: float = 10.0):
    origin = Vector((x, y, start_z))
    direction = Vector((0.0, 0.0, -1.0))
    best_hit = None
    best_normal = None
    best_dist = math.inf
    for bvh in bvh_list:
        loc, normal, _index, dist = bvh.ray_cast(origin, direction, max_dist)
        if loc is not None and dist < best_dist:
            best_hit = loc
            best_normal = normal
            best_dist = dist
    return best_hit, best_normal


def _check_uv_layers(mesh, log: CheckLog) -> None:
    uv_layers = list(mesh.uv_layers)
    if not uv_layers:
        log.check(False, "UV layers (>= 1 non-empty)", "0 UV layers")
        return

    mesh.calc_loop_triangles()
    valid_layers = []
    details = []
    for layer in uv_layers:
        data = layer.data
        if len(data) != len(mesh.loops) or not data:
            details.append(f"{layer.name}(empty)")
            continue
        us = [item.uv.x for item in data]
        vs = [item.uv.y for item in data]
        span_u = max(us) - min(us)
        span_v = max(vs) - min(vs)
        area = 0.0
        for tri in mesh.loop_triangles:
            uv0 = data[tri.loops[0]].uv
            uv1 = data[tri.loops[1]].uv
            uv2 = data[tri.loops[2]].uv
            area += 0.5 * abs(
                (uv1.x - uv0.x) * (uv2.y - uv0.y) - (uv2.x - uv0.x) * (uv1.y - uv0.y)
            )
        details.append(f"{layer.name}(span={span_u:.3f}x{span_v:.3f}, area={area:.3f})")
        if span_u > MIN_UV_SPAN and span_v > MIN_UV_SPAN and area > MIN_UV_AREA:
            valid_layers.append(layer.name)

    log.check(
        len(valid_layers) >= 1,
        "UV layers (>= 1 non-empty)",
        ", ".join(details),
    )


def _check_normals(obj, log: CheckLog) -> None:
    bm = _world_bmesh(obj)
    try:
        # 1) Adjacent manifold faces must have consistent winding along shared edges.
        winding_conflicts = 0
        for edge in bm.edges:
            if len(edge.link_loops) == 2:
                if edge.link_loops[0].vert == edge.link_loops[1].vert:
                    winding_conflicts += 1

        # 2) Every closed manifold connected component must have positive signed volume.
        visited = set()
        closed_components = 0
        inverted_components = 0
        open_components = 0
        for seed in bm.faces:
            if seed.index in visited:
                continue
            stack = [seed]
            comp_faces = []
            visited.add(seed.index)
            while stack:
                face = stack.pop()
                comp_faces.append(face)
                for edge in face.edges:
                    for neighbor in edge.link_faces:
                        if neighbor.index not in visited:
                            visited.add(neighbor.index)
                            stack.append(neighbor)

            comp_edges = {e for f in comp_faces for e in f.edges}
            is_closed = all(len(e.link_faces) == 2 for e in comp_edges)
            if not is_closed:
                open_components += 1
                continue

            closed_components += 1
            signed_vol = 0.0
            for face in comp_faces:
                verts = [v.co for v in face.verts]
                v0 = verts[0]
                for idx in range(1, len(verts) - 1):
                    signed_vol += v0.dot(verts[idx].cross(verts[idx + 1])) / 6.0
            if signed_vol < -1e-6:
                inverted_components += 1

        log.check(
            winding_conflicts == 0 and inverted_components == 0,
            "normals: no inverted shells or winding flips",
            f"closed_shells={closed_components}, inverted_shells={inverted_components}, "
            f"open_shells={open_components}, winding_conflicts={winding_conflicts}",
        )
    finally:
        bm.free()


# ============================================================================
# 【第 3 层】单资产与通道净空校验区：尺寸、Z 对齐、碰撞体与专项通行测试
# ============================================================================


def _check_dimensions_and_z(spec: AssetSpec, main_obj, main_bvh: BVHTree, hulls: list[dict], log: CheckLog) -> None:
    lo, hi = _mesh_bounds([main_obj])
    size = hi - lo
    center = (lo + hi) * 0.5

    dx = abs(size.x - spec.size_x)
    dy = abs(size.y - spec.size_y)
    cx = abs(center.x)
    cy = abs(center.y)
    log.check(
        dx <= SIZE_TOLERANCE_M and dy <= SIZE_TOLERANCE_M and cx <= SIZE_TOLERANCE_M and cy <= SIZE_TOLERANCE_M,
        f"footprint X/Y ({spec.size_x:.2f}x{spec.size_y:.2f} m, centered)",
        f"size={size.x:.4f}x{size.y:.4f} m, center=({center.x:.4f}, {center.y:.4f})",
    )

    if spec.z_mode == "top_zero":
        z_ok = abs(hi.z - spec.max_z) <= SIZE_TOLERANCE_M and abs(lo.z - spec.min_z) <= SIZE_TOLERANCE_M
        log.check(
            z_ok,
            f"Z alignment (top={spec.max_z:.2f}, min={spec.min_z:.2f})",
            f"min_z={lo.z:.4f}, max_z={hi.z:.4f}",
        )
    elif spec.z_mode == "bottom_zero":
        z_ok = abs(lo.z - spec.min_z) <= SIZE_TOLERANCE_M and abs(hi.z - spec.max_z) <= SIZE_TOLERANCE_M
        log.check(
            z_ok,
            f"Z alignment (bottom={spec.min_z:.2f}, top={spec.max_z:.2f})",
            f"min_z={lo.z:.4f}, max_z={hi.z:.4f}",
        )
    elif spec.z_mode == "tread_zero_railed":
        z_ok = abs(lo.z - spec.min_z) <= SIZE_TOLERANCE_M and abs(hi.z - spec.max_z) <= SIZE_TOLERANCE_M
        log.check(
            z_ok,
            f"Z bounds (truss min={spec.min_z:.2f}, railing max={spec.max_z:.2f})",
            f"min_z={lo.z:.4f}, max_z={hi.z:.4f}",
        )
        tread_errors = []
        ucx_bvhs = [h["bvh"] for h in hulls]
        for x in (-3.0, 0.0, 3.0):
            hit_mesh, _ = _raycast_down([main_bvh], x, 0.0, 0.5)
            hit_ucx, _ = _raycast_down(ucx_bvhs, x, 0.0, 0.5)
            if hit_mesh is None or abs(hit_mesh.z) > SIZE_TOLERANCE_M:
                tread_errors.append(f"mesh({x:.1f})={None if hit_mesh is None else f'{hit_mesh.z:.4f}'}")
            if hit_ucx is None or abs(hit_ucx.z) > SIZE_TOLERANCE_M:
                tread_errors.append(f"ucx({x:.1f})={None if hit_ucx is None else f'{hit_ucx.z:.4f}'}")
        log.check(
            not tread_errors,
            "Catwalk tread surface at Z=0.0 (mesh + UCX)",
            "all center samples within 0.02 m of Z=0.0" if not tread_errors else ", ".join(tread_errors),
        )
    elif spec.z_mode == "ramp_railed":
        upper = spec.max_z_upper if spec.max_z_upper is not None else spec.max_z
        z_ok = (
            abs(lo.z - spec.min_z) <= SIZE_TOLERANCE_M
            and (spec.max_z - SIZE_TOLERANCE_M) <= hi.z <= (upper + SIZE_TOLERANCE_M)
        )
        log.check(
            z_ok,
            f"Z bounds (base={spec.min_z:.2f}, top in [{spec.max_z:.2f}, {upper:.2f}])",
            f"min_z={lo.z:.4f}, max_z={hi.z:.4f}",
        )


def _check_special_passability(spec: AssetSpec, main_bvh: BVHTree, hulls: list[dict], log: CheckLog) -> None:
    if spec.name == "SM_Cyber_WallArch_8x6":
        # Explicit doorway center (0, 0, 2.0) and full 4.0m x 4.5m clearance grid.
        blocked = []
        center_blocker = _point_in_any_hull(Vector((0.0, 0.0, 2.0)), hulls, margin=0.01)
        if center_blocker:
            blocked.append(f"(0,0,2.0)->{center_blocker}")
        for x in (-1.85, 0.0, 1.85):
            for y in (-0.25, 0.0, 0.25):
                for z in (0.20, 2.00, 4.30):
                    hit = _point_in_any_hull(Vector((x, y, z)), hulls, margin=0.01)
                    if hit:
                        blocked.append(f"({x:.2f},{y:.2f},{z:.2f})->{hit}")
        # Confirm visual mesh does not block doorway center either.
        vis_loc, _n, _i, _d = main_bvh.ray_cast(Vector((0.0, -2.0, 2.0)), Vector((0.0, 1.0, 0.0)), 4.0)
        if vis_loc is not None:
            blocked.append(f"visual_mesh_hit_at_{_vec_text(vis_loc, 3)}")
        log.check(
            not blocked,
            "WallArch doorway clearance (4.0x4.5 m, center (0,0,2.0) open)",
            "doorway clear (UCX + visual)" if not blocked else "; ".join(blocked[:6]),
        )

        # Confirm left pillar, right pillar, and top lintel are backed by distinct hulls.
        probes = {
            "left_pillar": Vector((-3.0, 0.0, 2.0)),
            "right_pillar": Vector((3.0, 0.0, 2.0)),
            "top_lintel": Vector((0.0, 0.0, 5.25)),
        }
        hits = {label: _point_in_any_hull(pt, hulls, margin=0.02) for label, pt in probes.items()}
        unique_hits = {name for name in hits.values() if name is not None}
        log.check(
            all(v is not None for v in hits.values()) and len(unique_hits) >= 3,
            "WallArch UCX split (left pillar + right pillar + lintel)",
            ", ".join(f"{k}={v}" for k, v in hits.items()),
        )

    elif spec.name == "SM_Cyber_Catwalk_8x4":
        blocked = []
        for x in (-3.8, 0.0, 3.8):
            for y in (-1.3, 0.0, 1.3):
                for z in (0.25, 1.0, 1.8):
                    hit = _point_in_any_hull(Vector((x, y, z)), hulls, margin=0.01)
                    if hit:
                        blocked.append(f"({x:.1f},{y:.1f},{z:.2f})->{hit}")
        log.check(
            not blocked,
            "Catwalk corridor & both X ends clear",
            "walkway clear" if not blocked else "; ".join(blocked[:6]),
        )

        deck_hit = _point_in_any_hull(Vector((0.0, 0.0, -0.15)), hulls, margin=0.02)
        rail_pos = [h["name"] for h in hulls if h["max"].y >= 1.75 and h["max"].z >= 0.95]
        rail_neg = [h["name"] for h in hulls if h["min"].y <= -1.75 and h["max"].z >= 0.95]
        distinct = {n for n in ([deck_hit] + rail_pos + rail_neg) if n}
        log.check(
            deck_hit is not None and bool(rail_pos) and bool(rail_neg) and len(distinct) >= 3,
            "Catwalk UCX split (deck + both side railings)",
            f"deck={deck_hit}, +Y_rail={rail_pos}, -Y_rail={rail_neg}",
        )

    elif spec.name == "SM_Cyber_Ramp_8x4x6":
        ucx_bvhs = [h["bvh"] for h in hulls]
        slope_issues = []
        corridor_blocked = []
        for x in (-3.5, -2.0, -0.5, 0.0, 0.5, 2.0, 3.5):
            z_expected = RAMP_SLOPE_RATIO * (x + 4.0)
            hit_ucx, norm_ucx = _raycast_down(ucx_bvhs, x, 0.0, z_expected + 2.0, max_dist=5.0)
            if hit_ucx is None:
                slope_issues.append(f"ucx_miss@{x:.1f}")
            else:
                if abs(hit_ucx.z - z_expected) > 0.05:
                    slope_issues.append(f"ucx_z@{x:.1f}={hit_ucx.z:.3f}(exp {z_expected:.3f})")
                if norm_ucx is None or norm_ucx.normalized().dot(RAMP_EXPECTED_NORMAL) < 0.99:
                    dot_val = 0.0 if norm_ucx is None else norm_ucx.normalized().dot(RAMP_EXPECTED_NORMAL)
                    slope_issues.append(f"ucx_non_smooth@{x:.1f}(dot={dot_val:.3f})")

            hit_mesh, _ = _raycast_down([main_bvh], x, 0.0, z_expected + 2.0, max_dist=5.0)
            if hit_mesh is None or abs(hit_mesh.z - z_expected) > 0.08:
                slope_issues.append(
                    f"mesh_z@{x:.1f}={None if hit_mesh is None else f'{hit_mesh.z:.3f}'}(exp {z_expected:.3f})"
                )

            for y in (-1.3, 0.0, 1.3):
                for dz in (0.35, 1.25):
                    blocker = _point_in_any_hull(Vector((x, y, z_expected + dz)), hulls, margin=0.01)
                    if blocker:
                        corridor_blocked.append(f"({x:.1f},{y:.1f},{z_expected + dz:.2f})->{blocker}")

        log.check(
            not slope_issues,
            "Ramp smooth 36.87 deg slope (UCX plane + visual mesh)",
            "all 7 centerline samples match Z=0.75*(X+4) with smooth normal"
            if not slope_issues
            else "; ".join(slope_issues[:6]),
        )
        log.check(
            not corridor_blocked,
            "Ramp walkway corridor clear above slope",
            "corridor clear" if not corridor_blocked else "; ".join(corridor_blocked[:6]),
        )

        rail_pos = [h["name"] for h in hulls if h["max"].y >= 1.75 and (h["max"].y - h["min"].y) < 1.5]
        rail_neg = [h["name"] for h in hulls if h["min"].y <= -1.75 and (h["max"].y - h["min"].y) < 1.5]
        slope_hulls = [h["name"] for h in hulls if h["min"].y < -1.0 and h["max"].y > 1.0]
        distinct = set(rail_pos + rail_neg + slope_hulls)
        log.check(
            bool(slope_hulls) and bool(rail_pos) and bool(rail_neg) and len(distinct) >= 3,
            "Ramp UCX split (smooth slope hull + both side railings)",
            f"slope={slope_hulls}, +Y_rail={rail_pos}, -Y_rail={rail_neg}",
        )


def validate_asset(spec: AssetSpec, kit_dir: Path, log: CheckLog) -> None:
    """Validate one Kit A FBX asset against every geometry, collision, and material rule."""
    fbx_path = kit_dir / f"{spec.name}.fbx"
    print(f"\n=== {spec.name} ===")
    if not _load_fbx(fbx_path, log):
        return

    all_objects = list(bpy.data.objects)
    non_meshes = [f"{obj.name}({obj.type})" for obj in all_objects if obj.type != "MESH"]
    log.check(
        not non_meshes and len(all_objects) > 0,
        "scene clean (meshes only, no lights/cameras/empties)",
        f"objects={len(all_objects)}" + (f", non_mesh={non_meshes}" if non_meshes else ""),
    )

    meshes = [obj for obj in all_objects if obj.type == "MESH"]
    ucx_prefix = f"UCX_{spec.name}"
    ucx_objs = [obj for obj in meshes if obj.name == ucx_prefix or obj.name.startswith(f"{ucx_prefix}_")]
    other_ucx = [obj.name for obj in meshes if obj.name.startswith("UCX_") and obj not in ucx_objs]
    main_objs = [obj for obj in meshes if not obj.name.startswith("UCX_")]

    log.check(
        len(main_objs) == 1 and main_objs[0].name == spec.name and not other_ucx,
        f"main mesh named {spec.name} (and UCX prefix matches)",
        f"main={[o.name for o in main_objs]}, ucx={[o.name for o in ucx_objs]}"
        + (f", mismatched_ucx={other_ucx}" if other_ucx else ""),
    )
    if not main_objs:
        return
    main_obj = main_objs[0]
    main_mesh = main_obj.data

    delta = _matrix_delta(main_obj.matrix_world)
    log.check(
        delta <= PIVOT_EPSILON,
        "pivot/transform identity at (0,0,0)",
        f"max matrix delta={delta:.2e}",
    )

    hulls = [_build_hull_planes(obj) for obj in ucx_objs]
    bad_hulls = [
        f"{h['name']}(v={h['verts']},f={h['faces']},open={h['open_edges']},vol={h['volume']:.4f},out={h['max_out']:.4f})"
        for h in hulls
        if not h["is_convex"]
    ]
    log.check(
        len(hulls) >= spec.min_ucx and not bad_hulls,
        f"UCX convex hulls (>= {spec.min_ucx})",
        f"count={len(hulls)}" + (f", invalid={bad_hulls}" if bad_hulls else ""),
    )

    main_bm = _world_bmesh(main_obj)
    try:
        main_bvh = BVHTree.FromBMesh(main_bm)
        _check_dimensions_and_z(spec, main_obj, main_bvh, hulls, log)
        if hulls:
            _check_special_passability(spec, main_bvh, hulls, log)
    finally:
        main_bm.free()

    # Check overall UCX bounds roughly cover the main mesh footprint.
    if hulls:
        main_lo, main_hi = _mesh_bounds([main_obj])
        ucx_lo, ucx_hi = _mesh_bounds(ucx_objs)
        lo_diff = max(abs(ucx_lo.x - main_lo.x), abs(ucx_lo.y - main_lo.y))
        hi_diff = max(abs(ucx_hi.x - main_hi.x), abs(ucx_hi.y - main_hi.y))
        log.check(
            lo_diff <= 0.25 and hi_diff <= 0.25,
            "UCX X/Y coverage matches main mesh (<= 0.25 m)",
            f"main={_vec_text(main_lo, 2)}..{_vec_text(main_hi, 2)}, "
            f"ucx={_vec_text(ucx_lo, 2)}..{_vec_text(ucx_hi, 2)}",
        )

    slots = [slot.material.name if slot.material else None for slot in main_obj.material_slots]
    empty_slots = sum(1 for name in slots if name is None)
    disallowed = sorted({name for name in slots if name is not None and name not in ALLOWED_MATERIALS})
    log.check(
        len(slots) >= 1 and empty_slots == 0 and not disallowed,
        "material slots strictly in 6-material whitelist",
        f"slots={slots}" + (f", disallowed={disallowed}" if disallowed else ""),
    )

    _check_uv_layers(main_mesh, log)
    _check_normals(main_obj, log)

    main_mesh.calc_loop_triangles()
    tri_count = len(main_mesh.loop_triangles)
    log.check(
        MIN_TRIANGLES <= tri_count <= MAX_TRIANGLES,
        f"triangle count in [{MIN_TRIANGLES}, {MAX_TRIANGLES}]",
        f"triangles={tri_count}",
    )


# ============================================================================
# 【第 4 层】对外入口区：参数解析与 Kit A 全套门禁执行
# ============================================================================


def parse_args():
    """Parse CLI arguments after Blender's '--' separator."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(
        prog="check_cyber_kit.py",
        description="Validate V0.3 CyberHub Kit A FBX assets in Blender headless mode.",
    )
    parser.add_argument(
        "--kit-dir",
        default=str(DEFAULT_KIT_DIR),
        help="directory holding the 8 Kit A FBX files (default: RawAssets/Environments/CyberHub/KitA)",
    )
    return parser.parse_args(argv)


def validate_kit(kit_dir: Path) -> CheckLog:
    """Validate all 8 Kit A FBX files in kit_dir and return the aggregated log."""
    log = CheckLog()
    print(f"[check_cyber_kit] kit dir: {kit_dir}")
    for spec in KIT_A_SPECS:
        validate_asset(spec, kit_dir, log)

    blend_path = kit_dir / "cyber_kit_a.blend"
    preview_path = kit_dir / "preview_kit_a.png"
    log.info("companion files", f"blend={blend_path.is_file()}, preview={preview_path.is_file()}")
    return log


def main() -> int:
    """CLI entrypoint returning 0 on PASS and 1 on FAIL."""
    args = parse_args()
    log = validate_kit(Path(args.kit_dir))
    if log.failed == 0:
        print(f"\nRESULT: PASS ({log.passed} checks passed, 0 failed)")
        return 0
    print(f"\nRESULT: FAIL ({log.passed} checks passed, {log.failed} failed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
