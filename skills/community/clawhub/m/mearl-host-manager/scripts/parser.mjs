import { isIP } from 'node:net';

const START_MARKER = '# --- MEARL HOSTS START ---';
const END_MARKER = '# --- MEARL HOSTS END ---';
const MANAGED_HEADER = '# Managed by Mearl Host Manager. Do not edit inside this block manually.';
const RESOLVER_MANAGED_PREFIX = '# Managed by Mearl Host Manager';

const DOMAIN_RE = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$/i;

export function isValidIp(token) {
  const value = String(token ?? '').trim();
  if (!value) return false;
  const percentIndex = value.indexOf('%');
  const base = percentIndex === -1 ? value : value.slice(0, percentIndex);
  if (percentIndex !== -1 && !/^[a-zA-Z0-9._-]+$/.test(value.slice(percentIndex + 1))) {
    return false;
  }
  return isIP(base) !== 0;
}

export function isValidDomain(token) {
  const value = String(token ?? '').trim();
  return value.length > 0 && value.length <= 253 && DOMAIN_RE.test(value);
}

function parseHostTarget(rawTarget) {
  const stripped = rawTarget.slice('host://'.length).trim();
  if (!stripped) return null;
  let host = stripped;
  let port = null;
  if (host.startsWith('[')) {
    const close = host.indexOf(']');
    if (close === -1) return null;
    const inner = host.slice(1, close);
    const rest = host.slice(close + 1);
    if (rest.startsWith(':')) port = rest.slice(1);
    host = inner;
  } else if (host.includes(':') && !isValidIp(host)) {
    const lastColon = host.lastIndexOf(':');
    const maybePort = host.slice(lastColon + 1);
    if (/^\d+$/.test(maybePort)) {
      host = host.slice(0, lastColon);
      port = maybePort;
    }
  }
  if (!isValidIp(host) && !isValidDomain(host)) return null;
  return { target: host.toLowerCase(), port };
}

function parseResolverDirective(tokens, lineNumber) {
  if (tokens.length < 3) return null;
  const domain = tokens[1].toLowerCase();
  if (!isValidDomain(domain)) return null;

  const nameservers = [];
  let timeout = null;

  for (const token of tokens.slice(2)) {
    if (/^nameserver=/i.test(token)) {
      const values = token.slice(token.indexOf('=') + 1).split(',').map(v => v.trim()).filter(Boolean);
      for (const ip of values) {
        if (isValidIp(ip) && !nameservers.includes(ip)) nameservers.push(ip);
      }
      continue;
    }
    if (/^timeout=/i.test(token)) {
      const parsed = Number.parseInt(token.slice(token.indexOf('=') + 1), 10);
      if (Number.isInteger(parsed) && parsed > 0 && parsed <= 120) timeout = parsed;
      continue;
    }
    if (isValidIp(token) && !nameservers.includes(token)) {
      nameservers.push(token);
    }
  }

  if (nameservers.length === 0) return null;
  return { domain, nameservers, timeout, line: lineNumber };
}

export function parseProfileContent(content = '') {
  const entries = [];
  const aliases = [];
  const resolvers = [];
  const lines = String(content).split(/\r?\n/);

  for (let index = 0; index < lines.length; index += 1) {
    const raw = lines[index];
    const hashIndex = raw.indexOf('#');
    const body = (hashIndex === -1 ? raw : raw.slice(0, hashIndex)).trim();
    if (!body) continue;

    const tokens = body.split(/\s+/);
    if (tokens.length < 2) continue;

    if (tokens[0].toLowerCase() === '@resolver') {
      const directive = parseResolverDirective(tokens, index + 1);
      if (directive) resolvers.push(directive);
      continue;
    }

    if (tokens.length === 2 && /^host:\/\//i.test(tokens[1]) && isValidDomain(tokens[0])) {
      const parsedTarget = parseHostTarget(tokens[1]);
      if (parsedTarget) {
        aliases.push({
          domain: tokens[0].toLowerCase(),
          target: parsedTarget.target,
          port: parsedTarget.port,
          line: index + 1,
        });
      }
      continue;
    }

    const [ip, ...domains] = tokens;
    if (!isValidIp(ip)) continue;
    for (const domain of domains) {
      const normalized = domain.toLowerCase();
      if (!normalized) continue;
      entries.push({ ip, domain: normalized, line: index + 1 });
    }
  }

  return { entries, aliases, resolvers };
}

export function parseHostsEntries(content = '') {
  return parseProfileContent(content).entries;
}

export function detectConflicts(profiles = [], resolvedAliases = new Map()) {
  const byDomain = new Map();
  const push = (domain, record) => {
    let list = byDomain.get(domain);
    if (!list) {
      list = [];
      byDomain.set(domain, list);
    }
    list.push(record);
  };

  for (const profile of profiles) {
    if (!profile.enabled) continue;
    const { entries, aliases } = parseProfileContent(profile.content);
    for (const entry of entries) {
      push(entry.domain, {
        profileId: profile.id,
        profileName: profile.name,
        ip: entry.ip,
        line: entry.line,
      });
    }
    for (const alias of aliases) {
      const targetValue = isValidIp(alias.target)
        ? alias.target
        : (resolvedAliases.get(alias.target) || `host://${alias.target}`);
      push(alias.domain, {
        profileId: profile.id,
        profileName: profile.name,
        ip: targetValue,
        line: alias.line,
      });
    }
  }

  const conflicts = [];
  for (const [domain, occurrences] of byDomain.entries()) {
    const uniqueIps = new Set(occurrences.map(item => item.ip));
    if (uniqueIps.size <= 1) continue;
    conflicts.push({
      domain,
      effectiveIp: occurrences[0].ip,
      effectiveProfile: occurrences[0].profileName,
      entries: occurrences,
    });
  }
  return conflicts;
}

