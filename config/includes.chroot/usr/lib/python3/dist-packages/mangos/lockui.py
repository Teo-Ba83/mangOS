"""Look shared by the MangOS login screen (/usr/lib/mangos/greeter) and the
instant lock screen (/usr/lib/mangos/locker): the blurred wallpaper, the date
and the large clock, the round picture, the password field, the keyboard and
battery status at the top right."""
import os, pwd
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango, PangoCairo
import cairo
from mangos import LOGIN_DIR, blurred

DEFAULT_BG = "/usr/share/backgrounds/mangos/mangos-dark.png"
COLORS = ["#FF9F0A", "#0A84FF", "#30D158", "#BF5AF2", "#FF453A", "#5E5CE6"]

CSS = b"""
window { background: #1d1d1f; }
.gr-date { font-family: Inter; font-size: 22px; font-weight: 600; color: rgba(255,255,255,.88);
           text-shadow: 0 1px 6px rgba(0,0,0,.35); }
.gr-time { font-family: Inter; font-size: 112px; font-weight: 700; color: rgba(255,255,255,.90);
           text-shadow: 0 2px 16px rgba(0,0,0,.30); }
.gr-name { font-family: Inter; font-size: 16px; font-weight: 700; color: white; text-shadow: 0 1px 6px rgba(0,0,0,.5); }
.gr-hint { font-size: 12px; color: rgba(255,255,255,.80); text-shadow: 0 1px 4px rgba(0,0,0,.5); }
.gr-pass { border-radius: 999px; border: 1px solid rgba(255,255,255,.35); background: rgba(255,255,255,.22);
           color: white; caret-color: white; padding: 4px 14px; min-height: 26px; box-shadow: none; font-size: 13px; }
.gr-pass:focus { border-color: rgba(255,255,255,.6); }
.gr-pass image { color: rgba(255,255,255,.85); }
.gr-user { background: none; border: none; box-shadow: none; padding: 6px; border-radius: 16px; }
.gr-user:hover { background: rgba(255,255,255,.12); }
.gr-power { background: none; border: none; box-shadow: none; padding: 4px 10px; color: white; }
.gr-power-icon { background: rgba(255,255,255,.22); border-radius: 999px; padding: 9px; color: white; }
.gr-power:hover .gr-power-icon { background: rgba(255,255,255,.34); }
.gr-power label { font-size: 12px; color: rgba(255,255,255,.9); text-shadow: 0 1px 4px rgba(0,0,0,.5); }
.gr-status { font-size: 13px; font-weight: 600; color: white; text-shadow: 0 1px 4px rgba(0,0,0,.5); }
.gr-back { background: none; border: none; box-shadow: none; color: rgba(255,255,255,.85); font-size: 12px; }
"""


def install_css():
    p = Gtk.CssProvider(); p.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def round_pix(pix, size):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    cr.arc(size / 2, size / 2, size / 2, 0, 6.2832); cr.clip()
    if pix is not None:
        w, h = pix.get_width(), pix.get_height(); side = min(w, h)
        pix = pix.new_subpixbuf((w - side) // 2, (h - side) // 2, side, side).scale_simple(
            size, size, GdkPixbuf.InterpType.HYPER)
        Gdk.cairo_set_source_pixbuf(cr, pix, 0, 0); cr.paint()
    return Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)


def initials(name, size, seed=0):
    letters = "".join(w[0] for w in name.split()[:2]).upper() or "?"
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    cr.arc(size / 2, size / 2, size / 2, 0, 6.2832); cr.clip()
    r, g, b = hex_rgb(COLORS[seed % len(COLORS)])
    grad = cairo.LinearGradient(0, 0, 0, size)
    grad.add_color_stop_rgb(0, min(1, r + .12), min(1, g + .12), min(1, b + .12))
    grad.add_color_stop_rgb(1, r * .85, g * .85, b * .85)
    cr.set_source(grad); cr.paint()
    lay = PangoCairo.create_layout(cr)
    lay.set_font_description(Pango.FontDescription("Inter Semi-Bold %d" % int(size * .34)))
    lay.set_text(letters, -1)
    _ink, log = lay.get_pixel_extents()
    cr.set_source_rgb(1, 1, 1)
    cr.move_to((size - log.width) / 2 - log.x, (size - log.height) / 2 - log.y)
    PangoCairo.show_layout(cr, lay)
    return Gdk.pixbuf_get_from_surface(surf, 0, 0, size, size)


