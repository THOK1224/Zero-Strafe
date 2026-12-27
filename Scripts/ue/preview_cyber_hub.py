"""在独立 UE 编辑器会话用实际关卡、光照和材质截图，退出时不保存相机。"""
from pathlib import Path
from time import monotonic

import unreal as ue

OUTPUT = Path(__file__).resolve().parents[2] / "RawAssets/Environments/CyberHub"
VIEWS = [
    ("Lvl_CyberHub_S01", "preview_s01", (-4900,-4400,2360), (0,1300,800)),
    ("Lvl_CyberHub_S01", "preview_plaza", (-3510,-1180,245), (0,650,1070)),
    ("Lvl_CyberHub_S01", "preview_bridge", (-4510,6130,2950), (-970,3120,630)),
    ("Lvl_CyberHub_S01", "preview_gate", (-1350,9200,320), (0,11900,395)),
    ("Lvl_CyberHub_S01", "preview_tunnel", (-1250,-3550,-425), (500,-3150,-455)),
    ("Lvl_CyberKit_Test", "preview_test", (-2160,-2280,1370), (0,80,380)),
]


def _captures():
    editor = ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    for level, name, pos, target in VIEWS:
        if editor.get_editor_world().get_name() != level:
            assert ue.EditorLoadingAndSavingUtils.load_map("/Game/ZeroStrafe/Maps/" + level)
        location = ue.Vector(*pos)
        rotation = ue.MathLibrary.find_look_at_rotation(location, ue.Vector(*target))
        camera = actors.spawn_actor_from_class(ue.CameraActor, location, rotation, transient=True)
        camera.get_component_by_class(ue.CameraComponent).set_field_of_view(78.)
        path = OUTPUT / (name+".png")
        task = ue.AutomationLibrary.take_high_res_screenshot(1600,900,str(path),camera,delay=1.5)
        start = monotonic()
        while not task.is_task_done():
            if monotonic()-start > 100:
                raise TimeoutError(name)
            yield
        actors.destroy_actor(camera)
        print(f"CYBER captured {name}")
        yield


def capture_tick(delta):
    """每次视口完成绘制后再换相机。"""
    try:
        next(Captures)
    except Exception as exc:
        ue.unregister_slate_post_tick_callback(Handle)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        if not isinstance(exc, StopIteration):
            raise


if __name__ == "__main__":
    Captures = _captures()
    ue.EditorPythonScripting.set_keep_python_script_alive(True)
    Handle = ue.register_slate_post_tick_callback(capture_tick)
