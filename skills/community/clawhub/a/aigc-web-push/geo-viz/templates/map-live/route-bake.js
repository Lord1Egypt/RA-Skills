/**
 * 路线 → 关键帧时间轴（仅生成器；交片运行时不走这里）
 * 浏览器：window.__MAP_LIVE_ROUTE_BAKE__
 */
(function (global) {
  const SKINS = {
    plane: { prefer3d: false, street: false, buildings: false },
    satellite: { prefer3d: false, street: false, buildings: false },
    satellite3d: { prefer3d: true, street: false, buildings: false },
    building3d: { prefer3d: true, street: false, buildings: true },
    street: { prefer3d: true, street: true, buildings: true },
  };

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }
  function normalizeSkin(name) {
    return SKINS[name] ? name : "plane";
  }

  function haversine(a, b) {
    const toRad = Math.PI / 180;
    const dLat = (b[1] - a[1]) * toRad;
    const dLng = (b[0] - a[0]) * toRad;
    const lat1 = a[1] * toRad;
    const lat2 = b[1] * toRad;
    const h =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
    return 6371000 * 2 * Math.asin(Math.sqrt(h));
  }

  function buildDist(path) {
    const dist = [0];
    let total = 0;
    for (let i = 1; i < path.length; i++) {
      total += haversine(path[i - 1], path[i]);
      dist.push(total);
    }
    return { dist, total: total || 1 };
  }

  function pointAt(path, dist, total, t) {
    if (!path.length) return [0, 0];
    if (t <= 0) return path[0];
    if (t >= 1) return path[path.length - 1];
    const target = total * t;
    let i = 1;
    while (i < dist.length && dist[i] < target) i++;
    const a = path[i - 1];
    const b = path[i] || a;
    const seg = dist[i] - dist[i - 1] || 1;
    const u = (target - dist[i - 1]) / seg;
    return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
  }

  function bearing(from, to) {
    const lng1 = (from[0] * Math.PI) / 180;
    const lat1 = (from[1] * Math.PI) / 180;
    const lng2 = (to[0] * Math.PI) / 180;
    const lat2 = (to[1] * Math.PI) / 180;
    const y = Math.sin(lng2 - lng1) * Math.cos(lat2);
    const x =
      Math.cos(lat1) * Math.sin(lat2) -
      Math.sin(lat1) * Math.cos(lat2) * Math.cos(lng2 - lng1);
    return ((Math.atan2(y, x) * 180) / Math.PI + 360) % 360;
  }

  function smoothPath(pts, iterations) {
    let p = Array.isArray(pts) ? pts.slice() : [];
    const n = Math.max(0, Math.min(4, iterations | 0));
    for (let k = 0; k < n; k++) {
      if (p.length < 3) break;
      const out = [p[0]];
      for (let i = 0; i < p.length - 1; i++) {
        const a = p[i];
        const b = p[i + 1];
        out.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25]);
        out.push([a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]);
      }
      out.push(p[p.length - 1]);
      p = out;
    }
    return p;
  }

  function cameraForMode(mode, tInShot) {
    const u = Math.min(1, Math.max(0, tInShot));
    switch (mode) {
      case "overview":
        return { pitch: 0, zoom: 14.3, follow: 0.25 };
      case "approach":
        return { pitch: lerp(10, 38, u), zoom: lerp(15.05, 16.0, u), follow: 0.6 };
      case "street3d":
        return { pitch: lerp(57, 63, u), zoom: 17.55, follow: 1 };
      case "wide":
        return { pitch: lerp(38, 16, u), zoom: lerp(16.35, 15.1, u), follow: 0.45 };
      default:
        return { pitch: 35, zoom: 16, follow: 0.8 };
    }
  }

  function shotAt(shots, t) {
    let acc = 0;
    for (let i = 0; i < shots.length; i++) {
      const w = shots[i].weight;
      if (t <= acc + w || i === shots.length - 1) {
        const local = w > 0 ? (t - acc) / w : 0;
        return {
          index: i,
          mode: shots[i].mode,
          skin: normalizeSkin(shots[i].skin),
          local: Math.min(1, Math.max(0, local)),
        };
      }
      acc += w;
    }
    const last = shots[shots.length - 1];
    return {
      index: shots.length - 1,
      mode: last.mode,
      skin: normalizeSkin(last.skin),
      local: 1,
    };
  }

  function refineCam(cam, skin, mode) {
    const meta = SKINS[normalizeSkin(skin)] || SKINS.plane;
    let pitch = cam.pitch;
    let zoom = cam.zoom;
    let follow = cam.follow;
    if (meta.street) {
      pitch = Math.max(pitch, 60);
      zoom = Math.max(zoom, 17.6);
      follow = 1;
    } else if (meta.buildings && mode === "street3d") {
      pitch = Math.max(pitch, 52);
      zoom = Math.max(zoom, 16.8);
    }
    return { pitch, zoom, follow, skin, mode };
  }

  function blendedCamera(shots, t, edge) {
    const shot = shotAt(shots, t);
    const cam = cameraForMode(shot.mode, shot.local);
    const e = edge || 0.2;
    if (shot.local < e && shot.index > 0) {
      const prev = shots[shot.index - 1];
      const prevCam = cameraForMode(prev.mode, 1);
      const k = Math.min(1, Math.max(0, shot.local / e));
      const skin = shot.local < e * 0.45 ? normalizeSkin(prev.skin) : shot.skin;
      return refineCam(
        {
          pitch: lerp(prevCam.pitch, cam.pitch, k),
          zoom: lerp(prevCam.zoom, cam.zoom, k),
          follow: lerp(prevCam.follow, cam.follow, k),
        },
        skin,
        shot.mode
      );
    }
    if (shot.local > 1 - e && shot.index < shots.length - 1) {
      const next = shots[shot.index + 1];
      const nextCam = cameraForMode(next.mode, 0);
      const k = Math.min(1, Math.max(0, (shot.local - (1 - e)) / e));
      const skin = shot.local > 1 - e * 0.45 ? normalizeSkin(next.skin) : shot.skin;
      return refineCam(
        {
          pitch: lerp(cam.pitch, nextCam.pitch, k),
          zoom: lerp(cam.zoom, nextCam.zoom, k),
          follow: lerp(cam.follow, nextCam.follow, k),
        },
        skin,
        shot.mode
      );
    }
    return refineCam(cam, shot.skin, shot.mode);
  }

  function routeToTimeline(path, shots, durationSec, opts) {
    opts = opts || {};
    const use3D = !!opts.use3D;
    const headingMode = String(opts.headingMode || "auto").toLowerCase();
    const lookAhead = Number(opts.lookAhead) || 0.02;
    const edge = Number(opts.edge) || 0.2;
    const distMeta = buildDist(path);
    const keys = [];
    const n = Math.max(24, Math.min(180, Math.round(durationSec * 2)));
    for (let i = 0; i <= n; i++) {
      const t = (durationSec * i) / n;
      const u = i / n;
      const pos = pointAt(path, distMeta.dist, distMeta.total, u);
      const look = pointAt(
        path,
        distMeta.dist,
        distMeta.total,
        Math.min(1, u + lookAhead)
      );
      const target = blendedCamera(shots, u, edge);
      let rotation = 0;
      if (use3D) {
        const rotFollow = bearing(pos, look) - 90;
        if (headingMode === "follow") rotation = rotFollow;
        else if (headingMode === "north") rotation = 0;
        else if (target.mode === "street3d") rotation = rotFollow;
        else if (target.mode === "approach" && target.follow > 0.85) {
          rotation = rotFollow * 0.35;
        }
      }
      keys.push({
        t: +t.toFixed(3),
        cam: {
          center: pos,
          zoom: target.zoom,
          pitch: use3D ? target.pitch : 0,
          rotation: use3D ? rotation : 0,
        },
        skin: normalizeSkin(target.skin),
      });
    }
    return keys;
  }

  global.__MAP_LIVE_ROUTE_BAKE__ = {
    buildDist: buildDist,
    pointAt: pointAt,
    smoothPath: smoothPath,
    routeToTimeline: routeToTimeline,
  };
})(typeof window !== "undefined" ? window : globalThis);
