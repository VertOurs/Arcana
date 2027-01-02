// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Templates as T

// The menu of the window itself, under its button. What it opens gives the keyboard back to the button.
QQC2.Menu {
    id: menu

    // The button that opens the menu.
    required property Item button
    required property string version
    // The window "Choose the tools": the entries open it too.
    required property T.Popup toolsDialog
    // What the user chose, opened once the menu is closed: both would take the keyboard at once.
    property T.Popup next: null

    // No browser could open this address.
    signal pageNotOpened(address: string)

    function toggle(): void {
        if (visible) {
            close();
        } else {
            // Qt gives the keyboard back to what had it before.
            button.forceActiveFocus();
            open();
        }
    }

    function openPage(address: string): void {
        if (!Qt.openUrlExternally(address)) {
            pageNotOpened(address);
        }
    }

    objectName: "generalMenu"
    parent: button
    x: button.width - width
    y: button.height
    // A click on the button closes the menu too, without opening it again.
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent

    // The keyboard is on the first line, and the screen reader says it.
    onOpened: currentIndex = 0
    onClosed: {
        if (next) {
            next.open();
            next = null;
        } else {
            button.forceActiveFocus();
        }
    }

    QQC2.MenuItem {
        text: qsTr("Choose the tools...")
        onTriggered: menu.next = menu.toolsDialog
    }

    QQC2.MenuItem {
        text: qsTr("Keyboard shortcuts")
        onTriggered: menu.next = shortcutsDialog
    }

    QQC2.MenuItem {
        text: qsTr("Report a problem...")
        onTriggered: menu.openPage("https://github.com/VertOurs/Arcana/issues")
    }

    QQC2.MenuItem {
        text: qsTr("About Arcana")
        onTriggered: menu.next = aboutDialog
    }

    ShortcutsDialog {
        id: shortcutsDialog

        parent: menu.button.QQC2.Overlay.overlay
        onClosed: menu.button.forceActiveFocus()
    }

    AboutDialog {
        id: aboutDialog

        parent: menu.button.QQC2.Overlay.overlay
        version: menu.version
        onClosed: menu.button.forceActiveFocus()
        onPageAsked: address => menu.openPage(address)
    }
}
