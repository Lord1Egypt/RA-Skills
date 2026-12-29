/** Markers carry translated labels and inline emphasis; destinations and styles remain in the document. */
export function createLinkMarkup() {
  const marker = (id, closing = false) => `[[${closing ? '/' : ''}mearl-link:${id}]]`;
  const styleMarker = (id, closing = false) => `[[${closing ? '/' : ''}mearl-style:${id}]]`;
  const stripStyleMarkers = value => String(value || '').replace(/\[\[\/?mearl-style:\d+\]\]/g, '');
  const validateRanges = (list, textLength, label) => {
    const seen = new Set();
    let offset = 0;
    if (list !== undefined && (!Array.isArray(list) || list.length > 64)) throw new Error(`Invalid translation ${label}`);
    for (const entry of list ?? []) {
      if (!entry || !Number.isSafeInteger(entry.id) || entry.id < 0 || entry.id >= 64 || seen.has(entry.id) || !Number.isSafeInteger(entry.start) || !Number.isSafeInteger(entry.end) || entry.start < offset || entry.end <= entry.start || entry.end > textLength) throw new Error(`Invalid translation ${label} range`);
      seen.add(entry.id); offset = entry.end;
    }
  };
  const source = item => {
    validateRanges(item.links, item.text.length, 'links');
    validateRanges(item.styles, item.text.length, 'styles');
    const combined = [
      ...(item.links ?? []).map(link => ({ ...link, kind: 'link' })),
      ...(item.styles ?? []).map(style => ({ ...style, kind: 'style' })),
    ].sort((a, b) => a.start - b.start || a.end - b.end);
    const segments = []; let offset = 0;
    for (const entry of combined) {
      if (entry.start < offset || !item.text.slice(entry.start, entry.end).trim()) throw new Error(`Invalid translation ${entry.kind === 'link' ? 'link' : 'style'} range`);
      if (entry.start > offset) segments.push({ text: item.text.slice(offset, entry.start) });
      segments.push(entry.kind === 'link' ? { text: item.text.slice(entry.start, entry.end), id: entry.id } : { text: item.text.slice(entry.start, entry.end), styleId: entry.id });
      offset = entry.end;
    }
    if (offset < item.text.length) segments.push({ text: item.text.slice(offset) });
    return segments;
  };
  const encode = item => source(item).map(segment =>
    segment.id !== undefined
      ? marker(segment.id) + segment.text + marker(segment.id, true)
      : segment.styleId !== undefined
        ? styleMarker(segment.styleId) + segment.text + styleMarker(segment.styleId, true)
        : segment.text,
  ).join('');
  const decodeStyles = (value, expectedStyles) => {
    if (!expectedStyles?.size) {
      const cleaned = stripStyleMarkers(value);
      return cleaned ? [{ text: cleaned }] : [];
    }
    const tokens = /\[\[(\/?)mearl-style:(\d+)\]\]/g;
    const segments = [];
    let offset = 0, active;
    for (const token of value.matchAll(tokens)) {
      const id = Number(token[2]);
      if (!expectedStyles.has(id)) return [{ text: stripStyleMarkers(value) }];
      if (!token[1]) {
        if (active !== undefined) return [{ text: stripStyleMarkers(value) }];
        if (token.index > offset) segments.push({ text: value.slice(offset, token.index) });
        active = id;
      } else {
        if (active !== id || !value.slice(offset, token.index).trim()) return [{ text: stripStyleMarkers(value) }];
        segments.push({ styleId: id, text: value.slice(offset, token.index) });
        active = undefined;
      }
      offset = token.index + token[0].length;
    }
    if (active !== undefined) return [{ text: stripStyleMarkers(value) }];
    if (offset < value.length) segments.push({ text: value.slice(offset) });
    return segments;
  };
  const decode = (value, links, styles) => {
    const expectedStyles = styles?.length ? new Set(styles.map(style => style.id)) : null;
    if (!links?.length) return decodeStyles(value, expectedStyles);
    const expected = new Set(links.map(link => link.id)), seen = new Set(), segments = [];
    const tokens = /\[\[(\/?)mearl-link:(\d+)\]\]/g;
    let offset = 0, active;
    for (const token of value.matchAll(tokens)) {
      const id = Number(token[2]);
      if (!expected.has(id)) return null;
      if (!token[1]) {
        if (active !== undefined || seen.has(id)) return null;
        if (token.index > offset) segments.push(...decodeStyles(value.slice(offset, token.index), expectedStyles));
        active = id;
      } else {
        const inner = stripStyleMarkers(value.slice(offset, token.index));
        if (active !== id || !inner.trim()) return null;
        segments.push({ id, text: inner }); seen.add(id); active = undefined;
      }
      offset = token.index + token[0].length;
    }
    if (active !== undefined || seen.size !== expected.size) return null;
    if (offset < value.length) segments.push(...decodeStyles(value.slice(offset), expectedStyles));
    return segments;
  };
  return { source, encode, decode, marker, styleMarker, stripStyleMarkers };
}
