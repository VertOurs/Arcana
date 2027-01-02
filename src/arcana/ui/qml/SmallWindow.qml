// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// A small window with a text. The keyboard starts on it: the screen reader reads it, and the arrow keys show
// the end of it in a window that is too low.
BaseDialog {
    id: dialog

    // What a screen reader says of the content. Orca would leave out the shortest texts, and say the others
    // twice: they are all ignored.
    required property string spoken
    default property alias content: column.data

    function scroll(distance: real): void {
        const view = (contentItem as QQC2.ScrollView).contentItem as Flickable;
        view.contentY = Math.max(0, Math.min(view.contentY + distance, view.contentHeight - view.height));
    }

    page: column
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
