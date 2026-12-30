// KWin side. State says what should be tiled; sync() makes the windows match it.

var gap, baseRatio, othersDefault, neverTile, loginMode, workspaceModes;

function loadSettings() {
    gap = Number(readConfig("gap", 8));
    baseRatio = clampRatio(Number(readConfig("splitPercent", 50)) / 100);
    othersDefault = Number(readConfig("otherApps", 0)) === 1 ? "move" : "leave";
    neverTile = parseList(readConfig("neverTile", ""));
    loginMode = Number(readConfig("loginMode", 0));
    workspaceModes = String(readConfig("workspaceModes", ""));
}
loadSettings();

var spaces = {};    // desktop id -> { scope, app, ratio, moved, created }
var saved = {};     // window id -> original geometry, for windows we tiled
var floating = {};  // window id -> true when the user pulled it out
var snapped = {};   // window id -> the place bin/snap gave it
var sizes = {};     // window id -> its size before it was snapped, for when it is dragged away
var order = [];     // window ids in tiling order
var dragStart = {}; // window id -> geometry when an interactive move began
var syncing = false;

function idOf(w) { return String(w.internalId); }
function appOf(w) { return String(w.resourceClass).toLowerCase(); }
function copyRect(r) { return { x: r.x, y: r.y, width: r.width, height: r.height }; }

function space(desktop) {
    var id = String(desktop.id);
    if (!spaces[id]) {
        var scope = initialScope(loginMode, workspaceModes, workspace.desktops.indexOf(desktop));
        spaces[id] = { scope: scope, app: "", ratio: baseRatio, moved: [], created: null };
    }
    return spaces[id];
}

// The strip of Stage Manager and the bar of snapbar/, which on Wayland look like windows of an app without a name.
function ours(w) { return !w.managed || (!appOf(w) && /^lmux-(stage|stage-lens|snapbar)$/.test(String(w.caption))); }

function tileable(w) {
    return w && !ours(w) && !w.deleted && w.normalWindow && !w.transient && !w.modal && !w.specialWindow &&
        !w.skipTaskbar && !w.onAllDesktops && (w.fullScreen || (w.moveable && w.resizeable)) && // fullscreen windows report neither
       
        neverTile.indexOf(appOf(w)) < 0;
}

function onDesktop(w, desktop) {
    return w.onAllDesktops || w.desktops.indexOf(desktop) >= 0;
}

// Windows that belong to a workspace's tiling, whether or not they are visible now.
function members(desktop) {
    var s = space(desktop);
    if (s.scope === "off" || (s.scope === "app" && !s.app)) return [];
    return workspace.windowList().filter(function (w) {
        return tileable(w) && w.desktops[0] === desktop && !floating[idOf(w)] &&
            (s.scope === "all" || appOf(w) === s.app);
    });
}

function paused(w) {
    return w.minimized || w.fullScreen || (saved[idOf(w)] && w.maximizeMode !== 0);
}

// The Stage Manager strip is one of KWin's own windows and cannot reserve space, so it is
// recognised by shape: as long as a screen edge, narrow, and against it.
var strips = {}; // desktop id -> space taken at each edge, remembered while another desktop shows
function freeArea(screen, desktop) {
    var a = workspace.clientArea(KWin.PlacementArea, screen, desktop), id = String(desktop.id) + screen.name;
    if (desktop === workspace.currentDesktop) {
        strips[id] = { left: 0, right: 0, top: 0, bottom: 0 };
        workspace.windowList().forEach(function (w) {
            var g = w.frameGeometry;
            if (!ours(w) || w.hidden || String(w.caption) === "lmux-snapbar" || (appOf(w) && appOf(w).indexOf("kwin") !== 0)) return;
            if (w.opacity < 1 && w.opacity > .98) { // Stage Manager's short strip at the screen's edge, beside the Dock
                var s = strips[id];
                if (g.height > g.width) {
                    if (g.x + g.width / 2 < a.x + a.width / 2) s.left = Math.max(0, g.x + g.width - a.x);
                    else s.right = Math.max(0, a.x + a.width - g.x);
                } else if (g.y + g.height / 2 < a.y + a.height / 2) s.top = Math.max(0, g.y + g.height - a.y);
                else s.bottom = Math.max(0, a.y + a.height - g.y);
                return;
            }
            if (g.y === a.y && g.height === a.height && g.width <= a.width / 3) {
                if (g.x === a.x) strips[id].left = g.width;
                else if (g.x + g.width === a.x + a.width) strips[id].right = g.width;
            } else if (g.x === a.x && g.width === a.width && g.height <= a.height / 3) {
                if (g.y === a.y) strips[id].top = g.height;
                else if (g.y + g.height === a.y + a.height) strips[id].bottom = g.height;
            }
        });
    }
    var s = strips[id] || { left: 0, right: 0, top: 0, bottom: 0 };
    return { x: a.x + s.left, y: a.y + s.top, width: a.width - s.left - s.right, height: a.height - s.top - s.bottom };
}

