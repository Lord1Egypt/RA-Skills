/* 3deck space pack: item "thing", for what the catalog does not have (an analyser, a scanner, a kiosk, a tank), put together
 * from a body and parts by kit.compose (kit-compose.js; references/compose.md). It stands against the back wall, or in front
 * of the wall items with slot: "front". Points: name, name.<part> for each named part (or the only part of its kind), name.plate.
 * build.mjs bundles it only into a space that has a thing.
 */
(window.D3SPACE_PACKS = window.D3SPACE_PACKS || []).push({
  items: function (x) {
    var W = x.W, D = x.D, B = x.B, H = x.H;
    x.SLOT.thing = function (it) { return it.slot === 'front' ? 'front' : 'side'; };
    // a thing with no colour of its own takes the room's (F.thing: dark steel in a machine room, white in a clinic)
    var spec = function (o) { return { label: o.name, body: o.body, w: o.w, h: o.h, d: o.d, color: o.color || x.F.thing, parts: o.parts, plate: o.plate, shelves: o.shelves }; };
    // its footprint with every part that stands out, worked out once per item
    var bounds = function (o) {
      if (o._bb) return o._bb;
      var bb = new x.THREE.Box3(), tb = new x.THREE.Box3();
      x.kit.parts('thing', spec(o)).forEach(function (p) {
        if (!p.geometry.boundingBox) p.geometry.computeBoundingBox();
        bb.union(tb.copy(p.geometry.boundingBox).applyMatrix4(p.matrix));
      });
      return (o._bb = bb);
    };
    W.thing = function (o) { var b = bounds(o); return b.max.x - b.min.x + 0.3; };
    D.thing = function (o) { var b = bounds(o); return b.max.z - b.min.z + 0.3; };
    B.thing = function (o) {
      var b = bounds(o), front = o.slot === 'front', cx = -(b.min.x + b.max.x) / 2, cz = front ? -(b.min.z + b.max.z) / 2 : 0.15 - b.min.z;
      var g = x.place('thing', spec(o), cx, 0, cz, 0);
      x.kit.compose.points(g).forEach(function (p) { x.pto(p.part ? o.name + '.' + p.part : o.name, g, p.at, p.r); });
      var h = b.max.y, zc = cz + (b.min.z + b.max.z) / 2, wd = b.max.x - b.min.x;
      return { focus: [0, Math.min(h * 0.55, 1.3), zc], r: Math.max(wd, h) * 0.6, lamp: [0, Math.min(H - 0.8, h + 1.4), zc + 1.2] };
    };
  }
});
