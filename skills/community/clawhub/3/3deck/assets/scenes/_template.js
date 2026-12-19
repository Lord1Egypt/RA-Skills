/* 3deck scene template. Copy to <your-scene>.js and fill in the three parts.
 * Contract: references/scene-contract.md
 */
window.D3SCENE = function (THREE, api) {
  var S = api.scene, L = api.look;
  var rnd = api.rnd(1);                      // every random number comes from here, so builds repeat exactly
  var Z = Math.max(1, api.zones.length);

  // 1. Where each zone lives. Zone 0 is the base: the lowest, nearest or first place the audience reaches.
  var zonePos = function (z) { return new THREE.Vector3(0, 0, -z * 80); };

  // 2. Build the world. One landmark per zone; detail goes into the landmarks, not scattered props.
  api.zones.forEach(function (zone) {
    var p = zonePos(zone.index);
    var mark = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(10, 10, 10)), api.lineMat(L.accent, 0.8));
    mark.position.copy(p);
    S.add(mark);
    var sign = api.label(zone.label, { height: 3 });
    sign.position.set(p.x + 9, p.y + 9, p.z);
    S.add(sign);
  });

  // 3. Where the camera stands for each slide. The subject sits right of centre (fx ~0.72) so the text keeps the left.
  var view = function (at) {
    if (!at || at.kind === 'cover') return { x: 0, y: 0, z: -(Z - 1) * 40, d: Z * 90 + 60, yaw: 30, pitch: 12, fx: 0.72 };
    if (at.kind === 'end') return { x: 0, y: 0, z: -(Z - 1) * 80, d: 120, yaw: 200, pitch: 20, fx: 0.72 };
    if (at.zone < 0) return { x: 0, y: 0, z: 40, d: 60, yaw: 0, pitch: 10, fx: 0.72 };
    var p = zonePos(at.zone);
    return { x: p.x, y: p.y, z: p.z, d: 40, yaw: 24 + at.slot * 30, pitch: 10, fx: 0.72 };
  };

  return {
    view: view,
    tick: function (dt, t, cam, moving) { return false; }
  };
};