function adopt(w) {
    var id = idOf(w);
    if (order.indexOf(id) < 0) order.push(id);
    if (saved[id]) return;
    var mode = w.maximizeMode;
    if (w.tile) w.tile = null;
    if (mode !== 0) w.setMaximize(false, false);
    delete snapped[id];
    delete sizes[id];
    saved[id] = { geometry: copyRect(w.frameGeometry), maximize: mode };
}

function release(w) {
    var s = saved[idOf(w)];
    delete saved[idOf(w)];
    if (!s) return;
    if (w.maximizeMode !== 0) w.setMaximize(false, false);
    w.frameGeometry = s.geometry;
    if (s.maximize !== 0) w.setMaximize((s.maximize & 1) !== 0, (s.maximize & 2) !== 0);
}

// KWin on X11 can put a resized window's unseen resize border, which reaches past the screen's edge,
// over a hidden dock, which then never comes out. A change of stacking order puts it back beneath.
function restack(w) {
    var above = w.keepAbove;
    w.keepAbove = !above;
    w.keepAbove = above;
}

function place(w, rect) {
    var g = w.frameGeometry;
    if (g.x === rect.x && g.y === rect.y && g.width === rect.width && g.height === rect.height) return;
    w.frameGeometry = rect;
    restack(w);
}

function sync() {
    if (syncing) return;
    syncing = true;
    try {
        var wanted = {};
        workspace.desktops.forEach(function (desktop) {
            var s = space(desktop), mine = members(desktop);
            mine.forEach(function (w) { wanted[idOf(w)] = true; });
            workspace.screens.forEach(function (screen) {
                var shown = mine.filter(function (w) { return w.output === screen && !paused(w); });
                shown.forEach(adopt);
                shown.sort(function (a, b) { return order.indexOf(idOf(a)) - order.indexOf(idOf(b)); });
                var rects = dwindle(shown.length, freeArea(screen, desktop), gap, s.ratio);
                shown.forEach(function (w, i) { place(w, rects[i]); });
            });
        });
        workspace.windowList().forEach(function (w) {
            if (saved[idOf(w)] && !wanted[idOf(w)]) release(w);
        });
    } finally {
        syncing = false;
    }
}

var timer = new QTimer();
timer.singleShot = true;
timer.interval = 40;
timer.timeout.connect(sync);
function later() { if (!syncing) timer.start(); }

// Panels and docks can move or hide without KWin telling scripts, so look now and then.
function areas() {
    return workspace.desktops.map(function (d) {
        if (space(d).scope === "off") return "";
        return workspace.screens.map(function (s) {
            var a = freeArea(s, d);
            return [a.x, a.y, a.width, a.height].join();
        }).join(" ");
    }).join("|");
}
var lastAreas = "";
var areaTimer = new QTimer();
areaTimer.interval = 700;
areaTimer.timeout.connect(function () {
    var now = areas();
    if (now !== lastAreas) later();
    lastAreas = now;
});
areaTimer.start();

// --- one-app mode: what happens to the other apps ---

