"""Live check of Auto Fullscreener inside a real OBS Studio.

OBS is started with the script configured to open a projector one second after
start-up. The check then looks at the windows OBS really opened.

    docker build -t obs-rig dev/rig
    docker run --rm -e RIG_SCRIPTS=auto_fullscreener.py \
        -e RIG_SCRIPT_SETTINGS='{"auto_fullscreener.py": {"start_with_obs": true, "startup_seconds": 1}}' \
        -v "$PWD":/work obs-rig dev/tests/obs_live_check.py
"""
import ast
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rig"))
from obsrig import Checks, Rig  # noqa: E402

MOD = "auto_fullscreener"


def projectors() -> list[str]:
    return [title for title in Rig.window_titles() if "projector" in title.lower()]


def wait_for(condition, seconds: float) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(0.25)
    return condition()


def main() -> int:
    t = Checks()
    rig = Rig()
    print(rig.version())

    def opened() -> int:
        return (rig.log_text() or "").count("[Auto Fullscreener] opened")

    t.check("script loaded", "[Auto Fullscreener] v" in (rig.log_text() or ""))
    t.check("projector opens after OBS has started", wait_for(lambda: opened() == 1 and len(projectors()) == 1, 12),
            (opened(), projectors()))
    time.sleep(2.5)
    t.check("it opens only once", opened() == 1 and len(projectors()) == 1, (opened(), projectors()))

    rig.cl.trigger_hot_key_by_name("auto_fullscreener.open_projector")
    t.check("hotkey opens a projector (once per key press)", wait_for(lambda: opened() == 2, 5) and not wait_for(lambda: opened() > 2, 1.5),
            opened())

    def set_string(key: str, value: str) -> None:
        rig.py_eval(MOD, f'obs.obs_data_set_string(_settings, "{key}", "{value}")')

    rig_displays = ""
    rig.scene("Fullscreener Test Scene")
    try:
        set_string("projector_type", "scene")
        set_string("scene", "Fullscreener Test Scene")
        t.check("scene projector opens", rig.py_eval(MOD, "open_projector()") == "True"
                and wait_for(lambda: any("Fullscreener Test Scene" in title for title in projectors()), 5), projectors())
        set_string("scene", "")
        t.check("scene projector without a scene opens nothing", rig.py_eval(MOD, "open_projector()") == "False")
        for kind in ("program", "multiview", "preview"):
            set_string("projector_type", kind)
            t.check(f"{kind} projector opens", rig.py_eval(MOD, "open_projector()") == "True")
        set_string("projector_type", "nonsense")
        t.check("unknown type falls back to preview", rig.py_eval(MOD, "open_projector()") == "True")

        # the test button: a temporary source in a projector that closes by itself
        before = len(projectors())
        rig.py_eval(MOD, "test_display()")
        t.check("test image opens a projector", wait_for(lambda: any("Auto Fullscreener Test" in title for title in projectors()), 5),
                projectors())
        rig.py_eval(MOD, "test_display()")
        t.check("a second click while it shows is ignored", sum("Auto Fullscreener Test" in title for title in projectors()) == 1)
        t.check("test projector closes by itself", wait_for(lambda: not any("Auto Fullscreener Test" in title for title in projectors()), 8),
                projectors())
        t.check("other projectors stay open", len(projectors()) == before, (before, len(projectors())))
        names = [i["inputName"] for i in rig.cl.get_input_list().inputs]
        t.check("test source is gone", "Auto Fullscreener Test" not in names, names)

        t.check("properties build", rig.py_eval(MOD, "obs.obs_properties_destroy(script_properties())") == "None")
        rig_displays = rig.py_eval(MOD, "detect_displays()")
        rig.py_eval(MOD, 'obs.obs_data_set_int(_settings, "monitor", 3)')
        set_string("projector_type", "preview")
        t.check("a display that is not connected opens nothing", rig.py_eval(MOD, "open_projector()") == "False")
        rig.py_eval(MOD, 'obs.obs_data_set_int(_settings, "monitor", 0)')
        t.check("description names the version", rig.py_eval(MOD, "VERSION in script_description()") == "True")
    finally:
        rig.cleanup()

    log = rig.log_text() or ""
    bad = [ln for ln in log.splitlines() if any(word in ln for word in ("Traceback", "Python failure", "detection failed"))]
    t.check("no Python errors in the OBS log", not bad, bad[:4])
    found = ast.literal_eval(rig_displays) if rig_displays.startswith("[") else []
    t.check("the display OBS runs on is detected", len(found) >= 1 and all(d["width"] > 0 and d["height"] > 0 for d in found), rig_displays)
    return t.summary()


if __name__ == "__main__":
    sys.exit(main())
