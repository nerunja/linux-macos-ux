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

function tileable(w) {
    return w && w.managed && !w.deleted && w.normalWindow && !w.transient && !w.modal && !w.specialWindow &&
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

function adopt(w) {
    var id = idOf(w);
    if (order.indexOf(id) < 0) order.push(id);
    if (saved[id]) return;
    var mode = w.maximizeMode;
    if (w.tile) w.tile = null;
    if (mode !== 0) w.setMaximize(false, false);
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
                var rects = dwindle(shown.length, workspace.clientArea(KWin.PlacementArea, screen, desktop), gap, s.ratio);
                shown.forEach(function (w, i) { w.frameGeometry = rects[i]; });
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

function setScope(scope, others) {
    var desktop = workspace.currentDesktop, s = space(desktop), w = workspace.activeWindow;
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
}

// --- events ---

function dragDone(w) {
    var id = idOf(w), before = dragStart[id];
    delete dragStart[id];
    if (!before || !saved[id]) return;
    var g = w.frameGeometry;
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
    w.interactiveMoveResizeStarted.connect(function () { dragStart[idOf(w)] = copyRect(w.frameGeometry); });
    w.interactiveMoveResizeFinished.connect(function () { dragDone(w); });
}

function removed(w) {
    var id = idOf(w), i = order.indexOf(id);
    if (i >= 0) order.splice(i, 1);
    delete saved[id];
    delete floating[id];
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
    });
    later();
}

function activated(w) {
    // A workspace set to "app" at login adopts the first app used on it.
    var s = space(workspace.currentDesktop);
    if (s.scope === "app" && !s.app && tileable(w)) {
        s.app = appOf(w);
        later();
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
