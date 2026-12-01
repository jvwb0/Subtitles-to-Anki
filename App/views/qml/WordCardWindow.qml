import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Window {
    id: cardWin
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
    color: "transparent"
    visible: false
    width: 392
    height: Math.max(120, Math.min(540, cardFrame.implicitHeight + 28))

    onHeightChanged: overlayBridge.syncCardHeight(height)

    onActiveChanged: {
        // If user clicks outside the app/overlay while card is pinned, dismiss cleanly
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

        // Main floating dictionary card container
        Rectangle {
            id: cardFrame
            x: 16
            y: 8
            width: 360
            implicitHeight: cardContent.implicitHeight + 32
            height: Math.min(510, implicitHeight)
            radius: Theme.radius
            color: Theme.cardBg
            border.width: 1
            border.color: Theme.cardBorder

            // Smooth GPU fade + slide animation
            opacity: overlayBridge.cardVisible ? 1.0 : 0.0
            transform: Translate {
                y: overlayBridge.cardVisible ? 0 : 6
                Behavior on y {
                    NumberAnimation { duration: 130; easing.type: Easing.OutCubic }
                }
            }
            Behavior on opacity {
                NumberAnimation {
                    duration: 130
                    easing.type: Easing.OutCubic
                }
            }

            ColumnLayout {
                id: cardContent
                anchors.fill: parent
                anchors.margins: 16
                spacing: 10

                // ── Header: Word + Speak + Pin ───────────────────────────
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        text: overlayBridge.cardWord
                        color: "#ffffff"
                        font.family: Theme.fontFamily
                        font.pixelSize: 24
                        font.weight: Font.Bold
                        elide: Text.ElideRight
                        Layout.maximumWidth: 230
                    }

                    // Pronounce button
                    Rectangle {
                        width: 28
                        height: 28
                        radius: 8
                        color: speakArea.containsMouse ? "#1affffff" : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        Text {
                            anchors.centerIn: parent
                            text: "🔊"
                            font.pixelSize: 13
                            color: speakArea.containsMouse ? Theme.accent : Theme.muted
                        }

                        MouseArea {
                            id: speakArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.speakActiveWord()
                        }
                    }

                    Item { Layout.fillWidth: true }

                    // Pin / Bookmark button
                    Rectangle {
                        width: 30
                        height: 30
                        radius: 8
                        color: pinArea.containsMouse ? "#1affffff" : "transparent"
                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        Text {
                            anchors.centerIn: parent
                            text: overlayBridge.cardPinned ? "⚑" : "⚐"
                            font.pixelSize: 15
                            color: overlayBridge.cardPinned
                                ? Theme.accent
                                : (pinArea.containsMouse ? "#ffffff" : Theme.muted)
                            Behavior on color { ColorAnimation { duration: Theme.animFast } }
                        }

                        MouseArea {
                            id: pinArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.togglePin()
                        }
                    }
                }

                // ── Subheader: Base form + POS pill ──────────────────────
                RowLayout {
                    visible: overlayBridge.cardBaseForm !== "" || overlayBridge.cardPos !== ""
                    Layout.fillWidth: true
                    spacing: 8

                    Text {
                        visible: overlayBridge.cardBaseForm !== ""
                        text: overlayBridge.cardBaseForm
                        color: Theme.accent
                        font.family: Theme.fontFamily
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                    }

                    Rectangle {
                        visible: overlayBridge.cardPos !== ""
                        implicitWidth: posLabel.implicitWidth + 16
                        implicitHeight: 22
                        radius: 11
                        color: "#14ffffff"
                        border.width: 1
                        border.color: "#1fffffff"

                        Text {
                            id: posLabel
                            anchors.centerIn: parent
                            text: overlayBridge.cardPos
                            color: Theme.textSoft
                            font.family: Theme.fontFamily
                            font.pixelSize: 11
                            font.weight: Font.Medium
                        }
                    }
                }

                // ── Primary Definition / Loading / Error ─────────────────
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        visible: overlayBridge.cardError === ""
                        Layout.fillWidth: true
                        text: overlayBridge.cardLoading
                            ? "Loading definition…"
                            : overlayBridge.cardDefinition
                        color: overlayBridge.cardLoading ? Theme.muted : "#ffffff"
                        font.family: Theme.fontFamily
                        font.pixelSize: 14
                        font.weight: overlayBridge.cardLoading ? Font.Normal : Font.DemiBold
                        wrapMode: Text.Wrap
                        lineHeight: 1.35
                    }

                    Text {
                        visible: overlayBridge.cardError === "" && overlayBridge.cardUsageNote !== ""
                        Layout.fillWidth: true
                        text: overlayBridge.cardUsageNote
                        color: Theme.muted
                        font.family: Theme.fontFamily
                        font.pixelSize: 12
                        font.italic: true
                        wrapMode: Text.Wrap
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

                // ── Metadata Divider + Grid ──────────────────────────────
                Rectangle {
                    visible: overlayBridge.cardMetaRows.length > 0
                    Layout.fillWidth: true
                    height: 1
                    color: Theme.cardDivider
                }

                GridLayout {
                    visible: overlayBridge.cardMetaRows.length > 0
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 14
                    rowSpacing: 4

                    Repeater {
                        model: overlayBridge.cardMetaRows

                        delegate: Text {
                            required property var modelData
                            required property int index
                            text: modelData.text
                            color: modelData.isKey ? Theme.dim : Theme.textSoft
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            font.weight: modelData.isKey ? Font.Normal : Font.DemiBold
                            Layout.fillWidth: !modelData.isKey
                            wrapMode: Text.Wrap
                        }
                    }
                }

                // ── Example Quote Box ────────────────────────────────────
                Rectangle {
                    visible: overlayBridge.cardQuoteHtml !== ""
                    Layout.fillWidth: true
                    implicitHeight: quoteCol.implicitHeight + 18
                    radius: Theme.radiusMd
                    color: Theme.quoteBg
                    border.width: 1
                    border.color: Theme.cardDivider

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 8

                        Text {
                            text: "“"
                            color: Theme.dim
                            font.pixelSize: 16
                            font.weight: Font.Bold
                            Layout.alignment: Qt.AlignTop
                        }

                        ColumnLayout {
                            id: quoteCol
                            Layout.fillWidth: true
                            spacing: 3

                            Text {
                                Layout.fillWidth: true
                                text: overlayBridge.cardQuoteHtml
                                textFormat: Text.RichText
                                color: Theme.textSoft
                                font.family: Theme.fontFamily
                                font.pixelSize: 13
                                wrapMode: Text.Wrap
                                lineHeight: 1.35
                            }

                            Text {
                                visible: overlayBridge.cardQuoteTranslation !== ""
                                Layout.fillWidth: true
                                text: overlayBridge.cardQuoteTranslation
                                color: Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                font.italic: true
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }

                // ── Expandable More Details Section ──────────────────────
                Item {
                    visible: overlayBridge.cardExpanded
                    Layout.fillWidth: true
                    Layout.fillHeight: visible
                    Layout.minimumHeight: visible ? Math.min(80, detailsCol.implicitHeight + 6) : 0
                    Layout.preferredHeight: visible ? Math.min(180, Math.max(46, detailsCol.implicitHeight + 6)) : 0
                    Layout.maximumHeight: visible ? 220 : 0
                    clip: true

                    Flickable {
                        anchors.fill: parent
                        contentWidth: width
                        contentHeight: detailsCol.implicitHeight
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar {
                            policy: ScrollBar.AsNeeded
                        }

                        ColumnLayout {
                            id: detailsCol
                            width: parent.width - 8
                            spacing: 8

                            Text {
                                visible: overlayBridge.detailsLoading
                                text: "Loading full details…"
                                color: Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                            }

                            Text {
                                visible: !overlayBridge.detailsLoading
                                    && overlayBridge.cardSenses.length === 0
                                    && overlayBridge.cardForms.length === 0
                                    && overlayBridge.cardExtraProns.length === 0
                                    && overlayBridge.cardCollocations.length === 0
                                    && overlayBridge.cardGrammarNote === ""
                                text: overlayBridge.detailsError !== ""
                                    ? overlayBridge.detailsError
                                    : "No additional dictionary details available."
                                color: overlayBridge.detailsError !== "" ? Theme.danger : Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                wrapMode: Text.Wrap
                                Layout.fillWidth: true
                            }

                            Text {
                                visible: overlayBridge.cardSenses.length > 0
                                text: "MORE MEANINGS"
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: 10
                                font.weight: Font.ExtraBold
                                font.letterSpacing: 1.0
                            }

                            Repeater {
                                model: overlayBridge.cardSenses

                                delegate: ColumnLayout {
                                    required property var modelData
                                    required property int index
                                    Layout.fillWidth: true
                                    spacing: 2

                                    Text {
                                        Layout.fillWidth: true
                                        text: (index + 1) + ". " + modelData.definition
                                            + (modelData.tagsText ? " [" + modelData.tagsText + "]" : "")
                                        color: Theme.textSoft
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                        wrapMode: Text.Wrap
                                    }

                                    Text {
                                        visible: modelData.example !== ""
                                        Layout.fillWidth: true
                                        Layout.leftMargin: 12
                                        text: "e.g. " + modelData.example
                                        color: Theme.muted
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 12
                                        font.italic: true
                                        wrapMode: Text.Wrap
                                    }

                                    Text {
                                        visible: modelData.synonyms !== ""
                                        Layout.fillWidth: true
                                        Layout.leftMargin: 12
                                        text: "≈ " + modelData.synonyms
                                        color: Theme.accent
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        wrapMode: Text.Wrap
                                    }

                                    Text {
                                        visible: (modelData.antonyms || "") !== ""
                                        Layout.fillWidth: true
                                        Layout.leftMargin: 12
                                        text: "≠ " + modelData.antonyms
                                        color: Theme.danger
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        wrapMode: Text.Wrap
                                    }
                                }
                            }

                            Text {
                                visible: overlayBridge.cardCollocations.length > 0
                                Layout.topMargin: 4
                                text: "COLLOCATIONS & CHUNKS"
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: 10
                                font.weight: Font.ExtraBold
                                font.letterSpacing: 1.0
                            }

                            Flow {
                                visible: overlayBridge.cardCollocations.length > 0
                                Layout.fillWidth: true
                                spacing: 5

                                Repeater {
                                    model: overlayBridge.cardCollocations
                                    delegate: Rectangle {
                                        required property var modelData
                                        implicitWidth: collTxt.implicitWidth + 14
                                        implicitHeight: 22
                                        radius: 6
                                        color: "#14ffffff"
                                        border.width: 1
                                        border.color: Theme.cardDivider

                                        Text {
                                            id: collTxt
                                            anchors.centerIn: parent
                                            text: modelData
                                            color: Theme.textSoft
                                            font.family: Theme.fontFamily
                                            font.pixelSize: 11
                                        }
                                    }
                                }
                            }

                            Text {
                                visible: overlayBridge.cardGrammarNote !== ""
                                Layout.topMargin: 4
                                text: "GRAMMAR"
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: 10
                                font.weight: Font.ExtraBold
                                font.letterSpacing: 1.0
                            }

                            Text {
                                visible: overlayBridge.cardGrammarNote !== ""
                                Layout.fillWidth: true
                                text: overlayBridge.cardGrammarNote
                                color: Theme.textSoft
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                wrapMode: Text.Wrap
                            }

                            Text {
                                visible: overlayBridge.cardForms.length > 0
                                Layout.topMargin: 4
                                text: "KEY FORMS"
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: 10
                                font.weight: Font.ExtraBold
                                font.letterSpacing: 1.0
                            }

                            Flow {
                                visible: overlayBridge.cardForms.length > 0
                                Layout.fillWidth: true
                                spacing: 5

                                Repeater {
                                    model: overlayBridge.cardForms
                                    delegate: Rectangle {
                                        required property var modelData
                                        implicitWidth: formTxt.implicitWidth + 14
                                        implicitHeight: 22
                                        radius: 6
                                        color: "#14ffffff"
                                        border.width: 1
                                        border.color: Theme.cardDivider

                                        Text {
                                            id: formTxt
                                            anchors.centerIn: parent
                                            text: modelData
                                            color: Theme.textSoft
                                            font.family: Theme.fontFamily
                                            font.pixelSize: 11
                                        }
                                    }
                                }
                            }

                            Text {
                                visible: overlayBridge.cardExtraProns.length > 0
                                Layout.topMargin: 4
                                text: "PRONUNCIATION VARIANTS"
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: 10
                                font.weight: Font.ExtraBold
                                font.letterSpacing: 1.0
                            }

                            Text {
                                visible: overlayBridge.cardExtraProns.length > 0
                                Layout.fillWidth: true
                                text: overlayBridge.cardExtraProns.join(" · ")
                                color: Theme.muted
                                font.family: Theme.fontFamily
                                font.pixelSize: 11
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }

                // ── Footer: More Details + Add to Anki ───────────────────
                RowLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 2
                    spacing: 8

                    Rectangle {
                        implicitHeight: 34
                        implicitWidth: detBtnRow.implicitWidth + 20
                        radius: Theme.radiusSm
                        color: detBtnArea.containsMouse ? "#1affffff" : "#0effffff"
                        border.width: 1
                        border.color: Theme.cardBorder

                        Behavior on color { ColorAnimation { duration: Theme.animFast } }

                        RowLayout {
                            id: detBtnRow
                            anchors.centerIn: parent
                            spacing: 6

                            Text {
                                text: overlayBridge.cardExpanded ? "Less details" : "More details"
                                color: Theme.textSoft
                                font.family: Theme.fontFamily
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }

                            Text {
                                text: overlayBridge.cardExpanded ? "⌃" : "⌄"
                                color: Theme.muted
                                font.pixelSize: 12
                                font.weight: Font.Bold
                            }
                        }

                        MouseArea {
                            id: detBtnArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.toggleExpanded()
                        }
                    }

                    Item { Layout.fillWidth: true }

                    Rectangle {
                        implicitHeight: 34
                        implicitWidth: ankiBtnRow.implicitWidth + 24
                        radius: Theme.radiusSm
                        color: overlayBridge.cardSaved
                            ? "#2964d8b5"
                            : (ankiBtnArea.containsMouse ? Theme.accentHover : Theme.accent)
                        border.width: overlayBridge.cardSaved ? 1 : 0
                        border.color: Theme.accentBorder
                        scale: ankiBtnArea.pressed ? 0.96 : 1.0

                        Behavior on color { ColorAnimation { duration: Theme.animFast } }
                        Behavior on scale { NumberAnimation { duration: 80; easing.type: Easing.OutCubic } }

                        RowLayout {
                            id: ankiBtnRow
                            anchors.centerIn: parent
                            spacing: 6

                            Text {
                                text: overlayBridge.cardSaved ? "✓" : "+"
                                color: overlayBridge.cardSaved ? Theme.accent : Theme.accentDarkText
                                font.pixelSize: 14
                                font.weight: Font.ExtraBold
                            }

                            Text {
                                text: overlayBridge.cardSaved ? "Saved" : "Add to Anki"
                                color: overlayBridge.cardSaved ? Theme.accent : Theme.accentDarkText
                                font.family: Theme.fontFamily
                                font.pixelSize: 13
                                font.weight: Font.Bold
                            }
                        }

                        MouseArea {
                            id: ankiBtnArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: overlayBridge.addToAnki()
                        }
                    }
                }
            }

            // Downward caret aligned to the hovered word's horizontal center
            Rectangle {
                id: caret
                width: 12
                height: 12
                rotation: 45
                x: Math.max(22, Math.min(overlayBridge.cardCaretX - width / 2, cardFrame.width - 22 - width))
                y: cardFrame.height - 6
                color: "#f513171c"
                border.width: 1
                border.color: Theme.cardBorder
                z: -1
            }
        }
    }
}
