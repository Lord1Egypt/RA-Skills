export function haversineKm(a, b) {
  const R = 6371;
  const rad = (d) => (Number(d) * Math.PI) / 180;
  const dLat = rad(b.lat - a.lat), dLng = rad(b.lng - a.lng);
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}

export function routeLengthKm(points) {
  let total = 0;
  for (let i = 1; i < points.length; i++) total += haversineKm(points[i - 1], points[i]);
  return total;
}

export function nearestOrder(points, keepFirst = true) {
  if (points.length < 3) return points.slice();
  const first = keepFirst ? 0 : points.reduce((best, p, i) => i === 0 || haversineKm(points[0], p) < haversineKm(points[0], points[best]) ? i : best, 0);
  const rest = points.filter((_, i) => i !== first);
  const out = [points[first]];
  while (rest.length) {
    const cur = out[out.length - 1];
    let best = 0;
    for (let i = 1; i < rest.length; i++) if (haversineKm(cur, rest[i]) < haversineKm(cur, rest[best])) best = i;
    out.push(rest.splice(best, 1)[0]);
  }
  return out;
}

export function addRouteMaps(at, items, points, mode, coordOf, label = "route") {
  const push = (key, item) => { at[key] = items.length; items.push({ label: key, ...item }); };
  const via = points.slice(1, -1).map((p) => coordOf(p));
  push(label, {
    form: "dir",
    from: coordOf(points[0]),
    to: coordOf(points[points.length - 1]),
    type: mode,
    zoom: 13,
    ...(mode === "car" && via.length ? { via: via.join(";") } : {}),
  });
  for (let i = 1; i < points.length; i++) {
    push(`${label}${i}`, { form: "dir", from: coordOf(points[i - 1]), to: coordOf(points[i]), type: mode, zoom: 14 });
  }
  return at;
}

export function routeOverviewLabel(points) {
  return `起终点直达总览：${points[0].title || points[0].name} → ${points[points.length - 1].title || points[points.length - 1].name}`;
}
