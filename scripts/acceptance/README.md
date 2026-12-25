# Acceptance test in the virtual machine

One command on the computer that hosts the Mageia 10 virtual machine (VirtualBox), and one report to read in about ten minutes, in French: `rapport.html`.

**Not run on a VM yet** (2026-12-25). The first run is for tuning: the script always says where it is and why it stops. What is proved without a VM: "What the tests prove" below.

## What it does

It restores a snapshot, starts the VM, checks out the commit in the VM, builds the RPM with `packaging/arcana.spec`, installs it with dnf, runs `rpm -V arcana`, plays the scenarios, powers the VM off, and writes the report.

| Point of the report | Scenarios |
|---|---|
| 1. Start from the menu, each category, light then dark | `start-light`, `start-dark` |
| 2. Each tool: open, recognise its window, close, no message | `tools` |
| 3. Password window closed: HardDrake, then KDE Partition Manager | `cancelled` |
| 4. Real keyboard: search, Enter, close, arrows | `keyboard` |
| 5. Arcana closed while HardDrake is open | `left-open` |
| 6. Software sources: Emporium closed, open, removed | `software` |
| 7. Missing tools, then Esperanto | `missing-tools`, `esperanto` |

What it never does: touch a running VM; take, delete or edit a snapshot; change the settings of the VM; show or write the password; open a browser; apply a change in a tool. `snapshot restore` drops the current state of the VM: keep nothing in it.

## Before the first run

In the VM, once, then take the snapshot `arcana-base-1` with the screen unlocked:

- [ ] the guest additions of VirtualBox run;
- [ ] the user `vertours` logs in automatically into Plasma, or the snapshot is taken with the session open;
- [ ] the password of that user is made only of these letters, which are at the same place on every keyboard: b c d e f g h i j k l n o p r s t u v x y;
- [ ] that user may use sudo without a password (a VM for tests only): `visudo -f /etc/sudoers.d/zz-recette`, with the line `vertours ALL=(ALL) NOPASSWD: ALL`. The name matters: the last file in alphabetical order wins, and a name with a dot is ignored;
- [ ] git is installed, and the repository is cloned in `~/Arcana`;
- [ ] Emporium is installed (scenario 6). The other missing tools are installed by the test itself;
- [ ] kguiaddons is not installed (`rpm -q kguiaddons`): with it, the start proves less, and the report says so.

On the computer that hosts the VM:

```bash
mkdir -p ~/.config/arcana-vm-acceptance
```

```bash
(umask 077; read -rs -p 'Password of the VM: ' p; printf '%s\n' "$p" > ~/.config/arcana-vm-acceptance/password)
```

## Run it

The VM is powered off. Do not use its keyboard nor its mouse during the run.

```bash
bash scripts/acceptance/vm-acceptance.sh --branch main
```

One scenario only: add its name. Everything else: `--help`. The report and its archive are in `~/arcana-vm-acceptance`.

Without a clone on that computer, an archive of the script is enough. To make it, in a clone:

```bash
git archive --format=tar.gz --prefix=arcana-acceptance/ -o arcana-acceptance.tar.gz HEAD scripts/acceptance LICENSES
```

Unpacked there, it needs `--branch` or `--commit`.

## After the first run

The report shows the class of every window. Copy the ones that are still `?` into `windows.toml`: from then on, another window is an error.

To confirm in the VM, because nothing here could prove it:

- `ExitType=cgroup` keeps the tools open when Arcana closes (systemd.service(5), scenario 5);
- KWin sends its list of windows to `busctl --user monitor` in a full session too;
- the password window of Plasma is recognised (a window or a program with "polkit" in its name) and gets the keyboard;
- the exit status of each tool closed normally is 0: this is the rule of ADR 0009;
- what KDE Partition Manager does when its password is refused.

## The files

- `vm-acceptance.sh`: on the computer that hosts the VM. bash, coreutils, grep, sed, find and tar; ImageMagick makes the report smaller when it is there.
- `vm-acceptance-guest.sh`: in the VM, started by the first one.
- `scenarios.py`: the scenarios, in the session of the VM. It drives the installed Arcana, and asks the host for pictures, keys and the password.
- `windows.toml`: the class of the window of each tool.

The two shell scripts come from Emporium, by the same author, under BSD-3-Clause (`LICENSES/BSD-3-Clause.txt`), and were changed. Their headers name the commit.

## What the tests prove

- `tests/acceptance/`: the host script with a fake VBoxManage: the report, the refusals, the stops, the VM powered off, the password in no file, and no other command of VBoxManage.
- `tests/ui/test_scenarios.py`: every scenario in a real KWin without a screen, with the real window of Arcana, System Settings and BleachBit. The password window, the other tools and the host are fake.
- By hand, on 2026-12-25, in a container: the step `install` with the packages of Mageia (build, dnf, `rpm -V`).
