"""UE 5.9 Editor Python: Selective GASP Motion Matching migration & RTG_UEFNToLily setup.

Stages (select via env var ZS_GASP_STAGE or CLI arg --stage):
  - copy:      Run inside GameAnimationSample.uproject. Copies ONLY 1-hop direct deps of the
               16 core PoseSearch databases (skipping Normalization_Sets and CHT assets to
               prevent transitive bloat), 1-hop deps of Schemas & UEFN_Mannequin base folders,
               plus /Game/Misc/SandboxAnimCurveCompressionSettings.
  - configure: Run inside ZeroStrafe.uproject. Clears missing normalization_set references
               and dangling Blueprint AnimNotifies, creates/updates IKRig_UEFN_ZeroStrafe and
               RTG_UEFNToLily under /Game/ZeroStrafe/GASP/, and synchronously prebuilds all 16
               PoseSearch database indices into DDC.
"""

import os
import shutil
import sys
import unreal as ue

GASP_ROOT = r"O:\VS Code Community\Documents\FabLibrary\GameAnimationSample"
GASP_CONTENT = os.path.join(GASP_ROOT, "Content")
ZS_ROOT = r"O:\VS Code Community\project\Zero-Strafe"
ZS_CONTENT = os.path.join(ZS_ROOT, "Content")

CORE_DATABASES = [
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Dense/PSD_Dense_Stand_Idles",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_TurnInPlace",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Walk_Starts",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Walk_Loops",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Walk_Pivots",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Walk_Stops",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Run_Starts",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Run_Loops",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Run_Pivots",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Run_Stops",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Sprint_Starts",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Sprint_Loops",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Sprint_Pivots",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Sparse/PSD_Sparse_Stand_Sprint_Stops",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Jumps",
    "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/Extreme_Sparse/PSD_Extreme_Sparse_Stand_Idle_Lands",
]

EXPLICIT_EXTRA_ASSETS = [
    "/Game/Misc/SandboxAnimCurveCompressionSettings",
]

BASE_SUBDIRS = [
    "Characters/UEFN_Mannequin/Meshes",
    "Characters/UEFN_Mannequin/Rigs",
    "Characters/UEFN_Mannequin/Materials",
    "Characters/UEFN_Mannequin/Textures",
]

NORMALIZATION_PREFIX = "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Normalization_Sets/"
SCHEMAS_PREFIX = "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Schemas/"
DATABASES_PREFIX = "/Game/Characters/UEFN_Mannequin/Animations/MotionMatchingData/Databases/"
ALLOWED_PREFIX = "/Game/Characters/UEFN_Mannequin/"

BLOCKED_PREFIXES = (
    "/Game/Blueprints/",
    "/Game/Levels/",
    "/Game/MetaHumans/",
    "/Game/Audio/",
    "/Game/IsolatedExamples/",
    "/Game/Widgets/",
    "/Game/Movies/",
    "/Game/Developers/",
)


def parse_stage():
    stage = os.environ.get("ZS_GASP_STAGE", "").strip().lower()
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--stage" and i + 1 < len(args):
            stage = args[i + 1].strip().lower()
        elif a.startswith("--stage="):
            stage = a.split("=", 1)[1].strip().lower()
    if stage not in ("copy", "configure"):
        proj_dir = os.path.normpath(ue.Paths.project_dir()).lower()
        stage = "copy" if "gameanimationsample" in proj_dir else "configure"
    return stage


def _pkg_to_disk_uasset(pkg_path):
    if not pkg_path.startswith("/Game/"):
        return None
    rel = pkg_path[len("/Game/"):].replace("/", os.sep) + ".uasset"
    full = os.path.join(GASP_CONTENT, rel)
    return full if os.path.isfile(full) else None


def _is_blocked(pkg):
    return (
        not pkg
        or pkg.startswith("/Script/")
        or pkg.startswith("/Engine/")
        or pkg.startswith("/ControlRig/")
        or pkg.startswith("/ACLPlugin/")
        or any(pkg.startswith(bp) for bp in BLOCKED_PREFIXES)
    )


def _should_recurse_1hop(pkg):
    if pkg.startswith(SCHEMAS_PREFIX):
        return True
    for sub in BASE_SUBDIRS:
        if pkg.startswith("/Game/" + sub + "/"):
            return True
    return False


