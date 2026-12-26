"""UE 5.9 Editor Python: Batch-retarget core Rifle/Dash/Death anims to Lily
and wire SK_Lily + ABP_Lily + SM_HeroRifle onto BP_ThirdPersonCharacter.
"""

import os
import unreal as ue

EAL = ue.EditorAssetLibrary
BP_CHAR_PATH = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
SK_LILY_PATH = "/Game/ZeroStrafe/Characters/Lily/SK_Lily.SK_Lily"
SK_LILY_SKEL_PATH = "/Game/ZeroStrafe/Characters/Lily/SK_Lily_Skeleton.SK_Lily_Skeleton"
IDLE_ADS_ANIM_PATH = "/Game/ZeroStrafe/Characters/Lily/Anims/Lily_MF_Rifle_Idle_ADS.Lily_MF_Rifle_Idle_ADS"
NATIVE_LILY_ANIM_CLASS = "/Script/ZeroStrafe.ZeroStrafeLilyAnimInstance"
SM_RIFLE_PATH = "/Game/ZeroStrafe/Weapons/HeroRifle/SM_HeroRifle.SM_HeroRifle"
SKM_MANNY_PATH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"
RTG_PATH = "/Game/ZeroStrafe/Characters/Rigs/RTG_MannyToLily.RTG_MannyToLily"
OUT_ANIM_DIR = "/Game/ZeroStrafe/Characters/Lily/Anims"

CORE_ANIMS = [
    "/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS",
    "/Game/Characters/Mannequins/Anims/Rifle/MM_Rifle_Fire",
    "/Game/Characters/Mannequins/Anims/Rifle/MM_Rifle_Reload",
    "/Game/Characters/Mannequins/Anims/Rifle/MM_Rifle_Equip",
    "/Game/Characters/Mannequins/Anims/Rifle/MM_Rifle_DryFire",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Fwd",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Bwd",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Left",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Right",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Fwd_Left",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Fwd_Right",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Bwd_Left",
    "/Game/Characters/Mannequins/Anims/Rifle/Jog/MF_Rifle_Jog_Bwd_Right",
    "/Game/Characters/Mannequins/Anims/Rifle/Walk/MF_Rifle_Walk_Fwd",
    "/Game/Characters/Mannequins/Anims/Rifle/Walk/MF_Rifle_Walk_Bwd",
    "/Game/Characters/Mannequins/Anims/Rifle/Walk/MF_Rifle_Walk_Left",
    "/Game/Characters/Mannequins/Anims/Rifle/Walk/MF_Rifle_Walk_Right",
    "/Game/Characters/Mannequins/Anims/Rifle/Jump/MM_Rifle_Jump_Start",
    "/Game/Characters/Mannequins/Anims/Rifle/Jump/MM_Rifle_Jump_Fall_Loop",
    "/Game/Characters/Mannequins/Anims/Rifle/Jump/MM_Rifle_Jump_Fall_Land",
    "/Game/Characters/Mannequins/Anims/Rifle/HitReact/MM_HitReact_Front_Med_01",
    "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
    "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Dash",
]


def retarget_core_anims():
    if not EAL.does_directory_exist(OUT_ANIM_DIR):
        EAL.make_directory(OUT_ANIM_DIR)
    manny = ue.load_asset(SKM_MANNY_PATH)
    lily = ue.load_asset(SK_LILY_PATH)
    rtg = ue.load_asset(RTG_PATH)
    if not (manny and lily and rtg):
        print(f"[mvp-setup] ERROR missing retarget inputs: manny={manny} lily={lily} rtg={rtg}")
        return 0

    force_retarget = os.environ.get("ZS_FORCE_RETARGET") == "1"
    reg = ue.AssetRegistryHelpers.get_asset_registry()
    to_retarget = []
    skipped = 0
    for anim_pkg in CORE_ANIMS:
        base = anim_pkg.rsplit("/", 1)[-1]
        dst = f"{OUT_ANIM_DIR}/Lily_{base}"
        if EAL.does_asset_exist(dst):
            if force_retarget:
                EAL.delete_asset(dst)
            else:
                skipped += 1
                continue
        ad = EAL.find_asset_data(anim_pkg)
        if ad and ad.is_valid():
            to_retarget.append(ad)
        else:
            print(f"[mvp-setup] WARNING anim not found: {anim_pkg}")

    created = 0
    if to_retarget:
        res = ue.IKRetargetBatchOperation.duplicate_and_retarget(
            assets_to_retarget=to_retarget,
            source_mesh=manny,
            target_mesh=lily,
            ik_retarget_asset=rtg,
            search="",
            replace="",
            prefix="Lily_",
            suffix="",
        )
        print(f"[mvp-setup] duplicate_and_retarget returned {len(res)} asset(s)")
        for ad in res:
            src_pkg = str(ad.package_name)
            name = str(ad.asset_name)
            dst_pkg = f"{OUT_ANIM_DIR}/{name}"
            if src_pkg != dst_pkg:
                if EAL.does_asset_exist(dst_pkg):
                    EAL.delete_asset(dst_pkg)
                ok = EAL.rename_asset(src_pkg, dst_pkg)
                if ok:
                    EAL.save_asset(dst_pkg)
                    created += 1
                else:
                    print(f"[mvp-setup] WARNING failed to move {src_pkg} -> {dst_pkg}")
            else:
                EAL.save_asset(dst_pkg)
                created += 1

    # Ensure consistent in-place root lock on non-additive retargeted anims so CharacterMovementComponent
    # drives capsule motion without stray root-motion drift or RefPose scale mismatches.
    normalized = 0
    for anim_pkg in CORE_ANIMS:
        base = anim_pkg.rsplit("/", 1)[-1]
        dst = f"{OUT_ANIM_DIR}/Lily_{base}"
        anim = ue.load_asset(dst)
        if isinstance(anim, ue.AnimSequence):
            try:
                add_type = anim.get_editor_property("additive_anim_type")
                anim.set_editor_property("enable_root_motion", False)
                if add_type == ue.AdditiveAnimationType.AAT_NONE:
                    anim.set_editor_property("force_root_lock", True)
                    anim.set_editor_property("root_motion_root_lock", ue.RootMotionRootLock.REF_POSE)
                else:
                    anim.set_editor_property("force_root_lock", False)
                EAL.save_loaded_asset(anim)
                normalized += 1
            except Exception as exc:
                print(f"[mvp-setup] WARNING root-lock normalize {base}: {exc}")
    print(f"[mvp-setup] retarget complete: created={created}, already_existed={skipped}, root_lock_normalized={normalized}")
    return created + skipped


