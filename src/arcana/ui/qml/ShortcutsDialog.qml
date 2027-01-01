// SPDX-License-Identifier: GPL-2.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// The keys that do something in the main window (docs/adr/0009).
SmallWindow {
    id: dialog

    // Each key, and what it does.
    readonly property list<var> keys: [
        ["Ctrl+F", qsTr("Search")],
        [qsTr("Enter, Space"), qsTr("Open the tool")],
        [qsTr("Arrows"), qsTr("Go from one tool or category to another")],
        [qsTr("Home, End"), qsTr("Go to the first or the last tool")],
        [qsTr("Menu, Shift+F10"), qsTr("Choose another tool, when there are several")],
        [qsTr("Escape"), qsTr("Clear the search, or close what is open")],
        [qsTr("Tab"), qsTr("Go to the next part of the window")],
        ["F10", qsTr("Open the general menu")],
        ["Ctrl+Q", qsTr("Close Arcana")]
    ]

    objectName: "shortcutsDialog"
    title: qsTr("Keyboard shortcuts")
    spoken: keys.map(key => key.join(": ")).join(". ")
    preferredWidth: Kirigami.Units.gridUnit * 28

    Repeater {
        model: dialog.keys

        delegate: RowLayout {
            required property var modelData

            spacing: Kirigami.Units.largeSpacing

            QQC2.Label {
                Layout.preferredWidth: Kirigami.Units.gridUnit * 9
                text: parent.modelData[0]
                Accessible.ignored: true
                font.weight: Font.DemiBold
                wrapMode: Text.Wrap
            }

            QQC2.Label {
                Layout.fillWidth: true
                text: parent.modelData[1]
                Accessible.ignored: true
                wrapMode: Text.Wrap
            }
        }
    }
}
