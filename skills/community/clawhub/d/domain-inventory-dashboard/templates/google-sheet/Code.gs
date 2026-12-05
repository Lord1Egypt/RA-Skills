/**
 * Domain inventory, Google Sheet version (Apps Script).
 *
 * Tabs: Domains (tags, set by people), Status history (written by onEdit), Health (written
 * by the DNS check). The DNS check never writes to the Domains tab, so it cannot overwrite a tag.
 *
 * DNS checks use DNS over HTTPS at dns.google for MX, SPF, DMARC, and DKIM.
 * Blocklists (Spamhaus, SURBL, URIBL) are NOT checked here: they refuse queries that come
 * through public resolvers such as dns.google, and the refusal answer looks like a listing.
 * For blocklists, run scripts/dns_check.py from a machine with its own resolver, or use the
 * optional MCP health source described in the skill.
 */

var DOMAINS_TAB = 'Domains';
var HISTORY_TAB = 'Status history';
var HEALTH_TAB = 'Health';
var DOMAIN_HEADERS = ['domain', 'client', 'brand', 'purpose', 'status', 'status_since', 'provider',
  'inboxes', 'registrar', 'registrar_account', 'registered_on', 'renews_on', 'auto_renew',
  'yearly_cost', 'rest_until', 'next_action', 'notes'];
var HISTORY_HEADERS = ['changed_at', 'domain', 'from_status', 'to_status', 'changed_by', 'reason'];
var HEALTH_HEADERS = ['checked_at', 'domain', 'mx', 'spf', 'spf_lookups_top_level', 'dmarc_policy',
  'dmarc_rua', 'dkim_selectors_found', 'errors'];
var STATUSES = ['active', 'resting', 'set_aside', 'retired'];
var PURPOSES = ['cold_outbound', 'warmup_only', 'newsletter', 'brand_redirect'];
var DKIM_SELECTORS = ['google', 'selector1', 'selector2', 'default', 's1', 's2', 'k1'];

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Domain inventory')
    .addItem('Set up tabs', 'setupTabs')
    .addItem('Run DNS checks (MX, SPF, DMARC, DKIM)', 'runDnsChecks')
    .addItem('Flag overdue rests and renewals', 'flagDue')
    .addToUi();
}

function sheet_(name, headers) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(name) || ss.insertSheet(name);
  if (sh.getLastRow() === 0) {
    sh.appendRow(headers);
    sh.setFrozenRows(1);
    sh.getRange(1, 1, 1, headers.length).setFontWeight('bold');
  }
  return sh;
}

function setupTabs() {
  var d = sheet_(DOMAINS_TAB, DOMAIN_HEADERS);
  sheet_(HISTORY_TAB, HISTORY_HEADERS);
  sheet_(HEALTH_TAB, HEALTH_HEADERS);
  var col = function (name) { return DOMAIN_HEADERS.indexOf(name) + 1; };
  var rule = function (list) { return SpreadsheetApp.newDataValidation().requireValueInList(list, true).build(); };
  d.getRange(2, col('status'), 1000, 1).setDataValidation(rule(STATUSES));
  d.getRange(2, col('purpose'), 1000, 1).setDataValidation(rule(PURPOSES));
}

/** Logs every status change to Status history and stamps status_since. Simple trigger. */
function onEdit(e) {
  var sh = e.range.getSheet();
  if (sh.getName() !== DOMAINS_TAB || e.range.getRow() < 2) return;
  var statusCol = DOMAIN_HEADERS.indexOf('status') + 1;
  if (e.range.getColumn() !== statusCol || e.range.getNumColumns() !== 1) return;
  var row = e.range.getRow();
  var domain = sh.getRange(row, 1).getValue();
  var from = e.oldValue || '';
  var to = e.value || '';
  if (!domain || from === to) return;
  var who = (Session.getActiveUser() && Session.getActiveUser().getEmail()) || '';
  sheet_(HISTORY_TAB, HISTORY_HEADERS).appendRow([new Date(), domain, from, to, who, '']);
  sh.getRange(row, DOMAIN_HEADERS.indexOf('status_since') + 1).setValue(new Date());
}

