import QtQuick
import QtQuick.Layouts

Window {
    id: barWin
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    visible: false

    // Fixed geometry is set by Python — NEVER resizes when hovering words or opening the card.
    Item {
        id: barRoot
        anchors.fill: parent

        // Click on empty area of the bar dismisses any pinned card
        MouseArea {
            anchors.fill: parent
            onClicked: overlayBridge.dismissCard()
        }

        Item {
            id: subtitleBar
            visible: overlayBridge.words.length > 0
            property real maxTextWidth: Math.max(240, barRoot.width - 150)
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 8
            width: pill.width
            height: pill.height

            HoverHandler {
                id: barHover
                onHoveredChanged: overlayBridge.onBarHoverChanged(hovered)
            }

            Rectangle {
                id: pill
                anchors.centerIn: parent
                property real contentW: Math.max(
                    wordsBox.width,
                    transText.visible ? Math.min(subtitleBar.maxTextWidth, transText.implicitWidth) : 0
                )
                width: Math.min(barRoot.width - 110, contentW + 40)
                height: pillCol.implicitHeight + 20
                radius: Theme.radius
                color: Theme.pillBg
                border.width: 1
                border.color: "#18ffffff"

                Column {
                    id: pillCol
                    anchors.centerIn: parent
                    spacing: 4

                    Item {
                        id: wordsBox
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: wordsFlow.childrenRect.width
                        height: wordsFlow.childrenRect.height

                        Flow {
                            id: wordsFlow
                            width: subtitleBar.maxTextWidth
                            spacing: 4

                            Repeater {
                                model: overlayBridge.words

                                delegate: Rectangle {
                                    id: wordChip
                                    required property var modelData
                                    property bool isActive: overlayBridge.cardVisible && (
                                        overlayBridge.activeWordId === modelData.id
                                        || overlayBridge.activeChunkWordIds.indexOf(modelData.id) !== -1
                                    )
                                    property bool isHovered: wordArea.containsMouse

                                    width: wordLabel.implicitWidth + 14
                                    height: wordLabel.implicitHeight + 4
                                    radius: 9
                                    color: (isHovered || isActive) ? Theme.accentFill : "transparent"
                                    border.width: 1.5
                                    border.color: (isHovered || isActive) ? Theme.accent : "transparent"
                                    opacity: modelData.state === "provisional" ? 0.9 : 1.0

                                    Behavior on color {
                                        ColorAnimation { duration: Theme.animFast }
                                    }
                                    Behavior on border.color {
                                        ColorAnimation { duration: Theme.animFast }
                                    }

                                    // Crisp drop shadow copy behind text (zero shader overhead)
                                    Text {
                                        x: 7
                                        y: 3
                                        text: wordChip.modelData.text
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 26
                                        font.weight: Font.Bold
                                        color: "#cc000000"
                                    }

                                    Text {
                                        id: wordLabel
                                        anchors.centerIn: parent
                                        text: wordChip.modelData.text
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 26
                                        font.weight: Font.Bold
                                        color: "#ffffff"
                                    }

                                    MouseArea {
                                        id: wordArea
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor

                                        onEntered: {
                                            const pt = wordChip.mapToGlobal(wordChip.width / 2, 0)
                                            const barTop = pill.mapToGlobal(0, 0).y
                                            overlayBridge.onWordHover(wordChip.modelData.id, pt.x, barTop)
                                        }
                                        onExited: {
                                            overlayBridge.onWordLeave()
                                        }
                                        onClicked: {
                                            const pt = wordChip.mapToGlobal(wordChip.width / 2, 0)
                                            const barTop = pill.mapToGlobal(0, 0).y
                                            overlayBridge.onWordClick(wordChip.modelData.id, pt.x, barTop)
                                        }
                                    }
                                }
                            }
                        }
                    }

                    Text {
                        id: transText
                        visible: overlayBridge.translationVisible && overlayBridge.translationText !== ""
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: Math.min(subtitleBar.maxTextWidth, implicitWidth)
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        text: overlayBridge.translationText
                        font.family: Theme.fontFamily
                        font.pixelSize: 17
                        font.italic: true
                        color: "#d9ebf0f5"
                    }
                }
            }

            // Hover-revealed EN toggle pill on right edge
            Rectangle {
                id: enBtn
                anchors.left: pill.right
                anchors.leftMargin: 10
                anchors.verticalCenter: pill.verticalCenter
                width: 38
                height: 24
                radius: 12
                opacity: (barHover.hovered || enArea.containsMouse) ? 1.0 : 0.0
                color: overlayBridge.translationVisible ? "#f013171c" : "#db13171c"
                border.width: 1
                border.color: overlayBridge.translationVisible
                    ? Theme.accentBorder
                    : (enArea.containsMouse ? "#57ffffff" : "#29ffffff")

                Behavior on opacity {
                    NumberAnimation { duration: 150; easing.type: Easing.OutCubic }
                }
                Behavior on border.color {
                    ColorAnimation { duration: Theme.animFast }
                }

                Text {
                    anchors.centerIn: parent
                    text: "EN"
                    font.family: Theme.fontFamily
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    color: overlayBridge.translationVisible
                        ? Theme.accent
                        : (enArea.containsMouse ? "#ffffff" : "#adebf0f5")
                }

                MouseArea {
                    id: enArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: overlayBridge.toggleEnglish(!overlayBridge.translationVisible)
                }
            }
        }
    }
}
