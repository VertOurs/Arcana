// SPDX-License-Identifier: GPL-2.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.ApplicationWindow {
    id: root

    // An instance of arcana.ui.backend.Backend.
    required property var backend
    readonly property bool searching: searchField.text.trim() !== ""
    // The entry whose tool the button "Install" of the message installs. Empty without a button.
    property string missingEntry: ""
    // Changes when the list of the entries must be read again.
    property int revision: 0

    // Without any entry, the list was empty.
    function openEntry(entry: var): void {
        if (!entry) {
            return;
        }
        showAnswer(backend.open(entry.id), entry.id);
    }

    function installTool(): void {
        const entry = missingEntry;
        // The button goes away with the message: the keyboard goes back to the entry.
        entryList.forceActiveFocus();
        showAnswer(backend.install(entry), entry);
    }

    function showAnswer(answer: var, entry: string): void {
        message.visible = false;
        if (answer.started) {
            showPassiveNotification(answer.message, "short");
        } else {
            showMessage(answer.message, answer.can_install ? entry : "");
        }
    }

    // Show again what is installed. The list keeps its place, and does not move when nothing changed.
    function refresh(): void {
        const isInstalled = entry => entry.id === missingEntry && entry.notice === "";
        // Without any word, the search gives every entry.
        if (missingEntry && backend.search("").some(isInstalled)) {
            message.visible = false;
        }
        if (JSON.stringify(entriesToShow()) === JSON.stringify(entryList.model)) {
            return;
        }
        const index = entryList.currentIndex;
        const place = entryList.contentY;
        revision += 1;
        entryList.currentIndex = index;
        entryList.contentY = place;
    }

    function entriesToShow(): var {
        if (searching) {
            return backend.search(searchField.text);
        }
        const category = categoryList.model[categoryList.currentIndex];
        return category ? backend.entries(category.id) : [];
    }

    function showMessage(text: string, entry: string): void {
        missingEntry = entry;
        message.text = text;
        message.visible = true;
    }

    function clearSearch(): void {
        message.visible = false;
        searchField.clear();
        searchField.forceActiveFocus();
    }

    title: qsTr("Control Center")
    width: Kirigami.Units.gridUnit * 50
    height: Kirigami.Units.gridUnit * 32
    minimumWidth: Kirigami.Units.gridUnit * 30
    minimumHeight: Kirigami.Units.gridUnit * 20
    visible: true

    Component.onCompleted: searchField.forceActiveFocus()
    // The user may have installed a tool in another window.
    onActiveChanged: {
        if (active) {
            refresh();
        }
    }

    Connections {
        target: root.backend

        function onToolFailed(text: string): void {
            root.showMessage(text, "");
        }

        function onToolNotOpened(text: string): void {
            root.showPassiveNotification(text, "short");
        }

        function onToolEnded(): void {
            root.refresh();
        }
    }

    // The window already has this title.
    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.None
    pageStack.initialPage: Kirigami.Page {
        title: root.title
        padding: 0
        Keys.onEscapePressed: root.clearSearch()

        header: ColumnLayout {
            spacing: 0

            Kirigami.SearchField {
                id: searchField

                objectName: "searchField"
                Layout.fillWidth: true
                Layout.margins: Kirigami.Units.largeSpacing
                focus: true
                // The list follows the text by itself. "Accepted" must not depend on a delay.
                autoAccept: false
                placeholderText: qsTr("Search")
                Accessible.name: qsTr("Search")

                Keys.onDownPressed: entryList.forceActiveFocus()
                Keys.onReturnPressed: openFirstResult()
                Keys.onEnterPressed: openFirstResult()

                // Without any text, Enter would open a tool that the user did not choose.
                function openFirstResult(): void {
                    if (root.searching) {
                        root.openEntry(entryList.model[entryList.currentIndex]);
                    }
                }
            }

            Kirigami.InlineMessage {
                id: message

                objectName: "message"
                Layout.fillWidth: true
                position: Kirigami.InlineMessage.Position.Header
                type: Kirigami.MessageType.Error
                showCloseButton: true
                actions: [
                    Kirigami.Action {
                        text: qsTr("Install")
                        icon.name: "system-software-install"
                        visible: root.missingEntry !== ""
                        onTriggered: root.installTool()
                    }
                ]
            }

            Kirigami.Separator {
                Layout.fillWidth: true
            }
        }

        RowLayout {
            anchors.fill: parent
            spacing: 0

            QQC2.ScrollView {
                Layout.fillHeight: true
                Layout.preferredWidth: Kirigami.Units.gridUnit * 14

                ListView {
                    id: categoryList

                    objectName: "categoryList"
                    model: root.backend.categories()
                    clip: true
                    bottomMargin: Kirigami.Units.largeSpacing
                    activeFocusOnTab: true
                    Accessible.role: Accessible.List
                    Accessible.name: qsTr("Categories")

                    Keys.onRightPressed: entryList.forceActiveFocus()
                    Keys.onReturnPressed: entryList.forceActiveFocus()
                    Keys.onEnterPressed: entryList.forceActiveFocus()
                    Keys.onUpPressed: event => {
                        event.accepted = currentIndex <= 0;
                        if (event.accepted) {
                            searchField.forceActiveFocus();
                        }
                    }
                    // Choosing a category ends the search, which looks in all of them.
                    onCurrentIndexChanged: searchField.clear()

                    delegate: QQC2.ItemDelegate {
                        required property var modelData
                        required property int index

                        width: ListView.view.width
                        // The coloured line starts under the search field: the style draws it
                        // smallSpacing outside the content.
                        padding: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing
                        text: modelData.name
                        icon.name: modelData.icon
                        focusPolicy: Qt.ClickFocus
                        highlighted: ListView.isCurrentItem && !root.searching
                        onClicked: {
                            categoryList.currentIndex = index;
                            searchField.clear();
                        }
                    }
                }
            }

            Kirigami.Separator {
                Layout.fillHeight: true
            }

            QQC2.ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true

                ListView {
                    id: entryList

                    objectName: "entryList"
                    // Read again when the search, the category or the revision changes.
                    model: root.revision >= 0 ? root.entriesToShow() : []
                    clip: true
                    bottomMargin: Kirigami.Units.largeSpacing
                    activeFocusOnTab: true
                    Accessible.role: Accessible.List
                    Accessible.name: qsTr("Tools")

                    onModelChanged: currentIndex = 0
                    Keys.onLeftPressed: categoryList.forceActiveFocus()
                    Keys.onReturnPressed: root.openEntry(model[currentIndex])
                    Keys.onEnterPressed: root.openEntry(model[currentIndex])
                    Keys.onUpPressed: event => {
                        event.accepted = currentIndex <= 0;
                        if (event.accepted) {
                            searchField.forceActiveFocus();
                        }
                    }

                    delegate: EntryDelegate {
                        required property int index

                        width: ListView.view.width
                        highlighted: ListView.isCurrentItem && (entryList.activeFocus || root.searching)
                        onClicked: {
                            entryList.currentIndex = index;
                            root.openEntry(modelData);
                        }
                    }

                    Kirigami.PlaceholderMessage {
                        anchors.centerIn: parent
                        width: parent.width - Kirigami.Units.gridUnit * 4
                        visible: entryList.count === 0
                        icon.name: "system-search"
                        text: qsTr("Nothing found")
                        explanation: qsTr("Try another word.")
                    }
                }
            }
        }
    }
}
