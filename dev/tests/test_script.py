"""Offline test of auto_fullscreener.py with a fake obspython module (no OBS needed).

    python dev/tests/test_script.py
"""
import os
import platform
import sys
import types

# -- fake obspython: only what the script uses, recording what it is asked to do --
fake = types.ModuleType("obspython")
fake.LOG_INFO, fake.LOG_WARNING = 300, 200
fake.OBS_FRONTEND_EVENT_FINISHED_LOADING = 26
fake.OBS_SOURCE_VIDEO = 1
fake.locale = "en-US"
fake.logs, fake.opened, fake.timers, fake.removed_timers = [], [], [], []
fake.sources, fake.removed, fake.released = {}, [], []
fake.known_source_ids = {"text_ft2_source_v2", "color_source_v3"}
fake.hotkeys, fake.event_callbacks = {}, []


class Data(dict):
    """obs_data stand-in with defaults."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.defaults = {}

    def read(self, key, fallback):
        return self.get(key, self.defaults.get(key, fallback))


fake.obs_get_locale = lambda: fake.locale
fake.script_log = lambda level, message: fake.logs.append((level, message))
fake.obs_data_create = Data
fake.obs_data_release = lambda data: None
fake.obs_data_get_string = lambda data, key: data.read(key, "")
fake.obs_data_get_int = lambda data, key: data.read(key, 0)
fake.obs_data_get_bool = lambda data, key: data.read(key, False)
fake.obs_data_set_string = fake.obs_data_set_int = fake.obs_data_set_obj = lambda data, key, value: data.__setitem__(key, value)
fake.obs_data_set_default_bool = fake.obs_data_set_default_int = fake.obs_data_set_default_string = \
    lambda data, key, value: data.defaults.__setitem__(key, value)
fake.obs_data_get_array = lambda data, key: list(data.get(key, []))
fake.obs_data_array_count = len
fake.obs_data_array_release = lambda array: None
fake.obs_data_set_array = lambda data, key, array: data.__setitem__(key, array)
fake.obs_frontend_open_projector = lambda kind, monitor, geometry, name: fake.opened.append((kind, monitor, geometry, name))
fake.obs_frontend_add_event_callback = fake.event_callbacks.append
fake.timer_add = lambda callback, ms: fake.timers.append((callback, ms))
fake.timer_remove = fake.removed_timers.append
fake.remove_current_callback = lambda: None
fake.obs_source_get_display_name = lambda source_id: "x" if source_id in fake.known_source_ids else None


def _create_source(source_id, name, settings, hotkeys):
    fake.sources[name] = (source_id, dict(settings))
    return name


fake.obs_source_create = _create_source
fake.obs_source_remove = fake.removed.append
fake.obs_source_release = fake.released.append


def _register_hotkey(name, description, callback):
    fake.hotkeys[name] = (description, callback)
    return 7


fake.obs_hotkey_register_frontend = _register_hotkey
fake.loaded_bindings = []
fake.obs_hotkey_load = lambda hotkey, array: fake.loaded_bindings.append(array)
fake.obs_hotkey_save = lambda hotkey: ["binding"]
sys.modules["obspython"] = fake

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import auto_fullscreener as af  # noqa: E402

passed = failed = 0


def check(ok, name, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print("FAIL " + name + (f"  [{detail}]" if detail != "" else ""))


TWO = [{"x": 0, "y": 0, "width": 1920, "height": 1080, "primary": False},
       {"x": 1920, "y": 0, "width": 2560, "height": 1440, "primary": True}]
af.detect_displays = lambda: af.order_like_obs(TWO)

# -- displays ---------------------------------------------------------------------
xrandr = """Monitors: 3
 0: +DP-2 1920/527x1080/296+2560+0  DP-2
 1: +*DP-1 2560/597x1440/336+0+0  DP-1
 2: +HDMI-1 1280/300x720/200+-1280+0  HDMI-1
