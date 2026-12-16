# Known issues and limits (MangOS 0.1.0)

Things that are known not to work, or not to work exactly like macOS. Items
marked **untested on hardware** still need a try on the real MacBook A1181.

## Hardware (MacBook A1181, 2006-2008)

- **32-bit EFI.** MacBook2,1/3,1/4,1 firmware is 32-bit EFI on a 64-bit CPU.
  The ISO ships `BOOTIA32.EFI` and the installer installs `grub-efi-ia32` on
  these machines. Verified in a VM with 32-bit OVMF (live boot, full install,
  installed system starting on its own); **untested on hardware**.
  Fallback: choose **Windows** (legacy BIOS) in the Option-key boot picker.
- **`efi=noruntime` on 32-bit EFI.** The 64-bit kernel crashes when it calls
  32-bit EFI runtime services, so MangOS turns them off on those machines
  (automatically, only there). Consequence: Linux cannot read or change EFI
  variables, so the boot disk is chosen with the Option key or *Startup Disk*
  in macOS, not from Linux. The installer always writes the fallback loader
  `EFI/BOOT/BOOTIA32.EFI`, which the Mac firmware finds by itself.
- **Intel GMA 950 / X3100 graphics** only offer OpenGL 1.4-2.1. The XFCE
  compositor (shadows) is fine on them, but apps that need OpenGL 3+ fall back
  to software rendering (slower). See ArtCraft below.
- **Trackpad gestures.** The 2007 trackpad (appletouch driver) reports only
  basic multi-finger data: tap, two-finger scroll and two-finger click work;
  pinch/four-finger gestures (e.g. to open Launchpad) do not. Use Cmd+Space,
  F4 or the dock icon instead.
- **Fan control** uses `mbpfan`. **Brightness keys** (F1/F2) and the Control
  Center slider use the power manager's backlight helper (no password) and
  never go below 10 %, so the screen always stays lit.
- **Wi-Fi (Broadcom BCM4321/BCM4328, PCI 14e4:4328 on the MacBook3,1 and 4,1).**
  MangOS uses the proprietary `wl` driver (broadcom-sta-dkms), already
  compiled for the ISO's kernel, so it works offline. `b43`, `b43legacy`,
  `ssb`, `bcma`, `brcmsmac`, `brcm80211` and `b44` are blacklisted because
  they conflict with `wl` (`b44`, Broadcom Ethernet, would load `ssb` and grab
  the Wi-Fi card; it is not used on MacBooks). The open `b43` driver and its
  firmware stay installed as a reserve: choose **MangOS (Wi-Fi: b43 driver)**
  in the boot menu, or run `sudo mangos-wifi-driver b43` (and
  `sudo mangos-wifi-driver wl` to go back). `b43` support for the BCM4321
  (N-PHY) is less mature than `wl`.
  QEMU cannot emulate this card: the driver was built and loaded in a VM, but
  real Wi-Fi traffic is **untested on hardware**. The **Wi-Fi Check** icon on
  the live desktop prints `lspci -nn` and the Wi-Fi state, and saves it to
  `~/mangos-wifi-check.txt`.
- **Dual-band routers and mesh extenders.** On a network that is on both
  2.4 and 5 GHz under one name (e.g. a Virgin Media hub with an extender),
  `wl` associates on 5 GHz but often gets no address (DHCP), so the Wi-Fi
  icon keeps spinning; on 2.4 GHz it works (seen on the real MacBook4,1).
  After a network connects once, MangOS locks its saved profile to 2.4 GHz
  if that network is also on 2.4 GHz (5 GHz-only networks are left alone).
  Manually: `sudo nmcli connection modify "<name>" 802-11-wireless.band bg`;
  undo with `802-11-wireless.band ""`.
- **Mesh systems with WPA/WPA2 mixed security** (seen with a Tenda Nova
  Wi-Fi 5 mesh): with `wl` the Mac connects only the first time; later the
  WPA handshake is skipped and no address arrives, even on 2.4 GHz and tied
  to one node. With the reserve `b43` driver (`sudo mangos-wifi-driver b43`)
  it reconnects. Setting the mesh to WPA2-only (AES), where the mesh app
  allows it, is the other fix. Switching driver now unties saved networks
  from the old interface name, so they keep working.
