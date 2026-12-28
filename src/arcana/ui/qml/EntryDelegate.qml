// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// One entry: its icon, its name, one sentence, and a notice when its tool is not installed.
QQC2.ItemDelegate {
    id: delegate

    required property var modelData
    readonly property bool selected: highlighted || down
    readonly property color textColor: selected ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor

    text: modelData.name
    // The same distances as in the list of the categories (Main.qml).
    padding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
    // The list takes the focus of the Tab key, not each of its entries.
    focusPolicy: Qt.ClickFocus
    Accessible.description: [modelData.description, modelData.notice].join(" ")

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.medium
            Layout.preferredHeight: Kirigami.Units.iconSizes.medium
            source: delegate.modelData.icon
            fallback: "preferences-system"
            selected: delegate.selected
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            QQC2.Label {
                Layout.fillWidth: true
                text: delegate.text
                color: delegate.textColor
                wrapMode: Text.Wrap
            }

            QQC2.Label {
                Layout.fillWidth: true
                text: delegate.modelData.description
                color: delegate.textColor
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
    }
}