export function collectActiveResolvers(profiles = []) {
  const map = new Map();
  for (const profile of profiles) {
    if (!profile.enabled) continue;
    const { resolvers } = parseProfileContent(profile.content);
    for (const directive of resolvers) {
      if (!map.has(directive.domain)) {
        map.set(directive.domain, {
          ...directive,
          profileId: profile.id,
          profileName: profile.name,
        });
      }
    }
  }
  return [...map.values()];
}

function sanitizeInlineComment(value) {
  return String(value ?? '').replace(/[\r\n]+/g, ' ').trim();
}

export function renderResolverFile(directive) {
  const safeName = sanitizeInlineComment(directive.profileName);
  const lines = [
    `${RESOLVER_MANAGED_PREFIX} (profile: ${safeName})`,
    ...directive.nameservers.map(ns => `nameserver ${ns}`),
  ];
  if (directive.timeout) lines.push(`timeout ${directive.timeout}`);
  return `${lines.join('\n')}\n`;
}

function sanitizeManagedLine(raw) {
  if (raw.includes(START_MARKER) || raw.includes(END_MARKER)) {
    return `# [escaped] ${raw.replaceAll(START_MARKER, 'MEARL_HOSTS_START').replaceAll(END_MARKER, 'MEARL_HOSTS_END')}`;
  }
  return raw;
}

export function renderManagedBlock(profiles = [], { resolvedAliases = new Map(), failedAliases = new Map() } = {}) {
  const active = profiles.filter(profile => profile.enabled);
  if (active.length === 0) return '';

  const sections = [];
  for (const profile of active) {
    const rawLines = String(profile.content ?? '').replace(/\r\n/g, '\n').split('\n');
    const outLines = [];
    for (const raw of rawLines) {
      const safeRaw = sanitizeManagedLine(raw);
      const hashIndex = safeRaw.indexOf('#');
      const body = (hashIndex === -1 ? safeRaw : safeRaw.slice(0, hashIndex)).trim();
      if (!body) {
        outLines.push(safeRaw);
        continue;
      }
      const tokens = body.split(/\s+/);
      if (tokens[0].toLowerCase() === '@resolver') {
        outLines.push(`# ${safeRaw.trim()} (applied to /etc/resolver)`);
        continue;
      }
      if (tokens.length === 2 && /^host:\/\//i.test(tokens[1]) && isValidDomain(tokens[0])) {
        const parsedTarget = parseHostTarget(tokens[1]);
        if (parsedTarget) {
          const ip = isValidIp(parsedTarget.target)
            ? parsedTarget.target
            : resolvedAliases.get(parsedTarget.target);
          if (ip) {
            const portNote = parsedTarget.port ? ` (port :${parsedTarget.port} ignored in /etc/hosts)` : '';
            outLines.push(`${ip} ${tokens[0].toLowerCase()} # host://${parsedTarget.target}${portNote}`);
          } else {
            const reason = sanitizeInlineComment(failedAliases.get(parsedTarget.target) || 'DNS resolution failed');
            outLines.push(`# [unresolved] ${tokens[0].toLowerCase()} host://${parsedTarget.target} (${reason})`);
          }
          continue;
        }
      }
      outLines.push(safeRaw);
    }

    const safeProfileName = sanitizeInlineComment(profile.name);
    const header = `# === [${safeProfileName}] (${profile.type === 'remote' ? 'remote' : 'local'}) ===`;
    const bodyText = outLines.join('\n').trimEnd();
    sections.push(bodyText ? `${header}\n${bodyText}` : header);
  }

  return [START_MARKER, MANAGED_HEADER, ...sections, END_MARKER].join('\n');
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

const MANAGED_BLOCK_RE = new RegExp(
  `(?:\\r?\\n)*${escapeRegExp(START_MARKER)}[\\s\\S]*?${escapeRegExp(END_MARKER)}(?:\\r?\\n)*`,
  'g',
);

export function extractSystemSection(systemContent = '') {
  const normalized = String(systemContent).replace(/\r\n/g, '\n');
  const stripped = normalized.replace(MANAGED_BLOCK_RE, '\n').replace(/\n{3,}/g, '\n\n').trimEnd();
  return stripped ? `${stripped}\n` : '';
}

export function extractManagedBlock(systemContent = '') {
  const normalized = String(systemContent).replace(/\r\n/g, '\n');
  const start = normalized.indexOf(START_MARKER);
  const end = normalized.indexOf(END_MARKER);
  if (start === -1 || end === -1 || end < start) return '';
  return normalized.slice(start, end + END_MARKER.length);
}

export function mergeHostsFile(systemContent = '', managedBlock = '') {
  const newline = String(systemContent).includes('\r\n') ? '\r\n' : '\n';
  const base = extractSystemSection(systemContent).trimEnd();
  const block = String(managedBlock ?? '').replace(/\r\n/g, '\n').trim();

  let combined;
  if (!block) {
    combined = base ? `${base}\n` : '';
  } else if (!base) {
    combined = `${block}\n`;
  } else {
    combined = `${base}\n\n${block}\n`;
  }

  return newline === '\r\n' ? combined.replace(/\n/g, '\r\n') : combined;
}

export { START_MARKER, END_MARKER, RESOLVER_MANAGED_PREFIX };
