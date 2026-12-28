// The snap layouts in a bar at the top edge while a window is dragged there. This only draws; the tiling script, which
// knows the same places, puts the window where it is dropped.
import QtQuick
import QtQuick.Window
import org.kde.kwin
import "../code/logic.js" as Logic

Window {
    id: bar
    title: "lmux-snapbar"
    color: "transparent"
    flags: Qt.X11BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowStaysOnTopHint
           | Qt.WindowTransparentForInput
    visible: root.shown
    x: root.place.x
    y: root.place.y
    width: root.place.width
    height: root.place.height

    Rectangle {
        anchors.fill: parent
        color: "#f026262a"
        radius: 14
        Rectangle { // square at the edge
            width: parent.width
            height: 14
            color: parent.color
        }
        Text {
            anchors { top: parent.top; topMargin: 6; horizontalCenter: parent.horizontalCenter }
            text: "Drop on a place"
            color: "#8e8e93"
            font.pixelSize: 12
        }
        Repeater {
            model: root.place.cells
            delegate: Rectangle {
                required property var modelData
                required property int index
                x: modelData.x - root.place.x
                y: modelData.y - root.place.y
                width: modelData.width
                height: modelData.height
                radius: 4
                color: index === root.cell ? "#0a84ff" : "#55555e"
            }
        }
    }

    Item {
        id: root
        property bool shown: false
        property int cell: -1
        property var place: ({ x: 0, y: 0, width: 1, height: 1, cells: [] })
        property var watched: ({})

        function step(w) {
            if (!w.move) return;
            const a = Workspace.clientArea(KWin.PlacementArea, w.output, Workspace.currentDesktop), p = Workspace.cursorPos;
            const next = Logic.snapBar({ x: a.x, y: a.y, width: a.width, height: a.height });
            if (!shown) {
                // at the edge, within the bar's length; it stays until the pointer has clearly left it
                if (p.y > a.y + 12 || p.x < next.x || p.x > next.x + next.width) return;
                place = next;
                shown = true;
            } else if (!Logic.inside(p, next, 50)) {
                shown = false;
            }
            cell = Logic.cellAt(next, p);
        }
        function watch(w) {
            const id = String(w.internalId);
            if (watched[id] || !w.normalWindow) return;
            watched[id] = true;
            w.interactiveMoveResizeStepped.connect(() => root.step(w));
            w.interactiveMoveResizeFinished.connect(() => { root.shown = false; root.cell = -1; });
        }
        Connections {
            target: Workspace
            function onWindowAdded(w) { root.watch(w); }
            function onWindowRemoved(w) {
                delete root.watched[String(w.internalId)];
                if (w.move) root.shown = false;
            }
        }
        Component.onCompleted: Workspace.windows.forEach(watch)
    }
}
