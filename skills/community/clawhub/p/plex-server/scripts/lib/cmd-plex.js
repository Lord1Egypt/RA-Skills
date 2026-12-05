'use strict';
/**
 * Plex Media Server commands that need no adb (except `health`, which adds device diagnostics
 * only when a Shield is configured). Each handler takes (args, config) and prints JSON.
 */
const { plexApi } = require('./plex-http');
const { adbConnect, adbDiagnostics } = require('./adb');

async function health(args, config) {
  const output = {};

  // ADB health, only when a Shield is configured: without shield_ip, health is Plex-only and
  // runs no adb at all (it used to try `adb connect null:5555`).
  const conn = config.shield_ip ? adbConnect() : { connected: false, message: 'ADB not configured (no shield_ip)' };
  output.adb_connected = conn.connected;
  output.adb_message = conn.message;

  if (conn.connected) Object.assign(output, adbDiagnostics());

  // Plex health
  const plexStatus = await plexApi('/');
  try {
    const status = JSON.parse(plexStatus.stdout);
    output.plex = {
      friendlyName: status.MediaContainer?.friendlyName,
      version: status.MediaContainer?.version,
      platform: status.MediaContainer?.platform,
      size: status.MediaContainer?.size
    };
  } catch (_) {
    output.plex = { error: 'Could not reach Plex', raw: plexStatus.stdout?.slice(0, 200) };
  }

  // Plex sessions
  const sessions = await plexApi('/status/sessions');
  try {
    const sess = JSON.parse(sessions.stdout);
    output.active_sessions = (sess.MediaContainer?.Metadata || []).map(s => ({
      title: s.title,
      type: s.type,
      user: s.User?.title,
      player: s.Player?.title,
      state: s.Player?.state,
      progress: s.viewOffset ? `${Math.round(s.viewOffset / 60000)}min / ${Math.round(s.duration / 60000)}min` : 'N/A'
    }));
  } catch (_) {
    output.active_sessions = [];
  }

  console.log(JSON.stringify(output, null, 2));
}

async function plexStatus() {
  const result = await plexApi('/');
  try {
    const status = JSON.parse(result.stdout);
    console.log(JSON.stringify({
      friendlyName: status.MediaContainer?.friendlyName,
      version: status.MediaContainer?.version,
      platform: status.MediaContainer?.platform,
      machineIdentifier: status.MediaContainer?.machineIdentifier,
      size: status.MediaContainer?.size
    }, null, 2));
  } catch (_) {
    console.log(JSON.stringify({ error: 'Could not parse Plex response', raw: result.stdout?.slice(0, 300) }));
  }
}

async function sessions() {
  const result = await plexApi('/status/sessions');
  try {
    const data = JSON.parse(result.stdout);
    const list = (data.MediaContainer?.Metadata || []).map(s => ({
      title: s.title,
      grandparentTitle: s.grandparentTitle || null,
      type: s.type,
      user: s.User?.title,
      player: s.Player?.title,
      device: s.Player?.device,
      state: s.Player?.state,
      progress: s.viewOffset ? `${Math.round(s.viewOffset / 60000)}min / ${Math.round(s.duration / 60000)}min` : 'N/A',
      transcoding: s.TranscodeSession ? {
        videoDecision: s.TranscodeSession?.videoDecision,
        audioDecision: s.TranscodeSession?.audioDecision
      } : null
    }));
    console.log(JSON.stringify({ count: list.length, sessions: list }, null, 2));
  } catch (_) {
    console.log(JSON.stringify({ count: 0, sessions: [] }));
  }
}

async function libraries() {
  const result = await plexApi('/library/sections');
  try {
    const data = JSON.parse(result.stdout);
    const libs = (data.MediaContainer?.Directory || []).map(d => ({
      key: d.key,
      title: d.title,
      type: d.type,
      path: d.Location?.map(l => l.path)
    }));
    console.log(JSON.stringify(libs, null, 2));
  } catch (_) {
    console.log(JSON.stringify({ error: 'Could not fetch libraries' }));
  }
}

async function scan(args) {
  const sectionId = args[0];
  if (!sectionId) {
    console.error('Usage: scan <section_id>');
    process.exit(1);
  }
  // The section id goes into the request path: digits only.
  if (!/^\d{1,9}$/.test(sectionId)) {
    console.error('Error: section_id must be a number (see: libraries).');
    process.exit(1);
  }
  const result = await plexApi(`/library/sections/${sectionId}/refresh`, 'PUT');
  console.log(JSON.stringify({ status: 'scan_started', section_id: sectionId, response: result.status }));
}

async function recentlyAdded() {
  const result = await plexApi('/library/recentlyAdded');
  try {
    const data = JSON.parse(result.stdout);
    const items = (data.MediaContainer?.Metadata || []).slice(0, 20).map(r => ({
      title: r.title,
      type: r.type,
      year: r.year,
      addedAt: new Date(r.addedAt * 1000).toISOString().split('T')[0],
      libraryTitle: r.librarySectionTitle
    }));
    console.log(JSON.stringify({ count: items.length, items }, null, 2));
  } catch (_) {
    console.log(JSON.stringify({ count: 0, items: [] }));
  }
}

async function updaterStatus() {
  const result = await plexApi('/updater/status');
  console.log(result.stdout || JSON.stringify({ status: 'no_update_info' }));
}

module.exports = {
  'health': health,
  'plex-status': plexStatus,
  'sessions': sessions,
  'libraries': libraries,
  'scan': scan,
  'recently-added': recentlyAdded,
  'updater-status': updaterStatus
};
