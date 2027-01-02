// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// A few small words with a background of their own: readable on every theme, and on a chosen line too. As
// wide as its text, and never wider than its place in a layout: then the text wraps.
QQC2.Label {
    id: tag

    property color tint: Kirigami.Theme.neutralBackgroundColor

    Layout.fillWidth: true
    // A layout only gives whole pixels: rounded down, the last word would go to the next line.
    Layout.maximumWidth: Math.ceil(implicitWidth)
    font.pointSize: Kirigami.Theme.smallFont.pointSize
    horizontalAlignment: Text.AlignHCenter
    wrapMode: Text.Wrap
    leftPadding: Kirigami.Units.smallSpacing
    rightPadding: Kirigami.Units.smallSpacing

    background: Rectangle {
        color: tag.tint
        radius: Kirigami.Units.cornerRadius
    }
}
