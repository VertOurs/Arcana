// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: root

    title: qsTr("Control Center")
    width: Kirigami.Units.gridUnit * 50
    height: Kirigami.Units.gridUnit * 32
    visible: true

    pageStack.initialPage: Kirigami.Page {
        title: root.title

        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            icon.name: "preferences-system"
            text: qsTr("No tools yet")
            explanation: qsTr("This early version only opens its window. The tools come with the next one.")
        }
    }
}