function unusedDesktop(s) {
    var counts = workspace.desktops.map(function (d) {
        return workspace.windowList().filter(function (w) {
            return w.normalWindow && !w.onAllDesktops && onDesktop(w, d);
        }).length;
    });
    var i = pickUnused(counts, workspace.desktops.indexOf(workspace.currentDesktop));
    if (i >= 0) return workspace.desktops[i];
    var before = workspace.desktops.length;
    workspace.createDesktop(before, "Other apps");
    if (workspace.desktops.length === before) return null;
    s.created = workspace.desktops[before];
    return s.created;
}

function moveOthers(desktop, s) {
    var others = workspace.windowList().filter(function (w) {
        return (w.normalWindow || w.dialog) && !w.onAllDesktops && !w.minimized &&
            onDesktop(w, desktop) && appOf(w) !== s.app;
    });
    if (!others.length) return;
    var target = unusedDesktop(s);
    if (!target) {
        print("lmux-tiling: no unused workspace, leaving other apps in place");
        return;
    }
    space(target).scope = "off"; // a parking place, whatever its login mode
    others.forEach(function (w) {
        s.moved.push({ window: idOf(w), to: target });
        w.desktops = [target];
    });
}

function bringBack(desktop, s) {
    var moved = s.moved;
    s.moved = [];
    workspace.windowList().forEach(function (w) {
        moved.forEach(function (m) {
            // Leave it alone if the user has since put it somewhere else.
            if (m.window === idOf(w) && w.desktops.length === 1 && w.desktops[0] === m.to) w.desktops = [desktop];
        });
    });
    var made = s.created;
    s.created = null;
    if (made && workspace.desktops.indexOf(made) >= 0) {
        var used = workspace.windowList().some(function (w) { return !w.onAllDesktops && onDesktop(w, made); });
        if (!used) {
            delete spaces[String(made.id)];
            workspace.removeDesktop(made);
        }
    }
}

function raiseApp(desktop, app) {
    var active = workspace.activeWindow;
    members(desktop).forEach(function (w) { if (!w.minimized) workspace.raiseWindow(w); });
    if (active && appOf(active) === app) workspace.raiseWindow(active);
}

// The window in use, also while a panel of ours has the keyboard.
function front() {
    var d = workspace.currentDesktop;
    return workspace.stackingOrder.filter(function (w) { return tileable(w) && !w.minimized && onDesktop(w, d); }).pop();
}

// Tell bin/modes how this workspace is tiled. asked: the user has just changed it, so a message may show.
function report(asked) {
    var s = space(workspace.currentDesktop), w = front();
    callDBus("org.lmux.Modes", "/", "org.lmux.Modes", "Report", "tiling",
        JSON.stringify({ scope: s.scope, app: s.app, front: w ? appOf(w) : "" }), asked);
}

function setScope(scope, others, window) {
    var desktop = workspace.currentDesktop, s = space(desktop), w = window || workspace.activeWindow;
    var app = w && tileable(w) ? appOf(w) : "";
    if (scope === "app" && s.scope !== "app" && !app) return;
    var turnOff = scope === s.scope && (scope !== "app" || !app || app === s.app);
    bringBack(desktop, s);
    workspace.windowList().forEach(function (x) { if (onDesktop(x, desktop)) delete floating[idOf(x)]; });
    s.scope = turnOff ? "off" : scope;
    s.app = s.scope === "app" ? app : "";
    if (s.scope === "app") {
        if (others === "move") moveOthers(desktop, s);
        else raiseApp(desktop, app);
    }
    sync();
    report(true);
}

// --- snap layouts: bin/snap shows them, this side knows the windows and moves them ---

function zonesOf(tile, found) { // the zones for dragging with Shift held, in percent
    var n = tile.tiles ? tile.tiles.length : 0;
    for (var i = 0; i < n; i++) zonesOf(tile.tiles[i], found);
    var g = tile.relativeGeometry;
    if (!n) found.push([g.x * 100, g.y * 100, g.width * 100, g.height * 100]);
    return found;
}

