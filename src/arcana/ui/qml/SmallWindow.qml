// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// A small window over the big one, with a button that closes it, as Escape does. The keyboard starts on
// its text: the screen reader reads it, and the arrow keys show the end of it in a window that is too low.
Kirigami.Dialog {
    id: dialog

    // What a screen reader says of the content. Orca would leave out the shortest texts, and say the others
    // twice: they are all ignored.
    required property string spoken
    default property alias content: column.data

    // Move the content so that this part of it is in sight.
    function show(part: Item): void {
        const place = part.mapToItem(column, 0, 0).y;
        const view = (contentItem as QQC2.ScrollView).contentItem as Flickable;
        view.contentY = Math.max(Math.min(view.contentY, place), place + part.height - view.height);
    }

    function scroll(distance: real): void {
        const view = (contentItem as QQC2.ScrollView).contentItem as Flickable;
        view.contentY = Math.max(0, Math.min(view.contentY + distance, view.contentHeight - view.height));
    }

    // In the middle, as in Kirigami, but without its slide at the opening: on a screen with two pixels for
    // one, Qt finds a loop in it.
    y: Math.round((parent.height - height) / 2)
    // The button of Kirigami has only an icon, which cannot be seen on a dark window with Adwaita.
    showCloseButton: false
    padding: Kirigami.Units.largeSpacing
    // The buttons of Kirigami do not know the Enter key.
    footer: QQC2.Control {
        padding: Kirigami.Units.largeSpacing
        contentItem: RowLayout {
            QQC2.Button {
                Layout.alignment: Qt.AlignRight
                text: qsTr("Close")
                onClicked: dialog.close()
                Keys.onReturnPressed: click()
                Keys.onEnterPressed: click()
            }
        }
    }
    onOpened: column.forceActiveFocus()

    ColumnLayout {
        id: column

        spacing: Kirigami.Units.smallSpacing
        activeFocusOnTab: true
        // Of the roles of a text, the one that Orca reads once: a "static text" is also read with the title.
        Accessible.role: Accessible.Paragraph
        Accessible.name: dialog.spoken
        Keys.onUpPressed: dialog.scroll(-Kirigami.Units.gridUnit * 2)
        Keys.onDownPressed: dialog.scroll(Kirigami.Units.gridUnit * 2)
        Keys.onPressed: event => {
            const far = {
                [Qt.Key_PageUp]: -dialog.contentItem.height,
                [Qt.Key_PageDown]: dialog.contentItem.height,
                [Qt.Key_Home]: -height,
                [Qt.Key_End]: height
            }[event.key];
            event.accepted = far !== undefined;
            if (event.accepted) {
                dialog.scroll(far);
            }
        }
    }
}
