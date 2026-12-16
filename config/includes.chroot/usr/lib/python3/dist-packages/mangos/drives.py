"""Ejecting drives the way the Mac does: after Eject the drive leaves the
sidebar and can be unplugged. Used by Mango Finder (and the VM self-test).

What "Eject" does, by drive:
- a USB stick, a card, a CD: Gio eject (unmounts every partition, ejects);
- an external hard disk that the system does not call removable: stop the
  drive (unmounts every partition and powers it off), so it does not stay in
  the sidebar as an unmounted disk, which looked like "nothing happened";
- anything else (a network share, a phone): unmount.

Data still being written (a copy just finished: Linux keeps it in memory and
writes it out later) is written before the drive is let go, which can take a
while on a slow stick. `progress(text)` gets GIO's "please wait, writing"
messages so the user is told, and `done(ok, error)` comes at the end.
"""
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib


def how(obj):
    """('eject' | 'stop' | 'unmount', the object to call it on) for a Gio.Mount,
    Gio.Volume or Gio.Drive."""
    if isinstance(obj, Gio.Volume):
        m = obj.get_mount()
        if m is not None:
            return how(m)
        d = obj.get_drive()
        if obj.can_eject():
            return "eject", obj
        if d is not None and d.can_stop():
            return "stop", d
        return None, obj
    if isinstance(obj, Gio.Drive):
        if obj.can_eject():
            return "eject", obj
        if obj.can_stop():
            return "stop", obj
        return None, obj
    drive = obj.get_drive()
    if obj.can_eject():
        return "eject", obj
    if drive is not None and drive.can_stop():
        return "stop", drive
    if drive is not None and drive.can_eject():
        return "eject", drive
    if obj.can_unmount():
        return "unmount", obj
    return None, obj


def eject(obj, op, done, progress=None):
    """Eject obj (Gio.Mount / Volume / Drive). op: a Gio.MountOperation (a
    Gtk.MountOperation shows "in use by" and password questions)."""
    kind, target = how(obj)
    if kind is None:
        GLib.idle_add(done, False, GLib.Error.new_literal(
            Gio.io_error_quark(), "This drive cannot be ejected", int(Gio.IOErrorEnum.NOT_SUPPORTED)))
        return kind
    if progress is not None:
        def on_progress(_op, message, time_left, bytes_left):
            # GIO: bytes_left > 0 while writing, 0 when it may be removed
            if message:
                progress(message, bytes_left)
        op.connect("show-unmount-progress", on_progress)

    def finished(o, res):
        try:
            {"eject": o.eject_with_operation_finish, "stop": o.stop_finish,
             "unmount": o.unmount_with_operation_finish}[kind](res)
        except GLib.Error as e:
            done(False, e); return
        done(True, None)

    flags = Gio.MountUnmountFlags.NONE
    if kind == "eject":
        target.eject_with_operation(flags, op, None, finished)
    elif kind == "stop":
        target.stop(flags, op, None, finished)
    else:
        target.unmount_with_operation(flags, op, None, finished)
    return kind


def roots(obj):
    """The folders a drive is mounted on (to move windows away before ejecting)."""
    mounts = []
    if isinstance(obj, Gio.Mount):
        d = obj.get_drive()
        if d is None:
            return [obj.get_root()]
        obj = d
    if isinstance(obj, Gio.Volume):
        d = obj.get_drive()
        if d is None:
            m = obj.get_mount()
            return [m.get_root()] if m else []
        obj = d
    for v in obj.get_volumes():
        m = v.get_mount()
        if m is not None:
            mounts.append(m.get_root())
    return mounts
