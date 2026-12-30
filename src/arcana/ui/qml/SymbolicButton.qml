// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// A small button with an icon in one colour, the one of the text. Drawn here and not by the style, which
// leaves the icons of Adwaita in the grey of their file: they cannot be seen on a dark window.
QQC2.ToolButton {
    id: button

    // The name of the icon in the theme.
    required property string symbol
    // Another name, for the themes that do not have the first one.
    property string spareSymbol: ""
    property real symbolSize: Kirigami.Units.iconSizes.small

    display: QQC2.AbstractButton.IconOnly
    // Not displayed: for the screen reader and the bubble.
    Accessible.name: text
    // The style only knows the space bar.
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    QQC2.ToolTip.text: text
    QQC2.ToolTip.visible: hovered
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

    background: Rectangle {
        color: Qt.alpha(Kirigami.Theme.highlightColor, button.down || button.checked ? 0.5 : button.hovered ? 0.2 : 0)
        radius: Kirigami.Units.cornerRadius
        border.width: button.visualFocus ? 1 : 0
        border.color: Kirigami.Theme.highlightColor
    }

    contentItem: Item {
        implicitWidth: button.symbolSize
        implicitHeight: button.symbolSize

        // A mask, as in CategoryDelegate.qml.
        Kirigami.Icon {
            anchors.centerIn: parent
            width: button.symbolSize
            height: button.symbolSize
            source: button.symbol
            fallback: button.spareSymbol
            isMask: true
            color: Kirigami.Theme.textColor
        }
    }
}
