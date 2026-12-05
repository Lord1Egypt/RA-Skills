'use strict';
/**
 * adb helpers for the optional Nvidia Shield commands. adb runs only when a command calls one of
 * these functions, never on require, and never with the Plex token in its environment.
 */
const { spawnSync } = require('child_process');
const { envWithout } = require('../secret-input');
const { loadConfig, TOKEN_ENV } = require('./config');

// adb never needs the Plex token, so child processes don't inherit it.
function childEnv() {
  return envWithout([TOKEN_ENV]);
}

function adb(args) {
  const config = loadConfig();
  const target = `${config.shield_ip}:${config.adb_port}`;
  const result = spawnSync('adb', ['-s', target, ...args], {
    encoding: 'utf8',
    timeout: 15000,
    env: childEnv()
  });
  return { stdout: result.stdout?.trim() || '', stderr: result.stderr?.trim() || '', status: result.status };
}

function adbShell(cmd) {
  return adb(['shell', cmd]);
}

function adbConnect() {
  const config = loadConfig();
  const target = `${config.shield_ip}:${config.adb_port}`;
  const result = spawnSync('adb', ['connect', target], { encoding: 'utf8', timeout: 10000, env: childEnv() });
  const out = (result.stdout + result.stderr).trim();
  if (out.includes('connected') || out.includes('already connected')) {
    return { connected: true, message: out };
  }
  return { connected: false, message: out };
}

// Read-only device diagnostics shared by `health` and `adb-health` (same commands, same order).
function adbDiagnostics() {
  return {
    uptime: adbShell('uptime').stdout,
    memory: adbShell('dumpsys meminfo | grep "Used RAM"').stdout,
    disk: adbShell('df -h /data /sdcard 2>/dev/null').stdout,
    plex_process: adbShell('ps -A | grep -i plex').stdout || 'NOT RUNNING',
    battery: adbShell('dumpsys battery | grep -E "level|temperature|status"').stdout
  };
}

module.exports = { adb, adbShell, adbConnect, adbDiagnostics };
