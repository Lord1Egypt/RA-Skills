// Argument parsing, shared by the command line scripts.

const BARE_FLAGS = new Set(['--publish']);

function parseArgs(args) {
  const result = {};
  for (let i = 0; i < args.length; i++) {
    if (BARE_FLAGS.has(args[i])) continue;
    if (args[i].startsWith('--') && i + 1 < args.length) result[args[i].slice(2)] = args[++i];
  }
  return result;
}

function positionalArgs(args) {
  const result = [];
  for (let i = 0; i < args.length; i++) {
    if (BARE_FLAGS.has(args[i])) continue;
    if (args[i].startsWith('--')) { i++; continue; }
    result.push(args[i]);
  }
  return result;
}

module.exports = { parseArgs, positionalArgs };
