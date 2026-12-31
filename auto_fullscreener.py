"""Auto Fullscreener for OBS Studio

Opens a fullscreen projector (preview, program, a scene, a source or the
multiview) on a chosen display: automatically when OBS starts, with a hotkey or
with a button.

Author:  TheGeekFreaks
Version: 2.0.0
License: GPL-3.0
Source:  https://github.com/The-Geek-Freaks/Auto-Fullscreener
"""
import platform
import re
import subprocess

import obspython as obs

VERSION = "2.0.0"
HOTKEY_ID = "auto_fullscreener.open_projector"
TEST_SOURCE_NAME = "Auto Fullscreener Test"
TEST_SECONDS = 3
MAX_DISPLAYS = 10  # OBS itself supports projectors on up to ten displays

# value of the "projector_type" setting -> type name of obs_frontend_open_projector
PROJECTOR_TYPES = {
    "preview": "Preview",
    "program": "StudioProgram",
    "scene": "Scene",
    "source": "Source",
    "multiview": "Multiview",
}

TEXTS = {
    "en": {
        "description": "Opens a fullscreen projector on a chosen display: when OBS starts, with a hotkey "
                       "(Settings &rarr; Hotkeys &rarr; <i>%s</i>) or with the button below.",
        "startup": "Startup",
        "start_with_obs": "Open the projector when OBS starts",
        "start_with_obs_tip": "Opens the projector once after OBS has finished loading. If OBS also restores projectors "
                              "on its own (Settings → General → Projectors → Save projectors on exit), switch that off "
                              "to avoid a second projector.",
        "startup_seconds": "Delay after start (seconds)",
        "startup_seconds_tip": "Time to wait after OBS has finished loading, for displays that wake up slowly.",
        "display": "Display",
        "monitor": "Display",
        "monitor_tip": "The numbers match the display list in the OBS menu “Fullscreen Projector”.",
        "refresh": "Refresh lists",
        "test": "Show test image on this display (%d s)",
        "projector": "Projector",
        "projector_type": "Show",
        "type_preview": "Preview",
        "type_program": "Program (Studio Mode output)",
        "type_scene": "A scene",
        "type_source": "A source",
        "type_multiview": "Multiview",
        "scene": "Scene",
        "source": "Source",
        "open_now": "Open projector now",
        "hotkey": "Auto Fullscreener: open projector",
        "info": "Auto Fullscreener %s · A projector is closed with Esc or a right click on it; OBS offers no way "
                "for scripts to close it.",
        "display_label": "Display %d: %s",
        "display_unknown": "Display %d",
        "display_missing": "Display %d (not connected)",
        "primary": "primary",
        "test_text": "Auto Fullscreener\n%s",
        "log_opened": "opened %s projector on display %d",
        "log_no_name": "no %s selected, nothing opened",
        "log_bad_monitor": "display %d is not connected (%d found), nothing opened",
    },
    "de": {
        "description": "Öffnet einen Vollbild-Projektor auf einem gewählten Bildschirm: beim Start von OBS, per Hotkey "
                       "(Einstellungen &rarr; Hotkeys &rarr; <i>%s</i>) oder mit dem Knopf unten.",
        "startup": "Start",
        "start_with_obs": "Projektor beim Start von OBS öffnen",
        "start_with_obs_tip": "Öffnet den Projektor einmal, nachdem OBS fertig geladen hat. Stellt OBS Projektoren auch "
                              "selbst wieder her (Einstellungen → Allgemein → Projektoren → Projektoren beim Beenden "
                              "speichern), diese Option ausschalten, sonst öffnen sich zwei Projektoren.",
        "startup_seconds": "Verzögerung nach dem Start (Sekunden)",
        "startup_seconds_tip": "Wartezeit, nachdem OBS fertig geladen hat, für Bildschirme, die langsam aufwachen.",
        "display": "Bildschirm",
        "monitor": "Bildschirm",
        "monitor_tip": "Die Nummern entsprechen der Bildschirmliste im OBS-Menü „Vollbild-Projektor“.",
        "refresh": "Listen aktualisieren",
        "test": "Testbild auf diesem Bildschirm zeigen (%d s)",
        "projector": "Projektor",
        "projector_type": "Anzeigen",
        "type_preview": "Vorschau",
        "type_program": "Programm (Ausgabe im Studio-Modus)",
        "type_scene": "Eine Szene",
        "type_source": "Eine Quelle",
        "type_multiview": "Multiview",
        "scene": "Szene",
        "source": "Quelle",
        "open_now": "Projektor jetzt öffnen",
        "hotkey": "Auto Fullscreener: Projektor öffnen",
        "info": "Auto Fullscreener %s · Ein Projektor wird mit Esc oder einem Rechtsklick darauf geschlossen; OBS "
                "bietet Skripten keinen Weg, ihn zu schließen.",
        "display_label": "Bildschirm %d: %s",
        "display_unknown": "Bildschirm %d",
        "display_missing": "Bildschirm %d (nicht angeschlossen)",
        "primary": "Hauptbildschirm",
        "test_text": "Auto Fullscreener\n%s",
        "log_opened": "opened %s projector on display %d",
        "log_no_name": "no %s selected, nothing opened",
        "log_bad_monitor": "display %d is not connected (%d found), nothing opened",
    },
}