def stage_copy():
    reg = ue.AssetRegistryHelpers.get_asset_registry()
    opt = ue.AssetRegistryDependencyOptions(
        include_soft_package_references=True,
        include_hard_package_references=True,
        include_searchable_names=False,
        include_soft_management_references=False,
        include_hard_management_references=False,
    )

    to_copy = set()
    skipped_norm = set()
    blocked_refs = {}
    expand_queue = []

    # 1) 16 core databases + exact 1-hop direct dependencies (skip Normalization_Sets)
    for db_pkg in CORE_DATABASES:
        if not _pkg_to_disk_uasset(db_pkg):
            print(f"[gasp-copy] WARNING missing database on disk: {db_pkg}")
            continue
        to_copy.add(db_pkg)
        for dep in (reg.get_dependencies(db_pkg, opt) or []):
            d = str(dep)
            if d.startswith(NORMALIZATION_PREFIX):
                skipped_norm.add(d)
                continue
            if _is_blocked(d):
                if any(d.startswith(bp) for bp in BLOCKED_PREFIXES):
                    blocked_refs.setdefault(d, set()).add(db_pkg)
                continue
            if d.startswith(DATABASES_PREFIX) and d not in CORE_DATABASES:
                continue
            if d.startswith(ALLOWED_PREFIX) and _pkg_to_disk_uasset(d):
                to_copy.add(d)
                if _should_recurse_1hop(d):
                    expand_queue.append(d)

    # 2) Base UEFN_Mannequin assets (Meshes/Rigs/Materials/Textures)
    for sub in BASE_SUBDIRS:
        sub_dir = os.path.join(GASP_CONTENT, sub.replace("/", os.sep))
        if not os.path.isdir(sub_dir):
            continue
        for root, _, files in os.walk(sub_dir):
            for fname in files:
                if fname.endswith(".uasset"):
                    rel = os.path.relpath(os.path.join(root, fname), GASP_CONTENT)
                    pkg = "/Game/" + rel[:-len(".uasset")].replace(os.sep, "/")
                    to_copy.add(pkg)
                    expand_queue.append(pkg)

    # 3) 1-hop expansion ONLY for Schemas and base UEFN folders (never into Normalization_Sets or other DBs)
    expanded = set()
    while expand_queue:
        pkg = expand_queue.pop()
        if pkg in expanded:
            continue
        expanded.add(pkg)
        for dep in (reg.get_dependencies(pkg, opt) or []):
            d = str(dep)
            if d.startswith(NORMALIZATION_PREFIX):
                skipped_norm.add(d)
                continue
            if d.startswith(DATABASES_PREFIX) and d not in CORE_DATABASES:
                continue
            if _is_blocked(d):
                if any(d.startswith(bp) for bp in BLOCKED_PREFIXES):
                    blocked_refs.setdefault(d, set()).add(pkg)
                continue
            if d.startswith(ALLOWED_PREFIX) and _pkg_to_disk_uasset(d):
                if d not in to_copy:
                    to_copy.add(d)
                    if _should_recurse_1hop(d):
                        expand_queue.append(d)

    # 4) Explicit extra asset (/Game/Misc/SandboxAnimCurveCompressionSettings)
    for extra in EXPLICIT_EXTRA_ASSETS:
        if _pkg_to_disk_uasset(extra):
            to_copy.add(extra)
        else:
            print(f"[gasp-copy] WARNING missing explicit asset: {extra}")

    print(f"[gasp-copy] Skipped {len(skipped_norm)} NormalizationSet ref(s): {sorted(skipped_norm)}")
    if blocked_refs:
        print(f"[gasp-copy] Filtered {len(blocked_refs)} blocked external ref(s):")
        for target in sorted(blocked_refs.keys()):
            print(f"  [skip-ref] {target}")

    copied = 0
    skipped = 0
    total_bytes = 0
    for pkg in sorted(to_copy):
        rel = pkg[len("/Game/"):].replace("/", os.sep) + ".uasset"
        src = os.path.join(GASP_CONTENT, rel)
        dst = os.path.join(ZS_CONTENT, rel)
        sz = os.path.getsize(src)
        total_bytes += sz
        if os.path.isfile(dst) and os.path.getsize(dst) == sz:
            skipped += 1
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    total_mb = total_bytes / (1024 * 1024)
    print(
        f"[gasp-copy] DONE: total_assets={len(to_copy)}, copied={copied}, "
        f"already_synced={skipped}, total_mb={total_mb:.2f}"
    )
    if len(to_copy) == 0:
        raise RuntimeError("No GASP assets resolved for copy!")
    if total_mb > 200.0:
        raise RuntimeError(f"GASP copy size {total_mb:.2f} MB exceeded 200 MB limit!")


def _ensure_dir(pkg_dir):
    eal = ue.EditorAssetLibrary
    if not eal.does_directory_exist(pkg_dir):
        eal.make_directory(pkg_dir)


