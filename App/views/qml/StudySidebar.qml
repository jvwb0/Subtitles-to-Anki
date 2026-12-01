import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    id: sidebarWin
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    color: "transparent"
    visible: false
    width: 396
    height: 760

    property string activeTab: "meanings"

    Item {
        id: sidebarRoot
        anchors.fill: parent
        focus: true

        Keys.onEscapePressed: overlayBridge.closeStudySidebar()

        Rectangle {
            id: shell
            anchors.fill: parent
            anchors.margins: 8
            radius: 16
            color: "#f510141a"
            border.width: 1
            border.color: "#1fffffff"
            clip: true

            opacity: overlayBridge.sidebarVisible ? 1.0 : 0.0
            transform: Translate {
                x: overlayBridge.sidebarVisible ? 0 : 28
                Behavior on x {
                    NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
                }
            }
            Behavior on opacity {
                NumberAnimation { duration: 160; easing.type: Easing.OutCubic }
            }

            // Subtle top mint hairline
            Rectangle {
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                height: 2
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "transparent" }
                    GradientStop { position: 0.5; color: "#7064d8b5" }
                    GradientStop { position: 1.0; color: "transparent" }
                }
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 18
                spacing: 14

                // ── Sidebar Top Bar ──────────────────────────────────────
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Text {
                            text: "STUDY SIDEBAR"
                            color: Theme.accent
                            font.family: Theme.fontFamily
                            font.pixelSize: 10
                            font.weight: Font.ExtraBold
                            font.letterSpacing: 1.1
                        }
                        Text {
                            text: overlayBridge.cardWord !== ""
                                ? "Word Deep-Dive"
                                : "Hover any subtitle word"
                            color: Theme.muted
                            font.family: Theme.fontFamily
                            font.pixelSize: 11
                        }
                    }

                    Rectangle {
                        width: 28
                        height: 28
                        radius: 8
                        color: closeArea.containsMouse ? "#1affffff" : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }
                        Text {
                            anchors.centerIn: parent
                            text: "×"
                            color: closeArea.containsMouse ? Theme.text : Theme.muted
                            font.family: Theme.fontFamily
                            font.pixelSize: 18
                        }
                        MouseArea {
                            id: closeArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.closeStudySidebar()
                        }
                    }
                }

                // ── Top Section: Active Word Deep-Dive ───────────────────
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredHeight: 360
                    radius: 12
                    color: "#181d25"
                    border.width: 1
                    border.color: "#14ffffff"

                    Text {
                        visible: overlayBridge.cardWord === ""
                        anchors.centerIn: parent
                        width: parent.width - 36
                        text: "Hover or click a word on the subtitle bar to explore meanings, everyday forms, and Qwen context here."
                        color: Theme.dim
                        font.family: Theme.fontFamily
                        font.pixelSize: 13
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        lineHeight: 1.45
                    }

                    ColumnLayout {
                        visible: overlayBridge.cardWord !== ""
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 10

                        // Word header
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            Text {
                                text: overlayBridge.cardWord
                                color: Theme.text
                                font.family: Theme.fontFamily
                                font.pixelSize: 22
                                font.weight: Font.Bold
                                elide: Text.ElideRight
                                Layout.maximumWidth: 180
                            }

                            Rectangle {
                                visible: overlayBridge.cardPos !== ""
                                implicitWidth: sPosLbl.implicitWidth + 12
                                implicitHeight: 20
                                radius: 10
                                color: "#14ffffff"
                                Text {
                                    id: sPosLbl
                                    anchors.centerIn: parent
                                    text: overlayBridge.cardPos.toUpperCase()
                                    color: Theme.muted
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 9
                                    font.weight: Font.Bold
                                    font.letterSpacing: 0.6
                                }
                            }

                            Item { Layout.fillWidth: true }

                            // Monochrome play button (real scene clip if available, else TTS)
                            Rectangle {
                                width: 28
                                height: 28
                                radius: 8
                                color: playArea.containsMouse ? "#1affffff" : "#0effffff"
                                border.width: 1
                                border.color: playArea.containsMouse ? Theme.accentBorder : "#14ffffff"
                                Text {
                                    anchors.centerIn: parent
                                    text: "▶"
                                    color: playArea.containsMouse ? Theme.accent : Theme.textSoft
                                    font.pixelSize: 11
                                }
                                MouseArea {
                                    id: playArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        if (overlayBridge.hasSceneAudio) {
                                            overlayBridge.playSceneClip()
                                        } else {
                                            overlayBridge.speakActiveWord()
                                        }
                                    }
                                }
                            }

                            // Compact + Anki CTA
                            Rectangle {
                                height: 28
                                implicitWidth: sAnkiLbl.implicitWidth + 18
                                radius: 8
                                color: overlayBridge.cardSaved
                                    ? Theme.accentFill
                                    : (sAnkiArea.containsMouse ? Theme.accentHover : Theme.accent)
                                border.width: overlayBridge.cardSaved ? 1 : 0
                                border.color: Theme.accentBorder
                                Text {
                                    id: sAnkiLbl
                                    anchors.centerIn: parent
                                    text: overlayBridge.cardSaved ? "✓ Saved" : "+ Anki"
                                    color: overlayBridge.cardSaved ? Theme.accent : Theme.accentDarkText
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                }
                                MouseArea {
                                    id: sAnkiArea
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: overlayBridge.addToAnki()
                                }
                            }
                        }

                        // IPA + lemma subtitle
                        RowLayout {
                            visible: overlayBridge.cardPrimaryPron !== "" || overlayBridge.cardBaseForm !== ""
                            Layout.fillWidth: true
                            spacing: 10

                            Text {
                                visible: overlayBridge.cardBaseForm !== ""
                                text: "← " + overlayBridge.cardBaseForm
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                            Text {
                                visible: overlayBridge.cardPrimaryPron !== ""
                                text: overlayBridge.cardPrimaryPron
                                color: Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                            }
                            Item { Layout.fillWidth: true }
                        }

                        // Hero meaning
                        Text {
                            Layout.fillWidth: true
                            text: overlayBridge.cardLoading
                                ? "Looking up…"
                                : (overlayBridge.cardDefinition || overlayBridge.cardError)
                            color: overlayBridge.cardError !== "" ? Theme.danger : Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            wrapMode: Text.Wrap
                            lineHeight: 1.35
                        }

                        Text {
                            visible: overlayBridge.cardUsageNote !== ""
                            Layout.fillWidth: true
                            text: overlayBridge.cardUsageNote
                            color: Theme.muted
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            font.italic: true
                            wrapMode: Text.Wrap
                        }

                        // Segmented 3-Tab Bar: Meanings | Forms | AI Dive
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6

                            Repeater {
                                model: [
                                    { id: "meanings", label: "Meanings" },
                                    { id: "forms", label: "Forms" },
                                    { id: "ai", label: "✦ AI Dive" }
                                ]
                                delegate: Rectangle {
                                    required property var modelData
                                    property bool selected: sidebarWin.activeTab === modelData.id
                                    Layout.fillWidth: true
                                    height: 28
                                    radius: 8
                                    color: selected ? Theme.accentFill : (tabMA.containsMouse ? "#14ffffff" : "#0affffff")
                                    border.width: 1
                                    border.color: selected ? Theme.accentBorder : "#14ffffff"
                                    Behavior on color { ColorAnimation { duration: Theme.animFast } }
                                    Text {
                                        anchors.centerIn: parent
                                        text: modelData.label
                                        color: selected ? Theme.accent : Theme.textSoft
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                    }
                                    MouseArea {
                                        id: tabMA
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: sidebarWin.activeTab = modelData.id
                                    }
                                }
                            }
                        }

                        // Tab Body (scrollable)
                        Flickable {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            contentWidth: width
                            contentHeight: tabBodyCol.implicitHeight
                            clip: true
                            boundsBehavior: Flickable.StopAtBounds
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                            ColumnLayout {
                                id: tabBodyCol
                                width: parent.width - 4
                                spacing: 8

                                // TAB 1: Meanings (clickable to select for Anki)
                                ColumnLayout {
                                    visible: sidebarWin.activeTab === "meanings"
                                    Layout.fillWidth: true
                                    spacing: 6

                                    Text {
                                        visible: overlayBridge.detailsLoading
                                        text: "Loading meanings…"
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                    }

                                    Text {
                                        visible: !overlayBridge.detailsLoading && overlayBridge.cardSenses.length === 0
                                        text: "No alternate meanings listed."
                                        color: Theme.dim
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                    }

                                    Repeater {
                                        model: overlayBridge.cardSenses
                                        delegate: Rectangle {
                                            required property var modelData
                                            required property int index
                                            property bool isChosen: modelData.definition === overlayBridge.cardDefinition
                                            Layout.fillWidth: true
                                            implicitHeight: sRowCol.implicitHeight + 14
                                            radius: 9
                                            color: isChosen
                                                ? Theme.accentFill
                                                : (sRowMA.containsMouse ? "#14ffffff" : "#0affffff")
                                            border.width: 1
                                            border.color: isChosen ? Theme.accentBorder : "#12ffffff"

                                            ColumnLayout {
                                                id: sRowCol
                                                anchors.fill: parent
                                                anchors.margins: 8
                                                spacing: 2
                                                Text {
                                                    Layout.fillWidth: true
                                                    text: (index + 1) + ". " + modelData.definition
                                                    color: isChosen ? Theme.text : Theme.textSoft
                                                    font.family: Theme.fontFamily
                                                    font.pixelSize: 12
                                                    font.weight: isChosen ? Font.DemiBold : Font.Normal
                                                    wrapMode: Text.Wrap
                                                }
                                                Text {
                                                    visible: (modelData.example || "") !== ""
                                                    Layout.fillWidth: true
                                                    text: "“" + modelData.example + "”"
                                                    color: Theme.muted
                                                    font.family: Theme.fontFamily
                                                    font.pixelSize: 11
                                                    font.italic: true
                                                    wrapMode: Text.Wrap
                                                }
                                            }
                                            MouseArea {
                                                id: sRowMA
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: overlayBridge.selectSense(index)
                                            }
                                        }
                                    }
                                }

                                // TAB 2: Everyday Forms & Collocations
                                ColumnLayout {
                                    visible: sidebarWin.activeTab === "forms"
                                    Layout.fillWidth: true
                                    spacing: 8

                                    Text {
                                        visible: overlayBridge.cardForms.length === 0 && overlayBridge.cardCollocations.length === 0
                                        text: "No key forms or collocations for this word."
                                        color: Theme.dim
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                    }

                                    GridLayout {
                                        visible: overlayBridge.cardForms.length > 0
                                        Layout.fillWidth: true
                                        columns: 2
                                        columnSpacing: 8
                                        rowSpacing: 8

                                        Repeater {
                                            model: overlayBridge.cardForms
                                            delegate: Rectangle {
                                                required property var modelData
                                                Layout.fillWidth: true
                                                implicitHeight: fCol.implicitHeight + 12
                                                radius: 8
                                                color: "#0effffff"
                                                border.width: 1
                                                border.color: "#14ffffff"

                                                ColumnLayout {
                                                    id: fCol
                                                    anchors.fill: parent
                                                    anchors.margins: 7
                                                    spacing: 1
                                                    Text {
                                                        text: modelData.word || ""
                                                        color: Theme.text
                                                        font.family: Theme.fontFamily
                                                        font.pixelSize: 13
                                                        font.weight: Font.Bold
                                                    }
                                                    Text {
                                                        text: modelData.label || ""
                                                        color: Theme.muted
                                                        font.family: Theme.fontFamily
                                                        font.pixelSize: 10
                                                    }
                                                }
                                            }
                                        }
                                    }

                                    Flow {
                                        visible: overlayBridge.cardCollocations.length > 0
                                        Layout.fillWidth: true
                                        spacing: 6
                                        Repeater {
                                            model: overlayBridge.cardCollocations
                                            delegate: Rectangle {
                                                required property var modelData
                                                implicitWidth: cLbl.implicitWidth + 14
                                                implicitHeight: 24
                                                radius: 7
                                                color: "#12ffffff"
                                                Text {
                                                    id: cLbl
                                                    anchors.centerIn: parent
                                                    text: modelData
                                                    color: Theme.textSoft
                                                    font.family: Theme.fontFamily
                                                    font.pixelSize: 11
                                                }
                                            }
                                        }
                                    }
                                }

                                // TAB 3: One-Click Qwen AI Deep-Dive
                                ColumnLayout {
                                    visible: sidebarWin.activeTab === "ai"
                                    Layout.fillWidth: true
                                    spacing: 8

                                    Flow {
                                        Layout.fillWidth: true
                                        spacing: 6
                                        Repeater {
                                            model: [
                                                { id: "why_here", label: "Why here?" },
                                                { id: "street_vs_formal", label: "Street vs. Formal" },
                                                { id: "fresh_example", label: "New example" },
                                                { id: "compare_synonyms", label: "Synonyms" }
                                            ]
                                            delegate: Rectangle {
                                                required property var modelData
                                                property bool sel: overlayBridge.quickActionId === modelData.id
                                                implicitWidth: qaLbl.implicitWidth + 16
                                                implicitHeight: 26
                                                radius: 13
                                                color: sel ? Theme.accentFill : (qaMA.containsMouse ? "#18ffffff" : "#0effffff")
                                                border.width: 1
                                                border.color: sel ? Theme.accentBorder : "#1affffff"
                                                Text {
                                                    id: qaLbl
                                                    anchors.centerIn: parent
                                                    text: modelData.label
                                                    color: sel ? Theme.accent : Theme.textSoft
                                                    font.family: Theme.fontFamily
                                                    font.pixelSize: 11
                                                    font.weight: Font.DemiBold
                                                }
                                                MouseArea {
                                                    id: qaMA
                                                    anchors.fill: parent
                                                    hoverEnabled: true
                                                    cursorShape: Qt.PointingHandCursor
                                                    onClicked: overlayBridge.askQuickAction(modelData.id)
                                                }
                                            }
                                        }
                                    }

                                    Rectangle {
                                        visible: overlayBridge.quickActionLoading
                                            || overlayBridge.quickActionText !== ""
                                            || overlayBridge.quickActionError !== ""
                                        Layout.fillWidth: true
                                        implicitHeight: qaAns.implicitHeight + 18
                                        radius: 10
                                        color: "#12ffffff"
                                        border.width: 1
                                        border.color: overlayBridge.quickActionError !== "" ? "#44f0c36d" : "#1affffff"

                                        Text {
                                            id: qaAns
                                            anchors.fill: parent
                                            anchors.margins: 9
                                            text: overlayBridge.quickActionLoading
                                                ? "Asking Qwen…"
                                                : (overlayBridge.quickActionText || overlayBridge.quickActionError)
                                            color: overlayBridge.quickActionError !== "" ? Theme.warning : Theme.textSoft
                                            font.family: Theme.fontFamily
                                            font.pixelSize: 12
                                            wrapMode: Text.Wrap
                                            lineHeight: 1.4
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // ── Bottom Section: Live Scrolling Dialogue Feed ─────────
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredHeight: 300
                    spacing: 6

                    Text {
                        text: "LIVE DIALOGUE (" + overlayBridge.sidebarSentences.length + ")"
                        color: Theme.muted
                        font.family: Theme.fontFamily
                        font.pixelSize: 10
                        font.weight: Font.ExtraBold
                        font.letterSpacing: 1.0
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 12
                        color: "#181d25"
                        border.width: 1
                        border.color: "#14ffffff"

                        Text {
                            visible: overlayBridge.sidebarSentences.length === 0
                            anchors.centerIn: parent
                            text: "Captured dialogue lines will appear here."
                            color: Theme.dim
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                        }

                        ListView {
                            visible: overlayBridge.sidebarSentences.length > 0
                            anchors.fill: parent
                            anchors.margins: 8
                            clip: true
                            spacing: 6
                            model: overlayBridge.sidebarSentences
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                            delegate: Rectangle {
                                required property var modelData
                                width: ListView.view.width
                                height: feedCol.implicitHeight + 14
                                radius: 9
                                color: feedMA.containsMouse ? Theme.panelHover : "#0dffffff"
                                border.width: 1
                                border.color: feedMA.containsMouse ? Theme.accentBorder : "#10ffffff"
                                Behavior on color { ColorAnimation { duration: Theme.animFast } }

                                ColumnLayout {
                                    id: feedCol
                                    anchors.fill: parent
                                    anchors.margins: 8
                                    spacing: 2

                                    Text {
                                        text: modelData.time || "00:00"
                                        color: Theme.dim
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 10
                                        font.weight: Font.Bold
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: modelData.source || ""
                                        color: Theme.text
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 13
                                        font.weight: Font.Medium
                                        wrapMode: Text.Wrap
                                    }
                                    Text {
                                        visible: (modelData.translation || "") !== ""
                                        Layout.fillWidth: true
                                        text: modelData.translation || ""
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.italic: true
                                        wrapMode: Text.Wrap
                                    }
                                }

                                MouseArea {
                                    id: feedMA
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: overlayBridge.selectSidebarSentence(modelData.id)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
