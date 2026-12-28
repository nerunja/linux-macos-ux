// Scratchpad: one window that a key shows over everything and hides again.
// It is sticky, so the tiling script leaves it alone, and it stays in the window
// list, so it can always be reached without this script.

var CLASS = "lmux-scratchpad"; // the terminal started by lmux-scratchpad.desktop
var pad = null;                // { window, before, own }

function rect(r) { return { x: r.x, y: r.y, width: r.width, height: r.height }; }
function isOwn(w) { // on Wayland the terminal cannot be given a class, so its title has to do
    var c = String(w.resourceClass).toLowerCase();
    return c === CLASS || /^(xfce4-terminal|konsole|org\.kde\.konsole)$/.test(c) && /^Scratchpad( — Konsole)?$/.test(w.caption);
}

function place() {
    if (!pad) return;
    var w = pad.window;
    // Tiling, if on, has by now put the window back to its untiled size.
    if (!pad.before) {
        pad.before = { maximize: w.maximizeMode };
        if (w.maximizeMode !== 0) w.setMaximize(false, false);
        pad.before.geometry = rect(w.frameGeometry);
    }
    var a = workspace.clientArea(KWin.PlacementArea, workspace.activeScreen, workspace.currentDesktop);
    var width = Math.round(a.width * 0.6), height = Math.round(a.height * 0.6);
    w.frameGeometry = { x: Math.round(a.x + (a.width - width) / 2), y: Math.round(a.y + (a.height - height) / 2),
        width: width, height: height };
}
var placing = new QTimer();
placing.singleShot = true;
placing.interval = 150;
placing.timeout.connect(place);

function take(w) {
    if (pad) release();
    pad = { window: w, before: null, own: isOwn(w) };
    if (w.fullScreen) w.fullScreen = false;
    w.onAllDesktops = true;
    w.keepAbove = true;
    workspace.activeWindow = w;
    placing.start();
}

function release() {
    var p = pad, w = p.window;
    pad = null;
    placing.stop();
    w.minimized = false;
    w.keepAbove = false;
    if (p.before) {
        w.frameGeometry = p.before.geometry;
        if (p.before.maximize !== 0) w.setMaximize((p.before.maximize & 1) !== 0, (p.before.maximize & 2) !== 0);
    }
    w.desktops = [workspace.currentDesktop];
}

function covered() { // only a fullscreen window in use goes above it
    var a = workspace.activeWindow;
    return !!a && a !== pad.window && a.fullScreen && a.output === pad.window.output;
}

function toggle() {
    if (!pad) {
        callDBus("org.kde.kglobalaccel", "/component/lmux_scratchpad_desktop",
            "org.kde.kglobalaccel.Component", "invokeShortcut", "_launch");
    } else if (pad.window.minimized || covered()) {
        pad.window.minimized = false;
        workspace.activeWindow = pad.window;
    } else {
        pad.window.minimized = true;
    }
}

// The portal is the one way to a message whose arguments a KWin script can send.
// The window's name goes in the title, which is never read as markup.
function tell(w, text) {
    callDBus("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop", "org.freedesktop.portal.Notification",
        "AddNotification", "lmux-scratchpad", { title: String(w.caption) || "Window", body: text });
}

function sendOrReturn() {
    var w = workspace.activeWindow;
    if (!w || !w.normalWindow) return;
    if (pad && pad.window === w) {
        release();
        tell(w, "Out of the scratchpad: a normal window again.");
    } else {
        take(w);
        tell(w, "Now in the scratchpad: it stays above all other windows, on every workspace. Press Super+Shift+S to take it out.");
    }
}

function carry(index) {
    var w = workspace.activeWindow, d = workspace.desktops[index];
    if (!d) return;
    if (w && w.normalWindow && !w.onAllDesktops) w.desktops = [d];
    workspace.currentDesktop = d;
    if (w && w.normalWindow) workspace.activeWindow = w;
}

function report() { // for bin/quick-settings
    var w = pad && pad.window;
    callDBus("org.lmux.Status", "/", "org.lmux.Status", "Report", "scratchpad", JSON.stringify(
        w ? { app: String(w.resourceClass).toLowerCase(), title: String(w.caption), hidden: w.minimized } : null));
}

registerShortcut("lmux Status Scratchpad", "Scratchpad: tell quick settings what is in it", "", report);
registerShortcut("lmux Scratchpad", "Scratchpad: show or hide", "Meta+S", toggle);
registerShortcut("lmux Scratchpad Send", "Scratchpad: put this window in, or take it out", "Meta+Shift+S", sendOrReturn);
// With Shift held, KDE matches the symbol on the key, not the digit (US layout).
["!", "@", "#", "$"].forEach(function (symbol, i) {
    var n = i + 1;
    registerShortcut("lmux Carry " + n, "Go to workspace " + n + " with this window", "Meta+" + symbol,
        function () { carry(n - 1); });
});

function adopt(w) { if (!pad && isOwn(w) && w.normalWindow) take(w); }
workspace.windowAdded.connect(function (w) {
    adopt(w);
    if (/konsole$/.test(String(w.resourceClass))) w.captionChanged.connect(function () { adopt(w); }); // it gets its title later
});
workspace.windowRemoved.connect(function (w) { if (pad && pad.window === w) { pad = null; placing.stop(); } });
// Pick the scratchpad terminal up again after KWin restarts.
workspace.windowList().forEach(adopt);
