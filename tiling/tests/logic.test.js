const test = require("node:test");
const assert = require("node:assert");
const L = require("../src/logic.js");
const area = { x: 0, y: 26, width: 3840, height: 2134 };

test("dwindle: inside the area, no overlaps, exact gaps", () => {
    for (const gap of [0, 8, 20]) for (const ratio of [0.2, 0.5, 0.8]) for (let n = 0; n <= 8; n++) {
        const r = L.dwindle(n, area, gap, ratio);
        assert.equal(r.length, n);
        let sum = 0;
        r.forEach((a, i) => {
            assert.ok(a.width > 0 && a.height > 0);
            assert.ok(a.x >= gap && a.y >= area.y + gap);
            assert.ok(a.x + a.width <= area.width - gap && a.y + a.height <= area.y + area.height - gap);
            sum += (a.width + gap) * (a.height + gap);
            r.slice(i + 1).forEach((b) => assert.ok(
                a.x + a.width + gap <= b.x || b.x + b.width + gap <= a.x ||
                a.y + a.height + gap <= b.y || b.y + b.height + gap <= a.y));
        });
        if (n) assert.equal(sum, (area.width - gap) * (area.height - gap));
    }
});
test("dwindle: alternates direction", () => {
    const r = L.dwindle(3, area, 8, 0.5);
    assert.equal(r[0].height, 2118);
    assert.equal(r[1].x, r[2].x);
    assert.ok(r[2].y > r[1].y);
});
test("login modes", () => {
    assert.equal(L.initialScope(0, "all,all", 0), "off");
    assert.equal(L.initialScope(1, "", 3), "all");
    assert.deepEqual([0, 1, 2, 3].map((i) => L.initialScope(2, "off, ALL,app", i)), ["off", "all", "app", "off"]);
    assert.equal(L.initialScope(2, "nonsense", 0), "off");
});
test("unused workspace skips the current one", () => {
    assert.equal(L.pickUnused([0, 2, 0], 0), 2);
    assert.equal(L.pickUnused([1, 1], 0), -1);
});
test("neighbour", () => {
    const r = L.dwindle(3, area, 8, 0.5);
    assert.equal(L.neighbour(r, 0, "left"), -1);
    assert.equal(L.neighbour(r, 1, "down"), 2);
    assert.equal(L.neighbour(r, 2, "left"), 0);
});
test("snap places: exact gaps, and the same outer edge as dwindle", () => {
    const [a, b, c] = [[0, 0, 100 / 3, 100], [100 / 3, 0, 200 / 3, 50], [100 / 3, 50, 200 / 3, 50]].map((z) => L.zoneRect(z, area, 8));
    assert.equal(a.x, 8); assert.equal(a.height, 2118);
    assert.equal(b.x - a.x - a.width, 8); assert.equal(c.y - b.y - b.height, 8);
    assert.equal(b.x + b.width, 3832); assert.equal(c.y + c.height, 2152);
    assert.deepEqual(L.zoneRect([50, 0, 50, 100], area, 8), L.dwindle(2, area, 8, 0.5)[1]);
});
test("neighbours follow a shared edge", () => {
    const q = [[0, 0, 50, 50], [50, 0, 50, 50], [0, 50, 50, 50], [50, 50, 50, 50]].map((z) => L.zoneRect(z, area, 8));
    const now = { ...q[0], width: q[0].width + 200 }, r = q.map((o) => L.followEdges(q[0], now, o, 8));
    assert.deepEqual(r[0], now);
    assert.equal(r[1].x, q[1].x + 200); assert.equal(r[1].x + r[1].width, q[1].x + q[1].width);
    assert.equal(r[2].width, q[2].width + 200); assert.equal(r[3].x, q[3].x + 200);
    r.forEach((o, i) => { assert.equal(o.y, q[i].y); assert.equal(o.height, q[i].height); });
});
test("lists and ratio limits", () => {
    assert.deepEqual(L.parseList(" Plank, ,XTerm"), ["plank", "xterm"]);
    assert.equal(L.clampRatio(0.95), 0.8);
    assert.equal(L.clampRatio(0.1), 0.2);
});
