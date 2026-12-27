import { Script } from 'node:vm';

export const SUPPORTED_RUN_AT = new Set([
  'document-start',
  'document-body',
  'document-end',
  'document-idle',
  'context-menu',
]);

export const SUPPORTED_GRANTS = new Set([
  'none',
  'unsafeWindow',
  'GM_info',
  'GM_log',
  'GM_addStyle',
  'GM_addElement',
  'GM_getValue',
  'GM_setValue',
  'GM_deleteValue',
  'GM_listValues',
  'GM_addValueChangeListener',
  'GM_removeValueChangeListener',
  'GM_xmlhttpRequest',
  'GM_download',
  'GM_setClipboard',
  'GM_notification',
  'GM_openInTab',
  'GM_registerMenuCommand',
  'GM_unregisterMenuCommand',
  'GM_getResourceText',
  'GM_getResourceURL',
  'GM.info',
  'GM.addStyle',
  'GM.addElement',
  'GM.getValue',
  'GM.setValue',
  'GM.deleteValue',
  'GM.listValues',
  'GM.xmlHttpRequest',
  'GM.download',
  'GM.setClipboard',
  'GM.notification',
  'GM.openInTab',
  'GM.registerMenuCommand',
  'GM.unregisterMenuCommand',
  'GM.getResourceText',
  'GM.getResourceUrl',
]);

export const SENSITIVE_GRANTS = new Set([
  'GM_xmlhttpRequest',
  'GM.xmlHttpRequest',
  'GM_download',
  'GM.download',
  'GM_openInTab',
  'GM.openInTab',
  'GM_cookie',
  'GM.cookie',
]);