function snapState(screen) {
    var desktop = workspace.currentDesktop, active = workspace.activeWindow;
    var area = freeArea(screen, desktop), s = strips[String(desktop.id) + screen.name], zones = [];
    var staged = s.left + s.right + s.top + s.bottom > 0; // bringing back another app would end the stage
    try { zones = zonesOf(workspace.tilingForScreen(screen.name).rootTile, []); } catch (e) { print("lmux-tiling: no zones: " + e); }
    var windows = workspace.stackingOrder.slice().reverse().filter(function (w) {
        return !ours(w) && w.normalWindow && !w.skipTaskbar && onDesktop(w, desktop) &&
            (w.fullScreen || (w.moveable && w.resizeable)) && !(staged && w.minimized);
    });
    return { area: area, gap: gap, zones: zones, layouts: layoutsFor(area), windows: windows.map(function (w) {
        return { id: idOf(w), title: String(w.caption), app: appOf(w), desktop: String(w.desktopFileName || ""), active: w === active };
    }) };
}

// `was`: the window's place before it was dragged, if it was
function snapTo(id, zone, screen, was) {
    var w = workspace.windowList().filter(function (x) { return idOf(x) === id; })[0];
    if (!w) return;
    if (!sizes[id]) sizes[id] = copyRect(saved[id] ? saved[id].geometry : was || w.frameGeometry);
    floating[id] = true; // out of the tiling, like a window dropped in a zone
    delete saved[id];
    if (w.fullScreen) w.fullScreen = false;
    if (w.minimized) w.minimized = false;
    if (w.maximizeMode !== 0) w.setMaximize(false, false);
    if (w.tile) w.tile = null;
    var rect = zoneRect(zone, freeArea(screen, workspace.currentDesktop), gap);
    place(w, rect);
    snapped[id] = rect;
    workspace.raiseWindow(w);
    workspace.activeWindow = w;
    later();
}

// The bar that snapbar/ shows during a drag. Both sides work out when it shows and its cells in the same way.
var barFor = null; // the window being dragged while the bar shows
var haveBar = false;
function dragStep(w) {
    if (!w.move) return;
    var b = snapBar(workspace.clientArea(KWin.PlacementArea, w.output, workspace.currentDesktop));
    var a = workspace.clientArea(KWin.PlacementArea, w.output, workspace.currentDesktop), p = workspace.cursorPos;
    var on = barFor ? inside(p, b, 50) : haveBar && p.y <= a.y + 12 && p.x >= b.x && p.x <= b.x + b.width;
    barFor = on ? { id: idOf(w), bar: b } : null;
}

function snap() {
    var w = workspace.activeWindow, screen = w && w.normalWindow ? w.output : workspace.activeScreen;
    callDBus("org.lmux.Snap", "/", "org.lmux.Snap", "Exchange", JSON.stringify(snapState(screen)), function (jobs) {
        JSON.parse(jobs).forEach(function (j) { snapTo(j.id, j.zone, screen); });
    });
}

// Zones for dragging with Shift held: each side whole, and its two quarters. They overlap; KWin takes the zone whose
// middle is nearest the pointer, so the middle of a side gives the whole side.
function sideZones() {
    workspace.screens.forEach(function (screen) {
        var root = workspace.tilingForScreen(screen.name).rootTile;
        while (root.tiles.length > 0) root.tiles[0].remove();
        [[0, 0, 0.5, 1], [0.5, 0, 0.5, 1], [0, 0, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]].forEach(function (z) {
            root.split(0); // 0: floating
            root.tiles[root.tiles.length - 1].relativeGeometry = { x: z[0], y: z[1], width: z[2], height: z[3] };
        });
    });
}

