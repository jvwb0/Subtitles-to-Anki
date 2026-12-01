pragma Singleton
import QtQuick

QtObject {
    // Palette — matches the dark mint companion & overlay design
    readonly property color bg: "#111318"
    readonly property color railBg: "#0d0f12"
    readonly property color panel: "#191c22"
    readonly property color panelStrong: "#20242b"
    readonly property color panelHover: "#272c35"
    readonly property color heroTop: "#20242b"
    readonly property color heroBottom: "#171a1f"
    readonly property color line: "#14ffffff"
    readonly property color lineStrong: "#1fffffff"
    readonly property color text: "#f5f7fa"
    readonly property color textSoft: "#dfe3e8"
    readonly property color muted: "#9ba3af"
    readonly property color dim: "#777d87"

    readonly property color accent: "#64d8b5"
    readonly property color accentHover: "#78e2c3"
    readonly property color accentStrong: "#43c39e"
    readonly property color accentFill: "#2464d8b5"
    readonly property color accentBorder: "#9464d8b5"
    readonly property color accentDarkText: "#091310"

    readonly property color warning: "#f0c36d"
    readonly property color danger: "#f48c8c"

    // Overlay surfaces
    readonly property color pillBg: "#990a0d12"
    readonly property color cardBg: "#f213171c"
    readonly property color cardBorder: "#24ffffff"
    readonly property color cardDivider: "#14ffffff"
    readonly property color quoteBg: "#10ffffff"

    // Typography
    readonly property string fontFamily: "Segoe UI Variable"
    readonly property int radius: 14
    readonly property int radiusMd: 10
    readonly property int radiusSm: 9

    // Animation timings (ms)
    readonly property int animFast: 110
    readonly property int animNormal: 160
    readonly property int animView: 180
}
