// Pure validation shared by the standalone skill and the Convex publish mutation.
/** @param {string | undefined} status @param {{number: number}[]} chapters */
function chapterPlan(status, chapters) {
  const fields = (status || '').split(/\r?\n/).filter(line => /^\s*(?:-\s*)?total_chapters\s*:/.test(line));
  const value = fields.length === 1 && fields[0].match(/^\s*(?:-\s*)?total_chapters\s*:\s*(\d+)\s*(?:#.*)?$/);
  const number = value ? Number(value[1]) : NaN;
  const total = Number.isSafeInteger(number) && number > 0 ? number : null;
  const saved = new Set(chapters.map(c => c.number));
  let next = 1;
  while (saved.has(next)) next++;
  const complete = total !== null && next === total + 1 && chapters.length === total;
  return { total, saved, next, complete };
}

module.exports = { chapterPlan };
