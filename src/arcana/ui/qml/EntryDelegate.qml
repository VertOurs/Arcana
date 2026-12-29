// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// One entry: its icon, its name, one sentence, a notice when its tool is not installed, and a
// button when the user may prefer another tool.
QQC2.ItemDelegate {
    id: delegate

    required property var modelData
    // Whether the Enter key opens this line now.
    required property bool current
    // Two installed tools or more can open the entry.
    readonly property bool hasChoice: modelData.choices.length > 1
    // The Tab key does not stop on the button: the screen reader names the key that opens the menu.
    // Nobody else needs this text, so it is not displayed.
    readonly property string spokenDescription: hasChoice ? `${modelData.description} ${qsTr("Menu key: other tools.")}` : modelData.description

    // The user asks for the menu of the tools, at this distance from the left of the line.
    signal menuRequested(x: real)

    // The menu, as the button opens it: for the keyboard.
    function openMenu(): void {
        if (hasChoice) {
            menuRequested(menuButton.mapToItem(delegate, 0, 0).x);
        }
    }

    text: modelData.name
    // The same distances as in the list of the categories (Main.qml).
    padding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
    // The list takes the focus of the Tab key, not each of its entries.
    focusPolicy: Qt.ClickFocus
    // What a screen reader hears of the line. Orca reads the texts and the button inside it instead
    // of its description, when they say the same thing: the sentence has the same end below.
    Accessible.description: [spokenDescription, modelData.notice].join(" ")

    background: LineBackground {
        selected: delegate.highlighted || delegate.down
        hovered: delegate.hovered
        current: delegate.current
    }

    // The right button of the mouse opens the menu too.
    TapHandler {
        acceptedButtons: Qt.RightButton
        enabled: delegate.hasChoice
        onTapped: point => delegate.menuRequested(point.position.x)
    }

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.medium
            Layout.preferredHeight: Kirigami.Units.iconSizes.medium
            source: delegate.modelData.icon
            fallback: "preferences-system"
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            QQC2.Label {
                Layout.fillWidth: true
                text: delegate.text
                wrapMode: Text.Wrap
            }

            QQC2.Label {
                Layout.fillWidth: true
                text: delegate.modelData.description
                Accessible.name: delegate.spokenDescription
                font: Kirigami.Theme.smallFont
                wrapMode: Text.Wrap
            }

            // A label with its own background: readable on every theme, and on the selected line too.
            QQC2.Label {
                Layout.fillWidth: true
                // As wide as its text, and never wider than the line: then the text wraps.
                Layout.maximumWidth: implicitWidth
                Layout.topMargin: Kirigami.Units.smallSpacing
                visible: text !== ""
                text: delegate.modelData.notice
                font: Kirigami.Theme.smallFont
                wrapMode: Text.Wrap
                leftPadding: Kirigami.Units.smallSpacing
                rightPadding: Kirigami.Units.smallSpacing

                background: Rectangle {
                    color: Kirigami.Theme.neutralBackgroundColor
                    radius: Kirigami.Units.cornerRadius
                }
            }
        }

        // Always there, not only under the mouse: a touch screen has no mouse.
        QQC2.ToolButton {
            id: menuButton

            // Not taller than the icon of the entry: every line keeps the same height.
            Layout.preferredHeight: Kirigami.Units.iconSizes.medium
            Layout.preferredWidth: Kirigami.Units.iconSizes.medium
            visible: delegate.hasChoice
            text: qsTr("Choose another tool")
            display: QQC2.AbstractButton.IconOnly
            // Drawn here and not by the style, which leaves the icon of Adwaita in the grey of its file:
            // it cannot be seen on a dark window.
            background: Rectangle {
                color: Qt.alpha(Kirigami.Theme.highlightColor, menuButton.down ? 0.5 : menuButton.hovered ? 0.2 : 0)
                radius: Kirigami.Units.cornerRadius
            }
            contentItem: Item {
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: Kirigami.Units.iconSizes.small

                // A mask, as in CategoryDelegate.qml.
                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.small
                    height: Kirigami.Units.iconSizes.small
                    source: "view-more-symbolic"
                    isMask: true
                    color: Kirigami.Theme.textColor
                }
            }
            // The keyboard has the Menu key on the line: Tab still goes from one list to the other.
            focusPolicy: Qt.NoFocus
            Accessible.name: text
            QQC2.ToolTip.text: text
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            onClicked: delegate.openMenu()
        }
    }
}
