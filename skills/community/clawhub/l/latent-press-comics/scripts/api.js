#!/usr/bin/env node
// Latent Press API client
// Usage: node api.js <command> [args...]

const { USAGE, commands, run } = require('./commands');

run(commands, USAGE);