const MATCH_PATTERN_RE =
  /^(\*|https?):\/\/(\*|\*\.[a-z0-9.-]+|[a-z0-9.-]+|localhost)(:\d+)?(\/[^#]*)$/i;

export function isValidMatchPattern(value) {
  return typeof value === 'string' && value.length <= 2048 && MATCH_PATTERN_RE.test(value.trim());
}

export function normalizeRunAt(raw) {
  const value = String(raw || 'document-idle').trim().toLowerCase();
  if (SUPPORTED_RUN_AT.has(value)) return value;
  return 'document-idle';
}

export function toBrowserRunAt(runAt) {
  switch (runAt) {
    case 'document-start':
    case 'document-body':
      return 'document_start';
    case 'document-end':
      return 'document_end';
    default:
      return 'document_idle';
  }
}

export function parseUserScriptMetadata(code) {
  if (typeof code !== 'string') throw new Error('UserScript code must be a string');
  const lines = code.replace(/\r\n?/g, '\n').split('\n');
  let startLine = -1;
  let endLine = -1;
  for (let i = 0; i < lines.length; i++) {
    const trimmed = lines[i].trim();
    if (startLine === -1 && /^\/\/\s*==UserScript==\s*$/.test(trimmed)) {
      startLine = i;
      continue;
    }
    if (startLine !== -1 && /^\/\/\s*==\/UserScript==\s*$/.test(trimmed)) {
      endLine = i;
      break;
    }
  }

  const meta = {
    hasBlock: startLine !== -1 && endLine > startLine,
    startLine: startLine === -1 ? null : startLine + 1,
    endLine: endLine === -1 ? null : endLine + 1,
    name: '',
    localizedNames: {},
    namespace: '',
    version: '0.1.0',
    description: '',
    localizedDescriptions: {},
    author: '',
    icon: '',
    homepage: '',
    supportURL: '',
    downloadURL: '',
    updateURL: '',
    runAt: 'document-idle',
    injectInto: '',
    sandbox: '',
    noframes: false,
    unwrap: false,
    matches: [],
    includes: [],
    excludes: [],
    excludeMatches: [],
    grants: [],
    requires: [],
    resources: [],
    connects: [],
    rawDirectives: [],
  };

  if (!meta.hasBlock) return meta;

  for (let i = startLine + 1; i < endLine; i++) {
    const line = lines[i];
    const match = line.match(/^\s*\/\/\s*@([a-zA-Z0-9_:-]+)(?:\s+(.*))?$/);
    if (!match) continue;
    const key = match[1];
    const value = (match[2] ?? '').trim();
    meta.rawDirectives.push({ key, value, line: i + 1 });

    if (key === 'name') {
      if (!meta.name) meta.name = value;
    } else if (key.startsWith('name:')) {
      meta.localizedNames[key.slice(5)] = value;
    } else if (key === 'namespace') {
      if (!meta.namespace) meta.namespace = value;
    } else if (key === 'version') {
      if (value) meta.version = value;
    } else if (key === 'description') {
      if (!meta.description) meta.description = value;
    } else if (key.startsWith('description:')) {
      meta.localizedDescriptions[key.slice(12)] = value;
    } else if (key === 'author') {
      if (!meta.author) meta.author = value;
    } else if (key === 'icon' || key === 'iconURL' || key === 'icon64' || key === 'icon64URL') {
      if (!meta.icon && value) meta.icon = value;
    } else if (key === 'homepage' || key === 'homepageURL' || key === 'website' || key === 'source') {
      if (!meta.homepage && value) meta.homepage = value;
    } else if (key === 'supportURL') {
      if (!meta.supportURL && value) meta.supportURL = value;
    } else if (key === 'downloadURL') {
      if (!meta.downloadURL && value) meta.downloadURL = value;
    } else if (key === 'updateURL') {
      if (!meta.updateURL && value) meta.updateURL = value;
    } else if (key === 'run-at') {
      meta.runAt = normalizeRunAt(value);
    } else if (key === 'inject-into') {
      meta.injectInto = value.toLowerCase();
    } else if (key === 'sandbox') {
      meta.sandbox = value.toLowerCase();
    } else if (key === 'noframes') {
      meta.noframes = true;
    } else if (key === 'unwrap') {
      meta.unwrap = true;
    } else if (key === 'match') {
      if (value) meta.matches.push(value);
    } else if (key === 'include') {
      if (value) meta.includes.push(value);
    } else if (key === 'exclude') {
      if (value) meta.excludes.push(value);
    } else if (key === 'exclude-match') {
      if (value) meta.excludeMatches.push(value);
    } else if (key === 'grant') {
      if (value) meta.grants.push(value);
    } else if (key === 'require') {
      if (value) meta.requires.push(value);
    } else if (key === 'resource') {
      const resourceMatch = value.match(/^(\S+)\s+(\S+)$/);
      if (resourceMatch) meta.resources.push({ name: resourceMatch[1], url: resourceMatch[2] });
    } else if (key === 'connect') {
      if (value) meta.connects.push(value.toLowerCase());
    }
  }

  meta.matches = [...new Set(meta.matches)];
  meta.includes = [...new Set(meta.includes)];
  meta.excludes = [...new Set(meta.excludes)];
  meta.excludeMatches = [...new Set(meta.excludeMatches)];
  meta.grants = [...new Set(meta.grants)];
  meta.requires = [...new Set(meta.requires)];
  meta.connects = [...new Set(meta.connects)];

  return meta;
}

export function determineTargetWorld(meta) {
  const grants = meta.grants ?? [];
  if (meta.injectInto === 'page' || meta.sandbox === 'raw' || meta.unwrap) return 'MAIN';
  if (grants.includes('unsafeWindow')) return 'MAIN';
  if (grants.length === 1 && grants[0] === 'none') return 'MAIN';
  return 'USER_SCRIPT';
}

export function extractRequiredPermissions(meta) {
  const world = determineTargetWorld(meta);
  const sensitiveGrants = (meta.grants ?? []).filter(grant => SENSITIVE_GRANTS.has(grant));
  const needsConnect =
    meta.grants.includes('GM_xmlhttpRequest') || meta.grants.includes('GM.xmlHttpRequest');
  const connectHosts = needsConnect ? [...new Set(meta.connects)] : [];
  return {
    mainWorld: world === 'MAIN',
    sensitiveGrants,
    connectHosts,
  };
}

export function computePendingPermissions(required, approved = {}) {
  const approvedHosts = new Set((approved.connectHosts ?? []).map(h => String(h).toLowerCase()));
  const approvedGrants = new Set(approved.sensitiveGrants ?? []);
  const pending = [];
  if (required.mainWorld && approved.mainWorld !== true) {
    pending.push({ type: 'mainWorld', value: 'MAIN', reason: 'Runs in page MAIN world (unsafeWindow / @grant none)' });
  }
  for (const grant of required.sensitiveGrants ?? []) {
    if (!approvedGrants.has(grant)) {
      pending.push({ type: 'grant', value: grant, reason: `Requests sensitive API ${grant}` });
    }
  }
  for (const host of required.connectHosts ?? []) {
    if (!approvedHosts.has(host.toLowerCase())) {
      pending.push({
        type: 'connect',
        value: host,
        reason: host === '*' ? 'Requests cross-origin access to all hosts (@connect *)' : `Requests cross-origin access to ${host}`,
      });
    }
  }
  return pending;
}

function escapeRegExp(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export function matchUrlAgainstMatchPattern(pattern, rawUrl) {
  if (!isValidMatchPattern(pattern)) return false;
  let url;
  try {
    url = new URL(rawUrl);
  } catch {
    return false;
  }
  if (!['http:', 'https:'].includes(url.protocol)) return false;
  const match = pattern.trim().match(MATCH_PATTERN_RE);
  if (!match) return false;
  if (match[1] !== '*' && `${match[1].toLowerCase()}:` !== url.protocol) return false;
  const host = match[2].toLowerCase();
  if (
    host !== '*' &&
    host !== url.hostname.toLowerCase() &&
    !(
      host.startsWith('*.') &&
      (url.hostname.toLowerCase() === host.slice(2) ||
        url.hostname.toLowerCase().endsWith(host.slice(1)))
    )
  ) {
    return false;
  }
  if (match[3]) {
    const port = url.port || (url.protocol === 'https:' ? '443' : '80');
    if (match[3].slice(1) !== port) return false;
  }
  const pathExpr = `^${match[4].split('*').map(escapeRegExp).join('.*')}$`;
  return new RegExp(pathExpr).test(url.pathname + url.search);
}

export function matchUrlAgainstRule(rule, rawUrl) {
  if (typeof rule !== 'string' || !rule.trim()) return false;
  const trimmed = rule.trim();
  if (trimmed.startsWith('/') && trimmed.lastIndexOf('/') > 0) {
    const lastSlash = trimmed.lastIndexOf('/');
    const body = trimmed.slice(1, lastSlash);
    const flags = trimmed.slice(lastSlash + 1);
    if (/^[gimsuy]*$/.test(flags)) {
      try {
        return new RegExp(body, flags).test(rawUrl);
      } catch {
        return false;
      }
    }
  }
  if (isValidMatchPattern(trimmed)) return matchUrlAgainstMatchPattern(trimmed, rawUrl);
  const wildcard = `^${trimmed.split('*').map(escapeRegExp).join('.*')}$`;
  try {
    return new RegExp(wildcard, 'i').test(rawUrl);
  } catch {
    return false;
  }
}

export function deriveBrowserMatchPatterns(meta, overrides = {}) {
  const userMatches = overrides.matches ?? [];
  const rawPatterns = [...meta.matches, ...userMatches];
  const valid = [];
  for (const pattern of rawPatterns) {
    if (isValidMatchPattern(pattern)) valid.push(pattern.trim());
  }
  if (meta.includes.length > 0 && valid.length === 0) {
    valid.push('http://*/*', 'https://*/*');
  }
  const excludes = [...meta.excludeMatches, ...(overrides.excludeMatches ?? [])].filter(
    isValidMatchPattern,
  );
  return {
    matches: [...new Set(valid)],
    excludeMatches: [...new Set(excludes)],
  };
}

export function explainScriptMatch(meta, rawUrl, overrides = {}) {
  const effectiveExcludes = [...(meta.excludes ?? []), ...(overrides.excludes ?? [])];
  const effectiveExcludeMatches = [
    ...(meta.excludeMatches ?? []),
    ...(overrides.excludeMatches ?? []),
  ];
  for (const pattern of effectiveExcludeMatches) {
    if (matchUrlAgainstMatchPattern(pattern, rawUrl)) {
      return { matched: false, reason: 'excluded', rule: `@exclude-match ${pattern}` };
    }
  }
  for (const rule of effectiveExcludes) {
    if (matchUrlAgainstRule(rule, rawUrl)) {
      return { matched: false, reason: 'excluded', rule: `@exclude ${rule}` };
    }
  }
  const effectiveMatches = [...(meta.matches ?? []), ...(overrides.matches ?? [])];
  for (const pattern of effectiveMatches) {
    if (matchUrlAgainstMatchPattern(pattern, rawUrl)) {
      return { matched: true, reason: 'matched', rule: `@match ${pattern}` };
    }
  }
  for (const rule of meta.includes ?? []) {
    if (matchUrlAgainstRule(rule, rawUrl)) {
      return { matched: true, reason: 'matched', rule: `@include ${rule}` };
    }
  }
  return { matched: false, reason: 'no_match_rule', rule: null };
}

export function validateUserScript(code) {
  const syntaxErrors = [];
  const metadataWarnings = [];
  const compatIssues = [];

  if (typeof code !== 'string' || !code.trim()) {
    return {
      valid: false,
      metadata: null,
      world: 'USER_SCRIPT',
      syntaxErrors: [{ message: 'Script code is empty', line: 1, column: 1 }],
      metadataWarnings,
      compatIssues,
      requiredPermissions: { mainWorld: false, sensitiveGrants: [], connectHosts: [] },
    };
  }

  const metadata = parseUserScriptMetadata(code);
  if (!metadata.hasBlock) {
    metadataWarnings.push('Missing ==UserScript== metadata block');
  }
  if (!metadata.name) {
    metadataWarnings.push('Missing @name directive');
  }
  if (!metadata.matches.length && !metadata.includes.length) {
    metadataWarnings.push('No @match or @include directives declared; script will not auto-run');
  }
  for (const pattern of metadata.matches) {
    if (!isValidMatchPattern(pattern)) {
      metadataWarnings.push(`Invalid @match pattern: ${pattern}`);
    }
  }
  for (const pattern of metadata.excludeMatches) {
    if (!isValidMatchPattern(pattern)) {
      metadataWarnings.push(`Invalid @exclude-match pattern: ${pattern}`);
    }
  }
  for (const grant of metadata.grants) {
    if (!SUPPORTED_GRANTS.has(grant)) {
      compatIssues.push(`@grant ${grant} is not natively shimmed and may be unavailable`);
    }
  }
  if (metadata.runAt === 'context-menu') {
    compatIssues.push('@run-at context-menu runs on manual trigger via menu/run rather than page load');
  }

  try {
    new Script(`(async () => {\n${code}\n})`, { filename: 'userscript.user.js' });
  } catch (error) {
    const stack = String(error?.stack ?? '');
    const loc = stack.match(/userscript\.user\.js:(\d+)(?::(\d+))?/);
    const rawLine = loc ? Number(loc[1]) : 1;
    syntaxErrors.push({
      message: String(error?.message ?? error),
      line: Math.max(1, rawLine - 1),
      column: loc?.[2] ? Number(loc[2]) : 1,
    });
  }

  const world = determineTargetWorld(metadata);
  const requiredPermissions = extractRequiredPermissions(metadata);

  return {
    valid: syntaxErrors.length === 0 && metadata.hasBlock && Boolean(metadata.name),
    metadata,
    world,
    syntaxErrors,
    metadataWarnings,
    compatIssues,
    requiredPermissions,
  };
}