def _create_or_load_ikrig(pkg_dir, name, sk_mesh):
    eal = ue.EditorAssetLibrary
    asset_tools = ue.AssetToolsHelpers.get_asset_tools()
    full = f"{pkg_dir}/{name}"
    if eal.does_asset_exist(full):
        rig = ue.load_asset(full)
    else:
        _ensure_dir(pkg_dir)
        factory = ue.IKRigDefinitionFactory()
        rig = asset_tools.create_asset(name, pkg_dir, ue.IKRigDefinition, factory)
    ctrl = ue.IKRigController.get_controller(rig)
    ctrl.set_skeletal_mesh(sk_mesh)
    return rig, ctrl


def _safe_add_chain(ctrl, chain_name, start_bone, end_bone):
    try:
        existing = [str(c.chain_name) for c in ctrl.get_retarget_chains()]
        if chain_name in existing:
            print(f"[gasp-cfg] chain {chain_name} already exists")
            return True
    except Exception:
        pass
    try:
        ok = ctrl.add_retarget_chain(chain_name, start_bone, end_bone, "")
        print(f"[gasp-cfg] chain {chain_name}: {start_bone} -> {end_bone} (ok={ok})")
        return bool(ok)
    except Exception as exc:
        print(f"[gasp-cfg] ERROR chain {chain_name} failed ({start_bone}->{end_bone}): {exc}")
        return False


def _cleanup_databases_and_notifies():
    eal = ue.EditorAssetLibrary
    # 1) Unconditionally clear missing normalization_set & force-resave all 16 databases
    #    so stale PSN_* ImportMap entries are scrubbed even when UE loads the missing ref as None.
    db_cleaned = 0
    for db_pkg in CORE_DATABASES:
        db = ue.load_asset(db_pkg)
        if not db:
            print(f"[gasp-cfg] ERROR missing db during cleanup: {db_pkg}")
            continue
        try:
            db.modify()
            db.set_editor_property("normalization_set", None)
            if eal.save_loaded_asset(db, only_if_is_dirty=False):
                db_cleaned += 1
        except Exception as exc:
            print(f"[gasp-cfg] WARNING could not clear normalization_set on {db_pkg}: {exc}")
    print(f"[gasp-cfg] Cleared & resaved normalization_set on {db_cleaned}/{len(CORE_DATABASES)} database(s)")

    # 2) Strip dangling/filtered Blueprint AnimNotifies from copied UAnimSequences
    anim_assets = eal.list_assets("/Game/Characters/UEFN_Mannequin/Animations", recursive=True, include_folder=False)
    seq_modified = 0
    notifies_removed = 0
    for pkg in anim_assets:
        if "/MotionMatchingData/" in pkg:
            continue
        anim = ue.load_asset(pkg)
        if not isinstance(anim, ue.AnimSequence):
            continue
        try:
            notifies = list(anim.get_editor_property("notifies"))
        except Exception:
            continue
        if not notifies:
            continue
        kept = []
        removed_here = 0
        for ev in notifies:
            n_obj = None
            ns_obj = None
            try:
                n_obj = ev.get_editor_property("notify")
            except Exception:
                pass
            try:
                ns_obj = ev.get_editor_property("notify_state_class")
            except Exception:
                pass
            n_name = ""
            try:
                n_name = str(ev.get_editor_property("notify_name"))
            except Exception:
                pass
            is_dangling = (n_obj is None and ns_obj is None)
            is_filtered_bp = (
                is_dangling
                and ("FoleyEvent" in n_name or "EarlyTransition" in n_name or n_name in ("", "None"))
            )
            if is_dangling or is_filtered_bp:
                removed_here += 1
            else:
                kept.append(ev)
        if removed_here > 0:
            try:
                anim.set_editor_property("notifies", kept)
                eal.save_loaded_asset(anim)
                seq_modified += 1
                notifies_removed += removed_here
            except Exception as exc:
                print(f"[gasp-cfg] WARNING failed notify cleanup on {pkg}: {exc}")
    print(f"[gasp-cfg] Notify cleanup done: modified_anims={seq_modified}, removed_notifies={notifies_removed}")


