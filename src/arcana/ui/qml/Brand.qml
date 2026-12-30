// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// What this window is, under the categories.
Item {
    implicitHeight: content.implicitHeight + Kirigami.Units.gridUnit * 2

    ColumnLayout {
        id: content

        anchors.fill: parent
        anchors.margins: Kirigami.Units.gridUnit
        spacing: 0

        Image {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Kirigami.Units.gridUnit * 7
            // The proportions of the file.
            Layout.preferredHeight: Math.round(Layout.preferredWidth * 150 / 196)
            source: "../images/cards.svg"
            sourceSize: Qt.size(width, height)
            Accessible.ignored: true
        }

        Kirigami.Heading {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.smallSpacing
            // The name of the application: the same in every language, never translated.
            text: "Arcana"
            level: 3
            font.weight: Font.DemiBold
            horizontalAlignment: Text.AlignHCenter
        }

        QQC2.Label {
            Layout.fillWidth: true
            text: qsTr("Alternative control center for Mageia")
            font.pointSize: Kirigami.Theme.smallFont.pointSize
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
        }
    }
}
