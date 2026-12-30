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

// The edge the Dock is on, from its window, which is as long as the edge or centred on it; -1 without one.
function dockEdge(g, screen) {
    if (!g) return -1;
    if (g.height > g.width) return g.x + g.width / 2 < screen.x + screen.width / 2 ? 0 : 1;
    return g.y + g.height / 2 < screen.y + screen.height / 2 ? 2 : 3;
}

// The edge for the strip. side: the pick while the Dock is at the top or bottom, or away; beside: while it is at a side.
// The strip stays off the Dock's edge unless sharing that edge was asked for (shared).
function stripEdge(side, beside, dock, shared) {
    var pick = dock === 0 || dock === 1 ? beside : side;
    if (dock < 0 || pick !== dock || shared === dock) return pick;
    return dock === 0 || dock === 1 ? 3 : 0;
}

// Where a strip `length` long goes on an edge from lo to hi, wanted at `start`, without covering the Dock (from a to b,
// with `gap` to spare). With room on neither side it is made shorter, on the roomier one. Returns { start, length }.
function beside(start, length, lo, hi, a, b, gap) {
    start = Math.max(lo, Math.min(hi - length, start));
    if (b <= a || start + length + gap <= a || start >= b + gap) return { start: start, length: length };
    var before = a - gap - lo, after = hi - b - gap;
    var near = [before >= length ? a - gap - length : null, after >= length ? b + gap : null]
        .filter(function (s) { return s !== null; })
        .sort(function (x, y) { return Math.abs(x - start) - Math.abs(y - start); });
    if (near.length) return { start: near[0], length: length };
    return before >= after ? { start: lo, length: Math.max(0, before) } : { start: b + gap, length: Math.max(0, after) };
}

// Does rect reach into what the strip takes?
function crowds(rect, a, side, t) {
    var free = freeArea(a, side, t);
    return rect.x < free.x && side === 0 || rect.x + rect.width > free.x + free.width && side === 1 ||
        rect.y < free.y && side === 2 || rect.y + rect.height > free.y + free.height && side === 3;
}

// How much bigger an icon is, `distance` along the dock from the pointer. step: from one icon to the next.
function zoom(distance, step, most) {
    var t = Math.abs(distance) / (2 * step);
    return t >= 1 ? 1 : 1 + (most - 1) * (1 + Math.cos(Math.PI * t)) / 2;
}

// Magnified icons make room for each other, as in a dock. centres: where they rest, `step` apart; p: the pointer.
// The one under the pointer stays there. Returns { at, size } for each.
function spread(centres, p, step, size, most) {
    var sizes = centres.map(function (c) { return size * zoom(p - c, step, most); });
    var anchor = 0, before = 0;
    sizes.forEach(function (s, i) { anchor += (s - size) * Math.min(1, Math.max(0, (p - centres[i]) / step + 0.5)); });
    return centres.map(function (c, i) {
        var at = c + before + (sizes[i] - size) / 2 - anchor;
        before += sizes[i] - size;
        return { at: at, size: sizes[i] };
    });
}

if (typeof module !== "undefined") {
    module.exports = { parseList: parseList, touch: touch, stripApps: stripApps, plan: plan, clear: clear,
        thickness: thickness, place: place, freeArea: freeArea,
        dockEdge: dockEdge, stripEdge: stripEdge, crowds: crowds,
        zoom: zoom, spread: spread, beside: beside };
}
