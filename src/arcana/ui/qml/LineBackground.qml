// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import org.kde.kirigami as Kirigami

// The background of a line, in both lists. The texts of the line keep the normal colour of the
// theme: white on the full highlight colour cannot be read with Breeze (contrast 2.5, 4.5 is needed).
Rectangle {
    // The chosen line of its list.
    required property bool selected
    required property bool hovered
    // The line that the Enter key opens: at most one in the whole window.
    required property bool current

    objectName: "lineBackground"
    radius: Kirigami.Units.cornerRadius
    color: Qt.alpha(Kirigami.Theme.highlightColor, selected ? 0.5 : hovered ? 0.2 : 0)
    border.width: current ? 1 : 0
    border.color: Kirigami.Theme.highlightColor
}