"""
parsed = af.parse_xrandr(xrandr)
check(len(parsed) == 3 and parsed[1]["primary"] and parsed[1]["width"] == 2560 and parsed[2]["x"] == -1280, "xrandr output parsed", parsed)
ordered = af.order_like_obs(parsed)
check([d["width"] for d in ordered] == [2560, 1920, 1280], "primary display first, the rest in reported order", ordered)
check(af.order_like_obs([]) == [] and af.parse_xrandr("garbage") == [], "nothing found gives an empty list")
no_primary = [dict(d, primary=False) for d in parsed]
check(af.order_like_obs(no_primary) == no_primary, "without a primary the order is kept")
check(af.display_label(0, af.detect_displays()) == "Display 1: 2560x1440 @ 1920,0 (primary)", "label of a detected display",
      af.display_label(0, af.detect_displays()))
check(af.display_label(4, af.detect_displays()) == "Display 5 (not connected)", "label beyond the detected displays")
check(af.display_label(2, []) == "Display 3", "label without detection")
fake.locale = "de-DE"
check(af.display_label(0, af.detect_displays()).startswith("Bildschirm 1:") and "Hauptbildschirm" in af.display_label(0, af.detect_displays()),
      "German labels")
fake.locale = "en-US"
check(set(af.TEXTS["en"]) == set(af.TEXTS["de"]), "English and German texts have the same keys",
      set(af.TEXTS["en"]) ^ set(af.TEXTS["de"]))
if platform.system() == "Windows":
    real = af._windows_displays()
    check(len(real) >= 1 and sum(d["primary"] for d in real) == 1 and all(d["width"] > 0 for d in real), "Windows displays via ctypes", real)
if platform.system() == "Darwin":
    real = af._mac_displays()
    check(len(real) >= 1 and sum(d["primary"] for d in real) == 1 and all(d["width"] > 0 for d in real), "macOS displays via CoreGraphics", real)
    print("macOS displays:", real)

# -- loading ------------------------------------------------------------------------
settings = Data(projector_start_hotkey=["old binding"])
af.script_defaults(settings)
af.script_load(settings)
af.script_update(settings)
check(af.HOTKEY_ID in fake.hotkeys and fake.loaded_bindings == [["old binding"]], "hotkey registered, binding of 1.0 taken over",
      fake.loaded_bindings)
af.script_save(settings)
check(settings["open_projector_hotkey"] == ["binding"], "hotkey binding saved")
check(fake.timers == [] and fake.opened == [], "loading or changing settings opens nothing")
check(af.VERSION in af.script_description(), "description names the version")

# -- start with OBS --------------------------------------------------------------------
event = fake.event_callbacks[0]
event(fake.OBS_FRONTEND_EVENT_FINISHED_LOADING)
check(fake.timers == [], "auto start is off by default")
af.script_load(settings)
settings["start_with_obs"] = True
settings["startup_seconds"] = 4
event(fake.OBS_FRONTEND_EVENT_FINISHED_LOADING + 1)
check(fake.timers == [], "other events are ignored")
event(fake.OBS_FRONTEND_EVENT_FINISHED_LOADING)
check(len(fake.timers) == 1 and fake.timers[0][1] == 4000, "delay starts when OBS has finished loading", fake.timers)
event(fake.OBS_FRONTEND_EVENT_FINISHED_LOADING)
check(len(fake.timers) == 1, "only once per start")
fake.timers[0][0]()
check(fake.opened == [("Preview", 0, "", "")], "the timer opens the projector", fake.opened)

# -- projector types -------------------------------------------------------------------
fake.opened.clear()
for kind, expected in (("preview", "Preview"), ("program", "StudioProgram"), ("multiview", "Multiview")):
    settings["projector_type"] = kind
    settings["monitor"] = 1
    check(af.open_projector() is True and fake.opened[-1] == (expected, 1, "", ""), f"{kind} projector", fake.opened[-1:])
settings["projector_type"] = "scene"
check(af.open_projector() is False, "scene projector needs a scene")
settings["scene"] = "Main"
check(af.open_projector() is True and fake.opened[-1] == ("Scene", 1, "", "Main"), "scene projector")
settings["projector_type"], settings["source"] = "source", "Camera"
check(af.open_projector() is True and fake.opened[-1] == ("Source", 1, "", "Camera"), "source projector")
settings["projector_type"] = "preview"
settings["monitor"] = 2
count = len(fake.opened)
check(af.open_projector() is False and len(fake.opened) == count, "a display that is not connected opens nothing")
settings["monitor"] = 0

# -- hotkey ------------------------------------------------------------------------------
count = len(fake.opened)
fake.hotkeys[af.HOTKEY_ID][1](False)
check(len(fake.opened) == count, "key release opens nothing")
fake.hotkeys[af.HOTKEY_ID][1](True)
check(len(fake.opened) == count + 1, "key press opens the projector")

# -- test image ----------------------------------------------------------------------------
fake.timers.clear()
af.test_display()
check(af.TEST_SOURCE_NAME in fake.sources and fake.sources[af.TEST_SOURCE_NAME][0] == "text_ft2_source_v2", "text source created")
check("Display 1" in fake.sources[af.TEST_SOURCE_NAME][1]["text"], "test image names the display", fake.sources[af.TEST_SOURCE_NAME][1])
check(fake.opened[-1] == ("Source", 0, "", af.TEST_SOURCE_NAME) and fake.timers[-1][1] == af.TEST_SECONDS * 1000, "source projector and timer")
count = len(fake.opened)
af.test_display()
check(len(fake.opened) == count, "second click while showing is ignored")
fake.timers[-1][0]()
check(fake.removed == [af.TEST_SOURCE_NAME] and fake.released == [af.TEST_SOURCE_NAME] and af._test_source is None, "source removed after the delay")
fake.known_source_ids = {"color_source_v3"}
af.test_display()
check(fake.sources[af.TEST_SOURCE_NAME][0] == "color_source_v3", "falls back to a colour source without a text source")
af.script_unload()
check(len(fake.removed) == 2 and af._test_source is None, "unloading removes a test source that is still showing")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