_settings = None        # script settings, owned by OBS for as long as the script is loaded
_hotkey = None
_test_source = None
_autostart_pending = False


def tr(key):
    locale = obs.obs_get_locale() or "en-US"
    lang = "de" if locale.lower().startswith("de") else "en"
    return TEXTS[lang].get(key) or TEXTS["en"][key]


def log(message, level=None):
    obs.script_log(obs.LOG_INFO if level is None else level, "[Auto Fullscreener] " + message)


# ---------------------------------------------------------------------------
# Displays, in the order OBS (Qt) numbers them: the primary display first, the
# others in the order the system reports them.
# ---------------------------------------------------------------------------
def _windows_displays():
    import ctypes
    from ctypes import wintypes

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]

    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                   ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    user32 = ctypes.windll.user32
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFOEXW)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, enum_proc, wintypes.LPARAM]
    user32.EnumDisplayMonitors.restype = wintypes.BOOL
    found = []

    def callback(hmonitor, _hdc, _rect, _lparam):
        info = MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(MONITORINFOEXW)
        if user32.GetMonitorInfoW(hmonitor, ctypes.byref(info)):
            r = info.rcMonitor
            found.append({"x": r.left, "y": r.top, "width": r.right - r.left, "height": r.bottom - r.top,
                          "primary": bool(info.dwFlags & 1)})
        return True

    user32.EnumDisplayMonitors(None, None, enum_proc(callback), 0)
    return found


XRANDR_LINE = re.compile(r"^\s*\d+:\s+\+(\*?)\S+\s+(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)")


def parse_xrandr(text):
    """Displays from the output of `xrandr --listmonitors`."""
    found = []
    for line in text.splitlines():
        match = XRANDR_LINE.match(line)
        if match:
            found.append({"x": int(match.group(4)), "y": int(match.group(5)), "width": int(match.group(2)),
                          "height": int(match.group(3)), "primary": match.group(1) == "*"})
    return found


def _linux_displays():
    result = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True, timeout=3)
    return parse_xrandr(result.stdout)


def _mac_displays():
    import ctypes
    import ctypes.util

    class CGRect(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double), ("width", ctypes.c_double), ("height", ctypes.c_double)]

    cg = ctypes.CDLL(ctypes.util.find_library("CoreGraphics"))
    cg.CGDisplayBounds.restype = CGRect
    cg.CGDisplayBounds.argtypes = [ctypes.c_uint32]
    cg.CGMainDisplayID.restype = ctypes.c_uint32
    ids = (ctypes.c_uint32 * 16)()
    count = ctypes.c_uint32(0)
    if cg.CGGetActiveDisplayList(16, ids, ctypes.byref(count)) != 0:
        return []
    main = cg.CGMainDisplayID()
    found = []
    for display in ids[:count.value]:
        b = cg.CGDisplayBounds(display)
        found.append({"x": int(b.x), "y": int(b.y), "width": int(b.width), "height": int(b.height),
                      "primary": display == main})
    return found


