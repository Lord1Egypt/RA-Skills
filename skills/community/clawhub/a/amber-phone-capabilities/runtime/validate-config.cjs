const path = require('node:path');
try {
  const cfg = require('./secrets.cjs').loadConfig(__dirname);
  const names = ['TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN', 'TWILIO_CALLER_ID', 'OPENAI_API_KEY', 'OPENAI_PROJECT_ID', 'OPENAI_WEBHOOK_SECRET', 'PUBLIC_BASE_URL'];
  let missing = false;
  for (const name of names) {
    if (!cfg[name]) { console.log(`Missing: ${name}`); missing = true; }
    else console.log(`Configured: ${name}`);
  }
  require('./bridge-credential.cjs').resolveBridgeCredential(__dirname);
  if (missing) process.exitCode = 1;
} catch { console.error('Amber credential validation failed. Verify configuration and unlock/authenticate the vault. No plaintext fallback was used.'); process.exitCode = 1; }
