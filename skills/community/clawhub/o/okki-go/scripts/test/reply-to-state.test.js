const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {
  loadReplyToPreference,
  replyToStatePath,
  saveReplyToPreference
} = require('../lib/reply-to-state');

function makeScope(t, sharedInstallId, sharedConfigHome) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'okki-reply-root-'));
  const configHome = sharedConfigHome || fs.mkdtempSync(path.join(os.tmpdir(), 'okki-reply-config-'));
  fs.writeFileSync(path.join(root, '.okki-go-manifest.json'), JSON.stringify({ installId: sharedInstallId }));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  if (!sharedConfigHome) t.after(() => fs.rmSync(configHome, { recursive: true, force: true }));
  return { root, configHome };
}

test('reply-to preferences are isolated by Agent skill root even when package install id is shared', (t) => {
  const sharedConfigHome = fs.mkdtempSync(path.join(os.tmpdir(), 'okki-reply-shared-config-'));
  t.after(() => fs.rmSync(sharedConfigHome, { recursive: true, force: true }));
  const clientA = makeScope(t, 'shared-machine-install', sharedConfigHome);
  const clientB = makeScope(t, 'shared-machine-install', sharedConfigHome);

  saveReplyToPreference('rep.a@example.com', {
    skillRoot: clientA.root,
    configHome: clientA.configHome
  });
  saveReplyToPreference('rep.b@example.com', {
    skillRoot: clientB.root,
    configHome: clientB.configHome
  });

  assert.equal(loadReplyToPreference({
    skillRoot: clientA.root,
    configHome: clientA.configHome
  }).email, 'rep.a@example.com');
  assert.equal(loadReplyToPreference({
    skillRoot: clientB.root,
    configHome: clientB.configHome
  }).email, 'rep.b@example.com');
  assert.notEqual(
    replyToStatePath({ skillRoot: clientA.root, configHome: clientA.configHome }),
    replyToStatePath({ skillRoot: clientB.root, configHome: clientB.configHome })
  );
});

test('reply-to preference file is private and polluted state is quarantined', (t) => {
  const scope = makeScope(t, 'install-agent-private');
  const saved = saveReplyToPreference('rep@example.com', {
    skillRoot: scope.root,
    configHome: scope.configHome
  });
  assert.equal(fs.statSync(saved.path).mode & 0o777, 0o600);

  fs.writeFileSync(saved.path, '{invalid json');
  const loaded = loadReplyToPreference({
    skillRoot: scope.root,
    configHome: scope.configHome
  });
  assert.equal(loaded.email, null);
  assert.equal(loaded.recovered, true);
  assert.equal(fs.existsSync(saved.path), false);
  assert.equal(fs.existsSync(loaded.backup_path), true);
});
