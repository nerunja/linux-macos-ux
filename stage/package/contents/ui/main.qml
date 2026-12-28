// Stage Manager: one app's windows in the centre, the other apps in a strip.
// Everything it does is minimising and restoring, so windows stay in the panel's list.
import QtQuick
import QtQuick.Window
import org.kde.kirigami as Kirigami
import org.kde.kwin
import "../code/logic.js" as Logic

// The window has to be the outermost item: Qt never shows one nested in an item without a window.
Window {
    id: strip
    property bool open: !root.autoHide || hover.hovered
    readonly property bool covered: Workspace.activeWindow !== null && Workspace.activeWindow.fullScreen

    title: "lmux-stage"
    color: "transparent"
    flags: Qt.X11BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus | Qt.WindowStaysOnTopHint
    visible: root.active && !covered && root.area.width > 0 && !root.renewing
    // The tiling script leaves room for a strip as long as its edge; a hiding one is a little shorter.
    readonly property int across: open ? root.thickness : 4
    readonly property int along: (root.level ? root.area.width : root.area.height) - (root.autoHide ? 2 : 0)
    width: root.level ? along : across
    height: root.level ? across : along
    x: root.side === 1 ? root.area.x + root.area.width - width : root.area.x
    y: root.side === 3 ? root.area.y + root.area.height - height : root.area.y

    Item {
        anchors.fill: parent
        HoverHandler { id: hover }

        Flickable {
            id: view
            visible: strip.open
            readonly property int card: root.level ? (root.showTitles ? Math.max(110, root.iconSize + 16) : root.iconSize + 16)
                                                   : root.iconSize + 16 + root.titleHeight
            readonly property int length: Math.max(0, root.entries.length * (card + 8) - 8)
            contentWidth: root.level ? length : width
            contentHeight: root.level ? height : length
            width: root.level ? Math.min(length, parent.width - 16) : parent.width - 8
            height: root.level ? parent.height - 8 : Math.min(length, parent.height - 16)
            x: root.level ? Logic.place(parent.width, width, root.align, 8) : 4
            y: root.level ? 4 : Logic.place(parent.height, height, root.align, 8)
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
                spacing: 8
                Repeater {
                    model: root.entries
                    delegate: Rectangle {
                        id: card
                        required property var modelData
                        width: root.level ? view.card : view.width
                        height: root.level ? view.height : view.card
                        radius: 12
                        color: tap.containsMouse ? "#f03a3a40" : "#d0232327"
                        border.color: "#30ffffff"

                        Kirigami.Icon {
                            id: icon
                            source: card.modelData.icon
                            width: root.iconSize
                            height: root.iconSize
                            anchors { centerIn: parent; verticalCenterOffset: -root.titleHeight / 2 }
                        }
                        Rectangle {
                            visible: card.modelData.count > 1
                            anchors { right: icon.right; top: icon.top; rightMargin: -8 }
                            width: Math.max(20, number.implicitWidth + 10)
                            height: 20
                            radius: 10
                            color: "#0a84ff"
                            Text { id: number; anchors.centerIn: parent; text: card.modelData.count; color: "white"; font.pixelSize: 12 }
                        }
                        Text {
                            visible: root.showTitles
                            anchors { left: parent.left; right: parent.right; top: icon.bottom; margins: 5 }
                            text: card.modelData.title
                            textFormat: Text.PlainText
                            color: "#f2f2f7"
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

        property int side: 0        // 0 left, 1 right, 2 top, 3 bottom
        property int align: 1       // along that edge: 0 start, 1 centre, 2 end
        property int stripWidth: 0  // 0 fits the contents
        property int iconSize: 48
        property bool showTitles: false
        readonly property bool level: side >= 2
        readonly property int titleHeight: showTitles ? 20 : 0
        readonly property int thickness: Logic.thickness(stripWidth, iconSize, showTitles, level)
        property bool autoHide: false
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
            align = Number(KWin.readConfig("align", 1));
            stripWidth = Number(KWin.readConfig("stripWidth", 0));
            iconSize = Number(KWin.readConfig("iconSize", 48));
            showTitles = String(KWin.readConfig("showTitles", false)) === "true";
            autoHide = String(KWin.readConfig("autoHide", false)) === "true";
            excluded = Logic.parseList(KWin.readConfig("excluded", "plank,xfce4-panel,xfdesktop,rofi,lmux-scratchpad"));
            loginMode = Number(KWin.readConfig("loginMode", 0));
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
            const list = windowsOn(desktop);
            entries = s.on ? Logic.stripApps(plain(list), s.current, s.recent).map(app => {
                const mine = list.filter(w => appOf(w) === app);
                return { app: app, title: mine[mine.length - 1].caption, count: mine.length, icon: mine[mine.length - 1].icon };
            }) : [];
            active = s.on;
            if (s.on && !autoHide) clearance.restart();
        }

        // Tiling, if on, has already made room by the time this runs; otherwise move windows aside.
        function makeRoom() {
            if (!active || autoHide) return;
            const free = Logic.freeArea(area, side, thickness);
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
            if (watched[id] || !w.normalWindow) return;
            watched[id] = w;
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
                const was = root.loginMode, place = [root.side, root.thickness, root.autoHide].join();
                root.loadSettings();
                if (place !== [root.side, root.thickness, root.autoHide].join())
                    Workspace.desktops.forEach(d => root.unmove(root.windowsOn(d)));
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
