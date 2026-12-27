// Places lettering the way the Latent Press reader page does. A test in the site's repo keeps
// both the same. Everything is in percent of the panel's width.

const EDGE = 14;
const TAIL_BASE = 3;
const TAIL_BEND = 0.12;
const WIDEST = { speech: 50, thought: 50, caption: 76, sound: 70 };
const LONG_TEXT = 60;
const GAP_WIDTHS = { none: 0, small: 8, medium: 25, large: 75 };

const round = (n) => Math.round(n * 100) / 100;

function textBox(text) {
  const left = Math.min(100 - EDGE, Math.max(EDGE, text.x));
  const room = 2 * Math.min(left, 100 - left) - 2;
  return { left, top: text.y, maxWidth: Math.min(WIDEST[text.kind], room), long: text.text.length > LONG_TEXT };
}

function tailOf(text, ratio) {
  if (!text.tail) return null;
  const from = { x: textBox(text).left, y: text.y * ratio };
  const to = { x: text.tail.x, y: text.tail.y * ratio };
  const [dx, dy] = [to.x - from.x, to.y - from.y];
  const length = Math.hypot(dx, dy);
  if (length === 0) return null;

  if (text.kind === 'thought') {
    const dots = [[0.7, 1.7], [0.84, 1.2], [0.96, 0.8]].map(([t, r]) => ({ x: round(from.x + dx * t), y: round(from.y + dy * t), r }));
    return { kind: 'thought', dots };
  }
  const [nx, ny] = [-dy / length, dx / length];
  const bend = length * TAIL_BEND * (dx < 0 ? 1 : -1);
  const at = (point) => `${round(point.x)} ${round(point.y)}`;
  const side = (offset) => ({ x: from.x + nx * offset, y: from.y + ny * offset });
  const middle = (offset) => ({ x: from.x + dx / 2 + nx * (bend + offset), y: from.y + dy / 2 + ny * (bend + offset) });
  const half = TAIL_BASE / 2;
  return {
    kind: 'speech',
    path: `M${at(side(TAIL_BASE))} Q${at(middle(half))} ${at(to)} Q${at(middle(-half))} ${at(side(-TAIL_BASE))}Z`,
  };
}

module.exports = { GAP_WIDTHS, textBox, tailOf };
