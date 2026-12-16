"""Ejecting drives the way the Mac does: after Eject the drive leaves the
sidebar and the desktop at once and can be unplugged. Used by Mango Finder
(and the VM self-test).

How, for a USB stick, a card or an external disk:
1. unmount every partition of the drive (GIO, with the Finder's
   MountOperation for "in use by" questions). Data still in memory from a copy
   that just finished is written out here, which can take a while on a slow
   stick: GIO's "please wait" messages go to `progress(text, bytes_left)`.
   When this step is done the data is safe and `done(True, None)` is called;
2. then, without making the user wait, the drive is powered off (UDisks2
   Drive.PowerOff: it leaves the system, so its icons go away), or ejected if
   it cannot be powered off. Many USB sticks ignore "eject" or never answer
   it: GIO's own eject waits for that answer, which is why Eject used to look
   as if nothing happened (the stick stayed in the sidebar).
A network share or a phone is simply unmounted (or ejected, if GIO says so).
"""
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

UD = "org.freedesktop.UDisks2"


def drive_of(obj):
    if isinstance(obj, Gio.Drive):
        return obj
    d = obj.get_drive()
    if d is None and isinstance(obj, Gio.Mount) and obj.get_volume() is not None:
        d = obj.get_volume().get_drive()
    return d


def how(obj):
    """What Eject will do: 'drive' (unmount all, then power off / eject),
    'eject', 'unmount', or None when it cannot."""
    d = drive_of(obj)
    if d is not None and (d.can_eject() or d.can_stop() or d.is_removable() or d.is_media_removable()):
        return "drive"
    if isinstance(obj, Gio.Mount):
        if obj.can_eject():
            return "eject"
        if obj.can_unmount():
            return "unmount"
    if isinstance(obj, Gio.Volume) and obj.can_eject():
        return "eject"
    return None


def eject(obj, op, done, progress=None):
    """Eject obj (Gio.Mount / Volume / Drive); done(ok, GLib.Error or None)."""
    kind = how(obj)
    if progress is not None:
        def on_progress(_op, message, _time_left, bytes_left):
            if message:
                progress(message, bytes_left)
        op.connect("show-unmount-progress", on_progress)
    if kind is None:
        GLib.idle_add(done, False, GLib.Error.new_literal(
            Gio.io_error_quark(), "This drive cannot be ejected", int(Gio.IOErrorEnum.NOT_SUPPORTED)))
        return kind

    def finished(o, res, fin):
        try:
            fin(res)
        except GLib.Error as e:
            done(False, e); return
        done(True, None)

    flags = Gio.MountUnmountFlags.NONE
    if kind == "eject":
        obj.eject_with_operation(flags, op, None, lambda o, r: finished(o, r, o.eject_with_operation_finish))
    elif kind == "unmount":
        obj.unmount_with_operation(flags, op, None, lambda o, r: finished(o, r, o.unmount_with_operation_finish))
    else:
        drive = drive_of(obj)
        mounts = [v.get_mount() for v in drive.get_volumes() if v.get_mount() is not None]

        def next_mount():
            if not mounts:
                done(True, None)          # data written, nothing mounted: safe to unplug
                release(drive)
                return
            m = mounts.pop(0)

            def unmounted(o, res):
                try:
                    o.unmount_with_operation_finish(res)
                except GLib.Error as e:
                    done(False, e); return
                next_mount()
            m.unmount_with_operation(flags, op, None, unmounted)
        next_mount()
    return kind


def udisks_drive_path(drive):
    """The UDisks2 object of a Gio.Drive (matched through its block devices)."""
    devs = {drive.get_identifier("unix-device")}
    for v in drive.get_volumes():
        devs.add(v.get_identifier("unix-device"))
    devs.discard(None)
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    objs = bus.call_sync(UD, "/org/freedesktop/UDisks2", "org.freedesktop.DBus.ObjectManager",
                         "GetManagedObjects", None, GLib.VariantType("(a{oa{sa{sv}}})"),
                         Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]
    for _path, ifaces in objs.items():
        blk = ifaces.get(UD + ".Block")
        if not blk:
            continue
        dev = bytes(blk.get("PreferredDevice") or blk.get("Device") or []).rstrip(b"\0").decode()
        raw = bytes(blk.get("Device") or []).rstrip(b"\0").decode()
        if (dev in devs or raw in devs) and blk.get("Drive", "/") != "/":
            return bus, blk["Drive"], objs.get(blk["Drive"], {}).get(UD + ".Drive", {})
    return bus, None, {}


def release(drive):
    """After unmounting: power the drive off (or eject it), in the background."""
    try:
        bus, path, props = udisks_drive_path(drive)
    except GLib.Error:
        path = None
    if path and props.get("CanPowerOff"):
        bus.call(UD, path, UD + ".Drive", "PowerOff", GLib.Variant("(a{sv})", ({},)),
                 None, Gio.DBusCallFlags.NONE, 30000, None, lambda c, r: _ignore(c.call_finish, r))
    elif path and props.get("Ejectable"):
        bus.call(UD, path, UD + ".Drive", "Eject", GLib.Variant("(a{sv})", ({},)),
                 None, Gio.DBusCallFlags.NONE, 30000, None, lambda c, r: _ignore(c.call_finish, r))
    elif drive.can_stop():
        drive.stop(Gio.MountUnmountFlags.NONE, None, None, lambda d, r: _ignore(d.stop_finish, r))


def _ignore(fn, res):
    try:
        fn(res)
    except GLib.Error as e:
        print("mangos drives: power off / eject:", e.message, flush=True)


def roots(obj):
    """The folders a drive is mounted on (to move windows away before ejecting)."""
    d = drive_of(obj)
    if d is None:
        if isinstance(obj, Gio.Mount):
            return [obj.get_root()]
        m = obj.get_mount() if isinstance(obj, Gio.Volume) else None
        return [m.get_root()] if m else []
    return [v.get_mount().get_root() for v in d.get_volumes() if v.get_mount() is not None]
