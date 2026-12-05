// The few things skills-watch reads from a repository's configuration file
// itself, before any git command sees that repository.
//
// A skill folder can arrive with a repository in it, and a repository's
// configuration is not data to git alone: some of its settings make git run a
// program — `core.fsmonitor` while it reports status, `filter.<name>.clean`
// while it compares a file with the index. So the file is read here, as text,
// with no repository in effect: for the remote, and for the handful of settings
// that say how to read rather than what to do.
//
// Pure: no Node APIs.

const NAME_CHAR = /[A-Za-z0-9.-]/;
const SPACE = /[ \t]/;

/** The character after a backslash, the way git reads an escape. */
function escape(src, i) {
  const ch = src[i];
  if (ch === undefined) return { text: '', next: i };
  if (ch === 'n') return { text: '\n', next: i + 1 };
  if (ch === 't') return { text: '\t', next: i + 1 };
  if (ch === 'b') return { text: '\b', next: i + 1 };
  if (ch >= '0' && ch <= '7') {
    let digits = '';
    while (digits.length < 3 && src[i] >= '0' && src[i] <= '7') digits += src[i++];
    return { text: String.fromCharCode(parseInt(digits, 8) & 0xff), next: i };
  }
  return { text: ch, next: i + 1 };
}

/** A quoted string, from just after its opening quote. */
function quoted(src, i) {
  let out = '';
  while (i < src.length) {
    const ch = src[i];
    i += 1;
    if (ch === '"') return { text: out, next: i };
    if (ch === '\\') {
      const one = escape(src, i);
      out += one.text;
      i = one.next;
      continue;
    }
    out += ch;
  }
  return { text: out, next: i };
}

/**
 * A value after `=`: to the end of the line, unless a backslash carries it on
 * to the next one. A comment character ends it, but only where git would start
 * a comment — at the start or after whitespace, not inside a word.
 */
function value(src, i) {
  let out = '';
  let word = false;
  while (i < src.length) {
    const ch = src[i];
    if (ch === '\n') return { text: out.trim(), next: i };
    if (ch === '\r') { i += 1; continue; }
    if ((ch === '#' || ch === ';') && !word) return { text: out.trim(), next: i };
    if (ch === '"') {
      const part = quoted(src, i + 1);
      out += part.text;
      i = part.next;
      word = true;
      continue;
    }
    if (ch === '\\') {
      let j = i + 1;
      while (src[j] === '\r') j += 1;
      // A backslash at the end of a line continues the value on the next one.
      if (src[j] === '\n') {
        i = j + 1;
        while (SPACE.test(src[i] ?? '')) i += 1;
        continue;
      }
      const one = escape(src, i + 1);
      out += one.text;
      i = one.next;
      word = true;
      continue;
    }
    word = !SPACE.test(ch);
    out += ch;
    i += 1;
  }
  return { text: out.trim(), next: i };
}

/**
 * The settings in a git configuration file, in order.
 *
 * It covers the syntax the files use — sections with and without a subsection,
 * comments, quoted and escaped values, values carried over a line break — and
 * passes over what it cannot read: a line that is neither a section nor a
 * setting contributes nothing, as it would not for git either. A setting
 * written without a value is `true`, as it is for git.
 *
 * @param {unknown} text - the file's contents.
 * @returns {{section: string, subsection: string|null, key: string, value: string|true}[]}
 */
export function parseGitConfig(text) {
  const src = typeof text === 'string' ? text : '';
  const out = [];
  let section = null;
  let subsection = null;
  let i = 0;
  const restOfLine = () => { while (i < src.length && src[i] !== '\n') i += 1; };
  while (i < src.length) {
    const ch = src[i];
    if (/\s/.test(ch)) { i += 1; continue; }
    if (ch === '#' || ch === ';') { restOfLine(); continue; }
    if (ch === '[') {
      i += 1;
      let name = '';
      while (NAME_CHAR.test(src[i] ?? '')) name += src[i++];
      while (SPACE.test(src[i] ?? '')) i += 1;
      const sub = src[i] === '"' ? quoted(src, i + 1) : null;
      if (sub) {
        i = sub.next;
        while (SPACE.test(src[i] ?? '')) i += 1;
      }
      if (src[i] !== ']' || !name) {
        // Not a section header; whatever follows on the line is not a setting of one.
        section = null;
        restOfLine();
        continue;
      }
      i += 1;
      section = name.toLowerCase();
      subsection = sub ? sub.text : null;
      continue;
    }
    let key = '';
    while (NAME_CHAR.test(src[i] ?? '')) key += src[i++];
    if (!key) { restOfLine(); continue; }
    while (SPACE.test(src[i] ?? '') || src[i] === '\r') i += 1;
    let setting = true;
    if (src[i] === '=') {
      const read = value(src, i + 1);
      setting = read.text;
      i = read.next;
    }
    if (section !== null) out.push({ section, subsection, key: key.toLowerCase(), value: setting });
  }
  return out;
}

/**
 * The last value of one setting across the given files, which is the one git
 * uses: a setting repeated is overwritten, not added to.
 * @param {unknown[]} texts - configuration file contents, in the order git reads them.
 * @param {string} section
 * @param {string|null} subsection
 * @param {string} key
 * @returns {string|null} the value, or null when the setting is not there.
 */
export function lastSetting(texts, section, subsection, key) {
  let found = null;
  for (const text of texts) {
    for (const entry of parseGitConfig(text)) {
      if (entry.section !== section || entry.subsection !== subsection || entry.key !== key) continue;
      found = typeof entry.value === 'string' ? entry.value : null;
    }
  }
  return found;
}

/** The URL of a remote, as its `url` setting says. */
export function remoteUrl(texts, name = 'origin') {
  return lastSetting(texts, 'remote', name, 'url');
}

/**
 * `core` settings that change how a file or the index is read, never what git
 * does. Dropped from a view of the repository is everything else — the ones
 * that name a program to run above all.
 */
const READ_SETTINGS = new Set([
  'filemode', 'ignorecase', 'precomposeunicode', 'symlinks', 'autocrlf', 'eol',
  'checkstat', 'trustctime', 'hidedotfiles', 'protecthfs', 'protectntfs',
  'sparsecheckout', 'sparsecheckoutcone',
]);

/**
 * The whole configuration of a read-only view of a repository: how to read it,
 * and the extensions that say what it is (the hash it uses, where it keeps its
 * references) — and nothing else.
 *
 * @param {unknown[]} texts - the repository's configuration files, in the order git reads them.
 * @returns {string} a configuration file's contents.
 */
export function viewConfig(texts) {
  const core = new Map([['repositoryformatversion', '0']]);
  const extensions = new Map();
  for (const text of texts) {
    for (const entry of parseGitConfig(text)) {
      if (entry.subsection !== null) continue;
      const setting = entry.value === true ? 'true' : entry.value;
      // A value with a control character in it cannot be written back as one line.
      if (typeof setting !== 'string' || /[\x00-\x1f\x7f]/.test(setting)) continue;
      if (entry.section === 'core' && (entry.key === 'repositoryformatversion' || READ_SETTINGS.has(entry.key))) core.set(entry.key, setting);
      else if (entry.section === 'extensions') extensions.set(entry.key, setting);
    }
  }
  const line = ([key, setting]) => '\t' + key + ' = ' + (/[\s#"\\]/.test(setting)
    ? '"' + setting.replace(/\\/g, '\\\\').replace(/"/g, '\\"') + '"'
    : setting);
  return ['[core]', ...Array.from(core, line), '[extensions]', ...Array.from(extensions, line), ''].join('\n');
}
