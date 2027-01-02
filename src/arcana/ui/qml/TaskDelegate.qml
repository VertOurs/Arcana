// SPDX-License-Identifier: GPL-2.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// One entry in the window "Choose the tools": a line with the tool that opens it now. A click on it shows
// all its tools. It looks like a Surface, but is a simple Rectangle: without a graphics driver, Qt draws the
// ShadowedRectangle of Kirigami outside the list too, over the title and the buttons of the window.
Rectangle {
    id: delegate

    // An object of Backend.tasks().
    required property var task
    required property bool open
    // The line itself, for the keyboard.
    readonly property Item head: line
    readonly property color frameColor: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, Kirigami.Theme.frameContrast)

    signal toggled
    signal chosen(command: string)
    signal installAsked(command: string)

    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Button
    implicitHeight: column.implicitHeight + Kirigami.Units.smallSpacing * 2
    color: Kirigami.Theme.backgroundColor
    radius: Kirigami.Units.cornerRadius * 2
    border.width: 1
    border.color: open ? Kirigami.Theme.highlightColor : frameColor

    ColumnLayout {
        id: column

        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing

        QQC2.ItemDelegate {
            id: line

            Layout.fillWidth: true
            text: delegate.task.name
            focusPolicy: Qt.StrongFocus
            onClicked: delegate.toggled()
            // The style only knows the space bar.
            Keys.onReturnPressed: click()
            Keys.onEnterPressed: click()
            Accessible.role: Accessible.Button
            // Qt Quick has no other way to say it. Orca says the new description after a click.
            Accessible.description: `${delegate.task.current}. ${delegate.open ? qsTr("Expanded") : qsTr("Collapsed")}`

            background: LineBackground {
                selected: line.down
                hovered: line.hovered
                current: line.activeFocus
            }

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Medallion {
                    image: delegate.task.image
                    drawingSize: Kirigami.Units.iconSizes.small * 1.5
                    ring: false
                    angle: 0
                    lively: false
                }

                GridLayout {
                    // The tool goes under the name in a narrow window.
                    columns: delegate.width < Kirigami.Units.gridUnit * 30 ? 1 : 2
                    columnSpacing: Kirigami.Units.largeSpacing
                    rowSpacing: 0

                    QQC2.Label {
                        Layout.fillWidth: true
                        text: line.text
                        font.weight: Font.DemiBold
                        wrapMode: Text.Wrap
                        Accessible.ignored: true
                    }

                    QQC2.Label {
                        Layout.fillWidth: parent.columns === 1
                        Layout.maximumWidth: parent.columns === 1 ? Infinity : parent.width / 2
                        text: delegate.task.current
                        horizontalAlignment: parent.columns === 1 ? Text.AlignLeft : Text.AlignRight
                        wrapMode: Text.Wrap
                        Accessible.ignored: true
                    }
                }

                // A mask, as in CategoryDelegate.qml.
                Kirigami.Icon {
                    Layout.preferredWidth: Kirigami.Units.iconSizes.small
                    Layout.preferredHeight: Kirigami.Units.iconSizes.small
                    source: delegate.open ? "go-up-symbolic" : "go-down-symbolic"
                    isMask: true
                    color: Kirigami.Theme.textColor
                }
            }
        }

        // Made only for the line that is open.
        Repeater {
            model: delegate.open ? delegate.task.tools.length : 0

            delegate: ToolDelegate {
                required property int index

                Layout.fillWidth: true
                Layout.leftMargin: Kirigami.Units.largeSpacing
                Layout.rightMargin: Kirigami.Units.largeSpacing
                // The same line for the same tool, whatever changes in it: the keyboard stays there.
                tool: delegate.task.tools[index]
                onChosen: delegate.chosen(tool.command)
                onInstallAsked: delegate.installAsked(tool.command)
            }
        }

        // What to know before another tool is chosen. The keyboard goes there too, for the screen reader.
        QQC2.Control {
            Layout.fillWidth: true
            Layout.margins: Kirigami.Units.smallSpacing
            visible: delegate.open
            activeFocusOnTab: true
            Accessible.role: Accessible.Paragraph
            Accessible.name: (delegate.task.change_is_risky ? [warning.title, delegate.task.about_change] : [delegate.task.about_change]).join(" ")

            background: LineBackground {
                selected: false
                hovered: false
                current: parent.activeFocus
            }

            contentItem: ColumnLayout {
                Kirigami.InlineMessage {
                    id: warning

                    readonly property string title: qsTr("Read this before you change.")

                    Layout.fillWidth: true
                    visible: delegate.task.change_is_risky
                    type: Kirigami.MessageType.Warning
                    text: `<b>${title}</b> ${delegate.task.about_change}`
                    Accessible.ignored: true
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    visible: !delegate.task.change_is_risky
                    text: delegate.task.about_change
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    wrapMode: Text.Wrap
                    Accessible.ignored: true
                }
            }
        }
    }
}