def order_like_obs(displays):
    """Primary display first, the others in reported order."""
    return [d for d in displays if d["primary"]][:1] + [d for d in displays if not d["primary"]] \
        if any(d["primary"] for d in displays) else list(displays)


def detect_displays():
    """List of displays in OBS order; empty if they cannot be determined."""
    system = platform.system()
    try:
        if system == "Windows":
            found = _windows_displays()
        elif system == "Darwin":
            found = _mac_displays()
        else:
            found = _linux_displays()
    except FileNotFoundError:
        return []  # no xrandr (for example a pure Wayland session): the list shows plain numbers
    except Exception as exc:  # noqa: BLE001 - detection is a convenience, never fatal
        log("display detection failed: %s" % exc, obs.LOG_WARNING)
        return []
    return order_like_obs(found)[:MAX_DISPLAYS]


def display_label(index, displays):
    if index < len(displays):
        d = displays[index]
        text = "%dx%d @ %d,%d" % (d["width"], d["height"], d["x"], d["y"])
        if d["primary"]:
            text += " (%s)" % tr("primary")
        return tr("display_label") % (index + 1, text)
    if displays:
        return tr("display_missing") % (index + 1)
    return tr("display_unknown") % (index + 1)


# ---------------------------------------------------------------------------
# Opening projectors
# ---------------------------------------------------------------------------
def open_projector():
    """Open the configured projector. Returns True if OBS was asked to open one."""
    if _settings is None:
        return False
    kind = obs.obs_data_get_string(_settings, "projector_type")
    if kind not in PROJECTOR_TYPES:
        kind = "preview"
    monitor = obs.obs_data_get_int(_settings, "monitor")
    name = ""
    if kind in ("scene", "source"):
        name = obs.obs_data_get_string(_settings, kind)
        if not name:
            log(tr("log_no_name") % kind, obs.LOG_WARNING)
            return False
    displays = detect_displays()
    if monitor < 0 or (displays and monitor >= len(displays)):
        log(tr("log_bad_monitor") % (monitor + 1, len(displays)), obs.LOG_WARNING)
        return False
    obs.obs_frontend_open_projector(PROJECTOR_TYPES[kind], monitor, "", name)
    log(tr("log_opened") % (kind if not name else "%s '%s'" % (kind, name), monitor + 1))
    return True


def _autostart_timer():
    obs.remove_current_callback()
    open_projector()


def on_frontend_event(event):
    """Start the delay once OBS has finished loading. Loading the script later
    (adding it, reloading it, switching the scene collection) opens nothing."""
    global _autostart_pending
    if event != obs.OBS_FRONTEND_EVENT_FINISHED_LOADING or not _autostart_pending:
        return
    _autostart_pending = False
    if _settings is not None and obs.obs_data_get_bool(_settings, "start_with_obs"):
        delay = max(0, obs.obs_data_get_int(_settings, "startup_seconds"))
        obs.timer_add(_autostart_timer, max(1, delay * 1000))


def on_hotkey(pressed):
    if pressed:
        open_projector()


# ---------------------------------------------------------------------------
# Test image: a temporary source in a fullscreen projector. Removing the source
# makes OBS close the projector again.
# ---------------------------------------------------------------------------
def _release_test_source():
    global _test_source
    if _test_source is not None:
        obs.obs_source_remove(_test_source)
        obs.obs_source_release(_test_source)
        _test_source = None


def _test_timer():
    obs.remove_current_callback()
    _release_test_source()


