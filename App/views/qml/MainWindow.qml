import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes

Window {
    id: root
    width: 460
    height: 540
    minimumWidth: 400
    minimumHeight: 480
    visible: true
    title: "Subtitles to Anki"
    color: Theme.bg

    property string currentView: "watch"

    // Subtle radial mint glow in top-right corner of content area
    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ── Left Navigation Rail ─────────────────────────────────────────
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 72
            color: Theme.railBg

            // Right hairline divider
            Rectangle {
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                width: 1
                color: Theme.line
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.topMargin: 14
                anchors.bottomMargin: 12
                anchors.leftMargin: 8
                anchors.rightMargin: 8
                spacing: 4

                // Mint "S" Brand Mark
                Rectangle {
                    id: brandBtn
                    Layout.alignment: Qt.AlignHCenter
                    Layout.bottomMargin: 14
                    width: 44
                    height: 44
                    radius: 13
                    gradient: Gradient {
                        orientation: Gradient.Vertical
                        GradientStop { position: 0.0; color: "#70dfbf" }
                        GradientStop { position: 1.0; color: "#3fae91" }
                    }
                    scale: brandArea.pressed ? 0.94 : 1.0
                    Behavior on scale {
                        NumberAnimation { duration: 90; easing.type: Easing.OutCubic }
                    }

                    Text {
                        anchors.centerIn: parent
                        text: "S"
                        color: "#0b1814"
                        font.family: Theme.fontFamily
                        font.pixelSize: 20
                        font.weight: Font.ExtraBold
                    }

                    MouseArea {
                        id: brandArea
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.currentView = "watch"
                    }
                }

                // Watch Nav Button
                NavRailButton {
                    Layout.fillWidth: true
                    label: "Watch"
                    iconGlyph: "▶"
                    active: root.currentView === "watch"
                    onClicked: root.currentView = "watch"
                }

                // Session Nav Button
                NavRailButton {
                    Layout.fillWidth: true
                    label: "Session"
                    iconGlyph: "▤"
                    active: root.currentView === "session"
                    onClicked: root.currentView = "session"
                }

                Item { Layout.fillHeight: true }

                // Settings Button (bottom)
                Rectangle {
                    id: settingsBtn
                    Layout.alignment: Qt.AlignHCenter
                    width: 44
                    height: 44
                    radius: Theme.radiusMd
                    color: (root.currentView === "advanced" || settingsArea.containsMouse)
                        ? Theme.panel : "transparent"

                    Behavior on color {
                        ColorAnimation { duration: Theme.animFast }
                    }

                    Rectangle {
                        anchors.left: parent.left
                        anchors.verticalCenter: parent.verticalCenter
                        width: 2.5
                        height: root.currentView === "advanced" ? 24 : 0
                        radius: 2
                        color: Theme.accent
                        Behavior on height {
                            NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic }
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        text: "⚙"
                        font.pixelSize: 19
                        color: (root.currentView === "advanced" || settingsArea.containsMouse)
                            ? Theme.text : Theme.muted
                        Behavior on color {
                            ColorAnimation { duration: Theme.animFast }
                        }
                    }

                    MouseArea {
                        id: settingsArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.currentView = "advanced"
                    }
                }
            }
        }

        // ── Main Content Area ────────────────────────────────────────────
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            // Subtle ambient mint glow top-right
            Rectangle {
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.rightMargin: -120
                anchors.topMargin: -120
                width: 320
                height: 320
                radius: 160
                color: "#0d64d8b5"
            }

            // ── WATCH VIEW ───────────────────────────────────────────────
            Item {
                id: watchView
                anchors.fill: parent
                anchors.margins: 20
                property bool isActive: root.currentView === "watch"
                visible: opacity > 0.01
                opacity: isActive ? 1.0 : 0.0
                y: isActive ? 20 : 28
                Behavior on opacity {
                    NumberAnimation { duration: Theme.animView; easing.type: Easing.OutCubic }
                }
                Behavior on y {
                    NumberAnimation { duration: Theme.animView; easing.type: Easing.OutCubic }
                }

                Flickable {
                    anchors.fill: parent
                    contentWidth: width
                    contentHeight: watchCol.implicitHeight
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds

                    ColumnLayout {
                        id: watchCol
                        width: parent.width
                        spacing: 12

                        // Header
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.bottomMargin: 2

                            ColumnLayout {
                                spacing: 3

                                Text {
                                    text: appBridge.languageName.toUpperCase()
                                    color: Theme.muted
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.letterSpacing: 0.9
                                }

                                Text {
                                    text: "Watching"
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 22
                                    font.weight: Font.Bold
                                }
                            }

                            Item { Layout.fillWidth: true }

                            // Status Pill
                            Rectangle {
                                implicitHeight: 28
                                implicitWidth: statusRow.implicitWidth + 18
                                radius: 14
                                color: "transparent"
                                border.width: 1
                                border.color: Theme.line

                                RowLayout {
                                    id: statusRow
                                    anchors.centerIn: parent
                                    spacing: 7

                                    Rectangle {
                                        width: 7
                                        height: 7
                                        radius: 4
                                        color: appBridge.loading
                                            ? Theme.warning
                                            : (appBridge.running ? Theme.accent : Theme.dim)
                                        Behavior on color {
                                            ColorAnimation { duration: Theme.animNormal }
                                        }
                                    }

                                    Text {
                                        text: appBridge.statusText
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                    }
                                }
                            }
                        }

                        // Hero Live Subtitle Card
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.minimumHeight: 164
                            implicitHeight: Math.max(164, heroCol.implicitHeight + 40)
                            radius: Theme.radius
                            border.width: 1
                            border.color: Theme.line
                            gradient: Gradient {
                                GradientStop { position: 0.0; color: Theme.heroTop }
                                GradientStop { position: 1.0; color: Theme.heroBottom }
                            }

                            ColumnLayout {
                                id: heroCol
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.margins: 20
                                spacing: 6

                                Text {
                                    text: "LIVE SUBTITLE"
                                    color: Theme.accent
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 10
                                    font.weight: Font.ExtraBold
                                    font.letterSpacing: 1.1
                                }

                                Text {
                                    Layout.fillWidth: true
                                    Layout.topMargin: 4
                                    text: appBridge.sourceCaption !== ""
                                        ? appBridge.sourceCaption
                                        : (appBridge.running ? "Listening..." : "Start watching to begin")
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 22
                                    font.weight: Font.Normal
                                    wrapMode: Text.Wrap
                                    lineHeight: 1.25
                                }

                                Text {
                                    Layout.fillWidth: true
                                    visible: appBridge.translatedCaption !== ""
                                    text: appBridge.translatedCaption
                                    color: Theme.muted
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 14
                                    wrapMode: Text.Wrap
                                    lineHeight: 1.4
                                }
                            }
                        }

                        // Language + Show English Row
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 12

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 7

                                Text {
                                    text: "Language"
                                    color: Theme.muted
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                }

                                StyledComboBox {
                                    id: langCombo
                                    Layout.fillWidth: true
                                    model: appBridge.languages
                                    textRole: "name"
                                    currentIndex: appBridge.languageIndex
                                    onActivated: (idx) => {
                                        if (idx >= 0 && idx < appBridge.languages.length) {
                                            appBridge.setLanguage(appBridge.languages[idx].code)
                                        }
                                    }
                                }
                            }

                            RowLayout {
                                Layout.alignment: Qt.AlignBottom
                                Layout.preferredHeight: 42
                                spacing: 9

                                Text {
                                    text: "Show English"
                                    color: Theme.muted
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 12
                                    font.weight: Font.Bold
                                }

                                ToggleSwitch {
                                    checked: appBridge.englishEnabled
                                    onToggled: (val) => appBridge.setEnglishEnabled(val)
                                }
                            }
                        }

                        // Primary Start / Stop Button
                        Rectangle {
                            id: startBtn
                            Layout.fillWidth: true
                            Layout.preferredHeight: 48
                            radius: 11
                            opacity: appBridge.loading ? 0.55 : 1.0
                            color: {
                                if (appBridge.running && !appBridge.loading) {
                                    return startArea.containsMouse ? "#343b45" : "#2a3038"
                                }
                                return startArea.containsMouse ? Theme.accentHover : Theme.accent
                            }
                            scale: startArea.pressed && !appBridge.loading ? 0.985 : 1.0

                            Behavior on color {
                                ColorAnimation { duration: Theme.animFast }
                            }
                            Behavior on scale {
                                NumberAnimation { duration: 80; easing.type: Easing.OutCubic }
                            }

                            RowLayout {
                                anchors.centerIn: parent
                                spacing: 9

                                Text {
                                    text: appBridge.loading ? "…" : (appBridge.running ? "■" : "▶")
                                    color: (appBridge.running && !appBridge.loading)
                                        ? Theme.text : Theme.accentDarkText
                                    font.pixelSize: 11
                                    font.weight: Font.ExtraBold
                                }

                                Text {
                                    text: appBridge.loading
                                        ? "Loading model..."
                                        : (appBridge.running ? "Stop listening" : "Start listening")
                                    color: (appBridge.running && !appBridge.loading)
                                        ? Theme.text : Theme.accentDarkText
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 14
                                    font.weight: Font.ExtraBold
                                }
                            }

                            MouseArea {
                                id: startArea
                                anchors.fill: parent
                                hoverEnabled: true
                                enabled: !appBridge.loading
                                cursorShape: enabled ? Qt.PointingHandCursor : Qt.ForbiddenCursor
                                onClicked: {
                                    if (appBridge.running) {
                                        appBridge.stop()
                                    } else {
                                        appBridge.start()
                                    }
                                }
                            }
                        }

                        // Secondary Preview Overlay Button
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 34
                            radius: Theme.radiusSm
                            opacity: appBridge.running ? 0.45 : 1.0
                            color: appBridge.previewing
                                ? "#1464d8b5"
                                : (previewArea.containsMouse ? Theme.panel : "transparent")
                            border.width: 1
                            border.color: appBridge.previewing ? "#5964d8b5" : Theme.line

                            Behavior on color {
                                ColorAnimation { duration: Theme.animFast }
                            }

                            Text {
                                anchors.centerIn: parent
                                text: appBridge.previewing ? "Hide overlay preview" : "Preview overlay"
                                color: appBridge.previewing
                                    ? Theme.accent
                                    : (previewArea.containsMouse ? Theme.text : Theme.muted)
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }

                            MouseArea {
                                id: previewArea
                                anchors.fill: parent
                                hoverEnabled: true
                                enabled: !appBridge.running
                                cursorShape: enabled ? Qt.PointingHandCursor : Qt.ForbiddenCursor
                                onClicked: appBridge.previewOverlay()
                            }
                        }
                    }
                }
            }

            // ── SESSION / STUDY VIEW ─────────────────────────────────────
            Item {
                id: sessionView
                anchors.fill: parent
                anchors.margins: 20
                property bool isActive: root.currentView === "session"
                property string studyTab: "dialogue"
                visible: opacity > 0.01
                opacity: isActive ? 1.0 : 0.0
                y: isActive ? 20 : 28
                Behavior on opacity {
                    NumberAnimation { duration: Theme.animView; easing.type: Easing.OutCubic }
                }
                Behavior on y {
                    NumberAnimation { duration: Theme.animView; easing.type: Easing.OutCubic }
                }

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 14

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: "THIS SESSION"
                                color: Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                font.letterSpacing: 0.9
                            }
                            Text {
                                text: sessionView.studyTab === "dialogue" ? "Study & Dialogue" : "Recent Lookups"
                                color: Theme.text
                                font.family: Theme.fontFamily
                                font.pixelSize: 22
                                font.weight: Font.Bold
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }

                        ActionButton {
                            Layout.alignment: Qt.AlignVCenter
                            text: "Study sidebar"
                            onClicked: appBridge.toggleStudySidebar()
                        }

                        ActionButton {
                            Layout.alignment: Qt.AlignVCenter
                            text: "Clear view"
                            onClicked: appBridge.clear()
                        }
                    }

                    // Fluid segmented pill switcher (Dialogue | Lookups)
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        Rectangle {
                            id: tabDialogueBtn
                            height: 32
                            implicitWidth: dlgLbl.implicitWidth + 26
                            radius: 16
                            color: sessionView.studyTab === "dialogue"
                                ? Theme.accentFill
                                : (dlgArea.containsMouse ? Theme.panelHover : Theme.panel)
                            border.width: 1
                            border.color: sessionView.studyTab === "dialogue" ? Theme.accent : Theme.line
                            Behavior on color { ColorAnimation { duration: Theme.animFast } }
                            Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                            Text {
                                id: dlgLbl
                                anchors.centerIn: parent
                                text: "Dialogue  " + appBridge.sessionSentences.length
                                color: sessionView.studyTab === "dialogue" ? Theme.accent : Theme.textSoft
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                            MouseArea {
                                id: dlgArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: sessionView.studyTab = "dialogue"
                            }
                        }

                        Rectangle {
                            id: tabLookupsBtn
                            height: 32
                            implicitWidth: lkpLbl.implicitWidth + 26
                            radius: 16
                            color: sessionView.studyTab === "lookups"
                                ? Theme.accentFill
                                : (lkpArea.containsMouse ? Theme.panelHover : Theme.panel)
                            border.width: 1
                            border.color: sessionView.studyTab === "lookups" ? Theme.accent : Theme.line
                            Behavior on color { ColorAnimation { duration: Theme.animFast } }
                            Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                            Text {
                                id: lkpLbl
                                anchors.centerIn: parent
                                text: "Lookups  " + appBridge.lookupHistory.length
                                color: sessionView.studyTab === "lookups" ? Theme.accent : Theme.textSoft
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                            MouseArea {
                                id: lkpArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: sessionView.studyTab = "lookups"
                            }
                        }

                        Item { Layout.fillWidth: true }
                    }

                    // Dialogue cards (dark glass, interactive: click any line to inspect on overlay)
                    Rectangle {
                        visible: sessionView.studyTab === "dialogue"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: Theme.radius
                        color: Theme.panel
                        border.width: 1
                        border.color: Theme.line

                        Text {
                            visible: appBridge.sessionSentences.length === 0
                            anchors.centerIn: parent
                            text: appBridge.transcriptText !== ""
                                ? appBridge.transcriptText
                                : "Start listening to capture dialogue lines.\nClick any line here later to inspect its words on the overlay."
                            color: Theme.dim
                            font.family: Theme.fontFamily
                            font.pixelSize: 13
                            width: parent.width - 36
                            wrapMode: Text.Wrap
                            horizontalAlignment: Text.AlignHCenter
                            lineHeight: 1.4
                        }

                        ListView {
                            visible: appBridge.sessionSentences.length > 0
                            anchors.fill: parent
                            anchors.margins: 12
                            clip: true
                            spacing: 10
                            model: appBridge.sessionSentences
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                            delegate: Rectangle {
                                id: sentCard
                                required property var modelData
                                width: ListView.view.width
                                height: sentCol.implicitHeight + 22
                                radius: Theme.radiusMd
                                color: sentArea.containsMouse ? Theme.panelHover : Theme.panelStrong
                                border.width: 1
                                border.color: sentArea.containsMouse ? Theme.accentBorder : Theme.line

                                Behavior on color { ColorAnimation { duration: Theme.animFast } }
                                Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                                // Subtle left mint accent bar on hover
                                Rectangle {
                                    anchors.left: parent.left
                                    anchors.top: parent.top
                                    anchors.bottom: parent.bottom
                                    anchors.topMargin: 8
                                    anchors.bottomMargin: 8
                                    width: 3
                                    radius: 2
                                    color: Theme.accent
                                    opacity: sentArea.containsMouse ? 1.0 : 0.0
                                    Behavior on opacity { NumberAnimation { duration: Theme.animFast } }
                                }

                                ColumnLayout {
                                    id: sentCol
                                    anchors.fill: parent
                                    anchors.leftMargin: 14
                                    anchors.rightMargin: 14
                                    anchors.topMargin: 11
                                    anchors.bottomMargin: 11
                                    spacing: 5

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 8

                                        Rectangle {
                                            height: 20
                                            implicitWidth: tsLbl.implicitWidth + 14
                                            radius: 10
                                            color: "#14ffffff"
                                            Text {
                                                id: tsLbl
                                                anchors.centerIn: parent
                                                text: modelData.time || "00:00"
                                                color: Theme.muted
                                                font.family: Theme.fontFamily
                                                font.pixelSize: 11
                                                font.weight: Font.DemiBold
                                            }
                                        }

                                        Item { Layout.fillWidth: true }

                                        Text {
                                            text: "Inspect on overlay ↗"
                                            color: Theme.accent
                                            font.family: Theme.fontFamily
                                            font.pixelSize: 11
                                            font.weight: Font.Medium
                                            opacity: sentArea.containsMouse ? 1.0 : 0.0
                                            Behavior on opacity { NumberAnimation { duration: Theme.animFast } }
                                        }
                                    }

                                    Text {
                                        Layout.fillWidth: true
                                        text: modelData.source || ""
                                        color: Theme.text
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 15
                                        font.weight: Font.DemiBold
                                        wrapMode: Text.Wrap
                                        lineHeight: 1.3
                                    }

                                    Text {
                                        visible: (modelData.translation || "") !== ""
                                        Layout.fillWidth: true
                                        text: modelData.translation || ""
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 13
                                        font.italic: true
                                        wrapMode: Text.Wrap
                                        lineHeight: 1.3
                                    }
                                }

                                MouseArea {
                                    id: sentArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: appBridge.inspectSessionSentence(modelData.id)
                                }
                            }
                        }
                    }

                    // Lookup history cards (dark glass, high-contrast)
                    Rectangle {
                        visible: sessionView.studyTab === "lookups"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: Theme.radius
                        color: Theme.panel
                        border.width: 1
                        border.color: Theme.line

                        Text {
                            visible: appBridge.lookupHistory.length === 0
                            anchors.centerIn: parent
                            text: "Hover or click words on the subtitle bar to build your lookup history."
                            color: Theme.dim
                            font.family: Theme.fontFamily
                            font.pixelSize: 13
                            width: parent.width - 36
                            wrapMode: Text.Wrap
                            horizontalAlignment: Text.AlignHCenter
                            lineHeight: 1.4
                        }

                        ListView {
                            visible: appBridge.lookupHistory.length > 0
                            anchors.fill: parent
                            anchors.margins: 12
                            clip: true
                            spacing: 10
                            model: appBridge.lookupHistory
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                            delegate: Rectangle {
                                required property var modelData
                                width: ListView.view.width
                                height: lkpCol.implicitHeight + 22
                                radius: Theme.radiusMd
                                color: lkpCardArea.containsMouse ? Theme.panelHover : Theme.panelStrong
                                border.width: 1
                                border.color: lkpCardArea.containsMouse ? Theme.lineStrong : Theme.line
                                Behavior on color { ColorAnimation { duration: Theme.animFast } }
                                Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

                                ColumnLayout {
                                    id: lkpCol
                                    anchors.fill: parent
                                    anchors.leftMargin: 14
                                    anchors.rightMargin: 14
                                    anchors.topMargin: 11
                                    anchors.bottomMargin: 11
                                    spacing: 5

                                    RowLayout {
                                        Layout.fillWidth: true
                                        spacing: 8

                                        Text {
                                            text: modelData.word || ""
                                            color: Theme.text
                                            font.family: Theme.fontFamily
                                            font.pixelSize: 16
                                            font.weight: Font.Bold
                                        }

                                        Item { Layout.fillWidth: true }

                                        Rectangle {
                                            visible: Boolean(modelData.saved)
                                            height: 20
                                            implicitWidth: savedLbl.implicitWidth + 14
                                            radius: 10
                                            color: Theme.accentFill
                                            border.width: 1
                                            border.color: Theme.accentBorder
                                            Text {
                                                id: savedLbl
                                                anchors.centerIn: parent
                                                text: "✓ In Anki"
                                                color: Theme.accent
                                                font.family: Theme.fontFamily
                                                font.pixelSize: 10
                                                font.weight: Font.Bold
                                            }
                                        }
                                    }

                                    Text {
                                        Layout.fillWidth: true
                                        text: modelData.meaning || ""
                                        color: Theme.textSoft
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 13
                                        wrapMode: Text.Wrap
                                        maximumLineCount: 3
                                        elide: Text.ElideRight
                                        lineHeight: 1.3
                                    }

                                    Text {
                                        visible: (modelData.sentence || "") !== ""
                                        Layout.fillWidth: true
                                        text: "“" + (modelData.sentence || "") + "”"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                        font.italic: true
                                        wrapMode: Text.Wrap
                                    }
                                }

                                MouseArea {
                                    id: lkpCardArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                }
                            }
                        }
                    }
                }
            }

            // ── ADVANCED / SETTINGS VIEW ─────────────────────────────────
            Item {
                id: advancedView
                anchors.fill: parent
                anchors.margins: 20
                property bool isActive: root.currentView === "advanced"
                visible: opacity > 0.01
                opacity: isActive ? 1.0 : 0.0
                y: isActive ? 20 : 28
                Behavior on opacity {
                    NumberAnimation { duration: Theme.animView; easing.type: Easing.OutCubic }
                }
                Behavior on y {
                    NumberAnimation { duration: Theme.animView; easing.type: Easing.OutCubic }
                }

                Flickable {
                    anchors.fill: parent
                    contentWidth: width
                    contentHeight: advCol.implicitHeight
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds

                    ColumnLayout {
                        id: advCol
                        width: parent.width
                        spacing: 14

                        ColumnLayout {
                            spacing: 3
                            Text {
                                text: "TECHNICAL SETUP"
                                color: Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                font.letterSpacing: 0.9
                            }
                            Text {
                                text: "Advanced"
                                color: Theme.text
                                font.family: Theme.fontFamily
                                font.pixelSize: 22
                                font.weight: Font.Bold
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: panelCol.implicitHeight + 32
                            radius: Theme.radius
                            color: Theme.panel
                            border.width: 1
                            border.color: Theme.line

                            ColumnLayout {
                                id: panelCol
                                anchors.fill: parent
                                anchors.margins: 16
                                spacing: 14

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 7
                                    Text {
                                        text: "Recognition model"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                    }
                                    StyledComboBox {
                                        Layout.fillWidth: true
                                        model: appBridge.models
                                        textRole: "label"
                                        currentIndex: appBridge.modelIndex
                                        onActivated: (idx) => {
                                            if (idx >= 0 && idx < appBridge.models.length) {
                                                appBridge.setModel(appBridge.models[idx].name)
                                            }
                                        }
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 7
                                    Text {
                                        text: "Loopback device"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                    }
                                    StyledComboBox {
                                        Layout.fillWidth: true
                                        model: appBridge.devices
                                        textRole: "name"
                                        currentIndex: appBridge.deviceIndex
                                        onActivated: (idx) => {
                                            if (idx >= 0 && idx < appBridge.devices.length) {
                                                const devId = appBridge.devices[idx].id
                                                if (devId !== -1) {
                                                    appBridge.setDevice(devId)
                                                }
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 34
                                    Text {
                                        Layout.fillWidth: true
                                        text: "Use GPU"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                    }
                                    ToggleSwitch {
                                        checked: appBridge.gpuEnabled
                                        onToggled: (val) => appBridge.setGpuEnabled(val)
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 34
                                    Text {
                                        Layout.fillWidth: true
                                        text: "Save recording"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                        font.weight: Font.Bold
                                    }
                                    ToggleSwitch {
                                        checked: appBridge.saveWav
                                        onToggled: (val) => appBridge.setSaveWav(val)
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.topMargin: 2
                                    spacing: 8

                                    ActionButton {
                                        text: appBridge.loading
                                            ? "Loading..."
                                            : (appBridge.configDirty ? "Reload model" : "Load model")
                                        enabled: !appBridge.loading && !appBridge.running
                                        onClicked: appBridge.loadModel()
                                    }

                                    ActionButton {
                                        text: "Unload model"
                                        enabled: !appBridge.loading && !appBridge.running && appBridge.modelLoaded
                                        onClicked: appBridge.unloadModel()
                                    }

                                    Item { Layout.fillWidth: true }

                                    Text {
                                        text: "Advanced controls"
                                        color: Theme.dim
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                    }
                                }
                            }
                        }

                        // Self-Hosted Qwen Server (llama.cpp — desktop or Predator LAN)
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: qwenCol.implicitHeight + 32
                            radius: Theme.radius
                            color: Theme.panel
                            border.width: 1
                            border.color: Theme.line

                            ColumnLayout {
                                id: qwenCol
                                anchors.fill: parent
                                anchors.margins: 16
                                spacing: 10

                                RowLayout {
                                    Layout.fillWidth: true
                                    Text {
                                        text: "Self-Hosted Qwen Server (llama.cpp)"
                                        color: Theme.text
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 13
                                        font.weight: Font.Bold
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        visible: appBridge.qwenStatus !== ""
                                        text: appBridge.qwenStatus
                                        color: appBridge.qwenConnected ? Theme.accent : Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 5
                                    Text {
                                        text: "Server URL (desktop or Predator LAN IP)"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                    }
                                    TextField {
                                        id: qwenUrlField
                                        Layout.fillWidth: true
                                        text: appBridge.qwenUrl
                                        placeholderText: "http://127.0.0.1:8080"
                                        placeholderTextColor: Theme.dim
                                        color: Theme.text
                                        leftPadding: 12
                                        rightPadding: 12
                                        topPadding: 8
                                        bottomPadding: 8
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 13
                                        background: Rectangle {
                                            radius: Theme.radiusSm
                                            color: Theme.panelStrong
                                            border.width: 1
                                            border.color: qwenUrlField.activeFocus ? Theme.accent : Theme.lineStrong
                                        }
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 5
                                    Text {
                                        text: "Model identifier"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                    }
                                    TextField {
                                        id: qwenModelField
                                        Layout.fillWidth: true
                                        text: appBridge.qwenModel
                                        placeholderText: "qwen2.5-3b-instruct"
                                        placeholderTextColor: Theme.dim
                                        color: Theme.text
                                        leftPadding: 12
                                        rightPadding: 12
                                        topPadding: 8
                                        bottomPadding: 8
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 13
                                        background: Rectangle {
                                            radius: Theme.radiusSm
                                            color: Theme.panelStrong
                                            border.width: 1
                                            border.color: qwenModelField.activeFocus ? Theme.accent : Theme.lineStrong
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    ActionButton {
                                        text: "Apply & Connect"
                                        onClicked: appBridge.applyQwenServer(qwenUrlField.text, qwenModelField.text)
                                    }
                                    ActionButton {
                                        text: "Test"
                                        onClicked: appBridge.testQwenServer(qwenUrlField.text)
                                    }
                                    Item { Layout.fillWidth: true }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    onClosing: (close) => {
        appBridge.handleWindowClosing()
    }

    // ── Inline reusable sub-components ───────────────────────────────────
    component NavRailButton: Rectangle {
        id: navBtn
        property string label: ""
        property string iconGlyph: ""
        property bool active: false
        signal clicked()

        height: 58
        radius: Theme.radiusMd
        color: (active || navArea.containsMouse) ? Theme.panel : "transparent"

        Behavior on color {
            ColorAnimation { duration: Theme.animFast }
        }

        Rectangle {
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            width: 2.5
            height: navBtn.active ? 28 : 0
            radius: 2
            color: Theme.accent
            Behavior on height {
                NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic }
            }
        }

        Column {
            anchors.centerIn: parent
            spacing: 4

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: navBtn.iconGlyph
                font.pixelSize: 16
                color: (navBtn.active || navArea.containsMouse) ? Theme.text : Theme.muted
                Behavior on color {
                    ColorAnimation { duration: Theme.animFast }
                }
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: navBtn.label
                font.family: Theme.fontFamily
                font.pixelSize: 10
                font.weight: Font.Medium
                color: (navBtn.active || navArea.containsMouse) ? Theme.text : Theme.muted
                Behavior on color {
                    ColorAnimation { duration: Theme.animFast }
                }
            }
        }

        MouseArea {
            id: navArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: navBtn.clicked()
        }
    }

    component ActionButton: Rectangle {
        id: actBtn
        property string text: ""
        signal clicked()

        implicitHeight: 38
        implicitWidth: actLabel.implicitWidth + 26
        radius: Theme.radiusSm
        opacity: enabled ? 1.0 : 0.45
        color: (enabled && actArea.containsMouse) ? Theme.panelHover : Theme.panel
        border.width: 1
        border.color: Theme.line

        Behavior on color {
            ColorAnimation { duration: Theme.animFast }
        }

        Text {
            id: actLabel
            anchors.centerIn: parent
            text: actBtn.text
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 13
            font.weight: Font.Medium
        }

        MouseArea {
            id: actArea
            anchors.fill: parent
            hoverEnabled: true
            enabled: actBtn.enabled
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ForbiddenCursor
            onClicked: actBtn.clicked()
        }
    }
}
