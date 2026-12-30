// Stage Manager: one app's windows in the centre, the other apps in a strip.
// Everything it does is minimising and restoring, so windows stay in the panel's list.
import QtQuick
import QtQuick.Window
import QtQml.Models
import org.kde.kirigami as Kirigami
import org.kde.kwin
import "../code/logic.js" as Logic

// The window has to be the outermost item: Qt never shows one nested in an item without a window.
Window {
    id: strip
    property bool open: root.hide === 0 || hover.hovered || root.lensOn || (root.hide === 1 && !root.crowded)
    readonly property bool covered: Workspace.activeWindow !== null && Workspace.activeWindow.fullScreen

    title: "lmux-stage"
    // A short strip beside the Dock that stays wants room kept for it. KWin gives these windows no name that the tiling
    // script could read, so it is marked like this, too faintly to see.
    opacity: root.shared && !root.hide ? 0.99 : 1
    color: "transparent"
    flags: Qt.X11BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowStaysOnTopHint
    visible: root.active && !root.useDock && !covered && root.area.width > 0 && !root.renewing
    // The tiling script leaves room for a strip as long as its edge; a hiding one is a little shorter.
    readonly property int across: open ? root.thick : 4
    readonly property int along: root.shared ? Math.round(root.place.length) + 2 * root.pad
                                             : (root.level ? root.area.width : root.area.height) - (root.hide ? 2 : 0)
    width: root.level ? along : across
    height: root.level ? across : along
    x: root.edge === 1 ? root.base.x + root.base.width - width : root.level && root.shared ? Math.round(root.place.start) - root.pad : root.base.x
    y: root.edge === 3 ? root.base.y + root.base.height - height : !root.level && root.shared ? Math.round(root.place.start) - root.pad : root.base.y

    // Beside the Dock the bar is drawn as the Dock draws its own, from what bin/modes reads off it.
    component DockBar: Canvas {
        readonly property var skin: root.skin
        onSkinChanged: requestPaint()
        onVisibleChanged: requestPaint()
        onPaint: {
            const c = getContext("2d");
            c.reset();
            if (!skin) return;
            const along = root.level ? width : height, thick = root.level ? height : width, n = skin.inset.length;
            // s: along the bar; t: from the side that faces away from the screen's edge
            const point = (s, t) => root.edge === 3 ? [s, t] : root.edge === 2 ? [s, thick - t] : root.edge === 0 ? [thick - t, s] : [t, s];
            // a number for each row of the Dock's height, or -1 where its bar has nothing
            const rows = skin.inset.map((inset, i) => [inset, i]).filter(r => r[0] >= 0);
            if (!rows.length) return;
            const side = rows.map(r => [Math.min(r[0], along / 2), (r[1] + 0.5) * thick / n]);
            side.unshift([side[0][0], rows[0][1] * thick / n]);
            side.push([side[side.length - 1][0], (rows[rows.length - 1][1] + 1) * thick / n]);
            const shape = side.concat(side.slice().reverse().map(p => [along - p[0], p[1]])).map(p => point(p[0], p[1]));
            const far = point(0, side[0][1]), near = point(0, side[side.length - 1][1]), fill = c.createLinearGradient(far[0], far[1], near[0], near[1]);
            fill.addColorStop(0, skin.fill);
            fill.addColorStop(1, skin.near);
            c.beginPath();
            shape.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1]));
            c.closePath();
            c.fillStyle = fill;
            c.fill();
            if (skin.line !== skin.fill) {
                c.strokeStyle = skin.line;
                c.lineWidth = 1;
                c.stroke();
            }
        }
    }

    component AppIcon: Item {
        property var entry
        width: root.iconSize
        height: width
        Kirigami.Icon { anchors.fill: parent; source: entry.icon; roundToIconSize: false }   // or it snaps to 32, 48, 64…
        Item { // running
            id: mark
            readonly property bool docked: root.skin !== null && root.skin.dot !== ""
            readonly property int size: docked ? Math.max(3, Math.round(root.iconSize / 14)) : 4
            // how far outside the icon its middle is: as far as the Dock's, at the screen's edge
            readonly property real out: docked ? Math.max(0, (root.thick - root.iconSize) / 2 - 2) : 5
            width: size; height: size
            x: root.edge === 0 ? -out - size / 2 : root.edge === 1 ? parent.width + out - size / 2 : (parent.width - size) / 2
            y: root.edge === 2 ? -out - size / 2 : root.edge === 3 ? parent.height + out - size / 2 : (parent.height - size) / 2
            Rectangle { // the glow
                visible: mark.docked
                anchors.centerIn: parent
                width: mark.size * 2.6; height: width; radius: width / 2
                color: mark.docked ? root.skin.dot : "transparent"
                opacity: 0.35
            }
            Rectangle { anchors.fill: parent; radius: width / 2; color: mark.docked ? Qt.lighter(root.skin.dot, 1.5) : root.textColor }
        }
        Rectangle {
            visible: entry.count > 1
            anchors { right: parent.right; top: parent.top; rightMargin: -8 }
            width: Math.max(20, number.implicitWidth + 10)
            height: 20
            radius: 10
            color: "#0a84ff"
            Text { id: number; anchors.centerIn: parent; text: entry.count; color: "white"; font.pixelSize: 12 }
        }
    }

    Item {
        anchors.fill: parent
        HoverHandler {
            id: hover
            onPointChanged: if (hovered) root.magnify(strip.x + point.position.x, strip.y + point.position.y)
        }

        DockBar {
            visible: strip.open && root.skin !== null
            opacity: root.lensOn ? 0 : 1
            x: root.level ? view.x - root.pad : 0
            y: root.level ? 0 : view.y - root.pad
            width: root.level ? view.width + 2 * root.pad : root.thick
            height: root.level ? root.thick : view.height + 2 * root.pad
        }

        Rectangle { // the bar the icons sit on
            visible: strip.open && root.skin === null
            opacity: root.lensOn ? 0 : 1   // the magnified one is drawn over it
            x: view.x - (root.level ? 8 : 2)
            y: view.y - (root.level ? 2 : 8)
            width: view.width + (root.level ? 16 : 4)
            height: view.height + (root.level ? 4 : 16)
            radius: 18
            color: root.barColor
            border.color: "#30ffffff"
        }

        Flickable {
            id: view
            visible: strip.open
            opacity: root.lensOn ? 0 : 1
            // beside the Dock, and without titles, the icons stand as close as the Dock's do
            readonly property int gap: root.tight ? 0 : 8
            readonly property int card: root.tight ? root.tight
                                      : root.level ? (root.showTitles ? Math.max(110, root.iconSize + 16) : root.iconSize + 16)
                                                   : root.iconSize + 16 + root.titleHeight
            readonly property int length: Math.max(0, root.entries.length * (card + gap) - gap)
            contentWidth: root.level ? length : width
            contentHeight: root.level ? height : length
            readonly property int inset: root.skin ? 0 : 4    // beside the Dock the marks reach the screen's edge
            width: root.level ? Math.min(length, root.place.length) : parent.width - 2 * inset
            height: root.level ? parent.height - 2 * inset : Math.min(length, root.place.length)
            x: root.level ? Math.round(root.place.start) - strip.x : inset
            y: root.level ? inset : Math.round(root.place.start) - strip.y
            clip: true
            boundsBehavior: Flickable.StopAtBounds

            WheelHandler { // a plain wheel only scrolls lists that run up and down
                enabled: root.level
                onWheel: e => {
                    const end = Math.max(0, view.length - view.width);
                    view.contentX = Math.min(end, Math.max(0, view.contentX - e.angleDelta.y));
                }
            }

            Grid {
                columns: root.level ? Math.max(1, root.entries.length) : 1
                spacing: view.gap
                Repeater {
                    model: root.entries
                    delegate: Rectangle {
                        id: card
                        required property var modelData
                        width: root.level ? view.card : view.width
                        height: root.level ? view.height : view.card
                        radius: 12
                        color: tap.containsMouse ? "#30ffffff" : "transparent"

                        AppIcon {
                            id: icon
                            entry: card.modelData
                            anchors { centerIn: parent; verticalCenterOffset: -root.titleHeight / 2 }
                        }
                        Text {
                            visible: root.showTitles
                            anchors { left: parent.left; right: parent.right; top: icon.bottom; margins: 5 }
                            text: card.modelData.title
                            textFormat: Text.PlainText
                            color: root.textColor
                            font.pixelSize: 12
                            elide: Text.ElideRight
                            horizontalAlignment: Text.AlignHCenter
                            maximumLineCount: 1
                        }
                        MouseArea {
                            id: tap
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: root.bring(card.modelData.app)
                        }
                    }
                }
            }
        }
    }

    Item {
        id: root

        property int side: 0        // 0 left, 1 right, 2 top, 3 bottom: the pick while the Dock is at the bottom, or away
        property int sideBeside: 3  // the pick while the Dock is at a side
        property int dock: -1       // the edge the Dock is on, -1 without one
        property int edge: 0        // where the strip is: a pick, but never the Dock's edge
        property int switcher: 0    // 0 the strip, 1 the Dock, while one is running
        readonly property bool useDock: switcher === 1 && dock >= 0
        property int align: 1       // along that edge: 0 start, 1 centre, 2 end
        property int stripWidth: 0  // 0 fits the contents
        property int iconSize: 48
        property bool showTitles: false
        readonly property bool level: edge >= 2
        readonly property int titleHeight: showTitles ? 20 : 0
        readonly property int thickness: Logic.thickness(stripWidth, iconSize, showTitles, level)
        property int hide: 0        // 0 never, 1 while a window needs the space, 2 until the pointer comes
        property bool crowded: false
        property string placed: ""  // where windows were last made room for
        property real most: 1.5     // how much the icon under the pointer grows
        property color barColor: "#c0232327"
        property color textColor: "#f2f2f7"
        property int shareEdge: -1  // sharing this edge with the Dock was asked for
        property var at: [-1, -1, -1, -1]   // for each edge, how far along it the strip was dragged, in percent
        property real dragged: -1   // the same while it is being dragged
        property rect span: Qt.rect(0, 0, 0, 0)     // where the Dock can be seen
        property int dockThick: 0
        property var dockSkin: null     // how the Dock's background looks
        readonly property bool shared: dock >= 0 && edge === dock && !useDock
        readonly property var skin: shared ? dockSkin : null
        readonly property int tight: skin && skin.step > 0 && !showTitles ? Math.max(iconSize + 2, Math.round(skin.step * iconSize / skin.size)) : 0
        readonly property int pad: tight ? skin.pad : 8          // of the bar, past the first and last icon's share
        readonly property int endRoom: tight ? Math.max(4, pad + (tight - iconSize) / 2) : 16
        // Beside the Dock the strip is at the screen's own edge, in the room the Dock takes, and as thick as the Dock.
        readonly property rect base: shared ? screenArea : area
        property rect screenArea: Qt.rect(0, 0, 0, 0)
        readonly property int thick: shared && dockThick ? Math.max(iconSize + 8, dockThick) : thickness
        // how much room windows have to leave along the strip's edge, beyond what panels and docks already take
        readonly property int taken: !shared ? 0 : edge === 0 ? area.x - screenArea.x : edge === 1 ? screenArea.x + screenArea.width - area.x - area.width
            : edge === 2 ? area.y - screenArea.y : screenArea.y + screenArea.height - area.y - area.height
        readonly property int keep: shared ? Math.max(0, thick - taken) : thickness
        readonly property var place: {   // where the icons start along the edge, on the screen, and how long they may be
            const lo = (level ? area.x : area.y) + 8, hi = (level ? area.x + area.width : area.y + area.height) - 8;
            const length = Math.min(view.length, hi - lo);
            const pct = dragged >= 0 ? dragged : at[edge] >= 0 ? at[edge] : align * 50;
            const start = lo + (hi - lo - length) * pct / 100;
            if (!shared || dragged >= 0) return { start: start, length: length };
            const a = level ? span.x : span.y, size = level ? span.width : span.height;
            return Logic.beside(start, length, lo, hi, a, a + size, 24);
        }
        property bool lensOn: false // the pointer is on the strip: a second window draws it magnified
        property point pointer: Qt.point(0, 0)  // on the screen
        property int loginMode: 0
        property var excluded: []

        property var stages: ({})  // workspace id -> { on, current, recent }
        property var ours: ({})    // ids of windows we minimised
        property var moved: ({})   // id -> { before, after } for windows moved clear of the strip
        property var watched: ({}) // id -> window
        property bool busy: false
        property bool renewing: false
        property bool asked: false

        property bool active: false       // is the stage on for the workspace being shown
        property var entries: []          // the strip: { app, title, count, icon }
        property rect area: Qt.rect(0, 0, 0, 0)

        function loadSettings() {
            side = Number(KWin.readConfig("side", 0));
            sideBeside = Number(KWin.readConfig("sideBeside", 3));
            switcher = Number(KWin.readConfig("switcher", 0));
            align = Number(KWin.readConfig("align", 1));
            stripWidth = Number(KWin.readConfig("stripWidth", 0));
            iconSize = Number(KWin.readConfig("iconSize", 48));
            showTitles = String(KWin.readConfig("showTitles", false)) === "true";
            hide = Number(KWin.readConfig("hide", 0));
            most = Math.max(100, Number(KWin.readConfig("zoom", 150))) / 100;
            const bar = String(KWin.readConfig("barColor", "#232327"));
            barColor = "#c0" + bar.slice(-6);   // a little see-through
            textColor = String(KWin.readConfig("textColor", "#f2f2f7"));
            shareEdge = Number(KWin.readConfig("shareEdge", -1));
            at = [0, 1, 2, 3].map(i => Number(KWin.readConfig("at" + i, -1)));
            excluded = Logic.parseList(KWin.readConfig("excluded", "plank,xfce4-panel,xfdesktop,rofi,lmux-scratchpad"));
            loginMode = Number(KWin.readConfig("loginMode", 0));
        }

        function isDock(w) { return w.dock && !w.deleted && (appOf(w) === "plank" || appOf(w) === "crystal-dock"); }
        // Is x, y on the screen level with the icons? Past the ends of the bar there is nothing to magnify.
        function onBar(x, y) {
            const along = level ? x : y, from = level ? strip.x + view.x : strip.y + view.y, half = view.card / 2 + 4;
            return along >= from - half && along <= from + view.length + half;
        }
        // The strip was dragged so that the pointer, holding it `grip` in from its start, is at p along the edge.
        function drag(p, grip) {
            const lo = (level ? area.x : area.y) + 8, hi = (level ? area.x + area.width : area.y + area.height) - 8;
            const room = hi - lo - Math.min(view.length, hi - lo);
            const pct = room > 0 ? Math.max(0, Math.min(100, Math.round((p - grip - lo) * 100 / room))) : 50;
            dragged = Math.abs(pct - 50) <= 3 ? 50 : pct;    // near the middle it snaps there
        }
        function dropped() {
            if (dragged < 0) return;
            const all = at.slice();
            all[edge] = dragged;
            at = all;
            dragged = -1;
            placeCall.arguments = ["at" + edge, all[edge]];
            placeCall.call();
        }
        // The pointer is at x, y on the strip or on its magnified copy.
        function magnify(x, y) {
            // a list too long for the edge scrolls instead
            if (!active || !strip.open || view.length > (level ? view.width : view.height) || !entries.length || !onBar(x, y)) return;
            pointer = Qt.point(x, y);
            lensOn = true;
        }
        function idOf(w) { return String(w.internalId); }
        function appOf(w) { return String(w.resourceClass).toLowerCase(); }
        function screen() { return Workspace.screens[0]; }

        function stage(desktop) {
            const id = String(desktop.id);
            if (!stages[id]) stages[id] = { on: loginMode === 1, current: "", recent: [] };
            return stages[id];
        }

        function staged(w) {
            return w && w.managed && String(w.resourceClass) !== "" && !w.deleted && w.normalWindow && !w.transient && !w.skipTaskbar && !w.onAllDesktops &&
                w.minimizable && w.output === screen() && excluded.indexOf(appOf(w)) < 0;
        }

        function windowsOn(desktop) {
            return Workspace.windows.filter(w => staged(w) && w.desktops.indexOf(desktop) >= 0);
        }

        function plain(list) { return list.map(w => ({ id: idOf(w), app: appOf(w), minimized: w.minimized })); }

        // Make the windows of one workspace match its stage.
        function arrange(desktop) {
            const s = stage(desktop), list = windowsOn(desktop);
            if (!s.on) return;
            if (!s.current) {
                const w = Workspace.activeWindow;
                if (w && list.indexOf(w) >= 0 && !w.minimized) s.current = appOf(w);
            }
            if (s.current) s.recent = Logic.touch(s.recent, s.current);
            const todo = Logic.plan(plain(list), s.current, ours);
            busy = true;
            list.forEach(w => {
                const id = idOf(w);
                if (todo.show.indexOf(id) >= 0) { delete ours[id]; w.minimized = false; }
                if (todo.hide.indexOf(id) >= 0) { ours[id] = true; w.minimized = true; }
            });
            busy = false;
        }

        function refresh() {
            const desktop = Workspace.currentDesktop, s = stage(desktop);
            arrange(desktop);
            const a = Workspace.clientArea(KWin.PlacementArea, screen(), desktop);
            area = Qt.rect(a.x, a.y, a.width, a.height);
            const bar = Workspace.windows.find(w => isDock(w) && w.output === screen());
            dock = Logic.dockEdge(bar ? bar.frameGeometry : null, screen().geometry);
            edge = Logic.stripEdge(side, sideBeside, dock, shareEdge);
            const g = screen().geometry;
            screenArea = Qt.rect(g.x, g.y, g.width, g.height);
            if (shared) { spanCall.call(); lookCall.call(); } else { span = Qt.rect(0, 0, 0, 0); dockThick = 0; }
            const now = [edge, thickness, hide, useDock, shared].join();
            if (placed && placed !== now) {
                busy = true;
                Workspace.desktops.forEach(d => unmove(windowsOn(d)));
                busy = false;
            }
            placed = now;
            const list = windowsOn(desktop);
            if (!s.on) lensOn = false;
            entries = s.on ? Logic.stripApps(plain(list), s.current, s.recent).map(app => {
                const mine = list.filter(w => appOf(w) === app);
                return { app: app, title: mine[mine.length - 1].caption, count: mine.length, icon: mine[mine.length - 1].icon };
            }) : [];
            active = s.on;
            crowd();
            if (s.on && !hide && !useDock) clearance.restart();
        }

        function crowd() {
            crowded = hide === 1 && windowsOn(Workspace.currentDesktop)
                .some(w => !w.minimized && Logic.crowds(w.frameGeometry, area, edge, keep));
        }

        // Tiling, if on, has already made room by the time this runs; otherwise move windows aside.
        function makeRoom() {
            if (!active || hide || useDock) return;
            const free = Logic.freeArea(area, edge, keep);
            windowsOn(Workspace.currentDesktop).forEach(w => {
                if (w.minimized || w.fullScreen || w.move || w.resize) return;
                const g = { x: w.frameGeometry.x, y: w.frameGeometry.y, width: w.frameGeometry.width, height: w.frameGeometry.height };
                const to = Logic.clear(g, free, level);
                if (to.x === g.x && to.y === g.y && to.width === g.width && to.height === g.height) return;
                const id = idOf(w), maximize = w.maximizeMode;
                if (maximize !== 0) w.setMaximize(false, false);
                const f = w.frameGeometry;
                const before = moved[id] ? moved[id].before : { geometry: { x: f.x, y: f.y, width: f.width, height: f.height }, maximize: maximize };
                w.frameGeometry = Qt.rect(to.x, to.y, to.width, to.height);
                moved[id] = { before: before, after: to };
            });
        }

        function putBack(list) {
            list.forEach(w => {
                const id = idOf(w);
                if (ours[id]) { delete ours[id]; w.minimized = false; }
            });
            unmove(list);
        }

        // Return windows that were moved clear of the strip.
        function unmove(list) {
            list.forEach(w => {
                const id = idOf(w), m = moved[id];
                if (!m) return;
                delete moved[id];
                const g = w.frameGeometry, a = m.after;
                if (g.x !== a.x || g.y !== a.y || g.width !== a.width || g.height !== a.height) return; // changed since
                const b = m.before.geometry;
                w.frameGeometry = Qt.rect(b.x, b.y, b.width, b.height);
                if (m.before.maximize !== 0) w.setMaximize((m.before.maximize & 1) !== 0, (m.before.maximize & 2) !== 0);
            });
        }

        function toggle() {
            const desktop = Workspace.currentDesktop, s = stage(desktop), front = Workspace.activeWindow;
            s.on = !s.on;
            asked = true;
            s.current = "";
            if (!s.on) {
                busy = true;
                putBack(windowsOn(desktop));
                busy = false;
                if (front) Workspace.activeWindow = front;
            }
            refresh();
            asked = false;
        }

        // Tell bin/modes whether it is on for the workspace being shown. asked: the user has just changed it.
        function report() {
            modes.arguments = ["stage", JSON.stringify({ on: active }), asked];
            modes.call();
        }
        onActiveChanged: report()

        function bring(app) {
            const desktop = Workspace.currentDesktop, s = stage(desktop);
            const list = windowsOn(desktop).filter(w => appOf(w) === app);
            if (!list.length) return;
            s.current = app;
            // If the user minimised all of them, a click still has to show something.
            if (!list.some(w => ours[idOf(w)] || !w.minimized)) ours[idOf(list[list.length - 1])] = true;
            refresh();
            const top = Workspace.stackingOrder.filter(w => list.indexOf(w) >= 0 && !w.minimized).pop();
            if (top) Workspace.activeWindow = top;
        }

        function activated(w) {
            if (busy || !w) return;
            const main = w.transientFor ? w.transientFor : w;
            const s = stage(Workspace.currentDesktop);
            if (!s.on || !staged(main) || main.desktops.indexOf(Workspace.currentDesktop) < 0 || appOf(main) === s.current) return;
            delete ours[idOf(main)];
            s.current = appOf(main);
            later.restart();
        }

        function minimizedChanged(w) {
            if (busy) return;
            delete ours[idOf(w)]; // the user's doing now
            Workspace.desktops.forEach(d => {
                const s = stage(d);
                if (!s.on || w.desktops.indexOf(d) < 0) return;
                if (!w.minimized) s.current = appOf(w);
                else if (s.current === appOf(w) && !windowsOn(d).some(x => appOf(x) === s.current && !x.minimized)) s.current = "";
            });
            later.restart();
        }

        function watch(w) {
            const id = idOf(w);
            if (watched[id] || !(w.normalWindow || isDock(w))) return;
            watched[id] = w;
            if (isDock(w)) { // moved to another edge
                w.frameGeometryChanged.connect(() => later.restart());
                return;
            }
            w.frameGeometryChanged.connect(() => { if (root.active && root.hide === 1) root.crowd(); });
            w.minimizedChanged.connect(() => root.minimizedChanged(w));
            w.desktopsChanged.connect(() => later.restart());
            w.fullScreenChanged.connect(() => later.restart());
            w.captionChanged.connect(() => { if (root.active) later.restart(); });
        }

        function removed(w) {
            const id = idOf(w), app = appOf(w);
            delete ours[id]; delete moved[id]; delete watched[id];
            // When the centred app's last window closes, the most recent other app takes its place.
            Workspace.desktops.forEach(d => {
                const s = stage(d);
                if (!s.on || s.current !== app || windowsOn(d).some(x => x !== w && appOf(x) === app)) return;
                s.recent = s.recent.filter(a => a !== app);
                s.current = Logic.stripApps(plain(windowsOn(d).filter(x => x !== w)), "", s.recent)[0] || "";
                if (d === Workspace.currentDesktop && s.current) next.app = s.current;
            });
            if (next.app) next.restart(); else later.restart();
        }

        Timer { id: later; interval: 60; onTriggered: root.refresh() }
        Timer { id: next; property string app: ""; interval: 60; onTriggered: { const a = app; app = ""; root.bring(a); } }
        // When KWin rereads its settings it takes over the mouse buttons of every window, this one
        // included, and clicks stop arriving. Closing the window destroys it; showing it makes a new one.
        Timer {
            id: renew; interval: 150
            onTriggered: { root.renewing = true; strip.close(); root.renewing = false; }
        }
        // Drawn over the strip while the pointer is on it, wider than the strip so that icons can grow past it
        // and show their names. The strip itself keeps its size: that is what windows are kept clear of.
        Instantiator { // a new window each time, which also gets clicks after KWin reread its settings
            active: root.lensOn && root.active && strip.visible
            delegate: Window {
                id: lens
                title: "lmux-stage-lens"
                color: "transparent"
                flags: strip.flags
                visible: true

                readonly property bool level: root.level
                readonly property int step: view.card + view.gap
                readonly property real tall: root.iconSize * root.most      // the biggest icon
                readonly property int reach: Math.max(root.thick, Math.ceil(tall) + 20)  // what reacts, from the edge
                readonly property int across: reach + (level ? 36 : 280)    // and room for the name
                readonly property int extra: Math.ceil((tall - root.iconSize) * 2) + 16
                // along the edge, in screen coordinates
                readonly property real from: level ? strip.x + view.x : strip.y + view.y
                readonly property bool moving: root.dragged >= 0
                readonly property real shown: Math.min(view.length, root.place.length)
                // while being dragged it is the whole edge, so that it does not move under the pointer
                readonly property real begin: Math.max(level ? root.area.x : root.area.y, moving ? -100000 : from - extra - (level ? 140 : 0))
                readonly property real end: Math.min((level ? root.area.x + root.area.width : root.area.y + root.area.height) - 2,
                                                     moving ? 100000 : from + view.length + extra + (level ? 140 : 0))
                readonly property real p: level ? root.pointer.x : root.pointer.y
                readonly property var icons: Logic.spread(root.entries.map((e, i) => from + i * step + view.card / 2),
                                                          p, step, root.iconSize, root.most)
                readonly property int near: icons.findIndex(i => Math.abs(p - i.at) <= i.size / 2 + 4)

                width: level ? end - begin : across
                height: level ? across : end - begin
                x: root.edge === 1 ? root.base.x + root.base.width - width : level ? begin : root.base.x
                y: root.edge === 3 ? root.base.y + root.base.height - height : level ? root.base.y : begin

                // How far from the screen edge a point of this window is.
                function depth(x, y) { return root.edge === 0 ? x : root.edge === 1 ? width - x : root.edge === 2 ? y : height - y; }
                function follow(x, y) {
                    if (moving || press.pressed) return;
                    if (depth(x, y) > reach || !root.onBar(x + lens.x, y + lens.y)) root.lensOn = false;
                    else root.pointer = Qt.point(x + lens.x, y + lens.y);
                }
                // Where something `deep` from the edge and `size` big goes across the window.
                function inward(deep, size) { return root.edge === 1 ? width - deep - size : root.edge === 3 ? height - deep - size : deep; }

                Item {
                    anchors.fill: parent
                    HoverHandler {
                        id: over
                        onHoveredChanged: if (!hovered && !lens.moving && !press.pressed) root.lensOn = false
                        onPointChanged: if (hovered) lens.follow(point.position.x, point.position.y)
                    }
                    Timer { // the pointer can be gone again before the window is up, and then nothing would say so
                        interval: 500
                        running: !over.hovered && !press.pressed
                        onTriggered: root.lensOn = false
                    }
                    MouseArea { // a click picks an app; pressing and pulling moves the strip along its edge
                        id: press
                        anchors.fill: parent
                        property real first: 0
                        property real grip: 0
                        function along(mouse) { return lens.level ? mouse.x + lens.x : mouse.y + lens.y; }
                        onPressed: mouse => { first = along(mouse); grip = first - lens.from; }
                        onPositionChanged: mouse => {
                            if (pressed && (lens.moving || Math.abs(along(mouse) - first) > 10)) {
                                root.pointer = Qt.point(mouse.x + lens.x, mouse.y + lens.y);
                                root.drag(along(mouse), grip);
                            }
                        }
                        onReleased: mouse => {
                            if (lens.moving) { root.dropped(); root.lensOn = false; return; }
                            if (lens.near >= 0 && lens.depth(mouse.x, mouse.y) <= lens.reach) root.bring(root.entries[lens.near].app);
                        }
                        onCanceled: root.dragged = -1
                    }
                    DockBar {
                        readonly property var last: lens.icons.length ? lens.icons[lens.icons.length - 1] : null
                        readonly property real a: last ? lens.icons[0].at - lens.icons[0].size / 2 - root.endRoom : 0
                        readonly property real span: last ? last.at + last.size / 2 + root.endRoom - a : 0
                        visible: root.skin !== null
                        x: lens.level ? a - lens.x : lens.inward(0, root.thick)
                        y: lens.level ? lens.inward(0, root.thick) : a - lens.y
                        width: lens.level ? span : root.thick
                        height: lens.level ? root.thick : span
                    }
                    Rectangle { // the bar, as long as the icons now are
                        visible: root.skin === null
                        readonly property var last: lens.icons.length ? lens.icons[lens.icons.length - 1] : null
                        readonly property real a: last ? lens.icons[0].at - lens.icons[0].size / 2 - root.endRoom : 0
                        readonly property real span: last ? last.at + last.size / 2 + root.endRoom - a : 0
                        readonly property int thick: root.shared ? root.thick - 4 : root.iconSize + 20   // as tall as at rest
                        x: lens.level ? a - lens.x : lens.inward(2, thick)
                        y: lens.level ? lens.inward(2, thick) : a - lens.y
                        width: lens.level ? span : thick
                        height: lens.level ? thick : span
                        radius: 18
                        color: root.barColor
                        border.color: "#30ffffff"
                    }
                    Repeater {
                        model: root.entries
                        delegate: AppIcon {
                            required property var modelData
                            required property int index
                            readonly property var place: lens.icons[index] || { at: 0, size: root.iconSize }
                            entry: modelData
                            width: place.size
                            readonly property real deep: root.shared ? Math.max(4, (root.thick - root.iconSize) / 2) : 12
                            x: lens.level ? place.at - lens.x - width / 2 : lens.inward(deep, width)
                            y: lens.level ? lens.inward(deep, width) : place.at - lens.y - width / 2
                        }
                    }
                    Rectangle { // the name of the one under the pointer
                        id: name
                        readonly property var at: lens.near >= 0 ? lens.icons[lens.near] : null
                        visible: at !== null
                        width: Math.min(260, label.implicitWidth + 20)
                        height: 26
                        radius: 8
                        color: root.barColor
                        x: !at ? 0 : lens.level ? Math.max(0, Math.min(lens.width - width, at.at - lens.x - width / 2))
                                                : lens.inward(at.size + 20, width)
                        y: !at ? 0 : lens.level ? lens.inward(at.size + 20, height) : at.at - lens.y - height / 2
                        Text {
                            id: label
                            anchors.centerIn: parent
                            width: Math.min(240, implicitWidth)
                            text: lens.near >= 0 && root.entries[lens.near] ? root.entries[lens.near].title : ""
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: root.textColor
                            font.pixelSize: 13
                        }
                    }
                }
            }
        }
        onEntriesChanged: if (!entries.length) lensOn = false
        DBusCall {
            id: spanCall; service: "org.lmux.Modes"; path: "/"; dbusInterface: "org.lmux.Modes"; method: "DockSpan"
            onFinished: reply => {
                const g = String(reply[0]).split(",").map(Number);
                if (g.length !== 4 || !root.shared) return;
                if (g[0] !== root.span.x || g[1] !== root.span.y || g[2] !== root.span.width || g[3] !== root.span.height)
                    root.span = Qt.rect(g[0], g[1], g[2], g[3]);
                const thick = root.level ? g[3] : g[2];
                if (thick > 8 && thick < 400) root.dockThick = thick;   // as it is at rest; a hidden one shows only a sliver
            }
        }
        DBusCall {
            id: lookCall; service: "org.lmux.Modes"; path: "/"; dbusInterface: "org.lmux.Modes"; method: "DockLook"
            onFinished: reply => {
                const part = String(reply[0]).split(";");
                if (part.length !== 6) return;
                const space = part[5] ? part[5].split(",").map(Number) : [0, 0, 0];
                const colour = text => { const c = text.split(",").map(Number); return c.length === 4 ? "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + (c[3] / 255).toFixed(3) + ")" : ""; };
                // a Rectangle takes no "rgba(…)" text, which is what the Canvas wants
                const tint = text => { const c = text.split(",").map(Number); return c.length === 4 ? Qt.rgba(c[0] / 255, c[1] / 255, c[2] / 255, c[3] / 255) : ""; };
                const skin = { fill: colour(part[0]), near: colour(part[1]), line: colour(part[2]), dot: tint(part[3]), inset: part[4].split(",").map(Number), step: space[0], pad: space[1], size: space[2], from: String(reply[0]) };
                if (!root.dockSkin || root.dockSkin.from !== skin.from) root.dockSkin = skin;
            }
        }
        DBusCall { id: placeCall; service: "org.lmux.Modes"; path: "/"; dbusInterface: "org.lmux.Modes"; method: "Place" }
        Timer { interval: 1000; repeat: true; running: root.active && root.shared; onTriggered: { spanCall.call(); lookCall.call(); } }
        onKeepChanged: if (active && !hide && !useDock) clearance.restart()
        Timer { id: clearance; interval: 1200; onTriggered: root.makeRoom() }
        Timer { // panels and docks move without telling scripts
            interval: 1000; repeat: true; running: root.active
            onTriggered: {
                const a = Workspace.clientArea(KWin.PlacementArea, root.screen(), Workspace.currentDesktop);
                if (a.x !== root.area.x || a.y !== root.area.y || a.width !== root.area.width || a.height !== root.area.height) root.refresh();
            }
        }

        Connections {
            target: Workspace
            function onWindowAdded(w) { root.watch(w); later.restart(); }
            function onWindowRemoved(w) { root.removed(w); }
            function onWindowActivated(w) { root.activated(w); }
            function onCurrentDesktopChanged() { later.restart(); }
            function onDesktopsChanged() { later.restart(); }
            function onScreensChanged() { later.restart(); }
        }
        Connections {
            target: Options
            function onConfigChanged() {
                const was = root.loginMode;
                root.loadSettings();
                if (was !== root.loginMode) {
                    Workspace.desktops.forEach(d => {
                        const s = root.stage(d);
                        s.on = root.loginMode === 1;
                        if (!s.on) { root.busy = true; root.putBack(root.windowsOn(d)); root.busy = false; }
                    });
                }
                later.restart();
                renew.restart();
            }
        }
        DBusCall { id: modes; service: "org.lmux.Modes"; path: "/"; dbusInterface: "org.lmux.Modes"; method: "Report" }
        ShortcutHandler {
            name: "lmux Status Stage"
            text: "Stage Manager: tell bin/modes if it is on"
            onActivated: root.report()
        }
        ShortcutHandler {
            name: "lmux Stage Manager"
            text: "Stage Manager: on or off"
            sequence: "Meta+A"
            onActivated: root.toggle()
        }

        Component.onCompleted: {
            loadSettings();
            Workspace.windows.forEach(watch);
            later.restart();
        }
        // Leave no window hidden when the script is removed or KWin ends. KWin's workspace may be gone by then, and even
        // asking for it would crash KWin: at a normal end when the script is destroyed, and when another window manager
        // takes over already when aboutToQuit comes. So this uses our own list, in which windows that are gone are null.
        property bool ended: false
        function end() {
            if (ended) return;
            ended = true;
            busy = true;
            putBack(Object.keys(watched).map(id => watched[id]).filter(w => w && staged(w)));
        }
        Connections {
            target: Qt.application
            function onAboutToQuit() { root.end(); }
        }
        Component.onDestruction: end()
    }
}
