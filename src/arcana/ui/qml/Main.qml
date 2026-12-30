// SPDX-License-Identifier: GPL-2.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Templates as T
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
    // What a screen reader could not say while another window was in front.
    property list<string> unsaid: []

    // "withKeyboard": the user pressed a key, and did not use the mouse. Without any entry, the list was
    // empty.
    function openEntry(entry: var, withKeyboard: bool): void {
        if (!entry) {
            return;
        }
        // Too late to say how many results there are.
        resultsTimer.stop();
        showAnswer(backend.open(entry.id), entry.id);
        if (withKeyboard && missingEntry) {
            // The button "Install" is the next step.
            installFocus.restart();
        }
    }

    function installTool(): void {
        const entry = missingEntry;
        // The button goes away with the message: the keyboard goes back to the entry.
        focusEntries();
        showAnswer(backend.install(entry), entry);
    }

    function showAnswer(answer: var, entry: string): void {
        message.visible = false;
        if (answer.started) {
            showReminder(answer.message);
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

    // Open the menu of the tools of a line of the list, at this distance from its left.
    function showToolMenu(index: int, from: Item, x: real): void {
        const entry = entryList.model[index];
        // The line that the menu speaks about is the current one.
        entryList.currentIndex = index;
        toolMenu.line = index;
        // Emptied first: the menu is made again, even for the same entry.
        toolMenu.entry = null;
        toolMenu.entry = entry;
        toolMenu.popup(from, x, from.height);
    }

    // Keep the tool that the user prefers for an entry. An empty command: the default one.
    function preferTool(entry: string, command: string): void {
        message.visible = false;
        const problem = backend.prefer(entry, command);
        if (problem) {
            showMessage(problem, "");
        }
        refresh();
    }

    function showMessage(text: string, entry: string): void {
        missingEntry = entry;
        message.text = text;
        message.visible = true;
        say(text, Accessible.Assertive);
    }

    // A short text that goes away by itself.
    function showReminder(text: string): void {
        showPassiveNotification(text, "short");
        say(text, Accessible.Polite);
    }

    // Tell a text to the screen reader: it says nothing by itself of what appears in the window.
    function say(text: string, politeness: int): void {
        if (active) {
            // From a text field: of two texts in a row, Orca 49 loses the second one when it comes
            // from anything else, a list for example.
            searchField.Accessible.announce(text, politeness);
        } else {
            // The screen reader only listens to the window in front.
            unsaid.push(text);
        }
    }

    // Put the keyboard in the list of the entries. An empty list would show nothing of it.
    function focusEntries(): void {
        if (entryList.count > 0) {
            entryList.forceActiveFocus();
        } else {
            searchField.forceActiveFocus();
        }
    }

    function clearSearch(): void {
        message.visible = false;
        searchField.clear();
        searchField.forceActiveFocus();
    }

    // The name of the application: the same in every language, never translated.
    title: "Arcana"
    // Four cards in a row.
    width: Kirigami.Units.gridUnit * 58
    height: Kirigami.Units.gridUnit * 36
    minimumWidth: Kirigami.Units.gridUnit * 30
    minimumHeight: Kirigami.Units.gridUnit * 20
    visible: true

    Component.onCompleted: searchField.forceActiveFocus()
    // The user may have installed a tool in another window.
    onActiveChanged: {
        if (active) {
            refresh();
            unsaid.forEach(text => say(text, Accessible.Assertive));
            unsaid = [];
        }
    }

    // The number of results, once the user no longer types: not after each letter.
    Timer {
        id: resultsTimer

        interval: 1000
        onTriggered: {
            if (root.searching && entryList.count > 0) {
                root.say(qsTr("Results: {count}").replace("{count}", entryList.count), Accessible.Polite);
            } else if (root.searching) {
                // "Nothing found" is already said by PlaceholderMessage. It says this too, but Orca loses
                // the second of its two sentences.
                root.say(nothingFound.explanation, Accessible.Polite);
            }
        }
    }

    // Put the keyboard on the button "Install". Kirigami makes it a few frames after the message shows.
    FrameAnimation {
        id: installFocus

        onTriggered: {
            const button = message.nextItemInFocusChain() as T.AbstractButton;
            const found = button !== null && button.action === installAction;
            if (found) {
                button.forceActiveFocus(Qt.TabFocusReason);
            }
            // After one second, the keyboard stays where it is.
            if (found || !message.visible || elapsedTime > 1) {
                stop();
            }
        }
    }

    Connections {
        target: root.backend

        function onToolFailed(text: string): void {
            root.showMessage(text, "");
        }

        function onToolNotOpened(text: string): void {
            root.showReminder(text);
        }

        function onToolEnded(): void {
            root.refresh();
        }
    }

    // One menu for the whole list: the list destroys its lines when it is read again, and a menu
    // kept in a line would go away with it.
    QQC2.Menu {
        id: toolMenu

        // The entry whose tools the menu shows, and its line in the list.
        property var entry: null
        property int line: 0
        // The last line, only when the user chose a tool. An empty command: the default one.
        readonly property var back: ({
                command: "",
                name: qsTr("Back to the default choice"),
                current: false
            })

        // Under its line, or over it without room under it: pushed back into the window, the menu
        // would hide the line that it speaks about. Its height is only known once it is open.
        function place(): void {
            if (parent) {
                const room = root.contentItem.height - parent.mapToItem(root.contentItem, 0, parent.height).y;
                y = height > room ? -height : parent.height;
            }
        }

        objectName: "toolMenu"

        // Every line does something: a separator would stop the arrow keys for nothing.
        Instantiator {
            model: toolMenu.entry ? toolMenu.entry.choices.concat(toolMenu.entry.has_choice ? [toolMenu.back] : []) : []

            delegate: QQC2.MenuItem {
                required property var modelData

                text: modelData.name
                checkable: modelData.command !== ""
                // A round mark: one tool at a time.
                autoExclusive: true
                checked: modelData.current
                onTriggered: root.preferTool(toolMenu.entry.id, modelData.command)
            }

            onObjectAdded: (index, object) => toolMenu.insertItem(index, object as QQC2.MenuItem)
            onObjectRemoved: (index, object) => toolMenu.removeItem(object as QQC2.MenuItem)
        }

        onHeightChanged: place()
        // The keyboard is on the first line, and the screen reader says it.
        onOpened: currentIndex = 0
        // The keyboard goes back to the list, on the line of the menu.
        onClosed: {
            entryList.currentIndex = line;
            entryList.forceActiveFocus();
        }
    }

    // The window already has this title.
    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.None
    pageStack.initialPage: Kirigami.Page {
        title: root.title
        // Nothing to say: it fills the window and has the same name. Otherwise a screen reader calls
        // it "page tab", the role that Qt gives to every page.
        Accessible.ignored: true
        padding: 0
        Keys.onEscapePressed: root.clearSearch()

        header: ColumnLayout {
            spacing: 0

            RowLayout {
                objectName: "topBand"
                spacing: 0

                // Above the categories, and as wide as they are: the field has the same edges as the
                // coloured line of a category. In the column itself, the Tab key would not reach the
                // button of a message (tried during M3a).
                Item {
                    Layout.preferredWidth: categoryColumn.Layout.preferredWidth
                    implicitHeight: searchField.implicitHeight + Kirigami.Units.largeSpacing * 2

                    Kirigami.SearchField {
                        id: searchField

                        objectName: "searchField"
                        anchors.fill: parent
                        anchors.margins: Kirigami.Units.largeSpacing
                        focus: true
                        // The list follows the text by itself. "Accepted" must not depend on a delay.
                        autoAccept: false
                        placeholderText: qsTr("Search")
                        Accessible.name: qsTr("Search")
                        // The magnifying glass of Kirigami keeps the dark grey of its file with the icons of
                        // Adwaita: as a mask, it takes the colour that the field gives it.
                        Component.onCompleted: {
                            for (const child of children) {
                                if (child instanceof Kirigami.Icon) {
                                    child.isMask = true;
                                }
                            }
                        }

                        // The button of Kirigami has the same defect, and no way to change its icon.
                        rightActions: []
                        rightPadding: clearButton.width + Kirigami.Units.smallSpacing * 2

                        SymbolicButton {
                            id: clearButton

                            anchors.right: parent.right
                            anchors.rightMargin: Kirigami.Units.smallSpacing
                            anchors.verticalCenter: parent.verticalCenter
                            width: Kirigami.Units.iconSizes.smallMedium
                            height: width
                            padding: 0
                            visible: searchField.text !== ""
                            text: qsTr("Clear the search")
                            symbol: "edit-clear-symbolic"
                            focusPolicy: Qt.TabFocus
                            onClicked: root.clearSearch()
                        }

                        Keys.onDownPressed: root.focusEntries()
                        onTextChanged: resultsTimer.restart()
                        // Elsewhere, the screen reader reads what the keyboard is on.
                        onActiveFocusChanged: resultsTimer.stop()
                        Keys.onReturnPressed: openFirstResult()
                        Keys.onEnterPressed: openFirstResult()

                        // Without any text, Enter would open a tool that the user did not choose.
                        function openFirstResult(): void {
                            if (root.searching) {
                                root.openEntry(entryList.model[entryList.currentIndex], true);
                            }
                        }
                    }
                }

                // Shown whole or not at all: never cut.
                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.leftMargin: Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing

                    Kirigami.Heading {
                        objectName: "heading"
                        anchors.verticalCenter: parent.verticalCenter
                        visible: implicitWidth <= parent.width
                        text: root.searching ? qsTr("Search results") : categoryList.model[categoryList.currentIndex]?.name ?? ""
                        font.weight: Font.DemiBold
                        level: 2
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
                // From one of its buttons: only the message goes away, and the keyboard goes back to the line.
                Keys.onEscapePressed: visible = false
                // Its buttons go away with it: the keyboard goes to the list if it was there.
                onVisibleChanged: {
                    if (!visible && !searchField.activeFocus && !categoryList.activeFocus) {
                        root.focusEntries();
                    }
                }
                actions: [
                    Kirigami.Action {
                        id: installAction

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
                id: categoryColumn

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

                    Keys.onRightPressed: root.focusEntries()
                    Keys.onReturnPressed: openCategory()
                    Keys.onEnterPressed: openCategory()
                    Keys.onUpPressed: event => {
                        event.accepted = currentIndex <= 0;
                        if (event.accepted) {
                            searchField.forceActiveFocus();
                        }
                    }
                    // Choosing a category ends the search, which looks in all of them.
                    onCurrentIndexChanged: searchField.clear()

                    function openCategory(): void {
                        searchField.clear();
                        entryList.forceActiveFocus();
                    }

                    delegate: CategoryDelegate {
                        required property int index

                        width: ListView.view.width
                        // During a search, only when the keyboard is there: it must show somewhere.
                        highlighted: ListView.isCurrentItem && (!root.searching || categoryList.activeFocus)
                        current: ListView.isCurrentItem && categoryList.activeFocus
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
                    activeFocusOnTab: count > 0
                    Accessible.role: Accessible.List
                    Accessible.name: qsTr("Tools")

                    onModelChanged: currentIndex = 0
                    Keys.onLeftPressed: categoryList.forceActiveFocus()
                    Keys.onReturnPressed: root.openEntry(model[currentIndex], true)
                    Keys.onEnterPressed: root.openEntry(model[currentIndex], true)
                    Keys.onUpPressed: event => {
                        event.accepted = currentIndex <= 0;
                        if (event.accepted) {
                            searchField.forceActiveFocus();
                        }
                    }
                    // The two usual ways to a context menu with the keyboard.
                    Keys.onMenuPressed: (currentItem as EntryDelegate)?.openMenu()
                    Keys.onPressed: event => {
                        if (event.key === Qt.Key_F10 && event.modifiers === Qt.ShiftModifier) {
                            (currentItem as EntryDelegate)?.openMenu();
                            event.accepted = true;
                        }
                    }

                    delegate: EntryDelegate {
                        required property int index

                        width: ListView.view.width
                        // While the menu is open, the list has no keyboard: its line must still show.
                        highlighted: ListView.isCurrentItem && (entryList.activeFocus || root.searching || toolMenu.visible)
                        // During a search, Enter opens the first result from the search field too.
                        current: ListView.isCurrentItem && (entryList.activeFocus || root.searching && searchField.activeFocus)
                        onClicked: {
                            entryList.currentIndex = index;
                            root.openEntry(modelData, false);
                        }
                        // Before the line takes this key for a click.
                        Keys.onSpacePressed: root.openEntry(modelData, true)
                        onMenuRequested: x => root.showToolMenu(index, this, x)
                    }

                    Kirigami.PlaceholderMessage {
                        id: nothingFound

                        anchors.centerIn: parent
                        width: parent.width - Kirigami.Units.gridUnit * 4
                        visible: entryList.count === 0
                        icon.name: "system-search"
                        text: qsTr("Nothing found")
                        explanation: qsTr("Sound, appearance and accessibility are in the settings of your desktop.")
                    }
                }
            }
        }
    }
}