def stage_configure():
    eal = ue.EditorAssetLibrary
    asset_tools = ue.AssetToolsHelpers.get_asset_tools()
    gasp_dir = "/Game/ZeroStrafe/GASP"
    _ensure_dir(gasp_dir)

    _cleanup_databases_and_notifies()

    uefn_mesh = ue.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin.SKM_UEFN_Mannequin")
    lily_mesh = ue.load_asset("/Game/ZeroStrafe/Characters/Lily/SK_Lily.SK_Lily")
    rig_lily = ue.load_asset("/Game/ZeroStrafe/Characters/Rigs/IKRig_Lily.IKRig_Lily")

    if not isinstance(uefn_mesh, ue.SkeletalMesh):
        raise RuntimeError("Missing /Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
    if not isinstance(lily_mesh, ue.SkeletalMesh):
        raise RuntimeError("Missing /Game/ZeroStrafe/Characters/Lily/SK_Lily")
    if not isinstance(rig_lily, ue.IKRigDefinition):
        raise RuntimeError("Missing /Game/ZeroStrafe/Characters/Rigs/IKRig_Lily")

    # 1) Create IKRig_UEFN_ZeroStrafe matching the exact 8 chains on IKRig_Lily
    rig_uefn, c_uefn = _create_or_load_ikrig(gasp_dir, "IKRig_UEFN_ZeroStrafe", uefn_mesh)
    try:
        ok_root = c_uefn.set_retarget_root("pelvis")
        print(f"[gasp-cfg] IKRig_UEFN_ZeroStrafe root=pelvis (ok={ok_root})")
    except Exception as exc:
        print(f"[gasp-cfg] ERROR UEFN root failed: {exc}")

    chains = [
        ("Spine", "spine_01", "spine_05"),
        ("Head", "neck_01", "head"),
        ("LeftClavicle", "clavicle_l", "clavicle_l"),
        ("RightClavicle", "clavicle_r", "clavicle_r"),
        ("LeftArm", "upperarm_l", "hand_l"),
        ("RightArm", "upperarm_r", "hand_r"),
        ("LeftLeg", "thigh_l", "ball_l"),
        ("RightLeg", "thigh_r", "ball_r"),
    ]
    chain_ok = 0
    for cname, s, e in chains:
        if _safe_add_chain(c_uefn, cname, s, e):
            chain_ok += 1
    if not any(str(c.chain_name) == "Spine" for c in c_uefn.get_retarget_chains()):
        if _safe_add_chain(c_uefn, "Spine", "spine_01", "spine_03"):
            chain_ok += 1
    eal.save_loaded_asset(rig_uefn)

    # 2) Create RTG_UEFNToLily
    rtg_path = f"{gasp_dir}/RTG_UEFNToLily"
    if eal.does_asset_exist(rtg_path):
        rtg = ue.load_asset(rtg_path)
    else:
        factory = ue.IKRetargetFactory()
        rtg = asset_tools.create_asset("RTG_UEFNToLily", gasp_dir, ue.IKRetargeter, factory)

    rc = ue.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(ue.RetargetSourceOrTarget.SOURCE, rig_uefn)
    rc.set_ik_rig(ue.RetargetSourceOrTarget.TARGET, rig_lily)
    if hasattr(rc, "remove_all_ops"):
        rc.remove_all_ops()
    elif hasattr(rc, "get_num_retarget_ops") and hasattr(rc, "remove_retarget_op"):
        while rc.get_num_retarget_ops() > 0:
            rc.remove_retarget_op(0)
    if hasattr(rc, "add_default_ops"):
        rc.add_default_ops()
    rc.auto_map_chains(ue.AutoMapChainType.EXACT, True)
    op_cnt = rc.get_num_retarget_ops() if hasattr(rc, "get_num_retarget_ops") else -1
    eal.save_loaded_asset(rtg)
    print(f"[gasp-cfg] RTG_UEFNToLily saved (chains={chain_ok}/8, ops={op_cnt})")

    # 3) Verify and synchronously prebuild all 16 PoseSearch databases into DDC
    loaded_dbs = 0
    for db_pkg in CORE_DATABASES:
        db = ue.load_asset(db_pkg)
        if db is None:
            print(f"[gasp-cfg] ERROR missing database: {db_pkg}")
            continue
        loaded_dbs += 1
    print(f"[gasp-cfg] Loaded {loaded_dbs}/{len(CORE_DATABASES)} core PoseSearch databases")

    if hasattr(ue, "ZeroStrafeGaspDriverAnimInstance"):
        built = ue.ZeroStrafeGaspDriverAnimInstance.prebuild_all_gasp_databases()
        print(f"[gasp-cfg] PrebuildAllGaspDatabases built={built}/{len(CORE_DATABASES)}")
    else:
        print("[gasp-cfg] NOTE: ZeroStrafeGaspDriverAnimInstance not compiled yet; skip C++ prebuild")

    print("=== setup_gasp_motion_matching.py configure DONE ===")


def main():
    stage = parse_stage()
    print(f"[gasp] running stage={stage}")
    if stage == "copy":
        stage_copy()
    else:
        stage_configure()


if __name__ == "__main__":
    main()
