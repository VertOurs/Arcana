// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// A tool that asks for a password when it opens. A mask, as in CategoryDelegate.qml.
Kirigami.Icon {
    // For the bubble, and for the screen reader by what holds the padlock: it would say an icon apart.
    readonly property string words: qsTr("Asks for a password")

    implicitWidth: Kirigami.Units.iconSizes.small
    implicitHeight: Kirigami.Units.iconSizes.small
    source: "changes-prevent-symbolic"
    isMask: true
    color: Kirigami.Theme.textColor
    Accessible.ignored: true
    QQC2.ToolTip.text: words
    QQC2.ToolTip.visible: mouse.hovered
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

    HoverHandler {
        id: mouse
    }
}
