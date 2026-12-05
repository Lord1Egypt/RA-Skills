// Close the Loop inbox watch: the condition gate of an OpenClaw automation.
// On each tick it runs `mail.py new` (no model involved) and wakes the agent
// only when new mail has arrived, listing it in the wake-up message.
//
// Setup (references/wakeups.md) copies this file to ~/Boundary/inbox_trigger.js
// with __MAIL_PY__ replaced by the absolute path of scripts/mail.py, written
// with forward slashes, e.g. C:/Users/name/.openclaw/workspace/skills/close-the-loop/scripts/mail.py

const res = await exec({ command: 'python "__MAIL_PY__" new' });
const text = String(res?.aggregated ?? '').trim();
let out;
try {
  out = JSON.parse(text.split('\n').pop());
} catch (e) {
  throw new Error('mail.py new gave unreadable output: ' + text.slice(0, 300));
}
if (!out.ok) {
  throw new Error('mail.py new failed: ' + out.error);
}
const mails = out.emails || [];
if (mails.length === 0) {
  return { fire: false };
}
const lines = mails.map(m => `- ${m.MessageID} | ${m.From} <${m.SenderEmail}> | ${m.Subject} | ${m.ReceivedTime}`);
return { fire: true, message: `New mail (${mails.length}):\n${lines.join('\n')}` };