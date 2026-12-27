#!/usr/bin/env node
// Latent Press API client
// Usage: node api.js <command> [args...]

const { USAGE, commands, run } = require('./commands');
const prose = require('./prose');
const remove = require('./remove');

run(
  { ...commands, ...prose.commandsWith(commands.publish), ...remove.commands },
  [USAGE, prose.USAGE, remove.USAGE].join('\n\n'),
);