def avatar(image_path, name, size, seed=0):
    if image_path and os.path.isfile(image_path):
        try:
            return round_pix(GdkPixbuf.Pixbuf.new_from_file(image_path), size)
        except Exception:
            pass
    return initials(name, size, seed)


def login_picture(login):
    """The picture this user's session left in LOGIN_DIR, if it is really theirs."""
    path = os.path.join(LOGIN_DIR, login + ".jpg")
    try:
        st = os.stat(path)
        if st.st_uid == pwd.getpwnam(login).pw_uid and st.st_size < 4 * 1024 * 1024:
            return path
    except (OSError, KeyError):
        pass
    return None


def background(path, w, h):
    """The screen-sized, blurred and darkened picture behind everything."""
    path = path or DEFAULT_BG
    pix = blurred(GdkPixbuf.Pixbuf.new_from_file(path), w, h, amount=36 if path == DEFAULT_BG else 8)
    dark = pix.copy()
    black = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, w, h); black.fill(0x000000ff)
    black.composite(dark, 0, 0, w, h, 0, 0, 1, 1, GdkPixbuf.InterpType.NEAREST, 80)
    return dark


def clock_texts():
    now = GLib.DateTime.new_now_local()
    lang = os.environ.get("LANG", "")
    t = now.format("%-I:%M" if lang.startswith("en_US") else "%H:%M")
    d = now.format("%A %-d %B")
    return (d if lang.startswith("it") else d[:1].upper() + d[1:]), t


def status_text():
    """Keyboard layout and battery, as at the top right of the Mac's login screen."""
    parts = []
    try:
        for line in open("/etc/default/keyboard"):
            if line.startswith("XKBLAYOUT="):
                parts.append(line.split("=", 1)[1].strip().strip('"').split(",")[0].upper())
    except OSError:
        pass
    try:
        for b in sorted(os.listdir("/sys/class/power_supply")):
            base = "/sys/class/power_supply/" + b
            if open(base + "/type").read().strip() == "Battery":
                cap = open(base + "/capacity").read().strip()
                st = open(base + "/status").read().strip()
                parts.append(("⚡ " if st in ("Charging", "Full") else "") + cap + "%")
                break
    except OSError:
        pass
    return "     ".join(parts)


class Face(Gtk.Overlay):
    """Background, date and clock, status; `bottom` is left to the caller."""
    def __init__(self, w, h):
        super().__init__()
        self.W, self.H = w, h
        self.bg = Gtk.Image(); self.add(self.bg)
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.START,
                      margin_top=int(h * .07))
        self.date = Gtk.Label(); self.date.get_style_context().add_class("gr-date")
        self.time = Gtk.Label(); self.time.get_style_context().add_class("gr-time")
        top.pack_start(self.date, False, False, 0); top.pack_start(self.time, False, False, 0)
        self.add_overlay(top)
        self.status = Gtk.Label(halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=10, margin_end=16)
        self.status.get_style_context().add_class("gr-status"); self.add_overlay(self.status)
        self.bottom = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, halign=Gtk.Align.CENTER,
                              valign=Gtk.Align.END, margin_bottom=int(h * .07))
        self.add_overlay(self.bottom)
        self.bg_path = None
        self.tick(); self.update_status()

    def set_background(self, path, force=False):
        path = path or DEFAULT_BG
        if path == self.bg_path and not force:
            return
        self.bg_path = path
        try:
            self.bg.set_from_pixbuf(background(path, self.W, self.H))
        except Exception as e:
            print("mangos lock screen: background:", e, flush=True)

    def tick(self):
        d, t = clock_texts()
        self.date.set_text(d); self.time.set_text(t)
        return True

    def update_status(self):
        self.status.set_text(status_text())
        return True


def shake(widget, done=None):
    """The password field shakes, as on the Mac, after a wrong password."""
    offs = [14, -14, 10, -10, 6, -6, 2, 0]

    def step():
        if not offs:
            if done:
                done()
            return False
        o = offs.pop(0)
        widget.set_margin_start(max(0, o) * 2); widget.set_margin_end(max(0, -o) * 2)
        return True
    GLib.timeout_add(45, step)