def _create_test_source(label):
    text = tr("test_text") % label
    for source_id in ("text_gdiplus_v3", "text_gdiplus_v2", "text_ft2_source_v2"):
        if obs.obs_source_get_display_name(source_id):
            data = obs.obs_data_create()
            font = obs.obs_data_create()
            obs.obs_data_set_string(font, "face", "Arial" if "gdiplus" in source_id else "Sans Serif")
            obs.obs_data_set_int(font, "size", 96)
            obs.obs_data_set_obj(data, "font", font)
            obs.obs_data_set_string(data, "text", text)
            source = obs.obs_source_create(source_id, TEST_SOURCE_NAME, data, None)
            obs.obs_data_release(font)
            obs.obs_data_release(data)
            if source is not None:
                return source
    data = obs.obs_data_create()
    obs.obs_data_set_int(data, "color", 0xFF00A5FF)  # orange, 0xAABBGGRR
    source = obs.obs_source_create("color_source_v3", TEST_SOURCE_NAME, data, None)
    obs.obs_data_release(data)
    return source


def test_display(*_args):
    """Button: show a test image on the selected display for a few seconds."""
    global _test_source
    if _settings is None or _test_source is not None:
        return False
    monitor = obs.obs_data_get_int(_settings, "monitor")
    displays = detect_displays()
    if monitor < 0 or (displays and monitor >= len(displays)):
        log(tr("log_bad_monitor") % (monitor + 1, len(displays)), obs.LOG_WARNING)
        return False
    _test_source = _create_test_source(display_label(monitor, displays))
    if _test_source is None:
        log("could not create the test source", obs.LOG_WARNING)
        return False
    obs.obs_frontend_open_projector("Source", monitor, "", TEST_SOURCE_NAME)
    obs.timer_add(_test_timer, TEST_SECONDS * 1000)
    return False


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------
def _fill_displays(prop):
    obs.obs_property_list_clear(prop)
    displays = detect_displays()
    count = len(displays) if displays else MAX_DISPLAYS
    if _settings is not None:
        count = max(count, min(MAX_DISPLAYS, obs.obs_data_get_int(_settings, "monitor") + 1))
    for index in range(count):
        obs.obs_property_list_add_int(prop, display_label(index, displays), index)


def _fill_scenes(prop):
    obs.obs_property_list_clear(prop)
    obs.obs_property_list_add_string(prop, "", "")
    for name in obs.obs_frontend_get_scene_names() or []:
        obs.obs_property_list_add_string(prop, name, name)


def _fill_sources(prop):
    obs.obs_property_list_clear(prop)
    obs.obs_property_list_add_string(prop, "", "")
    names = []
    sources = obs.obs_enum_sources() or []
    for source in sources:
        if obs.obs_source_get_output_flags(source) & obs.OBS_SOURCE_VIDEO:
            name = obs.obs_source_get_name(source)
            if name and name != TEST_SOURCE_NAME:
                names.append(name)
    obs.source_list_release(sources)
    for name in sorted(names, key=str.lower):
        obs.obs_property_list_add_string(prop, name, name)


def _refresh_lists(props, *_args):
    _fill_displays(obs.obs_properties_get(props, "monitor"))
    _fill_scenes(obs.obs_properties_get(props, "scene"))
    _fill_sources(obs.obs_properties_get(props, "source"))
    return True


def _type_changed(props, _prop, settings):
    kind = obs.obs_data_get_string(settings, "projector_type")
    obs.obs_property_set_visible(obs.obs_properties_get(props, "scene"), kind == "scene")
    obs.obs_property_set_visible(obs.obs_properties_get(props, "source"), kind == "source")
    return True


