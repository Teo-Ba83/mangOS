#!/usr/bin/python3
# Run inside the image with a display (xvfb-run) and a D-Bus session: python3 tests/test_menubar.py
# Pieces of the MangOS menu bar that can be checked without real apps:
# settings file, clock format, tray icon pixels, the AppMenu registrar.
import datetime, json, os, runpy, tempfile
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
ns = runpy.run_path("/usr/bin/mangos-menubar", run_name="menubar")
GLib = ns["GLib"]
ok = fail = 0


def check(name, cond):
    global ok, fail
    print(("PASS " if cond else "FAIL ") + name, flush=True)
    ok, fail = ok + bool(cond), fail + (not cond)


# settings: defaults, then a saved change, unknown keys ignored
c = ns["load_cfg"]()
check("defaults", c == ns["DEFAULTS"])
cfg_path = os.path.join(os.environ["XDG_CONFIG_HOME"], "mangos", "menubar.json")
check("config path follows XDG_CONFIG_HOME", ns["CFG"] == cfg_path)
c["clock_seconds"] = True
ns["save_cfg"](c)
c2 = ns["load_cfg"]()
check("saved setting read back", c2["clock_seconds"] is True and c2["battery_percent"] is True)
with open(cfg_path, "w") as f:
    json.dump({"clock_24h": False, "bogus": 1}, f)
c3 = ns["load_cfg"]()
check("unknown keys ignored", "bogus" not in c3 and c3["clock_24h"] is False)
with open(cfg_path, "w") as f:
    f.write("{broken")
check("broken file -> defaults", ns["load_cfg"]() == ns["DEFAULTS"])


# clock format
class FakeClock:
    fmt = ns["Clock"].fmt
fc = FakeClock()
fc.cfg = dict(ns["DEFAULTS"])
check("clock default format", fc.fmt() == "%a %-d %b  %H:%M")
fc.cfg.update(clock_weekday=False, clock_date=False, clock_seconds=True)
check("clock time only with seconds", fc.fmt() == "%H:%M:%S")
fc.cfg.update(clock_24h=False, clock_seconds=False)
check("clock 12-hour", fc.fmt() == "%-I:%M %p")
check("clock format renders", bool(datetime.datetime(2026, 12, 14, 9, 5).strftime(fc.fmt())))

# tray icon pixels: StatusNotifierItem sends ARGB32 big-endian
red = bytes([255, 255, 0, 0]) * (16 * 16)
pb = ns["Tray"].pixmap([(16, 16, red)])
px = pb.get_pixels()
check("ARGB -> RGBA", pb.get_width() == 16 and tuple(px[:4]) == (255, 0, 0, 255))
big = ns["Tray"].pixmap([(8, 8, bytes(4 * 64)), (32, 32, bytes([255, 0, 255, 0]) * 1024)])
check("closest size scaled to 16", big.get_width() == 16 and tuple(big.get_pixels()[:4])[:3] == (0, 255, 0))
check("no pixmap -> None", ns["Tray"].pixmap([]) is None)


# the AppMenu registrar inside the bar
class Inv:
    def __init__(self): self.value = self.error = None
    def return_value(self, v): self.value = v
    def return_dbus_error(self, n, m): self.error = n


class FakeGM:
    on_reg_call = ns["GlobalMenu"].on_reg_call
    emit_reg = lambda self, *a: None
    on_owner = ns["GlobalMenu"].on_owner
    lookup = lambda self, *a: None
    window = None
    dynamic = []
    token = 0
gm = FakeGM(); gm.menus = {}
V = GLib.Variant
gm.on_reg_call(None, ":1.42", "/", "", "RegisterWindow", V("(uo)", (77, "/MenuBar/1")), Inv())
inv = Inv(); gm.on_reg_call(None, ":1.9", "/", "", "GetMenuForWindow", V("(u)", (77,)), inv)
check("registered window found", inv.value.unpack() == (":1.42", "/MenuBar/1"))
inv = Inv(); gm.on_reg_call(None, ":1.9", "/", "", "GetMenuForWindow", V("(u)", (5,)), inv)
check("unknown window -> empty", inv.value.unpack() == ("", "/"))
inv = Inv(); gm.on_reg_call(None, ":1.9", "/", "", "GetMenus", V("()", ()), inv)
check("GetMenus lists it", inv.value.unpack() == ([(77, ":1.42", "/MenuBar/1")],))
gm.on_owner(None, "", "", "", "NameOwnerChanged", V("(sss)", (":1.42", ":1.42", "")))
check("app gone -> forgotten", 77 not in gm.menus)
gm.on_reg_call(None, ":1.50", "/", "", "RegisterWindow", V("(uo)", (78, "/M")), Inv())
gm.on_reg_call(None, ":1.50", "/", "", "UnregisterWindow", V("(u)", (78,)), Inv())
check("unregister", 78 not in gm.menus)
inv = Inv(); gm.on_reg_call(None, ":1.9", "/", "", "Nope", V("()", ()), inv)
check("unknown method -> error", inv.error is not None)

print(f"{ok}/{ok + fail} passed")
raise SystemExit(1 if fail else 0)
