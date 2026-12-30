// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// One tool of an entry, in the window "Choose the tools": a round button, and "Install" when the tool is
// missing.
GridLayout {
    id: delegate

    // An object of Backend.tasks().
    required property var tool

    signal chosen
    signal installAsked

    // The button goes under the tool in a narrow window.
    columns: width < Kirigami.Units.gridUnit * 25 ? 1 : 2
    columnSpacing: Kirigami.Units.largeSpacing
    rowSpacing: 0

    QQC2.RadioButton {
        id: radio

        Layout.fillWidth: true
        padding: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.largeSpacing
        text: delegate.tool.name
        // A missing tool can be read, but not chosen.
        checkable: delegate.tool.notice === ""
        checked: delegate.tool.current
        // The choice is the one of the settings: the button says it again after a click, whatever happened.
        onClicked: {
            if (checkable) {
                delegate.chosen();
                checked = Qt.binding(() => delegate.tool.current);
            }
        }
        // The style only knows the space bar.
        Keys.onReturnPressed: click()
        Keys.onEnterPressed: click()
        Accessible.description: [delegate.tool.note, delegate.tool.default ? defaultTag.text : "", delegate.tool.asks_password ? padlock.words : "", delegate.tool.notice].filter(text => text !== "").join(". ")

        // The circle of the style is dark on a dark window, outside Plasma: nobody sees it. This one has the
        // colour of the text.
        indicator: Rectangle {
            x: radio.leftPadding
            y: radio.topPadding + Math.round((radio.availableHeight - height) / 2)
            implicitWidth: Kirigami.Units.iconSizes.small
            implicitHeight: implicitWidth
            radius: width / 2
            color: "transparent"
            border.color: Kirigami.Theme.textColor

            Rectangle {
                anchors.centerIn: parent
                width: parent.width / 2
                height: width
                radius: width / 2
                visible: radio.checked
                color: Kirigami.Theme.textColor
            }
        }

        background: LineBackground {
            selected: false
            hovered: radio.hovered && radio.checkable
            current: radio.activeFocus
        }

        // The texts are ignored: the button says them.
        contentItem: ColumnLayout {
            spacing: 0

            // The labels go under a long name.
            Flow {
                id: title

                Layout.fillWidth: true
                Layout.leftMargin: radio.indicator.width + radio.spacing
                spacing: Kirigami.Units.largeSpacing

                QQC2.Label {
                    width: Math.min(implicitWidth, title.width)
                    text: radio.text
                    wrapMode: Text.Wrap
                    Accessible.ignored: true
                }

                Padlock {
                    id: padlock

                    visible: delegate.tool.asks_password
                }

                Tag {
                    id: defaultTag

                    width: Math.min(implicitWidth, title.width)
                    visible: delegate.tool.default
                    text: qsTr("Default")
                    tint: Qt.alpha(Kirigami.Theme.highlightColor, 0.3)
                    Accessible.ignored: true
                }

                Tag {
                    width: Math.min(implicitWidth, title.width)
                    visible: text !== ""
                    text: delegate.tool.notice
                    Accessible.ignored: true
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.leftMargin: radio.indicator.width + radio.spacing
                text: delegate.tool.note
                font.pointSize: Kirigami.Theme.smallFont.pointSize
                wrapMode: Text.Wrap
                Accessible.ignored: true
            }
        }
    }

    QQC2.Button {
        visible: delegate.tool.can_install
        text: qsTr("Install")
        icon.name: "system-software-install"
        Accessible.description: delegate.tool.name
        onClicked: {
            // It goes away once the tool is installed: the keyboard goes to the tool now.
            radio.forceActiveFocus();
            delegate.installAsked();
        }
        Keys.onReturnPressed: click()
        Keys.onEnterPressed: click()
    }
}