- **Speed, measured on the MacBook4,1** (Speedtest, Virgin hub on 2.4 GHz,
  same room): `wl` 80 Mbit/s down, 26 up; `b43` 9 down, 10 up (Tenda mesh
  node with `b43`: about 15). `wl` is much faster; `b43` is the choice only
  for networks `wl` cannot reconnect to (the mixed WPA/WPA2 mesh above).
- **Panel Wi-Fi menu and duplicates.** Clicking a dual-band network in the
  Wi-Fi icon's menu picks its strongest (5 GHz) access point; if the saved
  profile is locked to 2.4 GHz, the menu does not match it, asks the
  password again and saves a copy ("Name 1"). Use **Network** (logo menu,
  Settings or Launchpad) instead: it connects the saved profile, removes
  duplicates, and has Forget and Details (DHCP or manual IP).
- **wl must win at boot.** On the MacBook4,1 b43's ssb (b43-pci-bridge)
  could take the card before wl, dropping Wi-Fi to b43 speed. MangOS keeps
  the Broadcom drivers out of the initramfs, reloads wl at boot if it did not
  bind, never swaps drivers while one holds the card (that froze the Mac),
  and ignores the live stick's `mangos.wifi=` option on an installed system.
  After changing driver, shut down fully (not restart) and power on.
  Verified: back to 82.9 down / 26.2 up with wl (21 Nov).
- When `wl` loads, the kernel logs "Unpatched return thunk in use" with a
  warning trace: the closed-source part of the driver predates current CPU
  mitigations. It is harmless (Broadcom/Debian note to ignore it on older
  CPUs) and the driver keeps working.
- **Kernel headers and a compiler are installed** (about 200 MB) so DKMS can
  rebuild `wl` when Debian updates the kernel. DKMS signs modules with a key
  it creates on each computer; the key from the build is deleted, never
  shipped. Secure Boot is not relevant on these Macs.

## Look and feel

- Window **bottom corners are square**: the XFCE window manager rounds only the
  title bar. Full rounded corners would need picom, too heavy for GMA graphics.
- The **top bar** is MangOS's own (`mangos-menubar`, since 0.5), no longer
  the Xfce panel. With the desktop in front it shows "Mango Finder" and its
  menus, like the Mac. If the bar crashes 3 times within 2 minutes, the Xfce
  panel comes back for that session (log: ~/.cache/mangos/menubar.log).
