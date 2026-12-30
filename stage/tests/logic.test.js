const test = require("node:test");
const assert = require("node:assert");
const L = require("../package/contents/code/logic.js");
const w = (id, app, minimized = false) => ({ id, app, minimized });

test("strip: other apps once each, most recent first", () => {
    const list = [w(1, "a"), w(2, "b"), w(3, "b"), w(4, "c"), w(5, "d")];
    assert.deepEqual(L.stripApps(list, "a", ["a", "c", "b"]), ["c", "b", "d"]);
    assert.deepEqual(L.stripApps(list, "", []), ["a", "b", "c", "d"]);
    assert.deepEqual(L.stripApps([], "a", ["a"]), []);
});
test("plan: hides others, restores only what the stage hid", () => {
    const list = [w(1, "a", true), w(2, "a", true), w(3, "b"), w(4, "c", true)];
    assert.deepEqual(L.plan(list, "a", { 1: true }), { hide: [3], show: [1] });
    assert.deepEqual(L.plan(list, "", {}), { hide: [3], show: [] });
});
test("touch moves to the front", () => assert.deepEqual(L.touch(["a", "b"], "b"), ["b", "a"]));
test("clear: moves aside, shrinks only when needed", () => {
    const left = { x: 130, y: 0, width: 1470, height: 1000 };
    assert.deepEqual(L.clear({ x: 0, y: 5, width: 400, height: 300 }, left), { x: 130, y: 5, width: 400, height: 300 });
    assert.deepEqual(L.clear({ x: 0, y: 0, width: 1600, height: 900 }, left), { x: 130, y: 0, width: 1470, height: 900 });
    assert.deepEqual(L.clear({ x: 500, y: 0, width: 400, height: 300 }, left), { x: 500, y: 0, width: 400, height: 300 });
    assert.equal(L.clear({ x: 1300, y: 0, width: 300, height: 9 }, { x: 0, y: 0, width: 1470, height: 9 }).x, 1170);
    const top = { x: 0, y: 72, width: 1600, height: 928 };
    assert.deepEqual(L.clear({ x: 9, y: 0, width: 400, height: 300 }, top, true), { x: 9, y: 72, width: 400, height: 300 });
    assert.deepEqual(L.clear({ x: 0, y: 0, width: 1600, height: 1000 }, top, true), top);
});
test("free area on each edge", () => {
    const a = { x: 10, y: 20, width: 1000, height: 800 };
    assert.deepEqual([0, 1, 2, 3].map(s => Object.values(L.freeArea(a, s, 72))),
        [[82, 20, 928, 800], [10, 20, 928, 800], [10, 92, 1000, 728], [10, 20, 1000, 728]]);
});
test("thickness: automatic, asked for, never below the icon", () => {
    assert.deepEqual([[0, 48, false, false], [0, 48, true, false], [0, 48, true, true], [200, 48, false, true], [30, 48, false, false]]
        .map(x => L.thickness(...x)), [72, 110, 92, 200, 72]);
});
test("place along an edge", () => assert.deepEqual([0, 1, 2].map(a => L.place(1000, 100, a, 8)), [8, 450, 892]));
test("the Dock's edge, from its window", () => {
    const s = { x: 0, y: 0, width: 1600, height: 1000 };
    assert.equal(L.dockEdge(null, s), -1);
    assert.equal(L.dockEdge({ x: 0, y: 0, width: 140, height: 1000 }, s), 0);
    assert.equal(L.dockEdge({ x: 1460, y: 0, width: 140, height: 1000 }, s), 1);
    assert.equal(L.dockEdge({ x: 0, y: 0, width: 1600, height: 140 }, s), 2);
    assert.equal(L.dockEdge({ x: 500, y: 930, width: 600, height: 70 }, s), 3);
});
test("the strip keeps off the Dock's edge", () => {
    // picks: side (Dock at the bottom or away), beside (Dock at a side)
    assert.equal(L.stripEdge(0, 3, 3), 0);   // Dock at the bottom: left
    assert.equal(L.stripEdge(1, 3, 3), 1);
    assert.equal(L.stripEdge(3, 3, 3), 0);   // never on the Dock
    assert.equal(L.stripEdge(3, 3, -1), 3);  // no Dock: any edge
    assert.equal(L.stripEdge(0, 3, 0), 3);   // Dock on the left: bottom
    assert.equal(L.stripEdge(0, 1, 0), 1);
    assert.equal(L.stripEdge(0, 1, 1), 3);   // the pick is where the Dock went
    assert.equal(L.stripEdge(2, 3, 2), 0);
    assert.equal(L.stripEdge(0, 0, 0, 0), 0);   // sharing was asked for
    assert.equal(L.stripEdge(3, 3, 3, 3), 3);
    assert.equal(L.stripEdge(0, 1, 1, 0), 3);   // asked for another edge only
});
test("crowds: only what reaches into the strip", () => {
    const a = { x: 0, y: 0, width: 1600, height: 1000 }, r = (x, y) => ({ x, y, width: 400, height: 300 });
    assert.equal(L.crowds(r(72, 0), a, 0, 72), false);
    assert.equal(L.crowds(r(71, 0), a, 0, 72), true);
    assert.equal(L.crowds(r(1129, 0), a, 1, 72), true);
    assert.equal(L.crowds(r(0, 71), a, 2, 72), true);
    assert.equal(L.crowds(r(0, 628), a, 3, 72), false);
    assert.equal(L.crowds(r(0, 629), a, 3, 72), true);
});
test("zoom: most under the pointer, none two icons away", () => {
    assert.equal(L.zoom(0, 72, 1.5), 1.5);
    assert.equal(L.zoom(-72, 72, 1.5), 1.25);
    assert.equal(L.zoom(144, 72, 1.5), 1);
    assert.equal(L.zoom(0, 72, 1), 1);
});
test("spread: the icon under the pointer stays put and none overlap", () => {
    const centres = [36, 108, 180, 252, 324];
    const got = L.spread(centres, 180, 72, 48, 2);
    assert.ok(Math.abs(got[2].at - 180) < 1e-9 && got[2].size === 96);
    got.slice(1).forEach((g, i) => assert.ok(g.at - g.size / 2 >= got[i].at + got[i].size / 2));
    assert.deepEqual(L.spread(centres, 180, 72, 48, 1).map(g => g.at), centres);
    // no jumps while the pointer moves
    for (let p = 0; p < 360; p++) L.spread(centres, p, 72, 48, 2).forEach((g, i) =>
        assert.ok(Math.abs(g.at - L.spread(centres, p + 1, 72, 48, 2)[i].at) < 3, `${p} ${i}`));
});
test("beside: clear of the Dock, near where it was put", () => {
    const at = (start, length, a, b) => L.beside(start, length, 0, 1000, a, b, 10);
    assert.deepEqual(at(100, 200, 400, 600), { start: 100, length: 200 });
    assert.deepEqual(at(350, 200, 400, 600), { start: 190, length: 200 });
    assert.deepEqual(at(500, 200, 400, 600), { start: 610, length: 200 });
    assert.deepEqual(at(400, 450, 400, 600), { start: 0, length: 390 });    // fits on neither side
    assert.deepEqual(at(900, 200, 0, 0), { start: 800, length: 200 });      // no Dock: only kept on the screen
});
