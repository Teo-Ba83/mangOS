<p align="center"><img src="branding/logo/mangos-logo-full.png" alt="MangOS logo" width="180"></p>

# MangOS

A Debian 13 (trixie) based system that looks and feels as close as possible
to macOS, built to give a 2007 polycarbonate MacBook (A1181, Core 2 Duo,
4 GB RAM) a second life, and the other Intel Macs from 2006 to 2012 with it
(one image for all: [which Macs](docs/MAC-MODELS.md)). Light enough for old Intel graphics, with the
ArtCraft creative apps preinstalled.

## Download

**[Download MangOS](https://github.com/Teo-Ba83/mangOS/releases)**: two images, same system inside.

| Image | For |
|---|---|
| `MangOS-<version>-amd64.iso` | Macs from late 2007 to 2012 (64-bit EFI), and PCs |
| `MangOS-<version>-efi32.iso` | 2006-2007 Macs with 32-bit EFI (MacBook2,1, MacBook Pro 2,x, iMac 5,x / 6,1, Mac mini 2,1, Mac Pro 1,1 / 2,1) |

Which one for your Mac: [docs/MAC-MODELS.md](docs/MAC-MODELS.md). Making the USB stick and
starting the Mac from it: [docs/INSTALL-USB.md](docs/INSTALL-USB.md). Only official
versions are published here (the newest is marked **Latest**). Installed systems update
themselves (Settings > Software Update) from
[mangos-updates](https://github.com/Teo-Ba83/mangos-updates), where testers also find the
beta builds.

| | |
|---|---|
| Base | Debian 13 stable, amd64, live-build |
| Desktop | XFCE 4.20 + Plank dock, WhiteSur theme (light/dark), Inter font |
| Top bar | MangOS's own menu bar (`mangos-menubar`): Mango menu, app name and global menu, status icons, Wi-Fi, sound, battery, Control Center, Spotlight, clock and Notification Center |
| Mango Drop | send and receive files: LocalSend (iPhone, Mac, Windows, Android) and Quick Share (Android), "Receive from phone" with a QR code; not compatible with Apple's AirDrop |
| Launchpad | full-screen app grid with search (rofi): dock icon or F4 |
| Spotlight | Cmd+Space: apps, files, calculator, web search |
| Control Center | top-bar icon: Wi-Fi, Bluetooth, Mango Drop, Do Not Disturb, Dark Mode, Night Shift, brightness, volume |
| Mission Control | F3, Ctrl+Up or a hot corner; Quick Look with Space in the Finder; screenshots on the Desktop (Cmd+Shift+3/4/5) |
| Keyboard | Command key works like on a Mac (keyd): Cmd+C/V/X/Z/Q/W/Tab/Space |
| Trackpad | tap to click, natural scrolling, two-finger right click |
| Wi-Fi | Broadcom BCM4321 (MacBook3,1 and 4,1): `wl` driver prebuilt with DKMS (offline); `b43` + firmware as reserve; *Wi-Fi Check* tool |
| Apps | ArtCraft launcher, WordCraft, PdfCraft, PhotoCraft, Firefox ESR, VLC |
| Store | Mango Store: Debian + Flathub in one catalog, Mac-style layout, Get/Open, updates, "Light / Medium / Heavy" and "Not compatible with this Mac" labels |
| Mac apps | Notes, Passwords (keychain + Wi-Fi), Calendar and Contacts (Google, iCloud), Notification Center on the clock, Backup (Time Machine-style) |
| Other Macs | Intel Macs 2006-2012: Intel, NVIDIA and ATI/AMD graphics, Broadcom and Atheros Wi-Fi, 32-bit EFI; About This Computer > System Report for testers ([table](docs/MAC-MODELS.md)) |
| Installer | Calamares with a macOS-installer style theme; BIOS, EFI64 and **EFI32** |
| Languages | English default, Italian included; more from *Settings > Language* |

## Screenshots (from VM tests)

| | |
|---|---|
| ![Desktop](docs/screenshots/27-final-efi32-live-desktop.png) | ![Logo menu](docs/screenshots/07-logo-menu.png) |
| ![Launchpad](docs/screenshots/24-launchpad-dark.png) | ![Installer](docs/screenshots/11-installer-1-welcome.png) |

## Updates

Installed systems update themselves from the web: every build publishes a
signed `mangos-system` package and MangOS installs new versions on its own.
See [`docs/UPDATES.md`](docs/UPDATES.md) (includes the one-time GitHub setup).

## Build

On Debian 13:
```sh
sudo apt install live-build debootstrap dctrl-tools apt-utils xorriso git curl rsync librsvg2-bin imagemagick \
  gtk-update-icon-cache b43-fwcutter bzip2 sassc libglib2.0-dev-bin libxml2-utils sudo \
  grub-efi-amd64-bin grub-efi-ia32-bin grub-efi-amd64-signed shim-signed grub-pc-bin \
  syslinux isolinux syslinux-efi mtools dosfstools squashfs-tools
sudo ./build.sh
```
On any other Linux distribution, `sudo scripts/buildenv.sh build` creates a
Debian build chroot and runs the same script inside it.

The result is `out/MangOS-<version>-amd64.iso` plus a `.sha256` file.
All upstream sources are pinned in [`scripts/versions.env`](scripts/versions.env).

Useful variables: `MANGOS_SKIP_ARTCRAFT=1`, `MANGOS_REQUIRE_ARTCRAFT=1`,
`MANGOS_APT_PROXY=http://…`, `MANGOS_BUILD_CA=/path/ca.crt` (see `build.sh`).

## Test

Always test in a VM before using a USB stick on the Mac:
```sh
scripts/test-vm.sh uefi32   # 32-bit EFI, like the MacBook (needs ovmf-ia32)
scripts/test-vm.sh bios     # legacy BIOS path
scripts/test-vm.sh install  # 64-bit UEFI with an empty disk, to try the installer
```
Results of each test are recorded in [`docs/TESTING.md`](docs/TESTING.md).

## Write to USB and install

See [`docs/INSTALL-USB.md`](docs/INSTALL-USB.md). Known problems are listed in
[`docs/KNOWN-ISSUES.md`](docs/KNOWN-ISSUES.md).

## Repository layout

```
build.sh                      the one build script
auto/config                   live-build options
config/package-lists/         packages in the image
config/hooks/live/            build-time setup (identity, desktop, ArtCraft, GRUB, boot)
config/includes.chroot/       files copied into the system
  etc/calamares/              installer settings + MangOS branding (QSS, slideshow)
  etc/keyd/, etc/X11/         Mac keyboard and trackpad behaviour
  etc/dconf/, usr/share/mangos/xfconf/   desktop, dock and top-bar defaults
  usr/bin/mangos-*            About, Welcome, Appearance, Language, Launchpad
  usr/share/plymouth/themes/mangos/      boot splash
branding/logo/                logo source (SVG) and generator for all sizes
scripts/                      build environment, themes, ArtCraft, wallpapers, VM tests
docs/                         USB/installation guide, tests, known issues
```

## Credits and licences

- MangOS logo, wallpapers and scripts: original work for this project.
- [WhiteSur](https://github.com/vinceliuice) GTK, icon and cursor themes by
  Vince Liuice (GPL-3.0 / MIT), built from pinned sources at build time.
- [ArtCraft](https://github.com/storytold) apps by storytold, downloaded from
  their official releases and verified against `SHA256SUMS.txt`.
- [Inter](https://rsms.me/inter/) font (OFL), from Debian.

MangOS is not affiliated with Apple. macOS is a trademark of Apple Inc.
