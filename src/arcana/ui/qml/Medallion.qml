// SPDX-License-Identifier: GPL-2.0-or-later

pragma ComponentBehavior: Bound

import QtQuick
import org.kde.kirigami as Kirigami

// The drawing of an entry on its disc of night, with a ring of stars around it on a card. The screen
// reader ignores it: the name of the entry says what it is.
Item {
    id: medallion

    required property url image
    // The size of the drawing. The other files are made for the same scale, where it has 64 units.
    required property real drawingSize
    required property bool ring
    // Where the stars of the ring are, in degrees.
    required property real angle
    // The ring makes one turn when this becomes true. Nothing moves without it.
    required property bool lively
    readonly property bool dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property string ringFile: dark ? "../images/orbit-dark.svg" : "../images/orbit-light.svg"
    property real turn: 0

    // An SVG file is drawn at the size that it is displayed at: sharp on every screen.
    component Drawing: Image {
        // The width of the file, in its own units.
        required property real units

        anchors.centerIn: parent
        width: Math.round(units * medallion.drawingSize / 64)
        height: width
        sourceSize: Qt.size(width, height)
        Accessible.ignored: true
    }

    // Without the ring, the size of the disc: the shadow around it may overflow.
    implicitWidth: Math.round((ring ? 140 : 98) * drawingSize / 64)
    implicitHeight: implicitWidth
    Accessible.ignored: true

    onLivelyChanged: {
        if (lively && ring) {
            turning.start();
        }
    }

    // The durations of Kirigami are almost nothing when the desktop has no animations: after a whole
    // turn, the ring is where it was.
    NumberAnimation {
        id: turning

        target: medallion
        property: "turn"
        from: 0
        to: 360
        duration: Kirigami.Units.veryLongDuration * 6
        easing.type: Easing.InOutSine
    }

    Drawing {
        units: 140
        visible: medallion.ring
        source: medallion.ring ? medallion.ringFile : ""
        rotation: medallion.angle + medallion.turn
    }

    Drawing {
        units: 124
        source: "../images/medallion.svg"
    }

    Drawing {
        units: 64
        source: medallion.image
    }
}
