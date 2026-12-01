import QtQuick
import QtQuick.Controls

ComboBox {
    id: control
    implicitHeight: 42
    font.family: Theme.fontFamily
    font.pixelSize: 13
    font.weight: Font.Medium

    background: Rectangle {
        radius: Theme.radiusMd
        color: control.hovered ? Theme.panelStrong : Theme.panel
        border.width: 1
        border.color: control.activeFocus || control.popup.visible
            ? "#a664d8b5"
            : Theme.line

        Behavior on color {
            ColorAnimation { duration: Theme.animFast }
        }
        Behavior on border.color {
            ColorAnimation { duration: Theme.animFast }
        }
    }

    contentItem: Text {
        leftPadding: 12
        rightPadding: 28
        text: control.displayText
        font: control.font
        color: Theme.text
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    indicator: Text {
        x: control.width - width - 11
        y: (control.height - height) / 2
        text: "▾"
        font.pixelSize: 12
        color: Theme.muted
        rotation: control.popup.visible ? 180 : 0
        Behavior on rotation {
            NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutCubic }
        }
    }

    delegate: ItemDelegate {
        id: del
        width: control.width
        height: 36
        highlighted: control.highlightedIndex === index

        contentItem: Text {
            text: control.textRole ? (Array.isArray(control.model) ? modelData[control.textRole] : model[control.textRole]) : modelData
            color: del.highlighted ? Theme.text : Theme.textSoft
            font.family: Theme.fontFamily
            font.pixelSize: 13
            font.weight: control.currentIndex === index ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            leftPadding: 4
        }

        background: Rectangle {
            radius: 7
            anchors.fill: parent
            anchors.margins: 2
            color: del.highlighted
                ? Theme.panelHover
                : (control.currentIndex === index ? Theme.accentFill : "transparent")
        }
    }

    popup: Popup {
        y: control.height + 4
        width: control.width
        implicitHeight: Math.min(contentItem.implicitHeight + 10, 260)
        padding: 5

        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0.0; to: 1.0; duration: 120; easing.type: Easing.OutCubic }
            NumberAnimation { property: "scale"; from: 0.97; to: 1.0; duration: 120; easing.type: Easing.OutCubic }
        }
        exit: Transition {
            NumberAnimation { property: "opacity"; from: 1.0; to: 0.0; duration: 90 }
        }

        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: control.popup.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            boundsBehavior: Flickable.StopAtBounds
            ScrollIndicator.vertical: ScrollIndicator {}
        }

        background: Rectangle {
            color: Theme.panelStrong
            border.color: Theme.lineStrong
            border.width: 1
            radius: Theme.radiusMd
        }
    }
}
