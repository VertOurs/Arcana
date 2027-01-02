// SPDX-License-Identifier: GPL-2.0-or-later

import QtQuick
import org.kde.kirigami as Kirigami

// What is laid on the window: a card, a row, the buttons of the top band. The colours of a button are
// lighter than the window in both schemes of Breeze; the ones of a view are darker in Breeze Dark.
Kirigami.ShadowedRectangle {
    readonly property color frameColor: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, Kirigami.Theme.frameContrast)

    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Button
    color: Kirigami.Theme.backgroundColor
    radius: Kirigami.Units.cornerRadius * 2
    border.width: 1
    border.color: frameColor
}