// Windows sharing the dragged edge move with it. Places are compared, since a window may not fill its place exactly.
function resizeNeighbours(w, before, g) {
    var id = idOf(w), old = snapped[id];
    if (g.width === before.width && g.height === before.height) { // moved away
        delete snapped[id];
        var size = sizes[id], p = workspace.cursorPos;
        delete sizes[id];
        if (size) w.frameGeometry = { x: Math.round(p.x - (p.x - g.x) * size.width / g.width), y: g.y, width: size.width, height: size.height };
        return;
    }
    var now = { x: old.x + g.x - before.x, y: old.y + g.y - before.y,
        width: old.width + g.width - before.width, height: old.height + g.height - before.height };
    snapped[id] = now;
    workspace.windowList().forEach(function (o) {
        var oid = idOf(o), at = snapped[oid];
        if (o === w || !at || o.output !== w.output || o.desktops[0] !== w.desktops[0] ||
            o.minimized || o.fullScreen || o.maximizeMode !== 0) return;
        var to = followEdges(old, now, at, gap);
        if (to.x === at.x && to.y === at.y && to.width === at.width && to.height === at.height) return;
        snapped[oid] = to;
        o.frameGeometry = to;
    });
}

// --- events ---

function dragDone(w) {
    var id = idOf(w), before = dragStart[id];
    delete dragStart[id];
    var g = w.frameGeometry;
    var bar = barFor && barFor.id === id ? barFor.bar : null, cell = bar ? cellAt(bar, workspace.cursorPos) : -1;
    barFor = null;
    if (before && cell >= 0) return snapTo(id, bar.cells[cell].zone, w.output, before);
    if (before && w.tile && w.tile !== before.tile) { // dropped in one of KWin's zones, or at a screen edge
        var z = w.tile.relativeGeometry;
        return snapTo(id, [z.x * 100, z.y * 100, z.width * 100, z.height * 100], w.output, before);
    }
    if (before && snapped[id]) return resizeNeighbours(w, before, g);
    if (!before || !saved[id]) return;
    var moved = g.x !== before.x || g.y !== before.y;
    var resized = g.width !== before.width || g.height !== before.height;
    if (moved && !resized) {
        floating[id] = true;
        delete saved[id]; // stays where it was dropped
    }
    later();
}

function watch(w) {
    if (!w.normalWindow) return;
    w.minimizedChanged.connect(later);
    w.desktopsChanged.connect(later);
    w.fullScreenChanged.connect(later);
    w.maximizedChanged.connect(later);
    w.outputChanged.connect(later);
    w.interactiveMoveResizeStarted.connect(function () { 
        dragStart[idOf(w)] = copyRect(w.frameGeometry);
        dragStart[idOf(w)].tile = w.tile;
        haveBar = false;
        callDBus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "isScriptLoaded", "lmux-snapbar", function (yes) { haveBar = yes; });
    });
    w.interactiveMoveResizeStepped.connect(function () { dragStep(w); });
    w.interactiveMoveResizeFinished.connect(function () { dragDone(w); });
}

function removed(w) {
    var id = idOf(w), i = order.indexOf(id);
    if (i >= 0) order.splice(i, 1);
    delete saved[id];
    delete floating[id];
    delete snapped[id];
    delete sizes[id];
    delete dragStart[id];
    // One-app mode ends with the app's last window, so moved windows come home.
    workspace.desktops.slice().forEach(function (d) {
        var s = space(d);
        if (s.scope !== "app" || appOf(w) !== s.app) return;
        var left = workspace.windowList().some(function (x) {
            return idOf(x) !== id && x.normalWindow && appOf(x) === s.app && onDesktop(x, d);
        });
        if (left) return;
        bringBack(d, s);
        s.app = "";
        if (loginMode !== 2) s.scope = "off";
        report(false);
    });
    later();
}

function activated(w) {
    // A workspace set to "app" at login adopts the first app used on it.
    var s = space(workspace.currentDesktop);
    if (s.scope === "app" && !s.app && tileable(w)) {
        s.app = appOf(w);
        later();
        report(false);
    }
}

function swap(direction) {
    var w = workspace.activeWindow;
    if (!w || !saved[idOf(w)]) return;
    var shown = members(workspace.currentDesktop).filter(function (x) { return x.output === w.output && !paused(x); });
    var j = neighbour(shown.map(function (x) { return x.frameGeometry; }), shown.indexOf(w), direction);
    if (j < 0) return;
    var a = order.indexOf(idOf(w)), b = order.indexOf(idOf(shown[j]));
    var t = order[a];
    order[a] = order[b];
    order[b] = t;
    sync();
}

