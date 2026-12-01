import QtQuick
import QtQuick.Layouts

// Minimal Luxury Glance Card — designed for 1-second comprehension over video.
// Zero clutter, strict 60-30-10 dark-glass hierarchy, monochrome vector/glyph controls.
// Click "Study sidebar →" to open the full Language Reactor-style docked right drawer.
Window {
    id: cardWin
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    color: "transparent"
    visible: false
    width: 368
    height: Math.max(120, Math.min(320, cardFrame.implicitHeight + 24))

    onHeightChanged: overlayBridge.syncCardHeight(height)

    onActiveChanged: {
        if (!active && overlayBridge.cardVisible && overlayBridge.cardPinned && !overlayBridge.modalOpen) {
            overlayBridge.dismissCard()
        }
    }

    Item {
        id: cardRoot
        anchors.fill: parent
        focus: true

        Keys.onEscapePressed: overlayBridge.dismissCard()

        HoverHandler {
            id: cardHover
            onHoveredChanged: {
                if (hovered) {
                    overlayBridge.onCardEnter()
                } else {
                    overlayBridge.onCardLeave()
                }
            }
        }

        Rectangle {
            id: cardFrame
            x: 16
            y: 8
            width: 336
            implicitHeight: cardCol.implicitHeight + 32
            height: Math.min(296, implicitHeight)
            radius: 16
            color: "#f411151b"
            border.width: 1
            border.color: overlayBridge.cardPinned ? Theme.accentBorder : "#22ffffff"
            clip: true

            Behavior on border.color { ColorAnimation { duration: Theme.animFast } }

            // Subtle top accent hairline
            Rectangle {
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                height: 2
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "transparent" }
                    GradientStop { position: 0.5; color: overlayBridge.cardPinned ? Theme.accent : "#6064d8b5" }
                    GradientStop { position: 1.0; color: "transparent" }
                }
            }

            opacity: overlayBridge.cardVisible ? 1.0 : 0.0
            transform: Translate {
                y: overlayBridge.cardVisible ? 0 : 8
                Behavior on y {
                    NumberAnimation { duration: 150; easing.type: Easing.OutCubic }
                }
            }
            Behavior on opacity {
                NumberAnimation { duration: 150; easing.type: Easing.OutCubic }
            }

            ColumnLayout {
                id: cardCol
                anchors.fill: parent
                anchors.leftMargin: 18
                anchors.rightMargin: 18
                anchors.topMargin: 16
                anchors.bottomMargin: 14
                spacing: 10

                // ── Zone 1: Crisp 1-Row Header ───────────────────────────
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        text: overlayBridge.cardWord
                        color: "#ffffff"
                        font.family: Theme.fontFamily
                        font.pixelSize: 22
                        font.weight: Font.Bold
                        elide: Text.ElideRight
                        Layout.maximumWidth: 160
                    }

                    Rectangle {
                        visible: overlayBridge.cardPos !== ""
                        implicitWidth: posLbl.implicitWidth + 12
                        implicitHeight: 20
                        radius: 10
                        color: "#14ffffff"
                        Text {
                            id: posLbl
                            anchors.centerIn: parent
                            text: overlayBridge.cardPos.toUpperCase()
                            color: "#98a3b3"
                            font.family: Theme.fontFamily
                            font.pixelSize: 9
                            font.weight: Font.Bold
                            font.letterSpacing: 0.7
                        }
                    }

                    Text {
                        visible: overlayBridge.cardPrimaryPron !== ""
                        text: overlayBridge.cardPrimaryPron
                        color: "#7f8a9a"
                        font.family: Theme.fontFamily
                        font.pixelSize: 11
                        elide: Text.ElideRight
                        Layout.fillWidth: true
                    }

                    Item {
                        visible: overlayBridge.cardPrimaryPron === ""
                        Layout.fillWidth: true
                    }

                    // Monochrome audio button (scene clip when available, else TTS)
                    Rectangle {
                        width: 26
                        height: 26
                        radius: 8
                        color: audioMA.containsMouse ? "#1affffff" : "#0effffff"
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }
                        Text {
                            anchors.centerIn: parent
                            text: "▶"
                            color: audioMA.containsMouse ? Theme.accent : "#98a3b3"
                            font.pixelSize: 10
                        }
                        MouseArea {
                            id: audioMA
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

                    // Monochrome pin indicator
                    Rectangle {
                        width: 26
                        height: 26
                        radius: 8
                        color: overlayBridge.cardPinned
                            ? Theme.accentFill
                            : (pinMA.containsMouse ? "#1affffff" : "transparent")
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }
                        Text {
                            anchors.centerIn: parent
                            text: overlayBridge.cardPinned ? "◆" : "◇"
                            color: overlayBridge.cardPinned ? Theme.accent : "#8b95a5"
                            font.pixelSize: 12
                        }
                        MouseArea {
                            id: pinMA
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.togglePin()
                        }
                    }
                }

                // ── Zone 2: Hero Meaning (Uncluttered Focal Point) ───────
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 5

                    RowLayout {
                        visible: overlayBridge.cardBaseForm !== ""
                            || overlayBridge.cardEnriched
                            || overlayBridge.cardEnriching
                        Layout.fillWidth: true
                        spacing: 8

                        Text {
                            visible: overlayBridge.cardBaseForm !== ""
                            text: "← " + overlayBridge.cardBaseForm
                            color: Theme.accent
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            font.weight: Font.DemiBold
                        }

                        Item { Layout.fillWidth: true }

                        Text {
                            visible: overlayBridge.cardEnriched || overlayBridge.cardEnriching
                            text: overlayBridge.cardEnriching ? "✦ Refining…" : "✦ Context"
                            color: Theme.accent
                            font.family: Theme.fontFamily
                            font.pixelSize: 10
                            font.weight: Font.DemiBold
                            opacity: overlayBridge.cardEnriching ? 0.7 : 1.0
                        }
                    }

                    Text {
                        visible: overlayBridge.cardError === ""
                        Layout.fillWidth: true
                        text: overlayBridge.cardLoading
                            ? "Looking up…"
                            : overlayBridge.cardDefinition
                        color: overlayBridge.cardLoading ? "#8b95a5" : "#f7f9fc"
                        font.family: Theme.fontFamily
                        font.pixelSize: 16
                        font.weight: overlayBridge.cardLoading ? Font.Normal : Font.DemiBold
                        wrapMode: Text.Wrap
                        maximumLineCount: 3
                        elide: Text.ElideRight
                        lineHeight: 1.38
                    }

                    Text {
                        visible: overlayBridge.cardError === "" && overlayBridge.cardUsageNote !== ""
                        Layout.fillWidth: true
                        text: overlayBridge.cardUsageNote
                        color: "#98a3b3"
                        font.family: Theme.fontFamily
                        font.pixelSize: 12
                        font.italic: true
                        wrapMode: Text.Wrap
                        maximumLineCount: 2
                        elide: Text.ElideRight
                    }

                    Text {
                        visible: overlayBridge.cardError !== ""
                        Layout.fillWidth: true
                        text: overlayBridge.cardError
                        color: Theme.danger
                        font.family: Theme.fontFamily
                        font.pixelSize: 13
                        wrapMode: Text.Wrap
                    }
                }

                // Hairline divider
                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: "#14ffffff"
                }

                // ── Zone 3: Minimal Action Footer ────────────────────────
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Rectangle {
                        height: 30
                        implicitWidth: deepLbl.implicitWidth + 18
                        radius: 9
                        color: deepMA.containsMouse ? "#16ffffff" : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        Text {
                            id: deepLbl
                            anchors.centerIn: parent
                            text: "Study sidebar →"
                            color: deepMA.containsMouse ? "#ffffff" : "#98a3b3"
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            font.weight: Font.Medium
                        }

                        MouseArea {
                            id: deepMA
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.openStudySidebar()
                        }
                    }

                    Item { Layout.fillWidth: true }

                    Rectangle {
                        height: 30
                        implicitWidth: ankiLbl.implicitWidth + 22
                        radius: 9
                        color: overlayBridge.cardSaved
                            ? Theme.accentFill
                            : (ankiMA.containsMouse ? Theme.accentHover : Theme.accent)
                        border.width: overlayBridge.cardSaved ? 1 : 0
                        border.color: Theme.accentBorder
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        Text {
                            id: ankiLbl
                            anchors.centerIn: parent
                            text: overlayBridge.cardSaved ? "✓ Saved" : "+ Anki"
                            color: overlayBridge.cardSaved ? Theme.accent : Theme.accentDarkText
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            font.weight: Font.Bold
                        }

                        MouseArea {
                            id: ankiMA
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.addToAnki()
                        }
                    }
                }
            }
        }
    }
}
