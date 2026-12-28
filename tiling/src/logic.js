// Pure layout and mode decisions. No KWin objects, so it runs under node.

// Dwindle: each window takes `ratio` of the space left, split along its longer side.
function dwindle(count, area, gap, ratio) {
    var rects = [];
    var r = { x: area.x + gap, y: area.y + gap, width: area.width - 2 * gap, height: area.height - 2 * gap };
    for (var i = 0; i < count; i++) {
        if (i === count - 1) {
            rects.push(r);
            break;
        }
        var wide = r.width >= r.height;
        var first = Math.round(((wide ? r.width : r.height) - gap) * ratio);
        if (wide) {
            rects.push({ x: r.x, y: r.y, width: first, height: r.height });
            r = { x: r.x + first + gap, y: r.y, width: r.width - first - gap, height: r.height };
        } else {
            rects.push({ x: r.x, y: r.y, width: r.width, height: first });
            r = { x: r.x, y: r.y + first + gap, width: r.width, height: r.height - first - gap };
        }
    }
    return rects;
}

function parseList(text) {
    return String(text || "").split(",").map(function (s) { return s.trim().toLowerCase(); })
        .filter(function (s) { return s.length > 0; });
}

// Scope a workspace starts with. index counts from 0.
function initialScope(loginMode, workspaceModes, index) {
    if (loginMode === 1) return "all";
    if (loginMode === 2) {
        var m = parseList(workspaceModes)[index];
        return m === "all" || m === "app" ? m : "off";
    }
    return "off";
}

// First workspace other than `current` with no windows, or -1.
function pickUnused(windowCounts, current) {
    for (var i = 0; i < windowCounts.length; i++) {
        if (i !== current && windowCounts[i] === 0) return i;
    }
    return -1;
}

// Nearest rect in a direction, or -1.
function neighbour(rects, from, direction) {
    var a = rects[from], best = -1, bestScore = Infinity;
    for (var i = 0; i < rects.length; i++) {
        if (i === from) continue;
        var dx = rects[i].x + rects[i].width / 2 - (a.x + a.width / 2);
        var dy = rects[i].y + rects[i].height / 2 - (a.y + a.height / 2);
        var along = { left: -dx, right: dx, up: -dy, down: dy }[direction];
        var across = Math.abs(direction === "left" || direction === "right" ? dy : dx);
        if (along <= 1) continue;
        var score = along + 2 * across;
        if (score < bestScore) { bestScore = score; best = i; }
    }
    return best;
}

function clampRatio(r) { return Math.min(0.8, Math.max(0.2, Math.round(r * 100) / 100)); }

if (typeof module !== "undefined") {
    module.exports = { dwindle: dwindle, parseList: parseList, initialScope: initialScope,
        pickUnused: pickUnused, neighbour: neighbour, clampRatio: clampRatio };
}
