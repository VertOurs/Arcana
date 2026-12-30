// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

SmallWindow {
    id: dialog

    required property string version
    readonly property string address: "https://github.com/VertOurs/Arcana"

    // The user wants to see this page in a browser.
    signal pageAsked(address: string)

    // Every text is in the middle, and goes to the next line rather than being cut.
    component Line: QQC2.Label {
        Layout.fillWidth: true
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        Accessible.ignored: true
    }

    objectName: "aboutDialog"
    title: qsTr("About Arcana")
    spoken: [heading.text, purpose.text, unofficial.text, author.text, license.text].map(text => text.replace(/[.]$/, "")).join(". ")
    preferredWidth: Kirigami.Units.gridUnit * 24

    Image {
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: Kirigami.Units.iconSizes.large
        Layout.preferredHeight: Kirigami.Units.iconSizes.large
        source: "../images/arcana.svg"
        sourceSize: Qt.size(width, height)
        Accessible.ignored: true
    }

    Kirigami.Heading {
        id: heading

        Layout.alignment: Qt.AlignHCenter
        // The name of the application: never translated.
        text: `Arcana ${dialog.version}`
        level: 2
        font.weight: Font.DemiBold
        Accessible.ignored: true
    }

    Line {
        id: purpose

        text: qsTr("Alternative control center for Mageia")
    }

    Line {
        id: unofficial

        text: qsTr("Arcana is an unofficial project, not made by Mageia.")
    }

    Line {
        id: author

        text: qsTr("Author: VertOurs")
    }

    Line {
        id: license

        text: qsTr("License: GPL-2.0-or-later")
    }

    QQC2.Button {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: parent.width
        text: dialog.address
        Accessible.description: qsTr("Open this page in the browser")
        onActiveFocusChanged: dialog.show(this)
        onClicked: dialog.pageAsked(dialog.address)
        Keys.onReturnPressed: click()
        Keys.onEnterPressed: click()
    }
}
