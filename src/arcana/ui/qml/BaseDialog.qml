// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// A window over the big one, with a button that closes it, as Escape does. Never higher than the big one:
// its content moves, and its foot stays in sight.
Kirigami.Dialog {
    id: dialog

    // The content, which moves.
    required property Item page
    // Over the button "Close", and at its left.
    property alias aboveButtons: above.data
    property alias otherButtons: others.data
    // What has the keyboard, in this window or not.
    readonly property Item focused: page.Window.activeFocusItem

    // Move the content so that this part of it is in sight: its top when it is too high.
    function show(part: Item): void {
        const place = part.mapToItem(page, 0, 0).y;
        const view = (contentItem as QQC2.ScrollView).contentItem as Flickable;
        view.contentY = Math.min(Math.max(view.contentY, place + part.height - view.height), place);
    }

    // Go to the next thing that the keyboard can use, or to the one before, as the Tab key does.
    function move(forward: bool): void {
        focused.nextItemInFocusChain(forward).forceActiveFocus(forward ? Qt.TabFocusReason : Qt.BacktabFocusReason);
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
        Keys.onUpPressed: dialog.move(false)
        Keys.onDownPressed: dialog.move(true)
        contentItem: ColumnLayout {
            spacing: 0

            ColumnLayout {
                id: above
            }

            RowLayout {
                spacing: Kirigami.Units.largeSpacing

                RowLayout {
                    id: others
                }

                Item {
                    Layout.fillWidth: true
                }

                QQC2.Button {
                    text: qsTr("Close")
                    onClicked: dialog.close()
                    Keys.onReturnPressed: click()
                    Keys.onEnterPressed: click()
                }
            }
        }
    }
}
