// SPDX-License-Identifier: GPL-2.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// The window "Choose the tools": for each entry that several tools can open, the one that does it.
BaseDialog {
    id: dialog

    // An instance of arcana.ui.backend.Backend.
    required property var backend
    property var tasks: []
    // The entry that the window was opened from. Empty from the general menu.
    property string fromEntry: ""
    // The entry whose tools show: one at a time. Empty when all the lines are closed.
    property string openTask: ""
    // Where the keyboard starts. Null for the text at the top.
    property TaskDelegate startLine: null
    readonly property alias message: message

    // The tool of an entry changed.
    signal changed
    // An installer was started, or could not be.
    signal answered(answer: var)

    // Read again what is installed and what the user chose. The lines stay the same, and the keyboard too.
    function refresh(): void {
        tasks = backend.tasks();
        resetButton.enabled = backend.has_choices();
    }

    // Do something with the settings: the answer is what to say when it could not be done.
    function change(problem: string): void {
        message.visible = false;
        refresh();
        changed();
        if (problem) {
            answered({
                started: false,
                message: problem,
                error: true
            });
        }
    }

    // What has the keyboard must be in sight.
    function showFocused(): void {
        for (let part = focused; part; part = part.parent) {
            if (part === column) {
                show(focused);
                return;
            }
        }
    }

    objectName: "toolsDialog"
    title: qsTr("Choose the tools")
    page: column
    preferredWidth: Kirigami.Units.gridUnit * 40
    // What opens under a line may push the line itself out of sight.
    onFocusedChanged: Qt.callLater(showFocused)
    // The keyboard is there before the window shows: a screen reader hears nothing else first.
    onAboutToShow: {
        message.visible = false;
        openTask = fromEntry;
        refresh();
        startLine = lines.itemAt(tasks.findIndex(task => task.id === openTask)) as TaskDelegate;
        (startLine?.head ?? intro).forceActiveFocus(Qt.TabFocusReason);
    }
    onOpened: show(startLine ?? intro)

    aboveButtons: Kirigami.InlineMessage {
        id: message

        objectName: "toolsMessage"
        Layout.fillWidth: true
        Layout.bottomMargin: Kirigami.Units.largeSpacing
        showCloseButton: true
    }

    otherButtons: QQC2.Button {
        id: resetButton

        text: qsTr("Back to the default choices")
        onClicked: {
            // It cannot be used any more: the keyboard goes to the next button.
            nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason);
            dialog.change(dialog.backend.forget_choices());
        }
        Keys.onReturnPressed: click()
        Keys.onEnterPressed: click()
    }

    ColumnLayout {
        id: column

        spacing: Kirigami.Units.smallSpacing
        Keys.onUpPressed: dialog.move(false)
        Keys.onDownPressed: dialog.move(true)

        QQC2.Label {
            id: intro

            Layout.fillWidth: true
            Layout.bottomMargin: Kirigami.Units.smallSpacing
            text: qsTr("For each task, Arcana opens the tool chosen for your desktop. You can take another one here.")
            wrapMode: Text.Wrap
            activeFocusOnTab: true
            // Of the roles of a text, the one that Orca reads once.
            Accessible.role: Accessible.Paragraph
        }

        Repeater {
            id: lines

            // A number and not the list itself: a new list would make every line again.
            model: dialog.tasks.length

            delegate: TaskDelegate {
                required property int index

                function keepInSight(): void {
                    if (open && head.activeFocus) {
                        dialog.show(this);
                    }
                }

                Layout.fillWidth: true
                // The scroll bar has a line on its edge.
                Layout.rightMargin: Kirigami.Units.smallSpacing
                task: dialog.tasks[index]
                open: dialog.openTask === task.id
                onToggled: dialog.openTask = open ? "" : task.id
                // Its tools are there now, or the line that was open over it is closed: as many tools as
                // possible in sight.
                onHeightChanged: keepInSight()
                onYChanged: keepInSight()
                onChosen: command => dialog.change(dialog.backend.prefer(task.id, command))
                onInstallAsked: command => {
                    message.visible = false;
                    dialog.answered(dialog.backend.install_tool(task.id, command));
                }
            }
        }
    }
}
