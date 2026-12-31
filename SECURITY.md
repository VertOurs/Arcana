# Security

## Report a problem

Please do not describe a security problem in a public issue. Use "Report a vulnerability" in the [Security tab](https://github.com/VertOurs/Arcana/security) of the repository. If that button is missing, open an issue that only asks for a private contact, without any detail.

This is a small project run by volunteers: expect an answer within a few days, not hours.

## Supported versions

| Version | Fixes |
|---|---|
| The [last release](https://github.com/VertOurs/Arcana/releases) | Yes |
| The older releases, and the packages that the CI builds for a branch or a pull request | No: install the last release |

Arcana is made for Mageia 10 only.

## Check the package

The package is not signed with OpenPGP: dnf says that it skipped this check. Two other checks tell whether a file is the right one.

- **Its proof of origin.** The CI signs each package that it builds on `main`, and the one of a release is one of them: which repository, which commit, which workflow. With [`gh`](https://cli.github.com), the program of GitHub, signed in to any account (Mageia 10 does not have it in its repositories):

  ```bash
  gh attestation verify arcana-*.noarch.rpm --repo VertOurs/Arcana
  ```

  Tried on 2026-12-31 with the package of `main`. A file that was changed, or built elsewhere, is refused. The package of a pull request has no proof.
- **Its sum.** The page of each release gives the SHA-256 sum of its package, to compare with the answer of `sha256sum arcana-*.noarch.rpm`.

## What Arcana does with privileges

- Arcana never runs as root, and refuses to start as root.
- It asks for no password. The tools it opens ask for it themselves, through polkit or by themselves.
- It only starts the programs named in its catalog, without a shell, with the arguments that are written there. It looks for them in the `PATH`, and never takes a program from the home of the user.
- It opens no network connection. Two lines of its menu open a page of GitHub in your browser, when you choose them.

## What Arcana writes

- `~/.config/arcana/settings.json` (or `$XDG_CONFIG_HOME/arcana`): the tools and the view that you chose. Nothing before the first choice.
- `~/.cache/arcana` (or `$XDG_CACHE_HOME/arcana`): a compiled copy of its own window, written by Qt.

Nothing else: no log, no history of what you opened or searched. The tools that it opens have their own files.

## What its package brings

The package of Arcana recommends other programs of Mageia ([the list](docs/DEPENDENCIES.md#the-tools)). dnf installs them by default, and `--setopt=install_weak_deps=False` leaves them out. Emporium is one of them. No repository of Mageia has it (2026-12-31); once a repository of your system does, dnf installs it with Arcana, or with an update of Arcana.

On every desktop, dnfdragora brings `dnf5daemon-server`, the program that does the work of the button "Install". It runs as root, D-Bus starts it when dnfdragora needs it, it does not listen on the network, and each of its actions asks for the password of the administrator.

On Plasma, `print-manager` brings with it other services of the system:

| Service | After the installation of Arcana | What it means |
|---|---|---|
| Avahi (`avahi-daemon`) | Switched on by the rules of Mageia: it runs from the next start of the computer, or as soon as a program asks for it | It listens on UDP port 5353, on every network card. It tells the local network the name of the computer, and that SSH answers on port 22, even without an SSH server: that is a file of the package `avahi`, `/etc/avahi/services/ssh.service`. It finds the printers |
| CUPS (`cups`, `cups-browsed`) | Installed and switched off | Nothing listens. If you switch it on to print, the settings of Mageia make it listen on TCP port 631, on every network card, and answer the computers of the local network only |
| `ipp-usb` | Off until a printer is plugged into a USB port, then started by the system | It listens on this computer only |

Seen on 2026-12-30 and 31 in containers with systemd and the packages of Mageia 10: the two units of Avahi are the only ones that the installation switches on (`ipp-usb` was read in its files, without a printer). A system may have them already. To switch Avahi off, as root:

```bash
systemctl disable --now avahi-daemon.service avahi-daemon.socket
```
