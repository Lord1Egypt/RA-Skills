'use strict';
/**
 * Shield commands over adb (they require shield_ip). Each handler takes (args, config) and
 * prints JSON. `reboot` and `restart-plex` change the device's state.
 */
const { adb, adbShell, adbConnect, adbDiagnostics } = require('./adb');

// Connect first; on failure print the reason and exit 1.
function requireConnection() {
  const conn = adbConnect();
  if (!conn.connected) {
    console.log(JSON.stringify({ error: 'ADB not connected', message: conn.message }));
    process.exit(1);
  }
}

async function connect() {
  const result = adbConnect();
  console.log(JSON.stringify(result, null, 2));
}

async function adbHealth() {
  requireConnection();
  console.log(JSON.stringify(adbDiagnostics(), null, 2));
}

async function reboot() {
  requireConnection();
  console.log(JSON.stringify({ status: 'rebooting' }));
  adb(['reboot']);
}

async function restartPlex() {
  requireConnection();
  adbShell('am force-stop com.plexapp.mediaserver.smb');
  console.log(JSON.stringify({ status: 'plex_stopped' }));
  // Give it a moment, then start
  await new Promise(r => setTimeout(r, 2000));
  adbShell('am start -n com.plexapp.mediaserver.smb/.MainActivity');
  console.log(JSON.stringify({ status: 'plex_restarted' }));
}

module.exports = {
  'connect': connect,
  'adb-health': adbHealth,
  'reboot': reboot,
  'restart-plex': restartPlex
};
