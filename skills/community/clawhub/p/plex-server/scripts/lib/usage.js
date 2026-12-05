'use strict';
// Usage text, printed on stderr when the CLI is run without a command.

function printUsage() {
  console.error('Usage: node shield-cli.js <command> [args]');
  console.error('\nThe Plex token comes from PLEX_TOKEN, a hidden prompt (run in a terminal), or --token-stdin.');
  console.error('It is never passed as an argument.');
  console.error('\nPlex Commands (no ADB needed):');
  console.error('  discover [--token-stdin]                         - List all Plex servers on account');
  console.error('  setup [--server N] [--shield-ip IP] [--allow-http] [--token-stdin]');
  console.error('                                                   - Auto-discover + configure (default: first server)');
  console.error('  configure --shield-ip IP [--plex-url URL] [--token-stdin]');
  console.error('                                                   - Manual config (skip auto-discovery)');
  console.error('  plex-status                                      - Plex server version + platform');
  console.error('  search <query>                                   - Search with full metadata');
  console.error('  format [--lang it|en]                            - Format search JSON → readable text (default it)');
  console.error('  sessions                                         - Active streams');
  console.error('  libraries                                        - Library sections with IDs');
  console.error('  scan <section_id>                                - Refresh a library');
  console.error('  recently-added                                   - Last 20 additions');
  console.error('  updater-status                                   - Check for Plex updates');
  console.error('  health                                           - Plex status + sessions (+ ADB if configured)');
  console.error('\nShield ADB Commands (require shield_ip):');
  console.error('  connect                                          - ADB connect');
  console.error('  adb-health                                       - Device health (uptime, mem, disk)');
  console.error('  reboot                                           - Reboot Shield');
  console.error('  restart-plex                                     - Force stop + start Plex app');
}

module.exports = { printUsage };