- The **app menu** (the app's name in bold) has About, Hide, Hide Others, Show
  All and Quit for every app (it opened empty up to build 74). **Settings…**
  appears only for apps MangOS can open on their settings directly (Firefox,
  Terminal, Mango Finder); for the others it is left out rather than shown and
  doing nothing. ⌘H / ⌥⌘H are not bound, so they are not shown.
- **Firefox** uses the window manager's title bar (traffic lights) instead of
  drawing its own grey buttons next to the tabs (`browser.tabs.inTitlebar` 0,
  a default the user can change in Customize Toolbar > Title Bar): one row
  more at the top. Firefox 153 ignores `widget.gtk.non-native-titlebar-buttons`.
- The top bar is **see-through** (Top Bar settings → Transparency, 0–80%,
  default 30%) but not blurred, so over a dark wallpaper a light bar looks
  greyish; at high transparency text over a busy wallpaper is harder to read.
  Without a compositor the bar is solid. Builds up to 68 could stay solid
  grey for the whole session when the bar started before the compositor.
- The **global menu** shows the menus of GTK 3 apps with a classic menu bar
  (tried with a test app; Terminal and the others: to check on the Mac).
  Firefox, VLC,
  Flatpak and the ArtCraft apps keep their menus inside the window; apps
  without a menu bar get the app menu only (Hide, Hide Others, Quit). The
  bar is the menu registrar itself: if it is not running, apps show their
  menus inside their windows again.
- **Menus** look like macOS 26 in every GTK 3 app, but without the
  blurred background (the window manager cannot blur, and the old Macs'
  graphics could not afford it): a slightly see-through colour instead.
  Firefox, VLC, LibreOffice and the ArtCraft apps draw their own menus.
  Shortcuts appear in Mac symbols (⌘V) in MangOS's own menus; other GTK apps
  still write them as "Ctrl+V".
- **Status icons** in the top bar: apps that use StatusNotifierItem
  (LocalSend, KDE Connect, Discord, Nextcloud…) appear there. Old-style tray
  icons (XEmbed: nm-applet, print queue) are not shown; Wi-Fi, sound and
  battery have their own icons and Bluetooth is in Control Center.
- **Volume keys** now go through `mangos-volume` (with the same bubble as
  brightness); before 0.5 the panel's sound plugin handled them.
- **Mac-style extras.** Cmd+Space opens **Spotlight** (Launchpad: F4 or the
  dock); **F3** or **Ctrl+Up** open **Mission Control** (F3 no longer means
  "find next" in Firefox: use Cmd+G); the bottom-left corner opens Mission
  Control and the bottom-right shows the desktop (Settings > Hot Corners).
  Mission Control shows minimised windows as their icon.
- **Mango Drop** (was "AirDrop") puts LocalSend and Quick Share in one
  window. It does **not** talk to Apple's AirDrop: iPhones and Macs need the
  free LocalSend app. **iPhone & Android** uses KDE Connect,
  installed on request (about 150 MB); its iPhone app has fewer features.
- **Night Shift** follows sunset and sunrise for the time zone's main city.
- **Cmd+C in Terminal** sends Ctrl+C (interrupt), as on any Linux; copy with
  Cmd+Shift+C there.
- **Launchpad** is a full-screen rofi grid: it pages with Page Up/Down or the
  scroll wheel, but has no folders or drag-and-drop arranging.
- Launchpad is **20% see-through**: it takes a picture of the screen when it
  opens and draws over it (rofi's "real" transparency stayed opaque under the
  Xfce window manager, up to build 69). Light cost, works without a
  compositor too; what is behind does not move while it is open. No blur.
- The San Francisco font is not redistributable; MangOS uses **Inter**.

## ArtCraft (alpha software)

- The ArtCraft `.deb` files are downloaded from GitHub at build time. If the
  build machine cannot reach GitHub, `build.sh` warns and builds the ISO
  **without** them (or fails with `MANGOS_REQUIRE_ARTCRAFT=1`). The ISOs built
  by GitHub Actions (release `v0.1.0-build.5` and later) include them; the
  earlier `v0.1.0-build.3` release does **not**, although its notes list the
  downloads (live-build skipped the packages because of their file names).
- ArtCraft apps are egui (Rust) applications using wgpu/OpenGL. On GMA 950 /
  X3100 they will probably run through Mesa's software renderer (llvmpipe),
  which works but is slow on a Core 2 Duo. **Untested on hardware.**
- The launcher installs further Craft apps with `apt` and asks for your
  password.
- **Window buttons.** PdfCraft and PhotoCraft draw their own title bar with
  Windows-style buttons by default; MangOS sets `CRAFT_TITLEBAR=system`
  (and `PDFCRAFT_`/`PHOTOCRAFT_`/`WORDCRAFT_TITLEBAR`) in the X session, so they
  get the window manager's title bar with the traffic lights, like WordCraft.
  `PHOTOCRAFT_TITLEBAR=app` (etc.) brings their own bar back. The **ArtCraft
  Launcher** (0.20.9) has no such switch: it always draws its own bar and
  buttons. `/usr/local/bin/pdfcraft` and `/usr/local/bin/photocraft` set the
  variable too and start the app in `/usr/bin`, so it also works in a session
  that was open before the update (build 73 needed a new login; the Dock kept
  the old environment).

## Updates

- **Two channels.** Every build is published as a *beta*; only builds
  promoted to *stable* reach everyone. Settings > Software Update has
  "Receive beta versions". A build is promoted by changing the number in
  `channels/stable-build` (or from Actions > "Promote a build to stable");
  its already-signed files become the stable release, nothing is rebuilt.
  Only the 6 newest builds (and the stable one) are kept.
- **Going back is the user's choice.** Software Update > "Go Back to the
  Previous Version" reinstalls the version you had before (kept on the disk,
  signed; downloaded again if needed); the version left is then skipped
  until a newer one is published. There is no automatic rollback. "Restore a
  Backup…" brings back the whole system (Debian updates included).