function doh_(name, type) {
  var url = 'https://dns.google/resolve?name=' + encodeURIComponent(name) + '&type=' + type;
  var res = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) throw new Error('DNS over HTTPS returned ' + res.getResponseCode());
  var body = JSON.parse(res.getContentText());
  return { status: body.Status, answers: (body.Answer || []) };
}

function txt_(name) {
  var r = doh_(name, 'TXT');
  return r.answers.filter(function (a) { return a.type === 16; })
    .map(function (a) { return a.data.replace(/^"|"$/g, '').replace(/" "/g, ''); });
}

function checkDomain_(domain) {
  var errors = [];
  var mx = doh_(domain, 'MX').answers.filter(function (a) { return a.type === 15; })
    .map(function (a) { return a.data.split(' ')[1]; });
  if (!mx.length) errors.push('no MX: replies bounce');
  var spf = txt_(domain).filter(function (t) { return /^v=spf1/i.test(t); });
  if (!spf.length) errors.push('no SPF');
  if (spf.length > 1) errors.push(spf.length + ' SPF records: merge into one');
  var lookups = spf.length ? (spf[0].match(/\b(include:|a\b|a:|mx\b|mx:|ptr|exists:|redirect=)/gi) || []).length : '';
  var dmarc = txt_('_dmarc.' + domain).filter(function (t) { return /^v=DMARC1/i.test(t.replace(/\s/g, '')); });
  var tags = {};
  if (dmarc.length) dmarc[0].split(';').forEach(function (p) {
    var kv = p.split('='); if (kv.length >= 2) tags[kv[0].trim().toLowerCase()] = kv.slice(1).join('=').trim();
  });
  if (!dmarc.length) errors.push('no DMARC');
  var found = DKIM_SELECTORS.filter(function (sel) {
    return txt_(sel + '._domainkey.' + domain).some(function (t) { return /p=[A-Za-z0-9+\/]/.test(t.replace(/\s/g, '')); });
  });
  if (!found.length) errors.push('no DKIM at the selectors checked; add your provider selector to DKIM_SELECTORS');
  return [new Date(), domain, mx.join(' '), spf[0] || '', lookups, tags.p || '', tags.rua || '',
    found.join(' '), errors.join('; ')];
}

function runDnsChecks() {
  var d = sheet_(DOMAINS_TAB, DOMAIN_HEADERS);
  var h = sheet_(HEALTH_TAB, HEALTH_HEADERS);
  var last = d.getLastRow();
  if (last < 2) return;
  var domains = d.getRange(2, 1, last - 1, 1).getValues().map(function (r) { return String(r[0]).trim().toLowerCase(); })
    .filter(function (x) { return x; });
  domains.forEach(function (dom) {
    try { h.appendRow(checkDomain_(dom)); }
    catch (err) { h.appendRow([new Date(), dom, '', '', '', '', '', '', 'check failed: ' + err.message]); }
  });
  SpreadsheetApp.getActiveSpreadsheet().toast('Checked ' + domains.length + ' domains. Blocklists are not checked here; see SETUP.md.');
}

/** Colors resting rows past rest_until and rows that renew in 30 days. Changes no values. */
function flagDue() {
  var d = sheet_(DOMAINS_TAB, DOMAIN_HEADERS);
  var last = d.getLastRow();
  if (last < 2) return;
  var vals = d.getRange(2, 1, last - 1, DOMAIN_HEADERS.length).getValues();
  var idx = function (n) { return DOMAIN_HEADERS.indexOf(n); };
  var today = new Date();
  vals.forEach(function (r, i) {
    var color = null;
    var rest = r[idx('rest_until')], renew = r[idx('renews_on')];
    if (r[idx('status')] === 'resting' && !rest) color = '#FEF3C7';
    if (r[idx('status')] === 'resting' && rest && new Date(rest) < today) color = '#FDE68A';
    if (renew && (new Date(renew) - today) / 864e5 <= 30 && (new Date(renew) - today) >= 0) color = '#FDE8E8';
    d.getRange(i + 2, 1, 1, DOMAIN_HEADERS.length).setBackground(color);
  });
}