function changeRatio(step) {
    var s = space(workspace.currentDesktop);
    s.ratio = clampRatio(s.ratio + step);
    sync();
}

function toggleFloat() {
    var w = workspace.activeWindow;
    if (!w) return;
    var id = idOf(w);
    if (floating[id]) delete floating[id];
    else if (saved[id]) floating[id] = true;
    sync();
}

registerShortcut("lmux Tile All", "Tiling: all apps", "Meta+Alt+T", function () { setScope("all"); });
registerShortcut("lmux Tile App", "Tiling: current app only", "Meta+Alt+C", function () { setScope("app", othersDefault); });
registerShortcut("lmux Tile App Alternate", "Tiling: current app only, other apps handled the other way", "Meta+Alt+Shift+C",
    function () { setScope("app", othersDefault === "move" ? "leave" : "move"); });
registerShortcut("lmux Tile Off", "Tiling: off", "Meta+Alt+O", function () { setScope("off"); });
registerShortcut("lmux Status Tiling", "Tiling: tell bin/modes the mode", "", function () { report(false); });
// For quick settings and the search: unlike the keys, these do not turn the mode off when it is on already.
registerShortcut("lmux Set Tile All", "Tiling: all apps, from a menu", "", function () {
    if (space(workspace.currentDesktop).scope !== "all") setScope("all"); else report(true);
});
registerShortcut("lmux Set Tile Front App", "Tiling: only the app in front, from a menu", "", function () {
    var w = front(), s = space(workspace.currentDesktop);
    if (w && (s.scope !== "app" || s.app !== appOf(w))) setScope("app", othersDefault, w); else report(true);
});
registerShortcut("lmux Retile", "Tiling: arrange again", "", function () { // for bin/workspace, once it has placed windows
    members(workspace.currentDesktop).forEach(function (w) { if (w.maximizeMode !== 0) w.setMaximize(false, false); });
    sync();
});
registerShortcut("lmux Snap", "Tiling: snap layouts", "", snap); // for bin/snap
registerShortcut("lmux Side Zones", "Tiling: drag zones for halves and quarters", "", sideZones); // for scripts/setup-extras.sh
registerShortcut("lmux Float", "Tiling: float or tile this window", "Meta+Alt+F", toggleFloat);
registerShortcut("lmux Ratio Grow", "Tiling: larger first window", "Meta+Alt+=", function () { changeRatio(0.05); });
registerShortcut("lmux Ratio Shrink", "Tiling: smaller first window", "Meta+Alt+-", function () { changeRatio(-0.05); });
["Left", "Right", "Up", "Down"].forEach(function (d) {
    registerShortcut("lmux Swap " + d, "Tiling: swap window " + d.toLowerCase(), "Meta+Alt+Shift+" + d,
        function () { swap(d.toLowerCase()); });
});

workspace.windowList().forEach(watch);
workspace.windowAdded.connect(function (w) { watch(w); later(); });
workspace.windowRemoved.connect(removed);
workspace.windowActivated.connect(activated);
workspace.currentDesktopChanged.connect(function () { report(false); });
workspace.desktopsChanged.connect(later);
workspace.screensChanged.connect(later);
workspace.virtualScreenGeometryChanged.connect(later);
function begin() {
    if (workspace.activeWindow) activated(workspace.activeWindow);
    later();
}

// Settings were applied in System Settings. KWin also sends this for unrelated changes.
options.configChanged.connect(function () {
    var modes = loginMode + "|" + workspaceModes, ratio = baseRatio;
    loadSettings();
    if (modes !== loginMode + "|" + workspaceModes) {
        workspace.desktops.slice().forEach(function (d) { bringBack(d, space(d)); });
        spaces = {};
    } else if (ratio !== baseRatio) {
        for (var id in spaces) spaces[id].ratio = baseRatio;
    }
    begin();
});

if (loginMode !== 0) begin();