- Going back becomes available after the first update installed with this
  updater (0.2.0); the version before it can still be downloaded while its
  build is kept.
- Updates change the system defaults; settings a user already changed
  (theme, dock, panel) stay as the user set them.
- Removing a program from the package list does not uninstall it from
  machines that already have it.

### What's new

- After every update (beta or stable) MangOS shows **What's New**: the
  changes since the build the computer had before, right away if someone
  is logged in, otherwise at the next login, once per user. Software
  Update > What's New… shows it again.
- The text is /usr/share/mangos/whats-new.txt, written by hand for users
  with every change (English and Italian). Each block carries the time it
  was written; the package's preinst records when the replaced build was
  made (/usr/share/mangos/build-info, or the time of its files for builds
  before this feature).
- The MangOS updater installs updates automatically in the background on
  both channels (MANGOS_AUTO_UPDATE=yes in /etc/mangos/updates.conf).

## Store

- The Store shows the apps of Debian's AppStream catalog. The catalog and
  icons (about 25 MB) are downloaded with the package lists: on a fresh
  installation the Store offers a "Download the catalog" button the first
  time, afterwards Debian's daily update keeps it fresh.
- **Apps of the week** (sliding banner and list on Discover) come from the
  Debian Popularity Contest (popcon.debian.org): the most used desktop apps
  among Debian users that are not installed yet, three new ones each ISO
  week. Debian publishes no weekly download counts, so this is "most used",
  not "most downloaded this week". The list is downloaded once a week
  (about 1 MB, first part of the popcon table). If popcon.debian.org cannot
  be reached, the Store uses the snapshot taken when the MangOS build was
  made (/usr/share/mangos/popcon-top.txt), then curated suggestions; the
  reason is written to ~/.cache/mangos-store/popcon.log.
- Each section starts with a curated list of well-known apps, then the rest
  alphabetically.
- Installing needs the administrator password (as on a Mac). Apps that are
  part of MangOS cannot be removed from the Store.
- "App Store" is an Apple trademark, so the MangOS one is called
  **Mango Store**, with its own icon (the MangOS mango on a teal tile).

### Labels: Light / Medium / Heavy, "Not compatible with this Mac"

- Every app page shows **On this Mac: Light / Medium / Heavy**, an estimate
  of memory and processor use. Known apps are listed in
  /usr/share/mangos/store-requirements.conf (from each project's published
  requirements); other Debian apps are judged from their size and what they
  are built on (Electron / Chromium and Java = heavy, web engines and KDE
  libraries = at least medium); other Flathub apps count as medium (they
  bring their own runtime). It is an estimate, not a measurement.
- **Not compatible with this Mac** (in lists, and a red box on the app page)
  is shown only when this machine misses a listed requirement: OpenGL
  version (measured with glxinfo once per boot; the GMA X3100 has 2.1),
  Vulkan, CPU features (e.g. AVX, which the Core 2 Duo lacks) or memory.
  On a newer Mac the same app shows no warning. Installing it anyway is
  allowed after a warning. Apps not in the list are never marked, so some
  incompatible ones can still slip through: tell us and they get added.

## Flathub

- The Mango Store is **one catalog**: every Debian app plus the apps only
  Flathub has (about 4,600 in all, e.g. Spotify, Discord, OBS, VS Code), in
  the same sections and search. Flathub is added automatically (from a repo
  file shipped with MangOS); its catalog (about 100 MB of data and icons) is
  downloaded in the background after the update, then refreshed daily.
