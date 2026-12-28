// Pure stage decisions. Windows are plain { id, app, minimized } objects.

function parseList(text) {
    return String(text || "").split(",").map(function (s) { return s.trim().toLowerCase(); })
        .filter(function (s) { return s.length > 0; });
}

// Most recently used first, without repeats.
function touch(recent, app) {
    return [app].concat(recent.filter(function (a) { return a !== app; }));
}

// Apps for the strip: everything except the one in the centre, most recent first.
function stripApps(windows, current, recent) {
    var apps = [];
    windows.forEach(function (w) {
        if (w.app !== current && apps.indexOf(w.app) < 0) apps.push(w.app);
    });
    var rank = function (a) { var i = recent.indexOf(a); return i < 0 ? recent.length : i; };
    return apps.map(function (a, i) { return [rank(a), i, a]; })
        .sort(function (x, y) { return x[0] - y[0] || x[1] - y[1]; })
        .map(function (x) { return x[2]; });
}

// What to change so that only `current` shows. `ours` holds ids that the stage minimised;
// windows the user minimised stay that way.
function plan(windows, current, ours) {
    var hide = [], show = [];
    windows.forEach(function (w) {
        if (w.app !== current && !w.minimized) hide.push(w.id);
        if (w.app === current && w.minimized && ours[w.id]) show.push(w.id);
    });
    return { hide: hide, show: show };
}

// How far the strip reaches in from its edge: the size asked for, or what the contents need (0).
function thickness(wanted, icon, titles, level) {
    if (level) return Math.max(wanted, icon + 24 + (titles ? 20 : 0));
    return wanted ? Math.max(wanted, icon + 24) : titles ? Math.max(110, icon + 24) : icon + 24;
}

// Offset of something `size` long on an edge `room` long. align: 0 start, 1 centre, 2 end.
function place(room, size, align, margin) {
    return align === 0 ? margin : align === 2 ? room - size - margin : Math.round((room - size) / 2);
}

// What the strip leaves. side: 0 left, 1 right, 2 top, 3 bottom.
function freeArea(a, side, t) {
    var level = side >= 2;
    return { x: a.x + (side === 0 ? t : 0), y: a.y + (side === 2 ? t : 0),
        width: a.width - (level ? 0 : t), height: a.height - (level ? t : 0) };
}

// Move a rect clear of the strip, shrinking it only if it cannot fit. level: the strip is at the top or bottom.
function clear(rect, free, level) {
    var pos = level ? "y" : "x", size = level ? "height" : "width";
    var to = { x: rect.x, y: rect.y, width: rect.width, height: rect.height };
    to[size] = Math.min(rect[size], free[size]);
    to[pos] = Math.min(Math.max(rect[pos], free[pos]), free[pos] + free[size] - to[size]);
    return to;
}

if (typeof module !== "undefined") {
    module.exports = { parseList: parseList, touch: touch, stripApps: stripApps, plan: plan, clear: clear,
        thickness: thickness, place: place, freeArea: freeArea };
}
