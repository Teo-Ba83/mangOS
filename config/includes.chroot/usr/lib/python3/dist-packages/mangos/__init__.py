"""Shared helpers for the small MangOS desktop tools."""
import locale, os

def is_italian():
    lang = os.environ.get("LANGUAGE") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    return lang.startswith("it")

def tr(en, it):
    """Tiny two-language translation helper (English default, Italian)."""
    return it if is_italian() else en

def read(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default

def os_release():
    data = {}
    for line in read("/etc/os-release").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            data[k] = v.strip('"')
    return data

CSS = b"""
.mangos-title { font-family: Inter; font-size: 26px; font-weight: 700; }
.mangos-subtitle { font-size: 13px; opacity: .65; }
.mangos-key { font-weight: 600; }
.mangos-value { opacity: .8; }
.mangos-card { border-radius: 14px; padding: 10px; border: 2px solid alpha(currentColor, .12); }
.mangos-card.selected { border-color: #0A84FF; }
button.suggested-action { background: #0A84FF; color: white; border-radius: 7px; padding: 4px 18px; border: none; }
"""

def load_css():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk
    p = Gtk.CssProvider(); p.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

# Keyboard shortcuts written the Mac way in menus: "<Primary><Shift>n" -> "⇧⌘N".
# keyd makes the Mac's Cmd key send Ctrl and Option send Alt, so Ctrl is ⌘.
_MAC_KEYS = {"BackSpace": "⌫", "Delete": "⌦", "Return": "↩", "KP_Enter": "⌤", "Escape": "⎋",
             "Tab": "⇥", "space": "Space", "Up": "↑", "Down": "↓", "Left": "←", "Right": "→",
             "Page_Up": "⇞", "Page_Down": "⇟", "Home": "↖", "End": "↘", "period": ".", "comma": ",",
             "plus": "+", "minus": "-", "equal": "=", "slash": "/", "backslash": "\\"}

def mac_keys(accel):
    """GTK accelerator string -> Mac symbols (order ⌃⌥⇧⌘ like macOS)."""
    import re
    mods = set(m.lower() for m in re.findall(r"<(\w+)>", accel))
    key = re.sub(r"<\w+>", "", accel)
    name = _MAC_KEYS.get(key, key.upper() if len(key) == 1 else key)
    out = ""
    if "super" in mods or "meta" in mods:
        out += "⌃"
    if "alt" in mods:
        out += "⌥"
    if "shift" in mods:
        out += "⇧"
    if mods & {"primary", "control", "ctrl"}:
        out += "⌘"
    return out + name

# Languages offered by Settings > Language, the Setup Assistant and the login screen.
LANGS = [("en_US.UTF-8", "English (US)"), ("en_GB.UTF-8", "English (UK)"),
         ("it_IT.UTF-8", "Italiano"), ("de_DE.UTF-8", "Deutsch"),
         ("fr_FR.UTF-8", "Français"), ("es_ES.UTF-8", "Español"),
         ("pt_PT.UTF-8", "Português"), ("pt_BR.UTF-8", "Português (Brasil)"),
         ("nl_NL.UTF-8", "Nederlands"), ("pl_PL.UTF-8", "Polski"),
         ("ro_RO.UTF-8", "Română"), ("uk_UA.UTF-8", "Українська")]

# Shared login pictures: each user's session leaves a small, already blurred
# copy of its wallpaper here (<user>.jpg, owned by the user), because the login
# screen runs as "lightdm" and cannot read home folders (mode 0700).
LOGIN_DIR = "/var/lib/mangos/login"


def wallpaper_path():
    """The wallpaper of the running session (xfdesktop), or the default one."""
    import subprocess
    try:
        out = subprocess.run(["xfconf-query", "-c", "xfce4-desktop", "-l", "-v"], capture_output=True,
                             text=True, timeout=5).stdout
        for line in out.splitlines():
            parts = line.split(None, 1)
            if len(parts) == 2 and parts[0].endswith("/last-image") and os.path.isfile(parts[1].strip()):
                return parts[1].strip()
    except Exception:
        pass
    mode = read(os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")),
                             "mangos", "appearance"), "light")
    return "/usr/share/backgrounds/mangos/mangos-%s.png" % ("dark" if mode == "dark" else "light")


def blurred(pix, width, height, amount=24):
    """A soft blur made only by scaling (cheap enough for the GMA X3100 era
    Macs: no shaders, a few milliseconds): fill width x height like a
    wallpaper, shrink a lot, grow back in steps."""
    from gi.repository import GdkPixbuf
    pw, ph = pix.get_width(), pix.get_height()
    s = max(width / pw, height / ph)
    cw, ch = max(1, int(pw * s)), max(1, int(ph * s))
    pix = pix.scale_simple(cw, ch, GdkPixbuf.InterpType.BILINEAR)
    pix = pix.new_subpixbuf((cw - width) // 2, (ch - height) // 2, width, height)
    w, h = width, height
    steps = []
    while w // 2 >= max(4, width // amount) and h // 2 >= 3:
        w, h = w // 2, h // 2
        pix = pix.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR); steps.append((w, h))
    for w, h in reversed(steps[:-1]):
        pix = pix.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
    return pix.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)