def script_properties():
    props = obs.obs_properties_create()

    startup = obs.obs_properties_create()
    prop = obs.obs_properties_add_bool(startup, "start_with_obs", tr("start_with_obs"))
    obs.obs_property_set_long_description(prop, tr("start_with_obs_tip"))
    prop = obs.obs_properties_add_int(startup, "startup_seconds", tr("startup_seconds"), 0, 3600, 1)
    obs.obs_property_set_long_description(prop, tr("startup_seconds_tip"))
    obs.obs_properties_add_group(props, "startup_group", tr("startup"), obs.OBS_GROUP_NORMAL, startup)

    display = obs.obs_properties_create()
    monitors = obs.obs_properties_add_list(display, "monitor", tr("monitor"),
                                           obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_INT)
    obs.obs_property_set_long_description(monitors, tr("monitor_tip"))
    _fill_displays(monitors)
    obs.obs_properties_add_button(display, "test_projector", tr("test") % TEST_SECONDS, test_display)
    obs.obs_properties_add_group(props, "display_group", tr("display"), obs.OBS_GROUP_NORMAL, display)

    projector = obs.obs_properties_create()
    kinds = obs.obs_properties_add_list(projector, "projector_type", tr("projector_type"),
                                        obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)
    for kind in PROJECTOR_TYPES:
        obs.obs_property_list_add_string(kinds, tr("type_" + kind), kind)
    obs.obs_property_set_modified_callback(kinds, _type_changed)
    scenes = obs.obs_properties_add_list(projector, "scene", tr("scene"),
                                         obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)
    _fill_scenes(scenes)
    sources = obs.obs_properties_add_list(projector, "source", tr("source"),
                                          obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)
    _fill_sources(sources)
    obs.obs_properties_add_button(projector, "refresh_lists", tr("refresh"), _refresh_lists)
    obs.obs_properties_add_button(projector, "open_now", tr("open_now"), lambda *_args: open_projector() and False)
    obs.obs_properties_add_group(props, "projector_group", tr("projector"), obs.OBS_GROUP_NORMAL, projector)

    obs.obs_properties_add_text(props, "info", tr("info") % VERSION, obs.OBS_TEXT_INFO)
    return props


# ---------------------------------------------------------------------------
# Script entry points
# ---------------------------------------------------------------------------
def script_description():
    return ("<b>Auto Fullscreener</b> v%s<br/>%s<br/><br/>"
            "<a href=\"https://github.com/The-Geek-Freaks/Auto-Fullscreener\">GitHub</a> &middot; "
            "<a href=\"https://tgf.click/discord\">Discord</a>") % (VERSION, tr("description") % tr("hotkey"))


def script_defaults(settings):
    obs.obs_data_set_default_bool(settings, "start_with_obs", False)
    obs.obs_data_set_default_int(settings, "startup_seconds", 10)
    obs.obs_data_set_default_int(settings, "monitor", 0)
    obs.obs_data_set_default_string(settings, "projector_type", "preview")
    obs.obs_data_set_default_string(settings, "scene", "")
    obs.obs_data_set_default_string(settings, "source", "")


def script_update(settings):
    global _settings
    _settings = settings


def script_load(settings):
    global _settings, _hotkey, _autostart_pending
    _settings = settings
    _autostart_pending = True
    _hotkey = obs.obs_hotkey_register_frontend(HOTKEY_ID, tr("hotkey"), on_hotkey)
    # 1.0 stored the binding under "projector_start_hotkey"
    saved = obs.obs_data_get_array(settings, "open_projector_hotkey")
    if obs.obs_data_array_count(saved) == 0:
        obs.obs_data_array_release(saved)
        saved = obs.obs_data_get_array(settings, "projector_start_hotkey")
    obs.obs_hotkey_load(_hotkey, saved)
    obs.obs_data_array_release(saved)
    obs.obs_frontend_add_event_callback(on_frontend_event)
    log("v%s loaded" % VERSION)


def script_save(settings):
    if _hotkey is None:
        return
    saved = obs.obs_hotkey_save(_hotkey)
    obs.obs_data_set_array(settings, "open_projector_hotkey", saved)
    obs.obs_data_array_release(saved)


def script_unload():
    obs.timer_remove(_autostart_timer)
    obs.timer_remove(_test_timer)
    _release_test_source()
