# SPDX-License-Identifier: GPL-2.0-or-later

%global app_id io.github.vertours.Arcana

# RPM reads the Python metadata and asks for python3dist(pyside6-essentials). No Mageia package
# provides that name: the PySide6 packages are listed one by one below instead.
%global __requires_exclude ^python3(\\.[0-9]+)?dist\\(pyside6

Name:           arcana
Version:        0.10.1
Release:        %mkrel 1
Summary:        Unofficial control center for Mageia
Group:          System/Configuration/Other
# Name used by Mageia for GPL-2.0-or-later.
License:        GPLv2+
URL:            https://github.com/VertOurs/Arcana
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  appstream
BuildRequires:  desktop-file-utils
BuildRequires:  gettext
BuildRequires:  pyproject-rpm-macros
BuildRequires:  python3-devel
BuildRequires:  python3-pytest
BuildRequires:  python3-setuptools
BuildRequires:  python3-wheel

Requires:       kirigami >= 6.22
Requires:       python3-pyside6-core >= 6.10
Requires:       python3-pyside6-gui
Requires:       python3-pyside6-qml
Requires:       python3-pyside6-quick
Requires:       python3-pyside6-quickcontrols2
Requires:       python3-pyside6-widgets
# Needed by the packages above, which do not ask for them:
# QtQml imports QtNetwork, QtQuick imports QtOpenGL.
Requires:       python3-pyside6-network
Requires:       python3-pyside6-opengl
# QtQuick.Controls and the other QML modules of Qt.
Requires:       qtdeclarative6
# The drawings of Arcana are SVG files: this package brings what reads them.
Requires:       qtsvg6
Requires:       qqc2-desktop-style >= 6.22
# The button "Install" opens dnfdragora. By the name of its Qt interface: with "dnfdragora", a double-click
# on the RPM asks the user to choose between GTK and Qt (docs/DEPENDENCIES.md).
Recommends:     dnfdragora-qt
# The dark colours outside Plasma. Without them, Arcana stays light (ADR 0010).
Recommends:     breeze-common
# The tools that Arcana opens first and that a new Mageia does not have (ADR 0012, docs/DEPENDENCIES.md).
# tests/core/test_new_system.py compares these lines with the catalog. On every desktop. Emporium is in no
# repository of Mageia: dnf passes over it.
Recommends:     emporium
Recommends:     timeshift
# On Plasma. The page of the date does not show the map of the time zones without qtlocation6.
Recommends:     (filelight if plasma-workspace)
Recommends:     (ksystemlog if plasma-workspace)
Recommends:     (partitionmanager if plasma-workspace)
Recommends:     (print-manager if plasma-workspace)
Recommends:     (qtlocation6 if plasma-workspace)
# On GNOME.
Recommends:     (baobab if gnome-shell)
Recommends:     (gnome-disk-utility if gnome-shell)
Recommends:     (gnome-font-viewer if gnome-shell)
Recommends:     (gnome-logs if gnome-shell)
# On the desktops that have no tool of their own for it. MATE has one for the disk space.
Recommends:     (baobab if (xfce4-session or lxqt-session or cinnamon-session))
Recommends:     (gnome-font-viewer if (xfce4-session or mate-session-manager or lxqt-session or cinnamon-session))
Recommends:     (gnome-logs if (xfce4-session or mate-session-manager or lxqt-session or cinnamon-session))
Recommends:     (gparted if (xfce4-session or mate-session-manager or lxqt-session or cinnamon-session))

%description
Arcana gathers the system settings of Mageia in one window. It does not
replace the tools: it finds them and opens them.

This is an unofficial project, not made by Mageia.

%prep
%autosetup

%build
%pyproject_wheel
%{python3} scripts/translations.py compile build/locale
%{python3} scripts/translations.py merge build/desktop

%install
%pyproject_install
%pyproject_save_files arcana

install -d %{buildroot}%{_datadir}/locale
cp -r build/locale/* %{buildroot}%{_datadir}/locale/
install -D -m 644 build/desktop/%{app_id}.desktop -t %{buildroot}%{_datadir}/applications
install -D -m 644 build/desktop/%{app_id}.metainfo.xml -t %{buildroot}%{_metainfodir}
install -D -m 644 packaging/%{app_id}.svg -t %{buildroot}%{_iconsdir}/hicolor/scalable/apps
%find_lang %{name}

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{app_id}.desktop
appstreamcli validate --no-net %{buildroot}%{_metainfodir}/%{app_id}.metainfo.xml
# The tests of the interface need Qt: they run in CI, not at each build.
%{python3} -m pytest -q tests/core tests/test_architecture.py tests/test_main.py

%files -f %{pyproject_files} -f %{name}.lang
%license LICENSE
%doc README.md CHANGELOG.md
%{_bindir}/arcana
%{_datadir}/applications/%{app_id}.desktop
%{_iconsdir}/hicolor/scalable/apps/%{app_id}.svg
%{_metainfodir}/%{app_id}.metainfo.xml
