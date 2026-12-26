# MangOS security

What protects a MangOS user, what was checked, and what is still up to the
user or the hardware. Every item marked "VM test" is checked again on every
build by `scripts/vm-selftest.py` (the `security` part of `mangos.selftest`).

## Protections

| Area | What MangOS does | Checked |
|---|---|---|
| Firewall | `mangos-firewall.service` loads `/usr/share/mangos/firewall.nft` before the network starts: nothing from outside can reach the computer except Bonjour (printers, 5353/udp), DHCP replies and Mango Drop (LocalSend 53317, Quick Share 9300/tcp). No answer to ping ("stealth mode", as on macOS). Everything the computer starts itself works as usual. | VM test: rules loaded, service enabled; the host connects from outside: a web server on a random port is unreachable, the LocalSend port is reachable; name lookups still work |
| Network services | No SSH or other remote login. Printing (CUPS) listens only on the computer itself. Nothing listens over TCP for the network. | VM test (`ss`) |
| Kernel | `/usr/lib/sysctl.d/60-mangos-security.conf`: programs cannot read the memory of other programs (`ptrace_scope=1`, stops password theft from the browser), kernel addresses and messages hidden, no ICMP redirects or source routing from the local network, hardened BPF JIT. User namespaces stay on: Flatpak and the browsers' sandboxes need them. | VM test |
| AppArmor | Installed and on: programs with a Debian profile (printing, man...) are kept inside their limits. | VM test: kernel on, tools installed, service enabled (Debian loads the profiles only on the installed system, not in the live session) |
| Programs that run as root (setuid) | Only Debian's usual ones; a new one fails the test. | VM test (allow list) |
| MangOS root helpers | Run through polkit with the administrator password (`auth_admin_keep`); arguments checked against strict patterns (package names, Flatpak IDs, snapshot names, locales). The language helper writes files in the user's home as the user (a planted link such as `~/.dmrc -> /etc/shadow` cannot make it change system files). | VM test (link attack on the language helper); code review |
| Updates | MangOS updates must carry a Sigstore signature made by this repository's GitHub workflow on a branch (`^https://github.com/<repo>/.github/workflows/build-iso.yml@refs/heads/`): unsigned, foreign or pull-request builds are refused, and a version older than the installed one is never installed unless the user goes back. Debian security updates install by themselves (`unattended-upgrades`). LocalSend is pinned by SHA-256. | VM test (tampered update refused; unattended-upgrades enabled) |
| Lock screen | Instant lock screen with a keyboard and pointer grab, PAM password check, locks before sleep (logind inhibitor), LightDM takes over if it ever crashes, and LightDM never stacks on top of it. | VM test (lock part) |
| Accounts | The installer no longer puts users in the `input` group (it let any program of theirs read every key typed, passwords included); updates take existing users out of it (`/etc/mangos/keep-input-group` keeps it). Passwords: at least 4 characters. No root password: administration through `sudo`/polkit. | VM test (installer settings) |
| Disk encryption | The installer offers "Encrypt system" (LUKS). Recommended for laptops: without it, someone with the computer in hand can read the disk. | — |

## Limits (not fixable by MangOS)

- Intel Macs of 2006-2012 get no firmware updates from Apple any more.
- The Broadcom `wl` Wi-Fi driver is closed source: nobody outside Broadcom can
  review or fix it.
- Core 2 Duo processors have no AES instructions: disk encryption works but
  makes disk access slower.
- CPU flaws (Spectre, Meltdown...): the Debian kernel's software mitigations
  are on; old processors get no new microcode.

## Audit log

| Date | Finding | Severity | Fix |
|---|---|---|---|
| 2026-12-26 | No firewall: Avahi and cups-browsed answered on the local network (public Wi-Fi) | Medium | `mangos-firewall` (build 86) |
| 2026-12-26 | Installer put users in `input`: any program of the user could log every key, passwords included | High | removed; updates take users out (build 86) |
| 2026-12-26 | `set-locale` (root, polkit) wrote and chowned `~/.dmrc` and `~/.xsessionrc` as root: a planted link could give the user's programs root within the 5 minutes polkit remembers the password | High | files written as the user (build 86) |
| 2026-12-26 | Kernel defaults let any program read other programs' memory (`ptrace_scope=0`) and accepted ICMP redirects | Medium | sysctl settings (build 86) |
| 2026-12-26 | AppArmor profiles shipped but the AppArmor tools were not installed, so no profile was loaded | Low | `apparmor` installed (build 86) |
| 2026-12-26 | Bare `openvpn.service` enabled with nothing to run | Info | disabled (build 86) |