- When an app exists in both, the Store shows the Debian version (lighter,
  shares the system's libraries) and its page has a **Source** switch:
  Debian (lighter) / Flathub (newer). "Prefer the newest versions
  (Flathub)" at the bottom of the sidebar makes Flathub the default.
- "Most downloaded this month" on Discover uses Flathub's own download
  statistics; LibreOffice and games or launchers that need Vulkan / OpenGL
  3+ are left out, because this Mac's graphics cannot run them.
- The first Flathub app also downloads its runtime (a few hundred MB);
  later apps share it. Flathub apps run in a sandbox; many are built with
  Electron and use software rendering on the GMA X3100.

## Notes, Passwords, Calendar and Contacts, Notification Center

- **Notes** (Launchpad): plain text files, first line = title, in
  ~/Documents/Notes (~/Documenti/Note in Italian). Saved automatically,
  folders, search, checklists (☐, a click ticks it). Synchronisation is
  optional: Notes > menu > Sync… moves them to a folder that is already
  synced (Nextcloud, Syncthing, Dropbox, a network share). There is no
  iCloud Notes sync (Apple offers no way for other systems to use it).
- **Passwords** (Settings, Launchpad): the login keyring (passwords saved
  by apps through libsecret) and the saved Wi-Fi networks, with show / copy
  (after your login password, then for 5 minutes), share a Wi-Fi network as
  a QR code, forget it. Firefox keeps its own passwords: a button opens
  them (about:logins). Wi-Fi networks saved for all users may also ask for
  the administrator password.
- **Calendar and Contacts** are GNOME Calendar and GNOME Contacts.
  **Settings > Internet Accounts** connects Google (Google sign-in page),
  iCloud (CalDAV / CardDAV with an app-specific password from
  account.apple.com, step by step) and others (Microsoft 365, Nextcloud).
  Not yet tried with real Google / iCloud accounts.
- **Notification Center**: a click on the date and time in the top bar
  opens today's date, a month calendar and the notifications received
  (newest first; remove one or Clear All), plus Do Not Disturb. The history
  is xfce4-notifyd's log (last 200 notifications), now on by default.

## Mango Drop (LocalSend, Quick Share)

- **Quick Share** for Android uses Packet (io.github.nozwock.Packet, from
  Flathub, installed on request: a few MB plus the GNOME runtime the first
  time, up to ~300 MB). RQuickShare was planned, but its GitHub downloads
  could not be fetched and checked from the build machine, while Flathub's are
  signed. Quick Share needs Bluetooth to find the phone: the MacBook4,1 has
  Bluetooth 2.0 without Low Energy, so Android phones may not see it; then use
  LocalSend (an app on the phone too). Not yet tried with a real phone.
- "Receive from phone" shows a QR code for localsend.org/download, so the
  phone can get LocalSend; files arrive in Downloads.
- On the MacBook (GMA X3100) LocalSend opened and closed at once. Most
  likely cause: LocalSend is a Flutter app and wants OpenGL 3; the GMA X3100
  has 2.1. Mango Drop (Control Center, Settings, Launchpad) starts it
  through /usr/lib/mangos/run-gl-safe: on graphics below OpenGL 3, or when it
  closes by itself within 10 seconds, it is started again drawn by the
  processor (LIBGL_ALWAYS_SOFTWARE=1), and that is remembered. Its output is
  in ~/.cache/mangos/localsend_app.log. Not yet confirmed on the Mac.

## Mango Finder

- Mango Finder is the file manager: Dock, folders on the desktop, "Show in
  folder" from other apps and the desktop's copy / move / Trash go through
  it. It runs in the background from login (`mangos-finder --daemon`).
  Thunar is still installed in this build, hidden, as a safety net; it is
  removed in the next build once Mango Finder has been tried on the Mac.
- Views: Icons, List, Columns, Gallery (Ctrl+1..4). File operations: copy /
  cut / paste (also with the desktop and other file managers), drag and
  drop (same disk moves, another disk or Ctrl copies), Move to Trash,
  Rename, New Folder, New Document (Templates folder: Modelli), Duplicate,
  Make Alias, Compress (.zip), Extract Here (Engrampa), Undo, Put Back,
  Empty Trash. Deleting always goes to the Trash; files are destroyed only by
  Empty Trash / Delete Immediately (after a confirmation) or on a disk
  without Trash after asking.
- USB sticks, disks, phones (MTP) and cameras open by themselves when
  connected, with a window (Settings: Ctrl+, or System Settings > Removable
  Drives). Eject with the button in the sidebar or Ctrl+E. A phone must be
  unlocked and set to "File transfer" for its files to appear.
- Eject (`mangos/drives.py`, since build 79), as on the Mac: the drive leaves
  the sidebar and the desktop and can be unplugged. Finder unmounts every
  partition of the drive (data from a copy that just finished is written
  first: the eject button turns into a spinner, the status bar counts down
  what is left, after 2 seconds a notification says not to unplug it yet),
  then powers the drive off in the background (UDisks2 PowerOff; Eject for
  a CD). Before, GIO's eject waited for the stick to answer "eject", which
  many USB sticks never do: the stick stayed in the sidebar and on the
  desktop and it looked as if nothing happened (reproduced in the VM test
  with a virtual USB stick: unmounted after 3 s, still listed 96 s later).
  A stick that is still connected after Eject stays hidden in the sidebar
  until it is unplugged or opened again. Windows showing the drive go to
  the home folder first, so Finder does not keep it busy.
  `mangos-finder --eject PATH` does the same from a terminal; the VM test
  plugs in a virtual USB stick and an external disk on every build.
- Network: computers sharing files (Windows, Mac, NAS) appear under Network
  when they announce themselves (Avahi, Windows network browsing; recent
  Windows versions often do not, wsdd is not in Debian 13); otherwise use
  Connect to Server (Ctrl+K), e.g. smb://nas.local/Documenti. Passwords can
  be remembered in the keyring.
- Enter opens (like most Linux file managers), F2 renames (the Mac uses
  Return to rename).
- Not yet: colour tags, Spotlight-style search across the whole disk, tabs.
- Large folders: 3,000 files take about 1.6 s on a modern PC; expect several
  seconds on a 2008 Core 2 Duo (the count is shown while loading).

## Mango Speed Test

- Measures against Cloudflare's speed test servers (speed.cloudflare.com):
  no account, no ads, but the test does contact Cloudflare and uses some
  tens of MB (more on fast lines). On a 2008 Core 2 Duo the processor can
  cap very fast results; it is meant to compare networks and drivers.

## Backups

- **Backup** (Settings, Launchpad) uses Timeshift: snapshots of the system
  (programs and settings, not documents) on the same disk, every day (3 kept),
  every week (2 kept) and before MangOS / Debian updates (last 3 kept, at most
  one every 6 hours). Set up automatically when there are at least 8 GB free.
- Flatpak apps and the package cache are not copied (they can be downloaded
  again).
- Restoring opens Timeshift and restarts the Mac. If MangOS does not start,
  boot the MangOS USB stick: Timeshift is there too.
- Backups on the same disk do not protect against a broken disk.

## Installer

- Under emulation (no KVM) the install took about 30 minutes; on the
  MacBook's SSD it should be much faster, but this is **untested on hardware**.
- The partition page preselects **Erase disk**; *Manual partitioning* is the
  last choice on the same page (Calamares cannot hide it behind a button).
- Installation is offline; updates are fetched after the first boot by the
  automatic security updates.

## Login and lock screen, Setup Assistant

- The login screen (`/usr/lib/mangos/greeter`, a LightDM greeter) is new in
  this build. If it cannot start (a missing library, a Python error before it
  talks to LightDM), `greeter-start` starts the standard GTK login screen
  instead, so logging in always stays possible. If it fails *after* talking to
  LightDM, LightDM shows the login again. Tested with LightDM 1.32 in test
  mode (right password, wrong password) and in the VM test (switch user, wrong
  password, right password); **not yet on the MacBook**.
- Locking is instant (since build 78): `/usr/lib/mangos/locker` runs in the
  background for the whole session with its window already built, so locking
  only shows it over the desktop, as on the Mac, instead of switching to
  LightDM's screen (several seconds on the MacBook4,1). It looks like the
  login screen (shared code: `mangos/lockui.py`) and checks the password with
  PAM (`/etc/pam.d/mangos-locker`).
  - Everything that locks goes through it: xflock4 (⌥⌘L, the Mango menu, the
    hot corners) runs xfce4-session's `LockCommand` = `/usr/lib/mangos/lock`;
    the power manager locks before sleeping the same way; the locker also
    locks on logind's PrepareForSleep (with a delay inhibitor so the screen is
    covered before the Mac sleeps), on `loginctl lock-session`, and 5 seconds
    after the screen blanks. light-locker's own locking is off (dconf).
  - Since build 82, ⌥⌘L, the Mango menu and the hot corners run
    `/usr/lib/mangos/lock` directly, and light-locker no longer starts at
    login (a per-user autostart override written by mangos-session-setup;
    Session and Startup can turn it back on). Before, while light-locker ran,
    Xfce sometimes locked with it instead of the instant lock screen: about 6
    seconds on the MacBook4,1, LightDM's screen with small password dots
    (reported on the Mac; the VM test did not see it because the live
    session stops light-locker; it now starts it first). The fallback when
    the instant lock screen cannot lock is LightDM itself (`dm-tool lock`).
  - While locked it holds the keyboard and pointer (X grab) and raises its
    window every second (notifications cannot stay on top). If it cannot take
    the keyboard within 3 seconds, or is not running, `lock` uses
    light-locker (LightDM's screen) instead. If it dies while locked,
    `locker-session` locks with light-locker at once and starts it again.
  - Known limits, as with every X11 lock screen: Ctrl+Alt+F1..F6 still
    switch to a text console (which asks for a password itself); between a
    crash of the locker and light-locker taking over there is about a
    second.
  - The live session never locks by itself (sleep, blank screen); ⌥⌘L does.
- The background is the user's wallpaper, blurred: each session leaves a small
  blurred copy in `/var/lib/mangos/login/<user>.jpg` at login and when the
  look changes (the login screen runs as "lightdm" and cannot read home
  folders). The first login after the update still shows the standard
  background.
- The installer (Calamares) writes `greeter-session=lightdm-greeter`; MangOS
  makes its greeter Debian's `lightdm-greeter` choice (update-alternatives,
  priority 90), and an install that named `lightdm-gtk-greeter` directly is
  switched to that choice on update.
- Setup Assistant: shown once per user at the first login after installing
  (not in the live session, not to users who already saw the old welcome
  window). Launchpad > Setup Assistant opens it again (missing from Launchpad in builds 77-80: its categories were not among those Launchpad shows; the VM test now checks that the MangOS apps are listed). Changing the language
  or the update channel asks for the password (administrator), and a new
  language is used after logging out and in, which the assistant does.
- Profile pictures: initials, emoji (Noto Color Emoji) or a photo, saved
  through AccountsService (the login screen reads it from there) and in
  `~/.face`.

## Automatic VM test of each build

- Every ISO built on GitHub is started in a virtual machine (KVM) before it is
  signed and published; if a check fails the build stops and nothing reaches
  the update channels. The screenshots are kept for 30 days as the run's
  "vm-test-build-N" artifact. A manual run can skip it (`skip_vm_test`).
- It tests the live session in a VM (standard VGA, software rendering), not
  Mac hardware: Wi-Fi, sleep, brightness, the GMA X3100 and real disks are
  still checked by hand.
- `mangos-selftest.service` and `/usr/lib/mangos/selftest` are in every image
  but do nothing unless the kernel command line has `mangos.selftest`, which
  only the VM test sets.