def ensure_weapon_socket():
    skel = ue.load_asset(SK_LILY_SKEL_PATH)
    idle_anim = ue.load_asset(IDLE_ADS_ANIM_PATH)
    if not skel:
        print(f"[mvp-setup] ERROR missing skeleton: {SK_LILY_SKEL_PATH}")
        return False
    ok = ue.ZeroStrafeLilyAnimInstance.ensure_weapon_socket_from_anim(
        skel,
        idle_anim,
        "WeaponSocket",
        "手首_R",
        "手首_L",
        "中指１_R",
        5.0,
    )
    if not ok:
        print("[mvp-setup] ERROR ensure_weapon_socket_from_anim returned False")
        return False
    saved_skel = EAL.save_loaded_asset(skel)
    lily = ue.load_asset(SK_LILY_PATH)
    saved_mesh = EAL.save_loaded_asset(lily) if lily else False
    print(f"[mvp-setup] WeaponSocket ensured & saved: skel={saved_skel}, mesh={saved_mesh}")
    return bool(saved_skel)


def wire_player_blueprint():
    bp = ue.load_asset(BP_CHAR_PATH)
    lily = ue.load_asset(SK_LILY_PATH)
    rifle = ue.load_asset(SM_RIFLE_PATH)
    anim_cls = ue.load_class(None, NATIVE_LILY_ANIM_CLASS)
    if not (bp and lily and rifle and anim_cls):
        print(f"[mvp-setup] ERROR missing BP inputs: bp={bp} lily={lily} rifle={rifle} anim_cls={anim_cls}")
        return False

    gc = ue.EditorAssetLibrary.load_blueprint_class(BP_CHAR_PATH)
    cdo = ue.get_default_object(gc) if gc else None
    if not cdo:
        print("[mvp-setup] ERROR could not load BP_ThirdPersonCharacter CDO")
        return False

    mesh_comp = cdo.get_editor_property("mesh")
    if mesh_comp:
        mesh_comp.set_skeletal_mesh_asset(lily)
        mesh_comp.set_editor_property("anim_class", anim_cls)
        print(f"[mvp-setup] BP Mesh set to {lily.get_name()}, AnimClass={anim_cls.get_path_name()}")

    rifle_set = False
    for smc in cdo.get_components_by_class(ue.StaticMeshComponent):
        if smc.get_name() == "Rifle":
            smc.set_static_mesh(rifle)
            smc.set_relative_scale3d(ue.Vector(1.0, 1.0, 1.0))
            rifle_set = True
            print(f"[mvp-setup] BP Rifle StaticMesh set to {rifle.get_name()}, scale=(1,1,1)")
            break
    if not rifle_set:
        print("[mvp-setup] WARNING Rifle StaticMeshComponent not found on CDO")

    ue.BlueprintEditorLibrary.compile_blueprint(bp)
    saved = EAL.save_loaded_asset(bp)
    print(f"[mvp-setup] BP_ThirdPersonCharacter compiled & saved={saved}")
    return bool(saved)


if __name__ == "__main__":
    retarget_core_anims()
    ensure_weapon_socket()
    wire_player_blueprint()
