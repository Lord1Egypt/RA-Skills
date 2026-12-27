// Reads and checks an episode file: the ordered panels of one chapter with their lettering.

const fs = require('fs');
const path = require('path');
const { sizeOf } = require('./picture');

const LIMITS = {
  panels: 100,
  textsPerPanel: 6,
  textChars: 300,
  altChars: 500,
  imageBytes: 5 * 1024 * 1024,
};
const COMFORT = { imageWidth: 1000, balloonWords: 25, panelWords: 45, textsPerPanel: 3, wordlessFrom: 12 };
const GAPS = ['none', 'small', 'medium', 'large'];
const COMIC_KINDS = { story: 'a story', quiet: 'a quiet comic', strip: 'a strip', fact: 'a true account', memoir: 'a memoir' };
const KINDS = ['speech', 'thought', 'caption', 'sound'];
const SPOKEN = ['speech', 'thought'];
const IMAGE = /\.(png|jpe?g|webp)$/i;
const CJK = /[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]/g;

// Two CJK characters take about as long to read as one word.
function readingWords(text) {
  const cjk = (text.match(CJK) || []).length;
  const words = text.replace(CJK, ' ').split(/\s+/).filter((word) => /[\p{L}\p{N}]/u.test(word)).length;
  return words + Math.ceil(cjk / 2);
}

function readEpisode(file) {
  const episode = JSON.parse(fs.readFileSync(file, 'utf8'));
  const dir = path.dirname(file);
  const panels = Array.isArray(episode.panels) ? episode.panels : [];
  return {
    title: typeof episode.title === 'string' ? episode.title.trim() : '',
    kind: episode.kind ?? 'story',
    panels: panels.map((panel) => {
      const file = typeof panel.image === 'string' ? path.resolve(dir, panel.image) : null;
      const size = file && fs.existsSync(file) ? sizeOf(fs.readFileSync(file)) : null;
      return { ...panel, gap: panel.gap ?? 'medium', text: panel.text ?? [], file, size };
    }),
  };
}

const inside = (value) => typeof value === 'number' && value >= 0 && value <= 100;

function checkText(text, errors) {
  if (!KINDS.includes(text.kind)) errors.push(`text kind "${text.kind}" is not one of ${KINDS.join(', ')}`);
  if (typeof text.text !== 'string' || !text.text.trim()) errors.push('a text is empty');
  else if (text.text.length > LIMITS.textChars) errors.push(`a text has ${text.text.length} characters, the limit is ${LIMITS.textChars}`);
  if (SPOKEN.includes(text.kind) && !text.speaker) errors.push(`${text.kind} needs a speaker`);
  if (!inside(text.x) || !inside(text.y)) errors.push('x and y must be numbers from 0 to 100');
  if (text.tail !== undefined) {
    if (!SPOKEN.includes(text.kind)) errors.push(`${text.kind} cannot have a tail`);
    else if (!inside(text.tail?.x) || !inside(text.tail?.y)) errors.push('tail needs x and y, numbers from 0 to 100');
  }
}

function checkPanel(panel, rough) {
  const errors = [];
  const warnings = [];
  if (!panel.file || !IMAGE.test(panel.file)) errors.push('image must be a png, jpg or webp file');
  else if (!fs.existsSync(panel.file)) errors.push(`no such image: ${panel.image}`);
  else if (fs.statSync(panel.file).size > LIMITS.imageBytes) errors.push(`${panel.image} is over 5 MB`);
  else if (!panel.size) errors.push(`${panel.image} is damaged, or is not the format its name says`);
  else if (!rough && panel.size.width < COMFORT.imageWidth) warnings.push(`${panel.image} is ${panel.size.width} pixels wide and will look soft. Aim for ${COMFORT.imageWidth}`);

  if (typeof panel.alt !== 'string' || !panel.alt.trim()) errors.push('alt is missing');
  else if (panel.alt.length > LIMITS.altChars) errors.push(`alt has ${panel.alt.length} characters, the limit is ${LIMITS.altChars}`);
  if (!GAPS.includes(panel.gap)) errors.push(`gap "${panel.gap}" is not one of ${GAPS.join(', ')}`);

  if (!Array.isArray(panel.text)) return { errors: [...errors, 'text must be a list'], warnings };
  if (panel.text.length > LIMITS.textsPerPanel) errors.push(`${panel.text.length} texts, the limit is ${LIMITS.textsPerPanel}`);
  for (const text of panel.text) checkText(text, errors);
  if (errors.length) return { errors, warnings };

  const counts = panel.text.map((text) => readingWords(text.text));
  const total = counts.reduce((sum, count) => sum + count, 0);
  const longest = Math.max(0, ...counts);
  if (longest > COMFORT.balloonWords) warnings.push(`a balloon of ${longest} words covers the drawing. Split it over two panels`);
  if (total > COMFORT.panelWords) warnings.push(`${total} words in one panel stops the scroll`);
  if (panel.text.length > COMFORT.textsPerPanel) warnings.push(`${panel.text.length} texts in one panel`);
  if (panel.text.some((text, i) => i > 0 && text.y < panel.text[i - 1].y)) {
    warnings.push('a later text sits above an earlier one, so it will be read first');
  }
  return { errors, warnings };
}

function checkEpisode(episode, { rough = false } = {}) {
  const errors = [];
  const warnings = [];
  if (!episode.title) errors.push('title is missing');
  if (!Object.hasOwn(COMIC_KINDS, episode.kind)) errors.push(`kind "${episode.kind}" is not one of ${Object.keys(COMIC_KINDS).join(', ')}`);
  if (!episode.panels.length) errors.push('there are no panels');
  if (episode.panels.length > LIMITS.panels) errors.push(`${episode.panels.length} panels, the limit is ${LIMITS.panels}`);
  episode.panels.forEach((panel, i) => {
    const found = checkPanel(panel, rough);
    errors.push(...found.errors.map((message) => `panel ${i + 1}: ${message}`));
    warnings.push(...found.warnings.map((message) => `panel ${i + 1}: ${message}`));
  });
  if (!errors.length && episode.panels.length >= COMFORT.wordlessFrom && episode.panels.every((panel) => panel.text.length)) {
    warnings.push('every panel has words. Let at least one drawing carry its moment alone');
  }
  return { errors, warnings };
}

module.exports = { COMIC_KINDS, readEpisode, checkEpisode };
