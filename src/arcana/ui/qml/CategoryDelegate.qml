// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// One category: its icon and its name.
QQC2.ItemDelegate {
    id: delegate

    required property var modelData
    // Whether the keyboard is on this line.
    required property bool current
    // Whether the entries in the window are the ones of this category.
    required property bool open

    // The coloured line starts under the search field: the style draws it smallSpacing outside the
    // content.
    padding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
    text: modelData.name
    focusPolicy: Qt.ClickFocus

    background: LineBackground {
        selected: delegate.highlighted || delegate.down
        hovered: delegate.hovered
        current: delegate.current
    }

    contentItem: RowLayout {
        // As in the style.
        spacing: Kirigami.Units.mediumSpacing

        // A mask takes the colour of the text. Otherwise the symbolic icons of Adwaita, MATE and
        // Mint-Y keep the grey of their file, which cannot be seen on a dark window.
        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
            source: delegate.modelData.icon
            isMask: true
            color: Kirigami.Theme.textColor
        }

        QQC2.Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            verticalAlignment: Text.AlignVCenter
            text: delegate.text
            font.weight: delegate.open ? Font.DemiBold : Font.Normal
            wrapMode: Text.Wrap
        }

        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
            visible: delegate.open
            source: Qt.resolvedUrl("../images/star.svg")
            isMask: true
            color: Kirigami.Theme.textColor
        }
    }
}
