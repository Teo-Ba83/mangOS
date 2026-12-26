#!/usr/bin/env python3
"""Boot a MangOS ISO in a virtual machine and run the desktop self-test.

    scripts/vm-selftest.py ISO OUTDIR [--timeout SECONDS] [--locale it_IT.UTF-8]
                           [--keyboard it] [--memory 4096]

The ISO's own kernel and initrd are started with its boot menu's parameters
plus `mangos.selftest`, which makes mangos-selftest.service (in the image)
start /usr/lib/mangos/selftest inside the live desktop and copy its
"MANGOS-SELFTEST ..." lines to the second serial port. "SHOT name" lines make this
script take a screenshot (QMP screendump) into OUTDIR.

Writes OUTDIR/serial.log (boot messages), OUTDIR/selftest.log, OUTDIR/results.txt, the screenshots and
OUTDIR/contact-sheet.png (if ImageMagick is installed).
Exit status: 0 all passed, 1 a check failed, 2 the test did not finish
(no boot, timeout, crash). Uses KVM when /dev/kvm is usable (minutes), else
software emulation (much slower).
"""
import argparse, json, os, re, shutil, socket, subprocess, sys, tempfile, time

PREFIX = "MANGOS-SELFTEST "


def sh(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def live_params(iso, work):
    """Kernel, initrd and parameters of the ISO's first live boot entry."""
    for f in ("boot/grub/grub.cfg", "live/vmlinuz", "live/initrd.img"):
        sh("xorriso", "-osirrox", "on", "-indev", iso, "-extract", "/" + f, os.path.join(work, os.path.basename(f)))
    cfg = open(os.path.join(work, "grub.cfg")).read()
    m = re.search(r"^\s*linux\s+/live/vmlinuz\S*\s+(.*)$", cfg, re.M)
    if not m:
        sys.exit("no live boot entry in grub.cfg")
    drop = ("quiet", "splash", "findiso", "locales=", "keyboard-layouts=")
    params = [p for p in m.group(1).split() if not p.startswith(drop) and "${" not in p]
    return os.path.join(work, "vmlinuz"), os.path.join(work, "initrd.img"), params


class QMP:
    def __init__(self, path):
        for _ in range(100):
            try:
                self.s = socket.socket(socket.AF_UNIX); self.s.connect(path); break
            except OSError:
                time.sleep(0.2)
        else:
            sys.exit("QEMU did not open its QMP socket")
        self.f = self.s.makefile("rw")
        self.f.readline()                       # greeting
        self.cmd("qmp_capabilities")

    def cmd(self, name, **args):
        self.f.write(json.dumps({"execute": name, "arguments": args} if args else {"execute": name}) + "\n")
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                return {"error": "QMP closed"}
            r = json.loads(line)
            if "return" in r or "error" in r:
                return r                         # skip asynchronous events


USB = {   # name: (label, MB, removable). "hdd" is a disk the system does not call removable
    "stick": ("MANGOSTICK", 64, True),
    "hdd": ("BACKUPDISK", 128, False),
}


def plug(qmp, work, name):
    """Plug a small FAT-formatted USB drive into the VM (hot plug, as a person would)."""
    if name not in USB:
        print("  unknown USB drive", name, flush=True); return
    label, mb, removable = USB[name]
    img = os.path.join(work, name + ".img")
    if not os.path.exists(img):
        with open(img, "wb") as f:
            f.truncate(mb * 1024 * 1024)
        subprocess.run(["mkfs.vfat", "-n", label, img], check=True, stdout=subprocess.DEVNULL)
        qmp.cmd("blockdev-add", **{"driver": "raw", "node-name": "blk-" + name,
                                   "file": {"driver": "file", "filename": img}})
    r = qmp.cmd("device_add", driver="usb-storage", bus="xhci.0", drive="blk-" + name,
                id="usb-" + name, removable=removable)
    if "error" in r:
        print("  plug failed:", r["error"], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso"); ap.add_argument("outdir")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--locale", default="it_IT.UTF-8")
    ap.add_argument("--keyboard", default="it")
    ap.add_argument("--memory", type=int, default=4096)
    ap.add_argument("--only", help="only these parts of the self-test, e.g. usb,lock")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    work = tempfile.mkdtemp(prefix="vm-selftest-")
    kernel, initrd, params = live_params(a.iso, work)
    append = " ".join(params + [f"locales={a.locale}", f"keyboard-layouts={a.keyboard}", "mangos.selftest",
                                *([f"mangos.selftest.only={a.only}"] if a.only else []),
                                "console=tty0", "console=ttyS0,115200"])
    kvm = os.access("/dev/kvm", os.R_OK | os.W_OK)
    serial = os.path.join(a.outdir, "selftest.log")      # second serial port (ttyS1): the self-test
    console = os.path.join(a.outdir, "serial.log")       # first one (ttyS0): kernel and boot messages
    qmp_path = os.path.join(work, "qmp.sock")
    # guest TCP ports reachable from here, for PROBE (the firewall test)
    fwd = {}
    for gp in PROBE_PORTS:
        with socket.socket() as so:
            so.bind(("127.0.0.1", 0)); fwd[gp] = so.getsockname()[1]
    cmd = ["qemu-system-x86_64", "-m", str(a.memory), "-smp", "2",
           *(["-enable-kvm", "-cpu", "host"] if kvm else ["-accel", "tcg", "-cpu", "max"]),
           "-vga", "std", "-display", "none", "-audiodev", "none,id=snd0",
           "-device", "intel-hda", "-device", "hda-duplex,audiodev=snd0",
           "-netdev", "user,id=n0," + ",".join(f"hostfwd=tcp:127.0.0.1:{hp}-:{gp}" for gp, hp in fwd.items()),
           "-device", "e1000,netdev=n0",
           "-device", "qemu-xhci,id=xhci",
           "-cdrom", a.iso, "-kernel", kernel, "-initrd", initrd, "-append", append,
           "-serial", f"file:{console}", "-serial", f"file:{serial}", "-qmp", f"unix:{qmp_path},server,nowait", "-no-reboot"]
    print(f"VM: {'KVM' if kvm else 'emulation (slow)'}; append: {append}", flush=True)
    vm = subprocess.Popen(cmd)
    qmp = QMP(qmp_path)
    results, done, booted = [], None, False
    start, pos, buf = time.time(), 0, ""
    last_line, peeks = time.time(), 0
    try:
        while time.time() - start < a.timeout:
            if vm.poll() is not None:
                print(f"VM stopped (exit {vm.returncode})", flush=True)
                break
            try:
                with open(serial, "rb") as f:
                    f.seek(pos); chunk = f.read(); pos += len(chunk)
            except FileNotFoundError:
                chunk = b""
            buf += chunk.decode("utf-8", "replace")
            *lines, buf = buf.split("\n")
            for line in lines:
                line = line.strip("\r")
                if PREFIX not in line:
                    continue
                msg = line.split(PREFIX, 1)[1]
                t = int(time.time() - start)
                last_line = time.time()
                print(f"[{t:4d}s] {msg}", flush=True)
                if msg.startswith("BOOTED"):
                    booted = True
                elif msg.startswith("SHOT "):
                    name = re.sub(r"[^A-Za-z0-9._-]", "_", msg[5:].strip())
                    r = qmp.cmd("screendump", filename=os.path.abspath(os.path.join(a.outdir, name + ".png")),
                                format="png")
                    if "error" in r:
                        print("  screendump failed:", r["error"], flush=True)
                elif msg.startswith("TYPE "):     # the guest asks us to type (login screen)
                    for ch in msg[5:].strip():
                        if ch.isalnum() and ch.isascii():
                            qmp.cmd("send-key", keys=[{"type": "qcode", "data": ch.lower()}])
                            time.sleep(0.15)
                elif msg.startswith("KEY "):     # one key, or a combination: KEY ctrl-alt-l
                    qmp.cmd("send-key", keys=[{"type": "qcode", "data": k} for k in msg[4:].strip().split("-")])
                elif msg.startswith("PLUG "):     # plug in a USB stick / disk: PLUG <stick|hdd>
                    plug(qmp, work, msg[5:].strip())
                elif msg.startswith("UNPLUG "):
                    r = qmp.cmd("device_del", id="usb-" + msg[7:].strip())
                    if "error" in r:
                        print("  unplug failed:", r["error"], flush=True)
                elif msg.startswith("PROBE "):    # PROBE <guest port> <open|closed>: from the network
                    gp, want = msg.split()[1:3]
                    got = probe(fwd.get(int(gp)))
                    r = "%s firewall: port %s %s from the network :: %s" % (
                        "PASS" if got == want else "FAIL", gp, want, got)
                    print(f"[{t:4d}s] {r}", flush=True)
                    results.append(r)
                elif msg.startswith(("PASS ", "FAIL ")):
                    results.append(msg)
                elif msg.startswith("DONE"):
                    done = msg
            if done:
                break
            # nothing from the guest for a while: keep a picture of the screen,
            # so a hang shows where it stopped (at most 30 kept)
            if time.time() - last_line > 120 and peeks < 30:
                peeks += 1; last_line = time.time()
                t = int(time.time() - start)
                qmp.cmd("screendump", format="png",
                        filename=os.path.abspath(os.path.join(a.outdir, f"waiting-{t:05d}s.png")))
                print(f"[{t:4d}s] (quiet for 2 minutes: waiting-{t:05d}s.png)", flush=True)
            time.sleep(1)
        if not done:
            qmp.cmd("screendump", filename=os.path.abspath(os.path.join(a.outdir, "timeout.png")), format="png")
    finally:
        try:
            qmp.cmd("quit")
        except Exception:
            pass
        try:
            vm.wait(30)
        except subprocess.TimeoutExpired:
            vm.kill()
        shutil.rmtree(work, ignore_errors=True)

    with open(os.path.join(a.outdir, "results.txt"), "w") as f:
        f.write("\n".join(results + [done or "NOT FINISHED"]) + "\n")
    shots = sorted(p for p in os.listdir(a.outdir) if p.endswith(".png") and p != "contact-sheet.png"
                   and not p.startswith("waiting-"))
    if shots and shutil.which("montage"):
        subprocess.run(["montage", *[os.path.join(a.outdir, p) for p in shots], "-tile", "4x", "-geometry",
                        "480x300+6+6", "-title", "MangOS VM self-test",
                        os.path.join(a.outdir, "contact-sheet.png")], check=False)
    fails = [r for r in results if r.startswith("FAIL ")]
    print(f"\n{len(results) - len(fails)} passed, {len(fails)} failed" + ("" if done else ", NOT FINISHED"))
    for r in fails:
        print("  " + r)
    if not booted:
        print("The system never reached the self-test service (no BOOTED line): see serial.log")
    sys.exit(2 if not done else 1 if fails else 0)


PROBE_PORTS = (8765, 53317, 22, 631)


def probe(port):
    """"open" if a web server in the guest answers on this port, else "closed".
    QEMU accepts the connection itself and then tries the guest: a port the
    guest's firewall drops never answers."""
    if not port:
        return "not forwarded"
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=5) as so:
            so.settimeout(8)
            so.sendall(b"GET / HTTP/1.0\r\n\r\n")
            return "open" if so.recv(64) else "closed"
    except OSError:
        return "closed"


if __name__ == "__main__":
    main()
