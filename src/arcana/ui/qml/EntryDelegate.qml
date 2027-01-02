// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// One entry, as a card or as a row: its drawing, its name, one sentence, a padlock when its tool asks for
// a password, and a notice when it is not installed. Only the places differ: what an entry says and does is the same in both views.
QQC2.ItemDelegate {
    id: delegate

    required property var modelData
    required property int index
    // A card, otherwise a row.
    required property bool card
    // Whether something may move.
    required property bool animated
    // Whether the Enter key opens this entry now.
    required property bool current
    // The padlock is a drawing, and nothing shows how to choose another tool: the screen reader says both.
    readonly property string spokenDescription: [modelData.description, modelData.asks_password ? `${padlock.words}.` : "", modelData.can_change ? qsTr("Menu key: other tools.") : ""].filter(text => text !== "").join(" ")
    // A card is narrow: the message names the package when the entry is opened.
    readonly property string notice: card && modelData.notice ? qsTr("Not installed") : modelData.notice
    // Half of the room between two entries.
    readonly property real gap: card ? Kirigami.Units.mediumSpacing : Kirigami.Units.smallSpacing
    // The thin line that follows the edge of a card, inside it.
    readonly property real thinLine: Kirigami.Units.smallSpacing + Kirigami.Units.smallSpacing / 2

    // The user would like to choose the tool of this entry.
    signal toolsAsked

    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Button
    text: modelData.name
    topInset: gap
    bottomInset: gap
    leftInset: gap
    rightInset: gap
    padding: gap + Kirigami.Units.largeSpacing + (card ? Kirigami.Units.smallSpacing : 0)
    // The style has a smaller one, for lines that touch each other.
    bottomPadding: padding
    // The end of a row is for the padlock.
    rightPadding: padding + (padlock.visible && !card ? padlock.width + Kirigami.Units.largeSpacing : 0)
    // Nothing happens between two entries.
    containmentMask: background
    // The list takes the focus of the Tab key, not each of its entries.
    focusPolicy: Qt.ClickFocus
    // What a screen reader hears of the entry. Orca reads the texts inside it instead of its
    // description, when they say the same thing: the sentence has the same end below.
    Accessible.description: [spokenDescription, notice].join(" ")

    background: Surface {
        shadow.size: Kirigami.Units.smallSpacing
        shadow.yOffset: 1
        shadow.color: Qt.alpha("black", 0.15)

        Rectangle {
            anchors.fill: parent
            anchors.margins: delegate.thinLine
            visible: delegate.card
            color: "transparent"
            radius: Kirigami.Units.cornerRadius
            border.width: 1
            border.color: Qt.alpha(Kirigami.Theme.highlightColor, 0.4)
        }

        LineBackground {
            anchors.fill: parent
            radius: parent.radius
            selected: delegate.highlighted || delegate.down
            hovered: delegate.hovered
            current: delegate.current
        }
    }

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: delegate.toolsAsked()
    }

    Padlock {
        id: padlock

        anchors.right: parent.right
        anchors.rightMargin: delegate.padding
        // In the corner of a card, and in the middle of the end of a row.
        y: delegate.card ? delegate.padding : Math.round((delegate.height - height) / 2)
        visible: delegate.modelData.asks_password
    }

    contentItem: GridLayout {
        columns: delegate.card ? 1 : 2
        columnSpacing: Kirigami.Units.largeSpacing
        rowSpacing: Kirigami.Units.smallSpacing

        Medallion {
            Layout.alignment: Qt.AlignCenter
            image: delegate.modelData.image
            drawingSize: delegate.card ? Kirigami.Units.iconSizes.large : Kirigami.Units.iconSizes.small * 1.5
            ring: delegate.card
            // No two neighbours have their stars at the same place.
            angle: delegate.index * 47 % 360
            lively: delegate.animated && (delegate.hovered || delegate.current)
        }

        GridLayout {
            // In a row, the notice goes at the end of the line when there is room for it: a row without
            // notice is not taller than the others for nothing.
            columns: delegate.card || delegate.width < Kirigami.Units.gridUnit * 30 ? 1 : 2
            columnSpacing: Kirigami.Units.largeSpacing
            rowSpacing: Kirigami.Units.smallSpacing

            ColumnLayout {
                Layout.fillWidth: true
                // Centred texts need some air between them.
                spacing: delegate.card ? Kirigami.Units.smallSpacing / 2 : 0

                QQC2.Label {
                    Layout.fillWidth: true
                    text: delegate.text
                    font.weight: Font.DemiBold
                    horizontalAlignment: delegate.card ? Text.AlignHCenter : Text.AlignLeft
                    wrapMode: Text.Wrap
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    text: delegate.modelData.description
                    Accessible.name: delegate.spokenDescription
                    font.pointSize: Kirigami.Theme.smallFont.pointSize
                    horizontalAlignment: delegate.card ? Text.AlignHCenter : Text.AlignLeft
                    wrapMode: Text.Wrap
                }
            }

            Tag {
                Layout.alignment: delegate.card ? Qt.AlignHCenter : Qt.AlignLeft | Qt.AlignVCenter
                visible: delegate.notice !== ""
                text: delegate.notice
            }
        }

        // The entries of a view have the same height: what is left goes to the bottom of the card.
        Item {
            Layout.fillHeight: true
            visible: delegate.card
        }
    }
}
