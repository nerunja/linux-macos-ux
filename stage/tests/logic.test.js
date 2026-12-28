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
