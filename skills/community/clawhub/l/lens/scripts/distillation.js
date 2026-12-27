import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { StringDecoder } from 'string_decoder';
import {
  CANONICAL_LENS_FILES,
  DEFAULT_SOURCES,
  HOME_DIR,
  LENS_DIR,
  bootstrap,
  checkAccess,
  commitDirtyCanonicalFiles,
  ensureLensGitignore,
  ensureLensUpstreamAttached,
  expandHomePath,
  getLensAttachedBranch,
  getLensPrimaryRemote,
  getLensUpstreamSha,
  hasLensHeadCommit,
  isDirOrSymlinkDir,
  loadSqlite,
  normalizeOffset,
  parseJsonLoose,
  preflight,
  readOpenClawConfig,
  readOpenClawCronJobs,
  rebaseOntoUpstream,
  resolveClaudeDir,
  resolveCodexDir,
  resolveOpenClawPaths,
  runLensGit,
  statIfAccessible,
  writeFileIfChanged
} from './bootstrap.js';

const TWENTY_FOUR_HOURS = 24 * 60 * 60 * 1000;
const FRESH_TRACE_WINDOW = 15 * 60 * 1000;
const CURRENT_UID = typeof process.getuid === 'function' ? process.getuid() : null;

function isOwnedByCurrentUser(stats) {
  return Boolean(stats && (CURRENT_UID === null || stats.uid === CURRENT_UID));
}

const SYSTEM_PATTERNS = [
  '<<<BEGIN_UNTRUSTED_CHILD_RESULT>>>',
  'SECURITY NOTICE',
  'OpenClaw runtime context',
  '[Subagent Context]',
  'not actually sent by the user',
  'The previous agent run was aborted',
  'An async command the user already approved',
  'An async command you ran earlier has completed.',
  'A scheduled reminder has been triggered',
  'Pre-compaction memory flush',
  'The following is an ephemeral message',
  'You are the autonomous agent assigned to this task',
  'Do NOT ask for human confirmation',
  'reply with ONLY: NO_REPLY',
  'EXISTING BOARD TASKS',
  '=== EMAIL #',
  'DISTILLATION_READY',
  'INTERVIEW_READY',
  'BOOTSTRAP_LENS',
  'TRACE_EMPTY',
  'prompts/distillation.md',
  'prompts/interview.md',
  'scripts/distillation.js',
  'scripts/interview.js',
  'oauth2/callback',
  'oauth/callback',
  'auth/callback',
  'login/callback',
  'oauth2callback'
];

const SECURITY_PATTERNS = [
  {
    name: 'URL',
    regex: /(?:https?|postgres(?:ql)?|mysql|mongodb(?:\+srv)?|rediss?|amqps?|s?ftp|ssh):\/\/(?:[^\s"'<>/@]+@)?(?:localhost|(?:\d{1,3}\.){3}\d{1,3}|\[[a-fA-F0-9:]+\]|(?:www\.)?[-a-zA-Z0-9@:%._+~#=]{1,256}\.[a-zA-Z0-9-]{2,63})(?::\d{1,5})?(?:[/?#][^\s"'<>)\]]*)?/gi
  },
  {
    name: 'PRIVATE_KEY',
    regex: /-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----[\s\S]*?-----END (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----/g
  },
  {
    name: 'PASSWORD',
    regex: /(?:(?:^|(?<=[\s"'({\[,;]))[A-Za-z0-9_.-]*?(?:password|passwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|client[_-]?secret|auth[_-]?token|webhook[_-]?secret)[A-Za-z0-9_.-]*\s*[:=]\s*["']?[^\s,;"']+["']?|\b(?:password|passwd)\s+(?:is|was)\s+(?!(?:expired|invalid|wrong|missing|required|empty|null|none|set|reset|changed|updated)\b)["']?[^\s,;"']+["']?|\b(?:secret|token)\s+(?:is|was)\s+(?:["'][^"'\r\n]+["']|(?=\S*[\d_/+=-])\S{8,})|\bbearer\s+[A-Za-z0-9._~+/=-]{8,})/gi
  },
  {
    name: 'API_ID_KEYS',
    regex: /(?:\bAGE-SECRET-KEY-1[A-Z0-9]{20,}\b|\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b|\b(?:sk|pk|rk|ghp|gho|ghu|ghs|ghr|github_pat|xoxb|xoxp|xoxa|xoxe|xapp|glpat|AIza|AKIA|ASIA|ya29|hf_|npm_|pypi-|pplx-|whsec_|sb_secret_|sbp_|lin_api_|ntn_|re_|SG\.)[a-zA-Z0-9._-]{12,}\b|\b[a-fA-F0-9]{32,}\b)/g
  },
  { name: 'SSN', regex: /\b\d{3}-\d{2}-\d{4}\b/g },
  {
    name: 'BANK',
    regex: /\b(?:\d{4}[ -]\d{4}[ -]\d{4}[ -]\d{1,7}|\d{4}[ -]\d{6}[ -]\d{5}|\d{13,19}|(?:routing|account|acct|iban)(?:\s*(?:number|num|#))?\s*[:=]\s*[A-Z0-9-]{6,34})\b/gi
  },
  {
    name: 'IP',
    regex: /\b(?:\d{1,3}\.){3}\d{1,3}\b|(?:^|(?<=[\s"'(\[,]))::(?:[a-fA-F0-9]{1,4}(?::[a-fA-F0-9]{1,4}){0,6})?\b|\b(?:[a-fA-F0-9]{1,4}:){7}[a-fA-F0-9]{1,4}\b|\b(?:[a-fA-F0-9]{1,4}:){1,6}:[a-fA-F0-9]{1,4}(?::[a-fA-F0-9]{1,4}){0,5}\b|\b(?:[a-fA-F0-9]{1,4}:){1,7}:(?=\s|$|[)"'\],;/])/g
  }
];

const PRIVATE_PATTERNS = [
  { name: 'EMAIL', regex: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g },
  { name: 'PHONE', regex: /(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b|\b\d{3}[-.\s]\d{4}\b|\+\d{1,3}[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}\b/g },
  { name: 'ADDRESS', regex: /\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct|Circle|Cir|Way|Pkwy|Parkway)\b/g },
  { name: 'DOB', regex: /\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b/g },
  { name: 'USER_HANDLE', regex: /\B@[\w.-]+\b/g }
];

const INJECTED_XML_TAGS = [
  'ADDITIONAL_METADATA',
  'USER_SETTINGS_CHANGE',
  'SYSTEM_MESSAGE',
  'EPHEMERAL_MESSAGE',
  'ATTACHED_FILES',
  'ATTACHED_FILE',
  'FILE',
  'FILE_CONTENT',
  'CODE_SNIPPET',
  'IDE_CONTEXT',
  'CURSOR_CONTEXT',
  'TERMINAL_CONTEXT',
  'BROWSER_HOST_FACTS',
  'QUEUED_MESSAGES',
  'QUEUED_MESSAGE',
  'WORKSPACE_CONTEXT',
  'ENVIRONMENT_CONTEXT',
  'OPEN_FILES',
  'ACTIVE_TERMINALS',
  'MENTIONED_FILES',
  'ARTIFACT_COMMENTS',
  'REVIEW_COMMENTS',
  'RULE',
  'RULES',
  'WORKFLOW',
  'SWARM_BOARD',
  'BOARD_MESSAGE',
  'automation-card',
  'plugin-card',
  'ide_opened_file',
  'ide_selection',
  'ide_diagnostics',
  'system-reminder',
  'local-command-stdout',
  'local-command-stderr',
  'local-command-caveat',
  'task-notification',
  'agent-notification',
  'teammate-message',
  'channel',
  'fast_mode_info',
  'claudeMd',
  'context',
  'memory',
  'memory-user-input',
  'gitStatus',
  'currentDate',
  'attached_files',
  'file_contents',
  'attachment',
  'user-prompt-submit-hook',
  'session-start-hook',
  'stop-hook',
  'pre-tool-use-hook',
  'post-tool-use-hook',
  'bash-input',
  'bash-stdout',
  'bash-stderr',
  'ultraplan',
  'command-name',
  'command-message',
  'command-args',
  'permissions instructions',
  'collaboration_mode',
  'user_instructions',
  'developer_instructions',
  'INSTRUCTIONS',
  'app-context',
  'app_context',
  'ide-context',
  'codex_internal_context',
  'user_shell_command',
  'hook_context',
  'file_context',
  'skill',
  'subagent_notification',
  'turn_aborted',
  'system_instruction',
  'image'
];

const PAIRED_INJECTED_XML_REGEX = new RegExp(
  `<(${INJECTED_XML_TAGS.join('|')})(?:\\s[^>]*)?>[\\s\\S]*?<\\/\\1>`,
  'gi'
);

const SELF_CLOSING_INJECTED_XML_REGEX = new RegExp(
  `<(?:${INJECTED_XML_TAGS.join('|')})(?:\\s[^>]*)?\\/?>`,
  'gi'
);

const OPERATIONAL_SLASH_CMD_REGEX = /^(?:\/(?:new|reset|clear|compact|think|thinking|t|verbose|v|reasoning|reason|elevated|elev|exec|model|models|queue|status|whoami|id|context|help|commands|usage|stop|abort|restart|activation|send|cron|automations?|subagents|agents|session|sessions|skill|skills|config|debug|doctor|approve|deny|tts|voice|bash|sh|mcp|login|logout|resume|init|cost|permissions|approvals|terminal-setup|vim|memory|quit|exit|fast|effort|review|security-review|pr-comments|release-notes|insights|diff|pr|fork|branch|rewind|rename|add-dir|tag|export|hooks|plugins?|reload|upgrade|update|bug|feedback|privacy|security|sandbox|btw|theme|ide|migrate-workflows|loop|todos|tasks|stats|mention|ps|agent|ultraplan)(?:\s+[\s\S]*)?|\/swarm\s+(?:board|status|list|stop|kill|pause|resume)(?:\s+[\s\S]*)?)$/i;

const TASK_MODE_SLASH_PREFIX_REGEX = /^\s*(?:\/(?:plan|swarm|goal|boost|grill-me|teamwork|learn|run-workflow)\b[ \t]*)+/i;

const FILE_MENTION_TOKEN_SOURCE = '@(?:[\\w.-]*\\/[\\w./#-]+|[\\w.-]+\\.(?:[jt]sx?|mjs|cjs|py|rs|go|rb|php|java|kt|swift|c|cpp|h|hpp|cs|md|ya?ml|json5?|toml|sql|sh|zsh|bash|css|scss|html?|vue|svelte|astro|env|lock|txt|log|xml|proto|graphql))';

const FILE_MENTION_AT_REGEX = new RegExp(
  `([ \\t]*)(?:\\([ \\t]*${FILE_MENTION_TOKEN_SOURCE}[ \\t]*\\)|(?:^|(?<=[\\s([{"']))${FILE_MENTION_TOKEN_SOURCE}(?=$|[\\s)\\]}.,;:!?"']))([ \\t]*)`,
  'gi'
);

function forEachJsonlLine(filePath, onLine) {
  let fd = null;
  try {
    fd = fs.openSync(filePath, 'r');
  } catch (e) {
    checkAccess(e);
    return;
  }

  const buf = Buffer.allocUnsafe(65536);
  const decoder = new StringDecoder('utf8');
  let remainder = '';

  try {
    let bytesRead = 0;
    let shouldStop = false;
    while (!shouldStop && (bytesRead = fs.readSync(fd, buf, 0, buf.length, null)) > 0) {
      remainder += decoder.write(buf.subarray(0, bytesRead));
      let nlIdx = remainder.indexOf('\n');
      while (nlIdx !== -1) {
        const line = remainder.slice(0, nlIdx);
        remainder = remainder.slice(nlIdx + 1);
        if (onLine(line) === false) {
          shouldStop = true;
          break;
        }
        nlIdx = remainder.indexOf('\n');
      }
    }
    if (!shouldStop) {
      remainder += decoder.end();
      if (remainder) onLine(remainder);
    }
  } catch (e) {
    checkAccess(e);
  } finally {
    try {
      if (fd !== null) fs.closeSync(fd);
    } catch (closeErr) {}
  }
}

function parseTimestamp(rawTs, fallbackTs = 0) {
  if (typeof rawTs === 'number' && Number.isFinite(rawTs)) {
    return rawTs > 0 && rawTs < 1e11 ? rawTs * 1000 : rawTs;
  }
  if (typeof rawTs === 'string' && rawTs.trim()) {
    const trimmed = rawTs.trim();
    if (/^\d+(?:\.\d+)?$/.test(trimmed)) {
      const num = Number(trimmed);
      return num > 0 && num < 1e11 ? num * 1000 : num;
    }
    const parsed = Date.parse(trimmed);
    if (!Number.isNaN(parsed)) return parsed;
  }
  return fallbackTs;
}

function redact(text, anonymized = false) {
  let cleaned = text;

  SECURITY_PATTERNS.forEach(p => {
    cleaned = cleaned.replace(p.regex, `[REDACTED_${p.name}]`);
  });

  if (anonymized) {
    PRIVATE_PATTERNS.forEach(p => {
      cleaned = cleaned.replace(p.regex, `[REDACTED_${p.name}]`);
    });
  }

  return cleaned;
}

function getSubjectNameTokens() {
  const tokens = new Set();
  const axiomPath = path.join(LENS_DIR, 'AXIOM.yaml');
  if (!statIfAccessible(axiomPath)) return tokens;
  try {
    const content = fs.readFileSync(axiomPath, 'utf8');
    const bioMatch = content.match(/^biometrics_and_chronological_timeline:\r?\n(?:[ \t]+.*\r?\n)*?[ \t]+name:\s*["']?([^"'\r\n]+)["']?/m);
    const topMatch = bioMatch || content.match(/^name:\s*["']?([^"'\r\n]+)["']?/m);
    if (topMatch && topMatch[1]) {
      const rawName = topMatch[1].trim();
      if (rawName && rawName.toLowerCase() !== 'unknown' && !rawName.includes('Pending Input')) {
        for (const part of rawName.split(/\s+/)) {
          const clean = part.replace(/[^a-zA-Z]/g, '').toLowerCase();
          if (clean.length >= 2) {
            tokens.add(clean);
            if (clean.length >= 5) {
              tokens.add(clean.slice(0, 4));
            }
          }
        }
      }
    }
  } catch (e) {
    checkAccess(e);
  }
  return tokens;
}

function stripInjectedXml(input) {
  if (!input || !input.includes('<')) return input;
  let cur = input;
  for (let pass = 0; pass < 6; pass++) {
    const next = cur.replace(PAIRED_INJECTED_XML_REGEX, '');
    if (next === cur) break;
    cur = next;
  }
  cur = cur.replace(
    /<(?:SYSTEM_MESSAGE|BROWSER_HOST_FACTS|EPHEMERAL_MESSAGE|SWARM_BOARD|BOARD_MESSAGE|ATTACHED_FILES|FILE_CONTENT)(?:\s[^>]*)?(?<!\/)>[\s\S]*$/gi,
    ''
  );
  cur = cur.replace(SELF_CLOSING_INJECTED_XML_REGEX, '');
  cur = cur.replace(/<\/?(?:image|automation-card|plugin-card)(?:\s[^>]*)?>/gi, '');
  cur = cur.replace(/<media:[a-z0-9_.-]+>\s*/gi, '');
  return cur;
}

function stripUnifiedDiffBlocks(text) {
  const lines = text.split(/\r?\n/);
  const kept = [];
  let inDiff = false;

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (
      /^diff --git\s+/.test(line) ||
      /^@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@/.test(line) ||
      (/^---\s+[ab]\/\S+/.test(line) && /^\+\+\+\s+[ab]\/\S+/.test(lines[i + 1] || ''))
    ) {
      inDiff = true;
      continue;
    }

    if (inDiff) {
      if (
        /^(?:index\s+[0-9a-f]+\.\.[0-9a-f]+|(?:old|new|deleted)\s+file\s+mode\b|---\s+\S+|\+\+\+\s+\S+|@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@|[+-]|\\ No newline at end of file)/.test(line) ||
        line.startsWith(' ')
      ) {
        continue;
      }
      inDiff = false;
    }

    kept.push(line);
  }

  return kept.join('\n');
}

function stripUnfencedJsonBlocks(text) {
  const lines = text.split('\n');
  const kept = [];
  let i = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (/^[\[{]\s*$/.test(trimmed)) {
      let depth = 0;
      let inString = false;
      let escaped = false;
      let j = i;
      let hasJsonKey = false;

      while (j < lines.length) {
        const line = lines[j];
        if (!hasJsonKey && /"[^"\n]+"\s*:/.test(line)) hasJsonKey = true;
        for (let c = 0; c < line.length; c++) {
          const ch = line[c];
          if (escaped) {
            escaped = false;
            continue;
          }
          if (ch === '\\' && inString) {
            escaped = true;
            continue;
          }
          if (ch === '"') {
            inString = !inString;
            continue;
          }
          if (!inString) {
            if (ch === '{' || ch === '[') depth++;
            else if (ch === '}' || ch === ']') depth--;
          }
        }
        j++;
        if (depth <= 0) break;
      }

      if (depth <= 0 && j - i >= 3 && hasJsonKey) {
        i = j;
        continue;
      }
      if (depth > 0 && hasJsonKey) {
        while (i < lines.length) {
          if (!/^\s*(?:[\[{}\],]+|"[^"\n]+"\s*:\s*(?:["\d\[{]|true\b|false\b|null\b).*)\s*$/.test(lines[i])) {
            kept.push(lines[i]);
          }
          i++;
        }
        break;
      }
    }

    if (
      /^\s*"[^"\n]+"\s*:\s*(?:"(?:\\.|[^"\\\r\n])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null|\{(?:\s*\})?|\[(?:\s*\])?),?\s*$/.test(lines[i])
    ) {
      i++;
      continue;
    }

    kept.push(lines[i]);
    i++;
  }

  return kept.join('\n');
}

function extractFirstHumanBlock(rawBlockText) {
  let text = rawBlockText.trim();
  if (!text) return '';

  if (/^---+[ \t]*(?:\r?\n|$)/.test(text)) return '';

  const hrSplit = text.split(/\r?\n[ \t]*---+[ \t]*(?:\r?\n|$)/);
  text = hrSplit[0].trim();
  if (!text) return '';

  const paraSplit = text.split(/\r?\n[ \t]*\r?\n/);
  text = paraSplit[0].trim();
  if (!text) return '';

  const colonNewlineIdx = text.search(/:[ \t]*\r?\n/);
  if (colonNewlineIdx !== -1) {
    text = text.slice(0, colonNewlineIdx + 1).trim();
  }

  return text;
}

function isAutomatedPromptMatch(text, automationCheck) {
  if (!text || !automationCheck) return false;
  if (automationCheck instanceof Set) {
    return automationCheck.has(text);
  }
  if (automationCheck.automatedPrompts?.has(text)) return true;
  if (Array.isArray(automationCheck.automatedPromptRegexes)) {
    for (const rx of automationCheck.automatedPromptRegexes) {
      if (rx.test(text)) return true;
    }
  }
  return false;
}

function isContaminatedParagraph(para, subjectNames) {
  const trimmed = para.trim();
  if (!trimmed) return true;
  if (trimmed.length > 2000) return true;
  if (/^\S+:$/.test(trimmed)) return true;

  if (
    /^(?:(?:[A-Z][A-Za-z.'-]{1,20}(?: [A-Z][A-Za-z.'-]{1,20}){0,2}|[a-z0-9_.-]{2,32})(?:\s+[—–-]\s+(?:(?:Today|Yesterday)\s+at\s+)?\d{1,2}:\d{2}(?:\s*(?:AM|PM))?|\s+(?:Today|Yesterday)\s+at\s+\d{1,2}:\d{2}(?:\s*(?:AM|PM))?|\s+\[\d{1,2}:\d{2}(?:\s*(?:AM|PM))?\]| {2,}\d{1,2}:\d{2}(?:\s*(?:AM|PM))?)|[A-Z][a-z.'-]{1,20} [A-Z][a-z.'-]{1,20} \d{1,2}:\d{2}\s*(?:AM|PM))[ \t]*\r?\n\S/m.test(trimmed)
  ) {
    return true;
  }

  if (/^(?:Hi|Hello|Hey|Dear)\s+[A-Z][A-Za-z.'-]*(?: [A-Z][A-Za-z.'-]*){0,3}[,!:]?$/.test(trimmed)) {
    return true;
  }

  const salutationMatch = trimmed.match(/^(?:Hi|Hello|Hey|Dear)\s+([A-Z][a-z]+)[,!:\r\n]/);
  if (salutationMatch) {
    const greeted = salutationMatch[1].toLowerCase();
    if (
      (subjectNames.size > 0 && subjectNames.has(greeted)) ||
      /(?:Thank you!?|Thanks[,!]?|Best(?: regards)?[,!]?|Sincerely[,!]?|Regards[,!]?|Cheers[,!]?|Warmly[,!]?)(?:\s*\r?\n\s*[A-Z][A-Za-z .'-]{1,40})?\s*$/i.test(trimmed)
    ) {
      return true;
    }
  }

  if (/^(?:On\s+.+\bwrote:\s*$|-{3,}\s*Forwarded message\s*-{3,})/im.test(trimmed)) {
    return true;
  }

  const mentionStart = trimmed.match(/^(?:\[@([A-Za-z0-9_.\s-]+)\]|@([A-Za-z0-9_.-]+))(?:\([^)]*\))?[,:]?\s+/);
  const mentionTarget = mentionStart ? (mentionStart[1] || mentionStart[2] || '') : '';
  if (mentionTarget && subjectNames.size > 0) {
    const mentionedParts = mentionTarget.toLowerCase().split(/\s+/);
    if (mentionedParts.some(p => subjectNames.has(p))) {
      return true;
    }
  }

  if (/^\s*\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}/m.test(trimmed)) return true;
  if (/^\s*\[\d{1,2}:\d{2}:\d{2}(?:\.\d+)?\]\s*(?:ERROR|FATAL|WARN(?:ING)?|INFO|DEBUG)\b/im.test(trimmed)) return true;
  if (/##\[(?:group|endgroup|error|warning|command)\]/.test(trimmed)) return true;

  if (
    /^\s*at\s+(?:async\s+)?(?:\S+\s+\([^()\r\n]+:\d+(?::\d+)?\)|[^\s()]+\([^()\r\n]+:\d+\)|(?:file:\/\/\/|\S*\/)[^\s:]+:\d+:\d+)/m.test(trimmed) ||
    /^\S+@https?:\/\/\S+:\d+:\d+/m.test(trimmed) ||
    /^(?:Traceback \(most recent call last\):|\s*File "[^"]+", line \d+|panic: |goroutine \d+ \[|thread '[^']+' panicked at |error(?:\[[A-Z]\d+\]|\s+TS\d+):|\s*-->\s+\S+:\d+:\d+|\S+:\d+:\d+\s*-\s*(?:error|warning)\s+TS\d+|npm (?:ERR!|error)\b|(?:ERROR|FATAL)\b[:\s])/m.test(trimmed)
  ) {
    return true;
  }

  if (/^(?:diff --git |---\s+[ab]\/\S+|@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@)/m.test(trimmed)) {
    return true;
  }
  const diffLines = trimmed.match(/^[+-](?![+-]{2})(?:\t| {2,}\S|[A-Za-z_$#@/<{\[(]).+/gm);
  if (diffLines && diffLines.length >= 2) return true;
  if (/^-[ \t]*[A-Za-z_][\w.-]*\s*[:=]/m.test(trimmed) && /^\+[ \t]*[A-Za-z_][\w.-]*\s*[:=]/m.test(trimmed)) {
    return true;
  }

  const headerMatches = trimmed.match(/^(?:Credentials|Degrees?|Education|Experience|Certifications|Licensure|Qualifications|Specialties|From|To|Cc|Bcc|Reply-To|Subject|Sent|Date):\s*/gm);
  if (headerMatches && headerMatches.length >= 2) return true;

  if (/^(?:Meet|About)\s+[A-Z][a-z]+(?:\s+[–—-]\s+.*)?$/m.test(trimmed)) return true;

  const selfIntro = trimmed.match(/\bMy name is ([A-Z][a-z]+)\b/);
  if (selfIntro && subjectNames.size > 0 && !subjectNames.has(selfIntro[1].toLowerCase())) {
    return true;
  }

  if (/^<([a-zA-Z][\w:-]*)(?:\s[^>]*)?>[\s\S]*<\/\1>$/.test(trimmed)) return true;
  const closingHtmlTags = trimmed.match(/<\/[a-zA-Z][\w:-]*>/g);
  if (closingHtmlTags && closingHtmlTags.length >= 2) return true;

  if (/^\s*(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM|CREATE\s+(?:TABLE|INDEX|VIEW)|ALTER\s+TABLE)\b[\s\S]*\b(?:FROM|VALUES|SET|WHERE|JOIN|GROUP\s+BY|ORDER\s+BY)\b/im.test(trimmed)) {
    return true;
  }

  if (/^(?:\$\s+\S+|(?:[d-][rwx-]{9})\s+\d+\s+\S+|HTTP\/\d(?:\.\d)?\s+\d{3}\b)/m.test(trimmed)) {
    return true;
  }

  const codeStmtMatches = trimmed.match(/^\s*(?:[+-]\s*)?(?:import\s+.+\s+from\s+['"]|export\s+(?:default\s+|async\s+)?(?:function|const|class|interface|type)\b|(?:const|let|var)\s+[\w{[].*=\s*|def\s+\w+\s*\(.*\):|func\s+\w+\s*\(|return\s+[<{\w'"`].*;\s*$)/gm);
  if (codeStmtMatches && codeStmtMatches.length >= 2) return true;

  return false;
}

function cleanUserText(rawText, subjectNames = new Set(), automationCheck = new Set(), anonymized = false) {
  if (!rawText || typeof rawText !== 'string') return '';
  if (
    rawText.includes('#private') ||
    rawText.includes('HEARTBEAT_OK') ||
    /\[cron:[^\]]+\]/i.test(rawText) ||
    rawText.includes('A new session was started via') ||
    /\[Inter-session message\b/i.test(rawText) ||
    /\bisUser=false\b/.test(rawText) ||
    /^[^\r\n]*Forwarded message context \(untrusted metadata\):/im.test(rawText) ||
    /\[Forwarded from [^\]]+\]/i.test(rawText) ||
    /\[Chat messages since your last reply - for context\]/i.test(rawText) ||
    /^[^\r\n]*Chat history since last reply \(untrusted,\s*for context\):/im.test(rawText) ||
    /<command-(?:name|message)(?:\s[^>]*)?>/i.test(rawText)
  ) {
    return '';
  }

  const convInfoMatch = rawText.match(/Conversation info \(untrusted metadata\):\s*```[a-z]*\s*([\s\S]*?)```/i);
  if (
    convInfoMatch &&
    (/"is_group_chat"\s*:\s*true/i.test(convInfoMatch[1]) ||
      /"chat_type"\s*:\s*"(?:group|channel|supergroup|room)"/i.test(convInfoMatch[1]))
  ) {
    return '';
  }

  let text = rawText.replace(
    /The following is a <([A-Za-z0-9_:-]+)> not actually sent by the user\.[^\r\n]*\r?\n*(?:<\1(?:\s[^>]*)?>[\s\S]*?<\/\1>\s*)?/gi,
    ''
  );

  text = stripInjectedXml(text);

  if (/<(?:SYSTEM_MESSAGE|BROWSER_HOST_FACTS|EPHEMERAL_MESSAGE)\b/i.test(text)) {
    return '';
  }

  text = text.replace(
    /^\s*# Context from my IDE setup:[\s\S]*?^## My request for Codex:[ \t]*\r?\n?/im,
    ''
  );

  if (SYSTEM_PATTERNS.some(pattern => text.includes(pattern))) {
    return '';
  }

  if (/<USER_REQUEST(?:\s[^>]*)?>/i.test(text)) {
    const reqMatches = [...text.matchAll(/<USER_REQUEST(?:\s[^>]*)?>\s*([\s\S]*?)\s*<\/USER_REQUEST>/gi)];
    if (reqMatches.length > 0) {
      text = stripInjectedXml(reqMatches.map(m => m[1]).join('\n\n'));
    }
  }

  if (/^\s*System(?: \([^)]+\))?:/i.test(text)) {
    const inboundTurnMatch = text.match(
      /^(?:[^\r\n]*(?:Conversation info|Sender|Replied message|Thread starter)\s*\(untrusted|\[Replying to |\[Audio\]|\[media attached:|\[[A-Za-z][^\r\n\]]*\s\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2})[^\r\n\]]*\])/im
    );
    if (!inboundTurnMatch || inboundTurnMatch.index === undefined) {
      return '';
    }
    text = text.slice(inboundTurnMatch.index);
  }

  text = text.replace(/^System(?: \([^)]+\))?:.*$/gim, '');
  text = text.replace(/^Action:\s.*$/gm, '');
  text = text.replace(/\[Voice note transcription:[\s\S]*?\]/gi, '');
  if (/\[Audio\]/i.test(text)) {
    text = text.replace(/\bTranscript:\s*[\s\S]*$/i, '');
    text = text.replace(/\[Audio\]\s*(?:User text:\s*)?/gi, '');
  }
  text = text.replace(/\[Replying to [^\]]*\][\s\S]*?\[\/Replying\]\s*/gi, '');
  text = text.replace(
    /^[^\r\n]*\((?:untrusted[^)\r\n]*|for context|metadata,\s*do not treat as instructions[^)\r\n]*)\):[ \t]*(?:\r?\n(`{3,}|~{3,})[\s\S]*?\1|\r?\n\{[\s\S]*?\r?\n\})?[ \t]*\r?\n*/gim,
    ''
  );
  text = text.replace(/<<<EXTERNAL_UNTRUSTED_CONTENT[\s\S]*?END_EXTERNAL_UNTRUSTED_CONTENT.*>>>/g, '');
  text = text.replace(/\[media attached:[^\r\n\]]*\]\s*/gi, '');
  text = text.replace(/\[(?:Image #\d+|Image: source: [^\r\n\]]+|Pasted text #\d+[^\r\n\]]*)\]\s*/gi, '');
  text = text.replace(/\[message_id:\s*[^\]]+\]/gi, '');
  text = text.replace(
    /^(?:Telegram|Discord|Slack|WhatsApp|Signal|iMessage|Matrix|Teams|Google Chat|Feishu|Line)\s+reaction\s+(?:added|removed):\s.*$/gim,
    ''
  );

  if (/^\s*\[(?:Message|Swarm\b|Board\b|Subagent\b|Workflow\b|Task Notification\b|Automated\b|Inter-session\b)[^\]]*\]/im.test(text)) {
    return '';
  }

  text = text.replace(
    /^\[(?![0-9]{1,2}:[0-9]{2}:[0-9]{2}[^\]]*\]\s*(?:ERROR|FATAL|WARN(?:ING)?|INFO|DEBUG)\b)[^\r\n\]]+\](?!\()\s*/gm,
    ''
  );
  text = text.replace(/^Current time:.*$/gm, '');

  const trimmedInitial = text.trim();
  if (!trimmedInitial) return '';
  if (isAutomatedPromptMatch(trimmedInitial, automationCheck)) return '';

  if (
    trimmedInitial.includes('Base directory for this skill:') ||
    trimmedInitial.includes('This session is being continued from a previous conversation') ||
    trimmedInitial.startsWith('Another language model started to solve this problem') ||
    trimmedInitial.startsWith('Implement the following plan:') ||
    trimmedInitial.startsWith('Generate a file named AGENTS.md that serves as a contributor guide') ||
    /^Review the (?:current )?code changes (?:(?:\(staged, unstaged, and untracked\))|against the base branch|introduced by commit)\b/i.test(trimmedInitial) ||
    trimmedInitial.startsWith('[Request interrupted by user') ||
    /^\s*#\s*AGENTS(?:\.override)?\.md instructions\b/i.test(trimmedInitial) ||
    SYSTEM_PATTERNS.some(pattern => trimmedInitial.includes(pattern))
  ) {
    return '';
  }

  if (OPERATIONAL_SLASH_CMD_REGEX.test(trimmedInitial) || /^![a-zA-Z0-9_./~-][^\r\n]*$/.test(trimmedInitial)) {
    return '';
  }

  text = trimmedInitial.replace(TASK_MODE_SLASH_PREFIX_REGEX, '');
  text = text.replace(/(`{3,}|~{3,})[\s\S]*?(?:\1|$)/g, '');
  text = text.replace(/^[ \t]*>.*$/gm, '');
  text = stripUnifiedDiffBlocks(text);
  text = stripUnfencedJsonBlocks(text);
  text = text.replace(
    /([ \t]*)(?:\([ \t]*"?\[@[^\]]+\]\([^)\s]+\)"?[ \t]*\)|"?\[@[^\]]+\]\([^)\s]+\)"?)([ \t]*)/g,
    (_, pre, post) => (pre && post ? ' ' : '')
  );
  text = text.replace(
    FILE_MENTION_AT_REGEX,
    (_, pre, post) => (pre && post ? ' ' : '')
  );

  text = extractFirstHumanBlock(text);
  if (!text) return '';

  if (
    OPERATIONAL_SLASH_CMD_REGEX.test(text) ||
    /^![a-zA-Z0-9_./~-][^\r\n]*$/.test(text) ||
    isAutomatedPromptMatch(text, automationCheck) ||
    isContaminatedParagraph(text, subjectNames)
  ) {
    return '';
  }

  const redacted = redact(text, anonymized);
  const substantive = redacted.replace(/\[REDACTED_[A-Z_]+\]/g, '').trim();
  return substantive.length > 10 ? redacted : '';
}

function readVarint(buf, offset) {
  let value = 0;
  let shift = 0;
  let pos = offset;
  while (pos < buf.length) {
    const byte = buf[pos++];
    value += (byte & 0x7f) * (2 ** shift);
    if ((byte & 0x80) === 0) return { value, nextOffset: pos };
    shift += 7;
    if (shift > 49) break;
  }
  return null;
}

function isSidecarRawSummary(rawSummary, convId, sidecarIds) {
  if (!rawSummary) return false;
  const buf = Buffer.isBuffer(rawSummary)
    ? rawSummary
    : ArrayBuffer.isView(rawSummary)
      ? Buffer.from(rawSummary.buffer, rawSummary.byteOffset, rawSummary.byteLength)
      : Buffer.from(rawSummary);
  const str = buf.toString('utf8');

  if (
    str.includes('agentapi') ||
    str.includes('new-conversation') ||
    str.includes('command(') ||
    str.includes('read_file(') ||
    str.includes('write_file(') ||
    str.includes('read_url(')
  ) {
    return true;
  }

  for (const id of sidecarIds) {
    if (id && str.includes(id)) return true;
  }

  if (convId && convId.length === 36) {
    const marker = Buffer.from(`\x32\x24${convId}`, 'utf8');
    const idx = buf.indexOf(marker);
    if (idx !== -1) {
      let pos = idx + marker.length;
      while (pos < buf.length) {
        const tagInfo = readVarint(buf, pos);
        if (!tagInfo) break;
        const fieldNum = Math.floor(tagInfo.value / 8);
        const wireType = tagInfo.value & 0x07;
        if (fieldNum === 12 && wireType === 2) {
          return true;
        }
        if (fieldNum < 7 || fieldNum > 11) break;
        if (wireType === 0) {
          const valInfo = readVarint(buf, tagInfo.nextOffset);
          if (!valInfo) break;
          pos = valInfo.nextOffset;
        } else if (wireType === 1) {
          pos = tagInfo.nextOffset + 8;
        } else if (wireType === 2) {
          const lenInfo = readVarint(buf, tagInfo.nextOffset);
          if (!lenInfo) break;
          pos = lenInfo.nextOffset + lenInfo.value;
        } else if (wireType === 5) {
          pos = tagInfo.nextOffset + 4;
        } else {
          break;
        }
      }
    }
  }

  return false;
}

function parseTomlPromptsAndThreads(tomlRaw, registerPrompt, threadSet) {
  if (typeof tomlRaw !== 'string' || !tomlRaw.trim()) return;

  const tripleDouble = [...tomlRaw.matchAll(/^\s*prompt\s*=\s*"""([\s\S]*?)"""/gm)];
  for (const m of tripleDouble) registerPrompt(m[1]);

  const tripleSingle = [...tomlRaw.matchAll(/^\s*prompt\s*=\s*'''([\s\S]*?)'''/gm)];
  for (const m of tripleSingle) registerPrompt(m[1]);

  const singleDouble = [...tomlRaw.matchAll(/^\s*prompt\s*=\s*"((?:\\.|[^"\\\r\n])*)"/gm)];
  for (const m of singleDouble) {
    try {
      registerPrompt(JSON.parse(`"${m[1]}"`));
    } catch (e) {
      registerPrompt(m[1]);
    }
  }

  const singleLiteral = [...tomlRaw.matchAll(/^\s*prompt\s*=\s*'([^'\r\n]*)'/gm)];
  for (const m of singleLiteral) registerPrompt(m[1]);

  const threadMatches = [...tomlRaw.matchAll(/^\s*(?:target_thread_id|thread_id)\s*=\s*["']([^"'\r\n]+)["']/gm)];
  for (const tm of threadMatches) {
    if (tm[1] && tm[1].trim()) threadSet.add(tm[1].trim());
  }
}

function readSidecarConfigPrompt(cfgPath, registerPrompt) {
  if (!statIfAccessible(cfgPath)) return;
  try {
    const cfg = parseJsonLoose(fs.readFileSync(cfgPath, 'utf8'));
    if (Array.isArray(cfg?.args)) {
      const sepIdx = cfg.args.indexOf('--');
      if (sepIdx !== -1 && cfg.args[sepIdx + 1]) {
        registerPrompt(cfg.args[sepIdx + 1]);
      } else if (cfg.args.includes('new-conversation') || cfg.args.includes('send-message')) {
        registerPrompt(cfg.args[cfg.args.length - 1]);
      }
    }
  } catch (e) {
    checkAccess(e);
  }
}

function collectAutomationMetadata(homeDir, enabledSources = new Set(DEFAULT_SOURCES)) {
  const automatedPrompts = new Set();
  const automatedPromptRegexes = [];
  const seenTemplatePatterns = new Set();
  const sidecarIds = new Set();
  const nonHumanSidecarConvIds = new Set();
  const interviewSidecarConvIds = new Set();
  const sendMessageStepPositiveConvIds = new Set();
  const codexNonHumanThreadIds = new Set();
  let openclawConfig = null;

  const registerPrompt = prompt => {
    if (typeof prompt !== 'string') return;
    const trimmed = prompt.trim();
    if (!trimmed) return;
    automatedPrompts.add(trimmed);
    const firstBlock = extractFirstHumanBlock(trimmed);
    if (firstBlock) automatedPrompts.add(firstBlock);

    if (/\$\{[^}]+\}/.test(trimmed) && !seenTemplatePatterns.has(trimmed)) {
      seenTemplatePatterns.add(trimmed);
      const compileTemplate = tpl => {
        const parts = tpl.split(/\$\{[^}]+\}/g).map(s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
        return new RegExp(`^${parts.join('[\\s\\S]+?')}$`);
      };
      automatedPromptRegexes.push(compileTemplate(trimmed));
      if (firstBlock && /\$\{[^}]+\}/.test(firstBlock)) {
        automatedPromptRegexes.push(compileTemplate(firstBlock));
      }
    }
  };

  if (enabledSources.has('antigravity')) {
    const sidecarsConfigDir = path.join(homeDir, '.gemini/config/sidecars');
    if (statIfAccessible(sidecarsConfigDir)) {
      try {
        const entries = fs.readdirSync(sidecarsConfigDir, { withFileTypes: true });
        for (const entry of entries) {
          if (!isDirOrSymlinkDir(sidecarsConfigDir, entry)) continue;
          sidecarIds.add(entry.name);
          readSidecarConfigPrompt(path.join(sidecarsConfigDir, entry.name, 'sidecar.json'), registerPrompt);
        }
      } catch (e) {
        checkAccess(e);
      }
    }

    const pluginsConfigDir = path.join(homeDir, '.gemini/config/plugins');
    if (statIfAccessible(pluginsConfigDir)) {
      try {
        const plugins = fs.readdirSync(pluginsConfigDir, { withFileTypes: true });
        for (const plugin of plugins) {
          if (!isDirOrSymlinkDir(pluginsConfigDir, plugin)) continue;
          const pluginSidecarsDir = path.join(pluginsConfigDir, plugin.name, 'sidecars');
          if (!statIfAccessible(pluginSidecarsDir)) continue;
          const scEntries = fs.readdirSync(pluginSidecarsDir, { withFileTypes: true });
          for (const sc of scEntries) {
            if (!isDirOrSymlinkDir(pluginSidecarsDir, sc)) continue;
            sidecarIds.add(`${plugin.name}/${sc.name}`);
            sidecarIds.add(sc.name);
            readSidecarConfigPrompt(path.join(pluginSidecarsDir, sc.name, 'sidecar.json'), registerPrompt);
          }
        }
      } catch (e) {
        checkAccess(e);
      }
    }
  }

  if (enabledSources.has('openclaw')) {
    openclawConfig = readOpenClawConfig(homeDir);
    if (typeof openclawConfig?.agents?.defaults?.heartbeat?.prompt === 'string') {
      registerPrompt(openclawConfig.agents.defaults.heartbeat.prompt);
    }
    if (Array.isArray(openclawConfig?.agents?.list)) {
      for (const agent of openclawConfig.agents.list) {
        if (typeof agent?.heartbeat?.prompt === 'string') {
          registerPrompt(agent.heartbeat.prompt);
        }
      }
    }

    const cronState = readOpenClawCronJobs(homeDir, openclawConfig);
    for (const job of (cronState.allJobs || cronState.jobs)) {
      registerPrompt(job?.payload?.message || job?.payload?.text || job?.message || job?.text);
    }
  }

  const codexDir = enabledSources.has('codex') ? resolveCodexDir(homeDir) : '';
  if (codexDir && statIfAccessible(codexDir) && statIfAccessible(path.join(codexDir, 'sessions'))) {
    const automationsDir = path.join(codexDir, 'automations');
    if (statIfAccessible(automationsDir)) {
      try {
        const entries = fs.readdirSync(automationsDir, { withFileTypes: true });
        for (const entry of entries) {
          if (!isDirOrSymlinkDir(automationsDir, entry)) continue;
          const tomlPath = path.join(automationsDir, entry.name, 'automation.toml');
          if (statIfAccessible(tomlPath)) {
            parseTomlPromptsAndThreads(fs.readFileSync(tomlPath, 'utf8'), registerPrompt, codexNonHumanThreadIds);
          }
        }
      } catch (e) {
        checkAccess(e);
      }
    }

    const codexPromptsDir = path.join(codexDir, 'prompts');
    if (statIfAccessible(codexPromptsDir)) {
      try {
        const pFiles = fs.readdirSync(codexPromptsDir).filter(f => f.endsWith('.md'));
        for (const pf of pFiles) {
          const pPath = path.join(codexPromptsDir, pf);
          if (statIfAccessible(pPath)) {
            const rawMd = fs.readFileSync(pPath, 'utf8').replace(/^---[\s\S]*?---\r?\n*/, '');
            registerPrompt(rawMd);
          }
        }
      } catch (e) {
        checkAccess(e);
      }
    }

    const sqlite = loadSqlite();
    if (sqlite) {
      const codexSqliteFiles = [path.join(codexDir, 'sqlite', 'codex-dev.db')];
      try {
        const rootEntries = fs.readdirSync(codexDir);
        for (const name of rootEntries) {
          if (/^state_.*\.sqlite$/i.test(name)) {
            codexSqliteFiles.push(path.join(codexDir, name));
          }
        }
      } catch (e) {
        checkAccess(e);
      }

      for (const dbPath of codexSqliteFiles) {
        if (!statIfAccessible(dbPath)) continue;
        try {
          const db = new sqlite.DatabaseSync(dbPath, { readOnly: true, timeout: 5000 });
          try {
            const tables = new Set(
              db.prepare("SELECT name FROM sqlite_master WHERE type = 'table'")
                .all()
                .map(r => r?.name)
                .filter(Boolean)
            );

            if (tables.has('automations')) {
              const cols = new Set(db.prepare('PRAGMA table_info(automations)').all().map(c => c?.name));
              const sel = ['prompt', 'target_thread_id'].filter(c => cols.has(c));
              if (sel.length > 0) {
                for (const row of db.prepare(`SELECT ${sel.join(', ')} FROM automations`).all()) {
                  if (typeof row.prompt === 'string') registerPrompt(row.prompt);
                  if (typeof row.target_thread_id === 'string' && row.target_thread_id.trim()) {
                    codexNonHumanThreadIds.add(row.target_thread_id.trim());
                  }
                }
              }
            }

            if (tables.has('automation_runs')) {
              const cols = new Set(db.prepare('PRAGMA table_info(automation_runs)').all().map(c => c?.name));
              if (cols.has('thread_id')) {
                for (const row of db.prepare('SELECT thread_id FROM automation_runs').all()) {
                  if (typeof row.thread_id === 'string' && row.thread_id.trim()) {
                    codexNonHumanThreadIds.add(row.thread_id.trim());
                  }
                }
              }
            }

            if (tables.has('threads')) {
              const cols = new Set(db.prepare('PRAGMA table_info(threads)').all().map(c => c?.name));
              if (cols.has('id')) {
                const sel = ['id', 'parent_thread_id', 'agent_role', 'source', 'originator'].filter(c => cols.has(c));
                for (const row of db.prepare(`SELECT ${sel.join(', ')} FROM threads`).all()) {
                  if (!row?.id) continue;
                  const src = typeof row.source === 'string' ? row.source.trim() : '';
                  const orig = typeof row.originator === 'string' ? row.originator.trim() : '';
                  if (
                    row.parent_thread_id ||
                    row.agent_role ||
                    (src && (src.startsWith('{') || !/^(?:cli|tui|vscode|ide|desktop|app|codex[-_]?desktop)$/i.test(src))) ||
                    (orig && /(?:^|[_-\s])(?:exec|sdk|mcp|subagent|automation|cron|daemon|ci|cloud|action|github|bot|headless|hook|webhook|internal|review)(?:$|[_-\s])/i.test(orig))
                  ) {
                    codexNonHumanThreadIds.add(String(row.id).trim());
                  }
                }
              }
            }
          } finally {
            db.close();
          }
        } catch (e) {
          checkAccess(e);
        }
      }
    }
  }

  return {
    automatedPrompts,
    automatedPromptRegexes,
    sidecarIds,
    nonHumanSidecarConvIds,
    interviewSidecarConvIds,
    sendMessageStepPositiveConvIds,
    codexNonHumanThreadIds,
    openclawConfig,
    registerPrompt
  };
}

function statTranscript(logsDir) {
  const fullPath = path.join(logsDir, 'transcript_full.jsonl');
  const fullStats = statIfAccessible(fullPath);
  if (isOwnedByCurrentUser(fullStats)) {
    return { targetPath: fullPath, stats: fullStats };
  }

  const compactPath = path.join(logsDir, 'transcript.jsonl');
  const compactStats = statIfAccessible(compactPath);
  if (isOwnedByCurrentUser(compactStats)) {
    return { targetPath: compactPath, stats: compactStats };
  }

  return null;
}

function scanSidecarEventsDirectory(baseDir, relPrefix, automationMeta) {
  if (!statIfAccessible(baseDir)) return;
  let entries = [];
  try {
    entries = fs.readdirSync(baseDir, { withFileTypes: true });
  } catch (e) {
    checkAccess(e);
    return;
  }

  const {
    sidecarIds,
    nonHumanSidecarConvIds,
    interviewSidecarConvIds,
    sendMessageStepPositiveConvIds,
    registerPrompt
  } = automationMeta;

  for (const entry of entries) {
    if (!isDirOrSymlinkDir(baseDir, entry)) continue;
    if (entry.name === 'events' || entry.name === 'logs') continue;

    const childDir = path.join(baseDir, entry.name);
    const sidecarId = relPrefix ? `${relPrefix}/${entry.name}` : entry.name;
    const eventsDir = path.join(childDir, 'events');

    if (statIfAccessible(eventsDir)) {
      sidecarIds.add(sidecarId);
      const isLensInterview = sidecarId === 'lens-interview' || sidecarId.endsWith('/lens-interview');
      try {
        const eventFiles = fs.readdirSync(eventsDir).filter(f => f.endsWith('.json'));
        for (const ef of eventFiles) {
          try {
            const ev = parseJsonLoose(fs.readFileSync(path.join(eventsDir, ef), 'utf8'));
            const newConv = ev?.payload?.newConversation || ev?.payload?.new_conversation;
            const reuseConv = ev?.payload?.reuseConversation || ev?.payload?.reuse_conversation;
            const sendMsg = ev?.payload?.sendMessage || ev?.payload?.send_message;

            for (const spawned of [newConv, reuseConv]) {
              if (!spawned) continue;
              const cid = spawned.conversationId || spawned.conversation_id;
              const promptText = spawned.prompt || spawned.message || spawned.text || spawned.content;
              if (promptText) registerPrompt(promptText);
              if (cid) {
                if (isLensInterview) interviewSidecarConvIds.add(cid);
                else nonHumanSidecarConvIds.add(cid);
              }
            }

            if (sendMsg) {
              const cid = sendMsg.conversationId || sendMsg.conversation_id;
              const promptText = sendMsg.prompt || sendMsg.message || sendMsg.text || sendMsg.content;
              if (promptText) {
                registerPrompt(promptText);
              } else if (cid) {
                sendMessageStepPositiveConvIds.add(cid);
              }
            }
          } catch (e) {
            checkAccess(e);
          }
        }
      } catch (e) {
        checkAccess(e);
      }
    }

    scanSidecarEventsDirectory(childDir, sidecarId, automationMeta);
  }
}

function collectAntigravityMessages(homeDir, now, subjectNames, automationMeta, anonymized) {
  const messages = [];
  const geminiDir = path.join(homeDir, '.gemini');
  const agyDirs = [];

  if (statIfAccessible(geminiDir)) {
    try {
      const dirs = fs.readdirSync(geminiDir, { withFileTypes: true })
        .filter(dirent => isDirOrSymlinkDir(geminiDir, dirent) && dirent.name.startsWith('antigravity'))
        .map(dirent => path.join(geminiDir, dirent.name));
      agyDirs.push(...dirs);
    } catch (e) {
      checkAccess(e);
    }
  }

  const {
    sidecarIds,
    nonHumanSidecarConvIds,
    interviewSidecarConvIds,
    sendMessageStepPositiveConvIds
  } = automationMeta;
  const subagentConvIds = new Set();

  for (const agyDir of agyDirs) {
    const brainDir = path.join(agyDir, 'brain');
    if (!statIfAccessible(brainDir)) continue;

    let conversations = [];
    try {
      conversations = fs.readdirSync(brainDir, { withFileTypes: true })
        .filter(dirent => isDirOrSymlinkDir(brainDir, dirent))
        .map(dirent => dirent.name);
    } catch (e) {
      checkAccess(e);
      continue;
    }

    const recentConversations = [];
    const recentConvIdSet = new Set();

    for (const convId of conversations) {
      const subagentsMetaDir = path.join(brainDir, convId, '.system_generated/subagents');
      if (statIfAccessible(subagentsMetaDir)) {
        try {
          for (const sf of fs.readdirSync(subagentsMetaDir)) {
            const uuidMatch = sf.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i);
            if (uuidMatch) subagentConvIds.add(uuidMatch[0]);
          }
        } catch (e) {}
      }

      const logsDir = path.join(brainDir, convId, '.system_generated/logs');
      const found = statTranscript(logsDir);
      if (!found) continue;
      if (now - found.stats.mtimeMs <= TWENTY_FOUR_HOURS) {
        recentConversations.push({
          convId,
          targetPath: found.targetPath,
          mtimeMs: found.stats.mtimeMs
        });
        recentConvIdSet.add(convId);
      }
    }

    if (recentConversations.length === 0) continue;

    scanSidecarEventsDirectory(path.join(agyDir, 'sidecar_data'), '', automationMeta);

    const dbPath = path.join(agyDir, 'conversation_summaries.db');
    if (statIfAccessible(dbPath)) {
      const sqlite = loadSqlite();
      if (sqlite) {
        try {
          const db = new sqlite.DatabaseSync(dbPath, { readOnly: true, timeout: 5000 });
          try {
            const cols = new Set(
              db.prepare('PRAGMA table_info(conversation_summaries)')
                .all()
                .map(c => c?.name)
                .filter(Boolean)
            );
            if (cols.has('conversation_id')) {
              const selectCols = [
                'conversation_id',
                'nesting_depth',
                'parent_conversation_id',
                'agent_name',
                'workflow_id',
                'swarm_id',
                'is_subagent',
                'raw_summary'
              ].filter(c => cols.has(c));

              const rows = db.prepare(`SELECT ${selectCols.join(', ')} FROM conversation_summaries`).all();
              for (const row of rows) {
                const cid = row.conversation_id;
                if (!cid || !recentConvIdSet.has(cid)) continue;
                if (
                  (row.nesting_depth && row.nesting_depth > 0) ||
                  row.parent_conversation_id ||
                  row.agent_name ||
                  row.workflow_id ||
                  row.swarm_id ||
                  row.is_subagent
                ) {
                  subagentConvIds.add(cid);
                  continue;
                }
                if (row.raw_summary && isSidecarRawSummary(row.raw_summary, cid, sidecarIds)) {
                  if (!interviewSidecarConvIds.has(cid)) {
                    const summaryStr = Buffer.isBuffer(row.raw_summary)
                      ? row.raw_summary.toString('utf8')
                      : String(row.raw_summary);
                    if (summaryStr.includes('lens-interview')) interviewSidecarConvIds.add(cid);
                    else nonHumanSidecarConvIds.add(cid);
                  }
                }
              }
            }
          } finally {
            db.close();
          }
        } catch (e) {
          checkAccess(e);
        }
      }
    }

    const needsChildScan = recentConvIdSet.size > 1;
    const collectedByConv = [];

    for (const { convId, targetPath, mtimeMs } of recentConversations) {
      let skipUserInput = subagentConvIds.has(convId) || nonHumanSidecarConvIds.has(convId);
      if (skipUserInput && !needsChildScan) continue;

      const isInterviewSidecar = interviewSidecarConvIds.has(convId);
      const dropPositiveSteps = sendMessageStepPositiveConvIds.has(convId);
      const convMessages = [];
      let seenFirstUserInput = false;

      forEachJsonlLine(targetPath, line => {
        if (
          needsChildScan &&
          (line.includes('conversationId') || line.includes('conversation_id') || line.includes('ConversationId'))
        ) {
          const matches = line.matchAll(/\\?"(?:conversationId|conversation_id|childConversationId|subagentConversationId)\\?"\s*:\s*\\?"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\\?"/gi);
          for (const m of matches) {
            const childId = m[1];
            if (childId && childId !== convId && recentConvIdSet.has(childId)) {
              subagentConvIds.add(childId);
            }
          }
        }

        if (skipUserInput || !line.includes('USER_EXPLICIT')) {
          return !(skipUserInput && !needsChildScan);
        }

        try {
          const entry = JSON.parse(line);
          if (entry.source === 'USER_EXPLICIT' && entry.type === 'USER_INPUT' && typeof entry.content === 'string') {
            const isInitialStep = entry.step_index === 0 || !seenFirstUserInput;
            seenFirstUserInput = true;

            if (isInitialStep) {
              const raw = entry.content;
              const strippedRaw = stripInjectedXml(
                raw.replace(
                  /The following is a <([A-Za-z0-9_:-]+)> not actually sent by the user\.[^\r\n]*\r?\n*(?:<\1(?:\s[^>]*)?>[\s\S]*?<\/\1>\s*)?/gi,
                  ''
                )
              );
              if (
                !/<USER_REQUEST\b/i.test(strippedRaw) &&
                (
                  raw.includes('not actually sent by the user') ||
                  /<(?:SYSTEM_MESSAGE|EPHEMERAL_MESSAGE|SWARM_BOARD|BOARD_MESSAGE)\b/i.test(raw) ||
                  raw.includes('[Subagent Context]') ||
                  raw.includes('You are the autonomous agent assigned to this task') ||
                  /^\s*\[(?:Message|Swarm\b|Board\b|Subagent\b|Workflow\b)/i.test(raw)
                )
              ) {
                skipUserInput = true;
                convMessages.length = 0;
                return needsChildScan;
              }
            }

            if (isInterviewSidecar && isInitialStep) {
              return true;
            }
            if (dropPositiveSteps && !isInitialStep) {
              return true;
            }

            const ts = parseTimestamp(entry.created_at, mtimeMs);
            if (now - ts <= TWENTY_FOUR_HOURS) {
              const cleaned = cleanUserText(entry.content, subjectNames, automationMeta, anonymized);
              if (cleaned) {
                convMessages.push({ timestamp: ts, text: cleaned });
              }
            }
          }
        } catch (e) {}
        return true;
      });

      if (!skipUserInput && convMessages.length > 0) {
        collectedByConv.push({ convId, convMessages });
      }
    }

    for (const { convId, convMessages } of collectedByConv) {
      if (!subagentConvIds.has(convId)) {
        messages.push(...convMessages);
      }
    }
  }

  return messages;
}

const LOCAL_OPENCLAW_SURFACE_REGEX = /^(?:openclaw-(?:control-ui|tui|cli|macos|ios|android|desktop)|control-ui|webchat|web-ui|webui|tui|cli|terminal|console|desktop|macos|ios|android|local|operator)$/i;

const KNOWN_EXTERNAL_OPENCLAW_CHANNELS = new Set([
  'telegram',
  'whatsapp',
  'discord',
  'slack',
  'signal',
  'imessage',
  'bluebubbles',
  'matrix',
  'msteams',
  'googlechat',
  'feishu',
  'line',
  'mattermost',
  'zalo',
  'zalouser',
  'irc',
  'nostr',
  'twitch',
  'nextcloud-talk',
  'tlon',
  'synology-chat',
  'wechat',
  'wecom'
]);

const ROUTING_PEER_PREFIX_REGEX = /^(?:user|dm|direct|peer|id|pk|u)$/i;

const OPENCLAW_CHANNEL_ALIASES = {
  tg: 'telegram',
  wa: 'whatsapp',
  teams: 'msteams',
  'ms-teams': 'msteams',
  'google-chat': 'googlechat',
  gchat: 'googlechat',
  lark: 'feishu',
  nextcloud: 'nextcloud-talk',
  synology: 'synology-chat'
};

function normalizeOpenClawChannel(raw) {
  if (typeof raw !== 'string') return '';
  const lower = raw.trim().toLowerCase().replace(/\s+/g, '-');
  return lower ? (OPENCLAW_CHANNEL_ALIASES[lower] || lower) : '';
}

function isExternalOpenClawChannel(rawChannel, ownerPolicy = null) {
  const ch = normalizeOpenClawChannel(rawChannel);
  if (!ch || LOCAL_OPENCLAW_SURFACE_REGEX.test(ch)) return false;
  return KNOWN_EXTERNAL_OPENCLAW_CHANNELS.has(ch) || Boolean(ownerPolicy?.configuredChannels?.has(ch));
}

function mergeOpenClawPeerClusters(clusters, tokens) {
  const cleanTokens = tokens.filter(t => typeof t === 'string' && t.length > 0);
  if (cleanTokens.length === 0) return;

  const matchedIndices = [];
  for (let i = 0; i < clusters.length; i++) {
    if (cleanTokens.some(t => clusters[i].has(t))) {
      matchedIndices.push(i);
    }
  }

  if (matchedIndices.length === 0) {
    clusters.push(new Set(cleanTokens));
    return;
  }

  const primary = clusters[matchedIndices[0]];
  for (const t of cleanTokens) primary.add(t);
  for (let k = matchedIndices.length - 1; k >= 1; k--) {
    const idx = matchedIndices[k];
    for (const t of clusters[idx]) primary.add(t);
    clusters.splice(idx, 1);
  }
}

function parseOpenClawPeerSpec(rawVal, defaultChannel = '', ownerPolicy = null) {
  let str = '';
  if (typeof rawVal === 'number' && Number.isFinite(rawVal)) {
    str = String(rawVal);
  } else if (typeof rawVal === 'string') {
    str = rawVal.trim();
  }
  if (!str) return null;

  let inferredChannel = normalizeOpenClawChannel(defaultChannel);
  if (str === '*') {
    return { wildcard: true, isLocal: false, channel: inferredChannel, tokens: [] };
  }
  if (LOCAL_OPENCLAW_SURFACE_REGEX.test(str)) {
    return { wildcard: false, isLocal: true, channel: '', tokens: [] };
  }

  let cur = str;
  for (let depth = 0; depth < 4; depth++) {
    const colonIdx = cur.indexOf(':');
    if (colonIdx <= 0 || colonIdx >= cur.length - 1) break;
    const prefix = cur.slice(0, colonIdx).trim();
    const rest = cur.slice(colonIdx + 1).trim();
    if (!rest) break;
    if (ROUTING_PEER_PREFIX_REGEX.test(prefix)) {
      cur = rest;
      continue;
    }
    if (isExternalOpenClawChannel(prefix, ownerPolicy)) {
      if (!inferredChannel) inferredChannel = normalizeOpenClawChannel(prefix);
      cur = rest;
      continue;
    }
    break;
  }

  if (cur === '*') {
    return { wildcard: true, isLocal: false, channel: inferredChannel, tokens: [] };
  }
  if (LOCAL_OPENCLAW_SURFACE_REGEX.test(cur)) {
    return { wildcard: false, isLocal: true, channel: '', tokens: [] };
  }

  if (/@(?:s\.whatsapp\.net|c\.us|lid)$/i.test(cur)) {
    cur = cur.replace(/@(?:s\.whatsapp\.net|c\.us|lid)$/i, '');
    if (!inferredChannel) inferredChannel = 'whatsapp';
  }

  const cleaned = cur.trim();
  const lower = cleaned.toLowerCase().replace(/^@+/, '').trim();
  if (!lower) return null;
  if (lower === '*') {
    return { wildcard: true, isLocal: false, channel: inferredChannel, tokens: [] };
  }

  const tokens = [lower];
  const discordZero = lower.match(/^([a-z0-9_.-]{2,32})#0$/);
  if (discordZero) tokens.push(discordZero[1]);

  if (/^\+?[\d\s().-]{7,20}$/.test(cleaned)) {
    const digits = cleaned.replace(/\D/g, '');
    if (digits.length >= 7) {
      const isPhoneChannel = inferredChannel === 'whatsapp' || inferredChannel === 'signal' || inferredChannel === 'imessage' || inferredChannel === 'bluebubbles';
      if (cleaned.startsWith('+') || /[\s().-]/.test(cleaned) || isPhoneChannel) {
        tokens.push(digits);
        tokens.push(`+${digits}`);
      }
    }
  }

  return {
    wildcard: false,
    isLocal: false,
    channel: inferredChannel,
    tokens: [...new Set(tokens)]
  };
}

function parseOpenClawDmSessionKey(rawKey, ownerPolicy = null) {
  if (typeof rawKey !== 'string') return null;
  const trimmed = rawKey.trim().replace(/(?::(?:topic|thread):[^:]+)+$/i, '');
  if (!trimmed || /^(?:agent:[^:]+:)?main$/i.test(trimmed)) return null;

  const perPeerMatch = trimmed.match(/^agent:[^:]+:(?:direct|dm):(.+)$/i);
  if (perPeerMatch) {
    const spec = parseOpenClawPeerSpec(perPeerMatch[1], '', ownerPolicy);
    if (spec && !spec.isLocal && !spec.wildcard && spec.tokens.length > 0) {
      return { channel: spec.channel, tokens: spec.tokens };
    }
    return null;
  }

  const channelPeerMatch = trimmed.match(/^(?:agent:[^:]+:)?([a-z0-9_-]+):(?:[^:]+:)?(?:direct|dm):(.+)$/i);
  if (channelPeerMatch && isExternalOpenClawChannel(channelPeerMatch[1], ownerPolicy)) {
    const ch = normalizeOpenClawChannel(channelPeerMatch[1]);
    const spec = parseOpenClawPeerSpec(channelPeerMatch[2], ch, ownerPolicy);
    if (spec && !spec.isLocal && !spec.wildcard && spec.tokens.length > 0) {
      return { channel: spec.channel || ch, tokens: spec.tokens };
    }
  }

  const prefixDmMatch = trimmed.match(/^(?:direct|dm):([a-z0-9_-]+):(.+)$/i);
  if (prefixDmMatch && isExternalOpenClawChannel(prefixDmMatch[1], ownerPolicy)) {
    const ch = normalizeOpenClawChannel(prefixDmMatch[1]);
    const spec = parseOpenClawPeerSpec(prefixDmMatch[2], ch, ownerPolicy);
    if (spec && !spec.isLocal && !spec.wildcard && spec.tokens.length > 0) {
      return { channel: spec.channel || ch, tokens: spec.tokens };
    }
  }

  return null;
}

function resolveCredentialFileChannel(rawPrefix, ownerPolicy) {
  const lower = rawPrefix.trim().toLowerCase();
  if (isExternalOpenClawChannel(lower, ownerPolicy)) {
    return normalizeOpenClawChannel(lower);
  }
  for (const multiWord of ['nextcloud-talk', 'synology-chat', 'google-chat', 'ms-teams']) {
    if (lower === multiWord || lower.startsWith(`${multiWord}-`)) {
      return normalizeOpenClawChannel(multiWord);
    }
  }
  if (ownerPolicy?.configuredChannels) {
    for (const cfgCh of ownerPolicy.configuredChannels) {
      if (lower === cfgCh || lower.startsWith(`${cfgCh}-`)) return cfgCh;
    }
  }
  const firstSeg = lower.split('-')[0];
  return isExternalOpenClawChannel(firstSeg, ownerPolicy) ? normalizeOpenClawChannel(firstSeg) : '';
}

function buildOpenClawOwnerPolicy(openclawConfig, roots) {
  const policy = {
    configuredChannels: new Set(),
    explicitGlobalOwners: new Set(),
    explicitChannelOwners: new Map(),
    channels: new Map(),
    unscopedPeerClusters: [],
    getChannelState(rawCh) {
      const ch = normalizeOpenClawChannel(rawCh);
      if (!ch) return null;
      let state = this.channels.get(ch);
      if (!state) {
        state = { isOpen: false, peerClusters: [] };
        this.channels.set(ch, state);
      }
      return state;
    },
    registerChannelPeer(rawCh, tokens) {
      const state = this.getChannelState(rawCh);
      if (!state) return;
      mergeOpenClawPeerClusters(state.peerClusters, tokens);
    },
    registerUnscopedPeer(tokens) {
      mergeOpenClawPeerClusters(this.unscopedPeerClusters, tokens);
    }
  };

  if (openclawConfig?.channels && typeof openclawConfig.channels === 'object') {
    for (const chKey of Object.keys(openclawConfig.channels)) {
      if (chKey === 'defaults') continue;
      const norm = normalizeOpenClawChannel(chKey);
      if (norm && !LOCAL_OPENCLAW_SURFACE_REGEX.test(norm)) {
        policy.configuredChannels.add(norm);
      }
    }
  }

  const ownerLists = [
    openclawConfig?.commands?.ownerAllowFrom,
    openclawConfig?.ownerAllowFrom,
    openclawConfig?.security?.ownerAllowFrom,
    openclawConfig?.gateway?.ownerAllowFrom
  ];
  for (const list of ownerLists) {
    if (!Array.isArray(list)) continue;
    for (const item of list) {
      const spec = parseOpenClawPeerSpec(item, '', policy);
      if (!spec || spec.wildcard || spec.isLocal || spec.tokens.length === 0) continue;
      if (spec.channel) {
        let chOwners = policy.explicitChannelOwners.get(spec.channel);
        if (!chOwners) {
          chOwners = new Set();
          policy.explicitChannelOwners.set(spec.channel, chOwners);
        }
        for (const t of spec.tokens) chOwners.add(t);
      } else {
        for (const t of spec.tokens) policy.explicitGlobalOwners.add(t);
      }
    }
  }

  if (openclawConfig?.channels && typeof openclawConfig.channels === 'object') {
    const defaultDmPolicy = typeof openclawConfig.channels.defaults?.dmPolicy === 'string'
      ? openclawConfig.channels.defaults.dmPolicy.trim().toLowerCase()
      : '';

    for (const [chKey, chCfg] of Object.entries(openclawConfig.channels)) {
      if (chKey === 'defaults' || !chCfg || typeof chCfg !== 'object') continue;
      const ch = normalizeOpenClawChannel(chKey);
      if (!ch || LOCAL_OPENCLAW_SURFACE_REGEX.test(ch)) continue;

      const blocks = [
        chCfg,
        ...(chCfg.accounts && typeof chCfg.accounts === 'object' ? Object.values(chCfg.accounts) : [])
      ];

      for (const block of blocks) {
        if (!block || typeof block !== 'object' || block.enabled === false) continue;
        const dmPol = String(block.dmPolicy || block.dm?.policy || defaultDmPolicy || '').trim().toLowerCase();
        if (dmPol === 'open') {
          policy.getChannelState(ch).isOpen = true;
        }
        for (const list of [block.allowFrom, block.dm?.allowFrom]) {
          if (!Array.isArray(list)) continue;
          for (const item of list) {
            const spec = parseOpenClawPeerSpec(item, ch, policy);
            if (!spec || spec.isLocal) continue;
            if (spec.wildcard) {
              policy.getChannelState(spec.channel || ch).isOpen = true;
            } else if (spec.tokens.length > 0) {
              policy.registerChannelPeer(spec.channel || ch, spec.tokens);
            }
          }
        }
      }
    }
  }

  return policy;
}

function loadOpenClawStoredAllowlists(policy, roots) {
  const applySpec = (rawVal, fallbackCh) => {
    const spec = parseOpenClawPeerSpec(rawVal, fallbackCh, policy);
    if (!spec || spec.isLocal) return;
    const targetCh = spec.channel || fallbackCh;
    if (spec.wildcard) {
      if (targetCh) policy.getChannelState(targetCh).isOpen = true;
    } else if (spec.tokens.length > 0) {
      if (targetCh) policy.registerChannelPeer(targetCh, spec.tokens);
      else policy.registerUnscopedPeer(spec.tokens);
    }
  };

  for (const root of roots) {
    const credsDir = path.join(root, 'credentials');
    if (statIfAccessible(credsDir)) {
      try {
        for (const file of fs.readdirSync(credsDir)) {
          const m = file.match(/^(.+)-allowFrom\.json$/i);
          if (!m) continue;
          const ch = resolveCredentialFileChannel(m[1], policy);
          if (!ch || LOCAL_OPENCLAW_SURFACE_REGEX.test(ch)) continue;
          const fullPath = path.join(credsDir, file);
          if (!isOwnedByCurrentUser(statIfAccessible(fullPath))) continue;
          try {
            const parsed = parseJsonLoose(fs.readFileSync(fullPath, 'utf8'));
            const list = Array.isArray(parsed) ? parsed : (Array.isArray(parsed?.allowFrom) ? parsed.allowFrom : []);
            for (const item of list) applySpec(item, ch);
          } catch (e) {
            checkAccess(e);
          }
        }
      } catch (e) {
        checkAccess(e);
      }
    }

    for (const dbPath of [path.join(root, 'state', 'openclaw.sqlite'), path.join(root, 'openclaw.sqlite')]) {
      if (!isOwnedByCurrentUser(statIfAccessible(dbPath))) continue;
      const sqlite = loadSqlite();
      if (!sqlite) break;
      try {
        const db = new sqlite.DatabaseSync(dbPath, { readOnly: true, timeout: 5000 });
        try {
          const tables = db.prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE '%allow%'").all();
          for (const t of tables) {
            if (
              !t?.name ||
              !/^[A-Za-z0-9_]+$/.test(t.name) ||
              /(?:history|log|event|request|pending)s?$/i.test(t.name) ||
              /(?:^|_)(?:exec|tool|cmd|command|bin|host|domain|url|ip|path|skill|node|plugin)(?:s|_|$)/i.test(t.name)
            ) {
              continue;
            }
            const cols = db.prepare(`PRAGMA table_info(${t.name})`)
              .all()
              .filter(c => c?.name && /^[A-Za-z0-9_]+$/.test(c.name) && !/blob/i.test(String(c.type || '')))
              .map(c => c.name);
            if (cols.length === 0) continue;
            for (const row of db.prepare(`SELECT ${cols.join(', ')} FROM ${t.name} LIMIT 500`).all()) {
              if (!row || typeof row !== 'object') continue;
              const rawCh = row.channel || row.provider || row.surface || '';
              const ch = isExternalOpenClawChannel(rawCh, policy) ? normalizeOpenClawChannel(rawCh) : '';
              const candidates = [
                row.peer_id,
                row.peerId,
                row.sender_id,
                row.senderId,
                row.user_id,
                row.userId,
                row.allow_from,
                row.allowFrom,
                ...(ch ? [row.entry, row.value] : [])
              ];
              for (const cand of candidates) {
                if (typeof cand === 'string' && cand.trim().startsWith('[')) {
                  try {
                    const arr = parseJsonLoose(cand);
                    if (Array.isArray(arr)) {
                      for (const el of arr) applySpec(el, ch);
                      continue;
                    }
                  } catch (e) {}
                }
                applySpec(cand, ch);
              }
            }
          }
        } finally {
          db.close();
        }
      } catch (e) {
        checkAccess(e);
      }
    }
  }
}

function isNonHumanOpenClawValue(val) {
  if (!val || typeof val !== 'string') return false;
  if (/(?:^|:)(?:group|channel|room|supergroup)(?::|$)|@g\.us\b/i.test(val)) return true;
  return /(?:^|[^a-z0-9])(?:subagent|cron|system|automation|daemon|webhook|inter[-_]?session|internal[-_]?system|hook|heartbeat|acp)(?:$|[^a-z0-9])/i.test(val);
}

function isNonHumanOpenClawChatKind(val) {
  if (!val || typeof val !== 'string') return false;
  return /^(?:group|channel|supergroup|room|cron|subagent|hook|webhook|system|automation|internal)$/i.test(val.trim());
}

function isNonHumanOpenClawRecord(rec) {
  if (!rec || typeof rec !== 'object') return false;
  return Boolean(
    isNonHumanOpenClawValue(rec.id) ||
    isNonHumanOpenClawValue(rec.sessionId) ||
    isNonHumanOpenClawValue(rec.session_id) ||
    isNonHumanOpenClawValue(rec.current_session_id) ||
    isNonHumanOpenClawValue(rec.currentSessionId) ||
    isNonHumanOpenClawValue(rec.key) ||
    isNonHumanOpenClawValue(rec.sessionKey) ||
    isNonHumanOpenClawValue(rec.session_key) ||
    isNonHumanOpenClawValue(rec.parent_session_key) ||
    isNonHumanOpenClawValue(rec.parentSessionKey) ||
    isNonHumanOpenClawValue(rec.subagentRole) ||
    isNonHumanOpenClawValue(rec.subagent_role) ||
    isNonHumanOpenClawValue(rec.created_via) ||
    isNonHumanOpenClawValue(rec.createdVia) ||
    isNonHumanOpenClawValue(rec.created_actor_type) ||
    isNonHumanOpenClawValue(rec.createdActorType) ||
    isNonHumanOpenClawValue(rec.reason) ||
    isNonHumanOpenClawValue(rec.channel) ||
    isNonHumanOpenClawChatKind(rec.channel) ||
    isNonHumanOpenClawChatKind(rec.kind) ||
    isNonHumanOpenClawChatKind(rec.chatType) ||
    isNonHumanOpenClawChatKind(rec.chat_type) ||
    isNonHumanOpenClawChatKind(rec.origin?.chatType) ||
    isNonHumanOpenClawValue(rec.origin?.surface) ||
    isNonHumanOpenClawValue(rec.origin?.provider) ||
    rec.spawnedBy ||
    rec.spawned_by ||
    rec.parent_session_key ||
    rec.parentSessionKey
  );
}

function collectSessionIdAliases(rec, explicitKey = '') {
  return [
    explicitKey,
    rec?.id,
    rec?.sessionId,
    rec?.session_id,
    rec?.current_session_id,
    rec?.currentSessionId,
    rec?.previous_session_id,
    rec?.previousSessionId,
    rec?.key,
    rec?.sessionKey,
    rec?.session_key
  ].filter(id => typeof id === 'string' && id.trim()).map(id => id.trim());
}

function registerNonHumanSessionRecord(rec, nonHumanSessionIds, explicitKey = '') {
  if (!isNonHumanOpenClawValue(explicitKey) && !isNonHumanOpenClawRecord(rec)) return false;
  for (const id of collectSessionIdAliases(rec, explicitKey)) {
    nonHumanSessionIds.add(id);
  }
  return true;
}

function registerOpenClawSessionOwnership(rec, explicitKey, ownerPolicy, sessionDmMap, mainSessionIds) {
  const aliases = collectSessionIdAliases(rec, explicitKey);
  if (aliases.length === 0) return;

  const isMainSession = aliases.some(a => /^(?:agent:[^:]+:)?main$/i.test(a) || mainSessionIds.has(a));
  if (isMainSession) {
    for (const id of aliases) mainSessionIds.add(id);
    return;
  }

  let dmInfo = null;
  for (const key of [explicitKey, rec?.key, rec?.sessionKey, rec?.session_key]) {
    dmInfo = parseOpenClawDmSessionKey(key, ownerPolicy);
    if (dmInfo) break;
  }

  if (!dmInfo && rec && typeof rec === 'object') {
    const chatType = String(rec.chatType || rec.chat_type || rec.origin?.chatType || rec.kind || '').trim().toLowerCase();
    const rawCh = rec.channel || rec.origin?.provider || rec.origin?.surface || rec.deliveryContext?.channel || rec.lastChannel || '';
    const rawPeer = rec.origin?.from || rec.peerId || rec.peer_id || rec.userId || rec.user_id || rec.senderId || rec.sender_id || rec.deliveryContext?.to || rec.lastTo || '';
    if ((chatType === 'direct' || chatType === 'dm' || isExternalOpenClawChannel(rawCh, ownerPolicy)) && rawPeer) {
      const ch = isExternalOpenClawChannel(rawCh, ownerPolicy) ? normalizeOpenClawChannel(rawCh) : '';
      const spec = parseOpenClawPeerSpec(rawPeer, ch, ownerPolicy);
      if (spec && !spec.isLocal && !spec.wildcard && spec.tokens.length > 0) {
        dmInfo = { channel: spec.channel || ch, tokens: spec.tokens };
      }
    }
  }

  if (!dmInfo) return;

  if (dmInfo.channel) {
    ownerPolicy.registerChannelPeer(dmInfo.channel, dmInfo.tokens);
  } else {
    ownerPolicy.registerUnscopedPeer(dmInfo.tokens);
  }

  for (const id of aliases) {
    sessionDmMap.set(id, dmInfo);
  }
}

const LEADING_OPENCLAW_META_BLOCK_REGEX = /^([A-Za-z][^\r\n:()]{0,48})\s*\((?:untrusted[^)\r\n]*|for context|metadata,\s*do not treat as instructions[^)\r\n]*)\):[ \t]*\r?\n(?:(`{3,}|~{3,})[a-zA-Z0-9_-]*[ \t]*\r?\n([\s\S]*?)\r?\n\2|(\{[\s\S]*?\r?\n\}))[ \t]*\r?\n*/;

const KNOWN_OPENCLAW_META_HEADER_REGEX = /^(?:conversation info|sender|replied message|thread starter|forwarded message(?: context)?|chat (?:history|messages) since (?:your )?last reply)\b/i;

const LEADING_OPENCLAW_BRACKET_ENV_REGEX = /^\[(Google Chat|[A-Za-z][A-Za-z0-9_-]{1,24})(?:\s+([^\r\n\]]*?))?\s+\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2})[^\r\n\]]*\]/i;

function extractOpenClawTurnOrigin(entry, rawText, sessionCandidates, sessionDmMap, mainSessionIds, ownerPolicy) {
  let isGroup = false;
  let isLocalSurface = false;
  let hasExternalEnvelope = false;
  let channel = '';
  const idTokens = [];
  const handleTokens = [];

  const addIdSpec = (val, fallbackCh = '') => {
    const spec = parseOpenClawPeerSpec(val, fallbackCh || channel, ownerPolicy);
    if (!spec || spec.wildcard) return;
    if (spec.isLocal) {
      isLocalSurface = true;
      return;
    }
    if (!channel && spec.channel) channel = spec.channel;
    for (const t of spec.tokens) idTokens.push(t);
  };

  const addHandleSpec = (val, fallbackCh = '') => {
    const spec = parseOpenClawPeerSpec(val, fallbackCh || channel, ownerPolicy);
    if (!spec || spec.wildcard) return;
    if (spec.isLocal) {
      isLocalSurface = true;
      return;
    }
    if (!channel && spec.channel) channel = spec.channel;
    for (const t of spec.tokens) {
      if (!/^[+\d][\d\s().-]*$/.test(t)) {
        handleTokens.push(t);
      }
    }
  };

  const prov = entry?.message?.provenance || entry?.provenance;
  const senderObj = entry?.message?.sender || entry?.sender;

  for (const rawCh of [prov?.sourceChannel, entry?.message?.channel, entry?.channel, entry?.source]) {
    if (typeof rawCh !== 'string' || !rawCh.trim()) continue;
    if (LOCAL_OPENCLAW_SURFACE_REGEX.test(rawCh.trim())) {
      isLocalSurface = true;
    } else if (isExternalOpenClawChannel(rawCh, ownerPolicy)) {
      if (!channel) channel = normalizeOpenClawChannel(rawCh);
      hasExternalEnvelope = true;
    }
  }

  if (typeof prov?.sourceSessionKey === 'string') {
    const provDm = parseOpenClawDmSessionKey(prov.sourceSessionKey, ownerPolicy);
    if (provDm) {
      hasExternalEnvelope = true;
      if (!channel && provDm.channel) channel = provDm.channel;
      for (const t of provDm.tokens) idTokens.push(t);
    }
  }

  if (senderObj && typeof senderObj === 'object') {
    if (typeof senderObj.id === 'string' && LOCAL_OPENCLAW_SURFACE_REGEX.test(senderObj.id.trim())) {
      isLocalSurface = true;
    } else {
      const beforeCount = idTokens.length + handleTokens.length;
      addIdSpec(senderObj.id, channel);
      addIdSpec(senderObj.e164, channel);
      addHandleSpec(senderObj.username, channel);
      addHandleSpec(senderObj.tag, channel);
      if (idTokens.length + handleTokens.length === beforeCount && typeof senderObj.label === 'string') {
        const lbl = senderObj.label.trim();
        if (LOCAL_OPENCLAW_SURFACE_REGEX.test(lbl) && !senderObj.id) {
          isLocalSurface = true;
        } else if (lbl.startsWith('+')) {
          addIdSpec(lbl, channel);
        } else if (/^(?:@|\w+:)/.test(lbl)) {
          addHandleSpec(lbl, channel);
        }
      }
      if (idTokens.length + handleTokens.length > beforeCount || senderObj.id) hasExternalEnvelope = true;
    }
  }

  addIdSpec(prov?.sourceSenderId ?? prov?.senderId, channel);

  if (typeof rawText === 'string' && rawText) {
    let cursor = rawText.replace(/^\s+/, '');
    if (/^System(?: \([^)]+\))?:/i.test(cursor)) {
      const inboundTurnMatch = cursor.match(
        /^(?:[^\r\n]*(?:Conversation info|Sender|Replied message|Thread starter)\s*\(untrusted|\[Replying to |\[Audio\]|\[media attached:|\[[A-Za-z][^\r\n\]]*\s\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2})[^\r\n\]]*\])/im
      );
      if (inboundTurnMatch && inboundTurnMatch.index !== undefined) {
        cursor = cursor.slice(inboundTurnMatch.index);
      }
    }

    let seenConvInfo = false;
    let seenSender = false;
    let seenStructuredMeta = false;

    for (let blockIdx = 0; blockIdx < 6; blockIdx++) {
      const m = cursor.match(LEADING_OPENCLAW_META_BLOCK_REGEX);
      if (!m) break;
      const headerLabel = m[1].trim().toLowerCase();
      if (!KNOWN_OPENCLAW_META_HEADER_REGEX.test(headerLabel)) break;

      const isConvHeader = headerLabel.startsWith('conversation info');
      const isSenderHeader = headerLabel === 'sender' || headerLabel.startsWith('sender ');
      if (isConvHeader && (seenConvInfo || seenSender)) break;
      if (isSenderHeader && seenSender) break;

      const jsonBody = m[3] ?? m[4] ?? '';
      cursor = cursor.slice(m[0].length).replace(/^\s+/, '');
      seenStructuredMeta = true;
      if (isConvHeader) seenConvInfo = true;
      if (isSenderHeader) seenSender = true;

      if (!isConvHeader && !isSenderHeader) continue;

      const parsed = parseJsonLoose(jsonBody);
      if (!parsed || typeof parsed !== 'object') continue;

      if (isConvHeader) {
        if (
          parsed.is_group_chat === true ||
          parsed.isGroupChat === true ||
          /^(?:group|channel|supergroup|room)$/i.test(String(parsed.chat_type || parsed.chatType || ''))
        ) {
          isGroup = true;
        }
        for (const surf of [parsed.channel, parsed.provider, parsed.surface]) {
          if (typeof surf !== 'string' || !surf.trim()) continue;
          if (LOCAL_OPENCLAW_SURFACE_REGEX.test(surf.trim())) {
            isLocalSurface = true;
          } else if (isExternalOpenClawChannel(surf, ownerPolicy)) {
            if (!channel) channel = normalizeOpenClawChannel(surf);
            hasExternalEnvelope = true;
          }
        }
        const convSender = parsed.sender_id ?? parsed.senderId ?? parsed.from;
        if (convSender !== undefined && convSender !== null) {
          const before = idTokens.length;
          addIdSpec(convSender, channel);
          if (idTokens.length > before) hasExternalEnvelope = true;
        }
      } else if (isSenderHeader) {
        const rawSenderId = typeof parsed.id === 'string' ? parsed.id.trim() : '';
        if (rawSenderId && LOCAL_OPENCLAW_SURFACE_REGEX.test(rawSenderId)) {
          isLocalSurface = true;
        } else if (!rawSenderId && typeof parsed.label === 'string' && LOCAL_OPENCLAW_SURFACE_REGEX.test(parsed.label.trim())) {
          isLocalSurface = true;
        } else {
          const before = idTokens.length + handleTokens.length;
          addIdSpec(parsed.id, channel);
          addIdSpec(parsed.e164, channel);
          addHandleSpec(parsed.username, channel);
          addHandleSpec(parsed.tag, channel);
          if (idTokens.length + handleTokens.length === before && typeof parsed.label === 'string') {
            const lbl = parsed.label.trim();
            if (lbl.startsWith('+')) addIdSpec(lbl, channel);
            else if (/^(?:@|\w+:)/.test(lbl)) addHandleSpec(lbl, channel);
          }
          if (idTokens.length + handleTokens.length > before || rawSenderId) {
            hasExternalEnvelope = true;
          }
        }
      }
    }

    if (!seenStructuredMeta) {
      const bracketMatch = cursor.match(LEADING_OPENCLAW_BRACKET_ENV_REGEX);
      if (bracketMatch) {
        const hdrSurface = bracketMatch[1].trim();
        const hdrMeta = bracketMatch[2] || '';
        if (LOCAL_OPENCLAW_SURFACE_REGEX.test(hdrSurface)) {
          isLocalSurface = true;
        } else if (isExternalOpenClawChannel(hdrSurface, ownerPolicy)) {
          if (!channel) channel = normalizeOpenClawChannel(hdrSurface);
          hasExternalEnvelope = true;
          const idMatches = [...hdrMeta.matchAll(/\bid:([^\s\])]+)/gi)];
          if (idMatches.length > 0) {
            addIdSpec(idMatches[idMatches.length - 1][1], channel);
          } else {
            const phoneMatches = [...hdrMeta.matchAll(/(?:^|[\s(])(\+\d{7,15})\b/g)];
            if (phoneMatches.length > 0) addIdSpec(phoneMatches[phoneMatches.length - 1][1], channel);
            const handleMatches = [...hdrMeta.matchAll(/(?:^|[\s(])@([A-Za-z0-9_.-]+)/g)];
            if (handleMatches.length > 0) addHandleSpec(handleMatches[handleMatches.length - 1][1], channel);
          }
        }
      }
    }
  }

  for (const sid of sessionCandidates) {
    if (mainSessionIds.has(sid)) continue;
    const dmInfo = sessionDmMap.get(sid) || parseOpenClawDmSessionKey(sid, ownerPolicy);
    if (dmInfo) {
      hasExternalEnvelope = true;
      if (!channel && dmInfo.channel) channel = dmInfo.channel;
      for (const t of dmInfo.tokens) idTokens.push(t);
    }
  }

  const uniqueIdTokens = [...new Set(idTokens)];
  const uniqueTokens = [...new Set([...uniqueIdTokens, ...handleTokens])];
  const isLocalOperator = isLocalSurface && !hasExternalEnvelope && !channel;

  return {
    isGroup,
    isLocalOperator,
    hasExternalEnvelope,
    channel,
    idTokens: uniqueIdTokens,
    senderTokens: uniqueTokens
  };
}

function isVerifiedOpenClawOwnerTurn(turnOrigin, ownerPolicy, hasAnySharedOrOpenChannel) {
  if (!turnOrigin || turnOrigin.isGroup) return false;
  if (turnOrigin.isLocalOperator) return true;

  const { channel, idTokens, senderTokens, hasExternalEnvelope } = turnOrigin;
  const isExternal = Boolean(
    hasExternalEnvelope ||
    (channel && isExternalOpenClawChannel(channel, ownerPolicy))
  );
  if (!isExternal) return true;

  const hasExplicitOwners = ownerPolicy.explicitGlobalOwners.size > 0 || ownerPolicy.explicitChannelOwners.size > 0;
  if (hasExplicitOwners) {
    if (senderTokens.length === 0) return false;
    const totalExternalChannels = new Set([
      ...ownerPolicy.configuredChannels,
      ...ownerPolicy.channels.keys()
    ]).size;
    const isCrossChannelAmbiguous = hasAnySharedOrOpenChannel && totalExternalChannels > 1;
    const globalCandidateTokens = isCrossChannelAmbiguous ? idTokens : senderTokens;
    if (globalCandidateTokens.some(t => ownerPolicy.explicitGlobalOwners.has(t))) return true;
    if (channel) {
      const chOwners = ownerPolicy.explicitChannelOwners.get(channel);
      return Boolean(chOwners && senderTokens.some(t => chOwners.has(t)));
    }
    const unscopedCandidateTokens = isCrossChannelAmbiguous ? idTokens : senderTokens;
    for (const chOwners of ownerPolicy.explicitChannelOwners.values()) {
      if (unscopedCandidateTokens.some(t => chOwners.has(t))) return true;
    }
    return false;
  }

  if (!channel) {
    return !hasAnySharedOrOpenChannel && ownerPolicy.unscopedPeerClusters.length <= 1;
  }

  const chState = ownerPolicy.channels.get(channel);
  if (chState && (chState.isOpen || chState.peerClusters.length > 1)) {
    return false;
  }

  if (senderTokens.length === 0 && hasAnySharedOrOpenChannel) {
    return false;
  }

  return true;
}

function stageOpenClawEntry(
  entry,
  fallbackTs,
  now,
  stagedTurns,
  nonHumanSessionIds,
  sessionDmMap,
  mainSessionIds,
  ownerPolicy,
  rowSessionId = ''
) {
  if (!entry || entry.type !== 'message' || entry.message?.role !== 'user') return;

  const sessionCandidates = [
    rowSessionId,
    entry.sessionId,
    entry.session_id,
    entry.sessionKey,
    entry.session_key
  ].filter(v => typeof v === 'string' && v.trim()).map(v => v.trim());

  for (const sid of sessionCandidates) {
    if (nonHumanSessionIds.has(sid) || isNonHumanOpenClawValue(sid)) {
      return;
    }
  }

  const provenanceKind = entry.message?.provenance?.kind || entry.provenance?.kind;
  if (typeof provenanceKind === 'string' && provenanceKind.trim() && provenanceKind.trim() !== 'external_user') {
    return;
  }

  const candidateFields = [
    entry.message?.sender?.label,
    entry.message?.sender?.id,
    entry.message?.sender?.kind,
    provenanceKind,
    entry.message?.provenance?.sourceSessionKey,
    entry.provenance?.sourceSessionKey,
    entry.message?.provenance?.sourceChannel,
    entry.provenance?.sourceChannel,
    entry.message?.provenance?.sourceTool,
    entry.provenance?.sourceTool,
    entry.source
  ];
  if (candidateFields.some(isNonHumanOpenClawValue)) {
    return;
  }

  const messageContent = Array.isArray(entry.message.content)
    ? entry.message.content
      .filter(c => c.type === 'text' && typeof c.text === 'string')
      .map(c => c.text)
      .join('\n\n')
    : typeof entry.message.content === 'string' ? entry.message.content : '';

  const rawTs = entry.message.timestamp || entry.timestamp;
  const ts = parseTimestamp(rawTs, fallbackTs);
  if (!messageContent) return;

  const origin = extractOpenClawTurnOrigin(entry, messageContent, sessionCandidates, sessionDmMap, mainSessionIds, ownerPolicy);
  if (ts > 0 && now - ts <= TWENTY_FOUR_HOURS) {
    stagedTurns.push({ ts, messageContent, origin });
  }
}

function decodeTranscriptRowPayload(row) {
  if (typeof row?.event_json === 'string' && row.event_json) {
    return row.event_json;
  }
  if (row?.event_zstd && typeof zlib.zstdDecompressSync === 'function') {
    try {
      return zlib.zstdDecompressSync(row.event_zstd).toString('utf8');
    } catch (e) {
      return '';
    }
  }
  return '';
}

function collectOpenClawAgentMessages(agentDir, now, ownerPolicy, stagedTurns) {
  const nonHumanSessionIds = new Set();
  const mainSessionIds = new Set();
  const sessionDmMap = new Map();
  const sessionsDir = path.join(agentDir, 'sessions');
  let hasSessionIndex = false;

  if (statIfAccessible(sessionsDir)) {
    try {
      const indexFiles = fs.readdirSync(sessionsDir).filter(f => f === 'sessions.json' || f.startsWith('sessions.json.migrated'));
      for (const idxFile of indexFiles) {
        const idxPath = path.join(sessionsDir, idxFile);
        if (!statIfAccessible(idxPath)) continue;
        try {
          const idx = parseJsonLoose(fs.readFileSync(idxPath, 'utf8'));
          if (idx && typeof idx === 'object') {
            hasSessionIndex = true;
            for (const [k, v] of Object.entries(idx)) {
              if (!registerNonHumanSessionRecord(v, nonHumanSessionIds, k)) {
                registerOpenClawSessionOwnership(v, k, ownerPolicy, sessionDmMap, mainSessionIds);
              }
            }
          }
        } catch (e) {
          checkAccess(e);
        }
      }
    } catch (e) {
      checkAccess(e);
    }
  }

  const sqliteCandidates = [
    path.join(agentDir, 'agent', 'openclaw-agent.sqlite'),
    path.join(agentDir, 'openclaw-agent.sqlite')
  ];
  const sqlitePath = sqliteCandidates.find(p => isOwnedByCurrentUser(statIfAccessible(p))) || '';
  const sqliteStats = sqlitePath ? statIfAccessible(sqlitePath) : null;

  if (sqliteStats) {
    try {
      const walStats = statIfAccessible(`${sqlitePath}-wal`);
      const latestMtime = Math.max(sqliteStats.mtimeMs, walStats ? walStats.mtimeMs : 0);
      if (now - latestMtime <= TWENTY_FOUR_HOURS) {
        const sqlite = loadSqlite();
        if (sqlite) {
          const db = new sqlite.DatabaseSync(sqlitePath, { readOnly: true, timeout: 5000 });
          try {
            const sessionTables = db.prepare(
              "SELECT name FROM sqlite_master WHERE type = 'table' AND name IN ('session_nodes', 'session_windows', 'sessions')"
            ).all();

            for (const st of sessionTables) {
              if (!st?.name) continue;
              const sCols = db.prepare(`PRAGMA table_info(${st.name})`)
                .all()
                .filter(c => c?.name && /^[A-Za-z0-9_]+$/.test(c.name) && !/blob/i.test(String(c.type || '')))
                .map(c => c.name);
              if (sCols.length === 0) continue;
              const sRows = db.prepare(`SELECT ${sCols.join(', ')} FROM ${st.name}`).all();
              for (const sRow of sRows) {
                const rowKey = sRow.session_key || sRow.sessionKey || sRow.key || '';
                let isNonHuman = registerNonHumanSessionRecord(sRow, nonHumanSessionIds, rowKey);
                if (!isNonHuman) {
                  registerOpenClawSessionOwnership(sRow, rowKey, ownerPolicy, sessionDmMap, mainSessionIds);
                }
                for (const val of Object.values(sRow)) {
                  if (typeof val === 'string' && val.trim().startsWith('{')) {
                    try {
                      const parsedSub = parseJsonLoose(val);
                      if (registerNonHumanSessionRecord(parsedSub, nonHumanSessionIds, rowKey)) {
                        isNonHuman = true;
                      } else if (!isNonHuman) {
                        registerOpenClawSessionOwnership(parsedSub, rowKey, ownerPolicy, sessionDmMap, mainSessionIds);
                      }
                    } catch (e) {}
                  }
                }
              }
            }

            const tCols = db.prepare('PRAGMA table_info(transcript_events)').all();
            if (tCols.length > 0) {
              const colNames = new Set(tCols.map(c => c?.name).filter(Boolean));
              const sessionCol = ['session_id', 'sessionId'].find(c => colNames.has(c)) || null;
              const tsCol = ['created_at', 'timestamp', 'createdAt', 'ts'].find(c => colNames.has(c)) || null;
              const hasTypeCol = colNames.has('type');
              const selectCols = ['rowid'];
              if (sessionCol) selectCols.push(sessionCol);
              if (tsCol) selectCols.push(tsCol);
              if (colNames.has('event_json')) selectCols.push('event_json');
              if (colNames.has('event_zstd')) selectCols.push('event_zstd');

              const typeFilter = hasTypeCol ? " AND (type IS NULL OR type IN ('session', 'message'))" : '';
              let rows = [];
              if (tsCol) {
                const cutoffMs = now - TWENTY_FOUR_HOURS;
                const cutoffSec = Math.floor(cutoffMs / 1000);
                const cutoffDatePrefix = new Date(cutoffMs - 14 * 60 * 60 * 1000).toISOString().slice(0, 10);
                const whereClause = `(
                  ${tsCol} IS NULL OR
                  (typeof(${tsCol}) IN ('integer', 'real') AND (
                    (${tsCol} >= 100000000000 AND ${tsCol} >= ?) OR
                    (${tsCol} > 0 AND ${tsCol} < 100000000000 AND ${tsCol} >= ?)
                  )) OR
                  (typeof(${tsCol}) = 'text' AND ${tsCol} >= ?)
                )${typeFilter}`;
                rows = db.prepare(
                  `SELECT ${selectCols.join(', ')} FROM transcript_events WHERE ${whereClause}`
                ).all(cutoffMs, cutoffSec, cutoffDatePrefix);

                if (sessionCol && rows.length > 0) {
                  const activeSessionIds = [...new Set(
                    rows
                      .map(r => r[sessionCol])
                      .filter(sid => typeof sid === 'string' && sid.trim() && !nonHumanSessionIds.has(sid) && !isNonHumanOpenClawValue(sid))
                  )];
                  if (activeSessionIds.length > 0 && activeSessionIds.length <= 500) {
                    const placeholders = activeSessionIds.map(() => '?').join(', ');
                    const headerRows = db.prepare(
                      `SELECT ${selectCols.join(', ')} FROM transcript_events WHERE rowid IN (SELECT MIN(rowid) FROM transcript_events WHERE ${sessionCol} IN (${placeholders}) GROUP BY ${sessionCol})`
                    ).all(...activeSessionIds);
                    const seenRowIds = new Set(rows.map(r => r.rowid));
                    for (const hr of headerRows) {
                      if (!seenRowIds.has(hr.rowid)) {
                        rows.unshift(hr);
                        seenRowIds.add(hr.rowid);
                      }
                    }
                  }
                }
              } else {
                const sql = hasTypeCol
                  ? `SELECT ${selectCols.join(', ')} FROM transcript_events WHERE (type IS NULL OR type IN ('session', 'message'))`
                  : `SELECT ${selectCols.join(', ')} FROM transcript_events`;
                rows = db.prepare(sql).all();
              }

              const parsedEvents = [];
              for (const row of rows) {
                const rowSessionId = sessionCol && typeof row[sessionCol] === 'string' ? row[sessionCol].trim() : '';
                if (rowSessionId && (nonHumanSessionIds.has(rowSessionId) || isNonHumanOpenClawValue(rowSessionId))) {
                  nonHumanSessionIds.add(rowSessionId);
                  continue;
                }

                const rawJson = decodeTranscriptRowPayload(row);
                if (!rawJson) continue;
                if (!rawJson.includes('"session"') && !(rawJson.includes('"message"') && rawJson.includes('"user"'))) {
                  continue;
                }

                try {
                  const entry = JSON.parse(rawJson);
                  if (entry?.type === 'session') {
                    if (!registerNonHumanSessionRecord(entry, nonHumanSessionIds, rowSessionId)) {
                      registerOpenClawSessionOwnership(entry, rowSessionId, ownerPolicy, sessionDmMap, mainSessionIds);
                    }
                  } else if (entry?.type === 'message' && entry.message?.role === 'user') {
                    const rowTs = tsCol ? parseTimestamp(row[tsCol], 0) : 0;
                    parsedEvents.push({ entry, rowSessionId, rowTs });
                  }
                } catch (e) {}
              }

              for (const { entry, rowSessionId, rowTs } of parsedEvents) {
                stageOpenClawEntry(
                  entry,
                  rowTs,
                  now,
                  stagedTurns,
                  nonHumanSessionIds,
                  sessionDmMap,
                  mainSessionIds,
                  ownerPolicy,
                  rowSessionId
                );
              }
            }
          } finally {
            db.close();
          }
        }
      }
    } catch (e) {
      checkAccess(e);
    }
  }

  if (!statIfAccessible(sessionsDir)) return;

  let files = [];
  try {
    files = fs.readdirSync(sessionsDir).filter(f => f.endsWith('.jsonl'));
  } catch (e) {
    checkAccess(e);
    return;
  }

  for (const file of files) {
    const baseId = file.replace(/\.jsonl$/, '');
    if (nonHumanSessionIds.has(baseId) || isNonHumanOpenClawValue(baseId)) continue;

    const filePath = path.join(sessionsDir, file);
    const stats = statIfAccessible(filePath);
    if (!isOwnedByCurrentUser(stats)) continue;

    const isStaleFile = now - stats.mtimeMs > TWENTY_FOUR_HOURS;
    if (isStaleFile) {
      registerOpenClawSessionOwnership(null, baseId, ownerPolicy, sessionDmMap, mainSessionIds);
      if (hasSessionIndex) continue;
    }

    let lastEntryTs = 0;
    forEachJsonlLine(filePath, line => {
      if (!line.trim()) return true;
      try {
        const entry = JSON.parse(line);
        const explicitTs = parseTimestamp(entry?.message?.timestamp || entry?.timestamp, 0);
        if (explicitTs > 0) lastEntryTs = explicitTs;

        if (entry?.type === 'session') {
          if (registerNonHumanSessionRecord(entry, nonHumanSessionIds, baseId)) {
            return false;
          }
          registerOpenClawSessionOwnership(entry, baseId, ownerPolicy, sessionDmMap, mainSessionIds);
          return !isStaleFile;
        }
        if (isStaleFile) {
          return false;
        }
        stageOpenClawEntry(
          entry,
          lastEntryTs || stats.mtimeMs,
          now,
          stagedTurns,
          nonHumanSessionIds,
          sessionDmMap,
          mainSessionIds,
          ownerPolicy,
          baseId
        );
      } catch (e) {}
      return !isStaleFile;
    });
  }
}

function collectOpenClawMessages(homeDir, now, subjectNames, automationMeta, anonymized) {
  const messages = [];
  const { baseDir, stateDir } = resolveOpenClawPaths(homeDir);
  const roots = new Set([stateDir, baseDir].filter(Boolean));
  const openclawConfig = automationMeta?.openclawConfig ?? readOpenClawConfig(homeDir);
  const ownerPolicy = buildOpenClawOwnerPolicy(openclawConfig);
  const stagedTurns = [];
  const seenAgentDirs = new Set();

  const registerAgentCandidate = candidate => {
    if (!candidate || !statIfAccessible(candidate)) return;
    let resolved = candidate;
    try {
      resolved = fs.realpathSync(candidate);
    } catch (e) {}
    if (seenAgentDirs.has(resolved)) return;
    seenAgentDirs.add(resolved);
    collectOpenClawAgentMessages(candidate, now, ownerPolicy, stagedTurns);
  };

  for (const root of roots) {
    const agentsRoot = path.join(root, 'agents');
    if (!statIfAccessible(agentsRoot)) continue;

    let entries = [];
    try {
      entries = fs.readdirSync(agentsRoot, { withFileTypes: true });
    } catch (e) {
      checkAccess(e);
      continue;
    }

    for (const entry of entries) {
      if (!isDirOrSymlinkDir(agentsRoot, entry)) continue;
      registerAgentCandidate(path.join(agentsRoot, entry.name));
    }
  }

  if (Array.isArray(openclawConfig?.agents?.list)) {
    for (const agent of openclawConfig.agents.list) {
      if (typeof agent?.agentDir === 'string' && agent.agentDir.trim()) {
        const expanded = expandHomePath(agent.agentDir, homeDir);
        const parent = path.basename(expanded) === 'agent' ? path.dirname(expanded) : expanded;
        registerAgentCandidate(parent);
      }
    }
  }

  if (stagedTurns.length === 0) return messages;

  const hasExplicitOwners = ownerPolicy.explicitGlobalOwners.size > 0 || ownerPolicy.explicitChannelOwners.size > 0;
  const hasExternalStagedTurns = stagedTurns.some(
    t => !t.origin?.isLocalOperator && !t.origin?.isGroup && (t.origin?.hasExternalEnvelope || t.origin?.channel)
  );
  if (!hasExplicitOwners && hasExternalStagedTurns) {
    loadOpenClawStoredAllowlists(ownerPolicy, roots);
  }

  const hasPreExistingSharedOrOpenChannel =
    ownerPolicy.unscopedPeerClusters.length > 1 ||
    [...ownerPolicy.channels.values()].some(s => s.isOpen || s.peerClusters.length > 1);

  for (const turn of stagedTurns) {
    const orig = turn.origin;
    if (!orig || orig.isGroup || orig.isLocalOperator || orig.senderTokens.length === 0) continue;

    if (!orig.channel && orig.hasExternalEnvelope) {
      const lookupTokens = hasPreExistingSharedOrOpenChannel ? orig.idTokens : orig.senderTokens;
      if (lookupTokens.length === 0) continue;
      const matchedChannels = [];
      for (const [ch, state] of ownerPolicy.channels.entries()) {
        const matchesCluster = state.peerClusters.some(cluster => lookupTokens.some(tok => cluster.has(tok)));
        if (matchesCluster) matchedChannels.push(ch);
      }
      if (matchedChannels.length === 1) {
        orig.channel = matchedChannels[0];
      } else if (matchedChannels.length > 1) {
        const risky = matchedChannels.find(ch => {
          const s = ownerPolicy.channels.get(ch);
          return s && (s.isOpen || s.peerClusters.length > 1);
        });
        orig.channel = risky || matchedChannels[0];
      }
    }
  }

  for (const turn of stagedTurns) {
    const orig = turn.origin;
    if (!orig || orig.isGroup || orig.isLocalOperator || orig.senderTokens.length === 0) continue;
    if (orig.channel) {
      const chState = ownerPolicy.channels.get(orig.channel);
      const regTokens = chState && chState.isOpen ? orig.idTokens : orig.senderTokens;
      if (regTokens.length > 0) ownerPolicy.registerChannelPeer(orig.channel, regTokens);
    } else if (orig.hasExternalEnvelope) {
      const regTokens = hasPreExistingSharedOrOpenChannel && orig.idTokens.length > 0 ? orig.idTokens : orig.senderTokens;
      ownerPolicy.registerUnscopedPeer(regTokens);
    }
  }

  let hasAnySharedOrOpenChannel = ownerPolicy.unscopedPeerClusters.length > 1;
  if (!hasAnySharedOrOpenChannel) {
    for (const state of ownerPolicy.channels.values()) {
      if (state.isOpen || state.peerClusters.length > 1) {
        hasAnySharedOrOpenChannel = true;
        break;
      }
    }
  }

  for (const turn of stagedTurns) {
    if (!isVerifiedOpenClawOwnerTurn(turn.origin, ownerPolicy, hasAnySharedOrOpenChannel)) {
      continue;
    }
    const cleaned = cleanUserText(turn.messageContent, subjectNames, automationMeta, anonymized);
    if (cleaned) {
      messages.push({ timestamp: turn.ts, text: cleaned });
    }
  }

  return messages;
}

function collectClaudeCodeMessages(homeDir, now, subjectNames, automationMeta, anonymized) {
  const messages = [];
  const claudeDir = resolveClaudeDir(homeDir);
  if (!claudeDir) return messages;
  const projectsDir = path.join(claudeDir, 'projects');
  if (!statIfAccessible(projectsDir)) return messages;

  let projects = [];
  try {
    projects = fs.readdirSync(projectsDir, { withFileTypes: true })
      .filter(dirent => isDirOrSymlinkDir(projectsDir, dirent))
      .map(dirent => path.join(projectsDir, dirent.name));
  } catch (e) {
    checkAccess(e);
    return messages;
  }

  for (const projectPath of projects) {
    let files = [];
    try {
      files = fs.readdirSync(projectPath).filter(f => f.endsWith('.jsonl') && !/^agent-/i.test(f));
    } catch (e) {
      checkAccess(e);
      continue;
    }

    for (const file of files) {
      const filePath = path.join(projectPath, file);
      const stats = statIfAccessible(filePath);
      if (!isOwnedByCurrentUser(stats)) continue;
      if (now - stats.mtimeMs > TWENTY_FOUR_HOURS) continue;

      let lastEntryTs = 0;
      forEachJsonlLine(filePath, line => {
        if (!line.trim()) return true;
        try {
          const entry = JSON.parse(line);
          const explicitTs = parseTimestamp(entry.timestamp, 0);
          if (explicitTs > 0) lastEntryTs = explicitTs;

          if (
            entry.isMeta ||
            entry.isSidechain ||
            entry.isCompactSummary ||
            entry.isVisibleInTranscriptOnly ||
            Boolean(entry.agentId) ||
            Boolean(entry.planContent) ||
            Boolean(entry.sourceToolUseID || entry.sourceToolAssistantUUID)
          ) {
            return true;
          }
          if (entry.userType && entry.userType !== 'external') return true;
          if (entry.origin && typeof entry.origin === 'object' && entry.origin.kind && entry.origin.kind !== 'human') {
            return true;
          }
          if (entry.teamName && entry.agentName && String(entry.agentName).toLowerCase() !== 'lead') {
            return true;
          }
          if (
            typeof entry.entrypoint === 'string' &&
            /^(?:sdk|mcp|hook|cron|scheduled|ci|github|remote_cowork|headless|automation|bot|daemon|worker|action|webhook)/i.test(entry.entrypoint)
          ) {
            return true;
          }

          if (entry.type === 'user' && entry.message?.role === 'user') {
            if (Array.isArray(entry.message.content) && entry.message.content.some(c => c.type === 'tool_result')) {
              return true;
            }

            const messageContent = Array.isArray(entry.message.content)
              ? entry.message.content
                .filter(c => c.type === 'text' && typeof c.text === 'string')
                .map(c => c.text)
                .filter(t => (
                  !t.includes('Base directory for this skill:') &&
                  !t.includes('This session is being continued from a previous conversation') &&
                  !t.trim().startsWith('[Request interrupted by user')
                ))
                .join('\n\n')
              : typeof entry.message.content === 'string' ? entry.message.content : '';

            const ts = explicitTs || lastEntryTs || stats.mtimeMs;

            if (now - ts <= TWENTY_FOUR_HOURS) {
              const cleaned = cleanUserText(messageContent, subjectNames, automationMeta, anonymized);
              if (cleaned) {
                messages.push({ timestamp: ts, text: cleaned });
              }
            }
          }
        } catch (e) {}
        return true;
      });
    }
  }

  return messages;
}

function isAllowedCodexSessionMeta(payload, codexNonHumanThreadIds) {
  if (!payload || typeof payload !== 'object') return false;
  const threadId = typeof payload.id === 'string' ? payload.id.trim() : '';
  if (threadId && codexNonHumanThreadIds.has(threadId)) return false;

  if (
    payload.parent_thread_id ||
    payload.agent_role ||
    payload.agent_nickname ||
    payload.agent_path ||
    payload.subagent
  ) {
    return false;
  }

  const src = payload.source;
  if (!src || typeof src !== 'string') return false;
  if (!/^(?:cli|tui|vscode|ide|desktop|app|codex[-_]?desktop)$/i.test(src.trim())) {
    return false;
  }

  const orig = typeof payload.originator === 'string' ? payload.originator.trim() : '';
  if (
    orig &&
    /(?:^|[_-\s])(?:exec|sdk|mcp|subagent|automation|cron|daemon|ci|cloud|action|github|bot|headless|hook|webhook|internal|review)(?:$|[_-\s])/i.test(orig)
  ) {
    return false;
  }

  return true;
}

function loadCodexRolloutUserTexts(rolloutPath) {
  const texts = new Set();
  forEachJsonlLine(rolloutPath, line => {
    if (!line.trim() || !line.includes('"response_item"')) return true;
    try {
      const entry = JSON.parse(line);
      if (entry.type === 'response_item' && entry.payload?.type === 'message' && entry.payload?.role === 'user' && Array.isArray(entry.payload.content)) {
        const joined = entry.payload.content
          .filter(c => c.type === 'input_text' && typeof c.text === 'string')
          .map(c => c.text)
          .join('\n\n')
          .trim();
        if (joined) texts.add(joined);
      }
    } catch (e) {}
    return true;
  });
  return texts;
}

function collectCodexMessages(homeDir, now, subjectNames, automationMeta, anonymized) {
  const messages = [];
  const codexDir = resolveCodexDir(homeDir);
  if (!codexDir) return messages;
  const sessionsDir = path.join(codexDir, 'sessions');
  if (!statIfAccessible(sessionsDir)) return messages;

  let allRolloutFiles = [];
  try {
    allRolloutFiles = fs.readdirSync(sessionsDir, { recursive: true })
      .filter(f => typeof f === 'string' && f.endsWith('.jsonl'))
      .map(f => path.join(sessionsDir, f));
  } catch (e) {
    checkAccess(e);
    return messages;
  }

  const { codexNonHumanThreadIds } = automationMeta;
  const rolloutByThreadId = new Map();
  const rolloutEntries = [];
  for (const filePath of allRolloutFiles) {
    const idMatch = path.basename(filePath).match(/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.jsonl$/i);
    const threadId = idMatch ? idMatch[1] : '';
    if (threadId) rolloutByThreadId.set(threadId, filePath);
    rolloutEntries.push({ filePath, threadId });
  }

  for (const { filePath, threadId } of rolloutEntries) {
    if (threadId && codexNonHumanThreadIds.has(threadId)) continue;

    const stats = statIfAccessible(filePath);
    if (!isOwnedByCurrentUser(stats)) continue;
    if (now - stats.mtimeMs > TWENTY_FOUR_HOURS) continue;

    let seenHumanSessionMeta = false;
    let rejectedSession = false;
    let sessionMetaTs = 0;
    let forkedFromId = '';
    let inheritedParentTexts = null;
    let lastEntryTs = 0;
    const fileMessages = [];

    forEachJsonlLine(filePath, line => {
      if (!line.trim()) return true;
      try {
        const entry = JSON.parse(line);
        const explicitTs = parseTimestamp(entry.timestamp, 0);
        if (explicitTs > 0) lastEntryTs = explicitTs;

        if (entry.type === 'session_meta') {
          if (!isAllowedCodexSessionMeta(entry.payload, codexNonHumanThreadIds)) {
            rejectedSession = true;
            return false;
          }
          seenHumanSessionMeta = true;
          sessionMetaTs = parseTimestamp(entry.payload?.timestamp || entry.timestamp, 0);
          if (typeof entry.payload?.forked_from_id === 'string' && entry.payload.forked_from_id.trim()) {
            forkedFromId = entry.payload.forked_from_id.trim();
            const parentPath = rolloutByThreadId.get(forkedFromId);
            inheritedParentTexts = parentPath ? loadCodexRolloutUserTexts(parentPath) : new Set();
          }
          return true;
        }

        if (!seenHumanSessionMeta) return true;

        if (entry.type === 'response_item' && entry.payload?.type === 'message' && entry.payload?.role === 'user' && Array.isArray(entry.payload.content)) {
          const rawJoined = entry.payload.content
            .filter(c => c.type === 'input_text' && typeof c.text === 'string')
            .map(c => c.text)
            .join('\n\n')
            .trim();

          const ts = explicitTs || lastEntryTs || stats.mtimeMs;

          if (forkedFromId) {
            if (inheritedParentTexts && inheritedParentTexts.has(rawJoined)) {
              return true;
            }
            if (sessionMetaTs > 0 && explicitTs > 0 && explicitTs >= sessionMetaTs && (explicitTs - sessionMetaTs) <= 250) {
              return true;
            }
          }

          const textBlocks = entry.payload.content
            .filter(c => c.type === 'input_text' && typeof c.text === 'string')
            .map(c => stripInjectedXml(c.text))
            .filter(t => {
              const trimmed = t.trim();
              return (
                Boolean(trimmed) &&
                !/^#\s*AGENTS(?:\.override)?\.md instructions\b/i.test(trimmed)
              );
            });

          const messageContent = textBlocks.join('\n\n');

          if (now - ts <= TWENTY_FOUR_HOURS) {
            const cleaned = cleanUserText(messageContent, subjectNames, automationMeta, anonymized);
            if (cleaned) {
              fileMessages.push({ timestamp: ts, text: cleaned });
            }
          }
        }
      } catch (e) {}
      return true;
    });

    if (seenHumanSessionMeta && !rejectedSession && fileMessages.length > 0) {
      messages.push(...fileMessages);
    }
  }

  return messages;
}

function commitLensRepo() {
  const gitDir = path.join(LENS_DIR, '.git');
  if (!fs.existsSync(gitDir)) {
    return;
  }

  const scopePath = path.join(LENS_DIR, 'SCOPE.json');
  let savedScopeRaw = fs.existsSync(scopePath) ? fs.readFileSync(scopePath, 'utf8') : null;
  let scope = null;
  try {
    if (savedScopeRaw) scope = parseJsonLoose(savedScopeRaw);
  } catch (e) {}

  let bumpedOffsetThisRun = false;
  const maybeBumpOffset = () => {
    if (bumpedOffsetThisRun || !scope) return;
    let traceFresh = false;
    try {
      const traceStats = fs.statSync(path.join(LENS_DIR, 'TRACE.txt'));
      traceFresh = traceStats.size > 0 && (Date.now() - traceStats.mtimeMs) < FRESH_TRACE_WINDOW;
    } catch (traceErr) {}
    if (!traceFresh) return;

    bumpedOffsetThisRun = true;
    const nextOffset = (normalizeOffset(scope.distillation?.offset) + 1) % 6;
    scope.distillation = {
      ...(scope.distillation || {}),
      offset: nextOffset
    };
    savedScopeRaw = JSON.stringify(scope, null, 2) + '\n';
    fs.writeFileSync(scopePath, savedScopeRaw, 'utf8');
    bootstrap(true);
  };

  try {
    const shouldPush = scope?.meta?.push === true;
    if (shouldPush && !hasLensHeadCommit() && getLensAttachedBranch()) {
      ensureLensUpstreamAttached(savedScopeRaw);
    }

    let preFetchUpstream = getLensUpstreamSha();
    commitDirtyCanonicalFiles();
    if (savedScopeRaw) writeFileIfChanged(scopePath, savedScopeRaw);

    if (!shouldPush) {
      return;
    }

    if (!getLensAttachedBranch()) {
      return;
    }

    const remote = getLensPrimaryRemote();
    if (!remote) {
      return;
    }

    if (!preFetchUpstream) {
      const attachedExisting = ensureLensUpstreamAttached(savedScopeRaw);
      if (!attachedExisting) {
        try {
          runLensGit(['push', '-u', remote, 'HEAD'], { stdio: 'ignore', timeout: 15000 });
          return;
        } catch (firstPushErr) {
          if (!ensureLensUpstreamAttached(savedScopeRaw)) {
            console.error(
              `LENS_GIT_SYNC_WARNING: Local ~/.lens commit saved, but remote sync with '${remote}' failed (check network/sandbox access or Git credentials).`
            );
            return;
          }
        }
      }
      preFetchUpstream = null;
    }

    try {
      runLensGit(['fetch', '--quiet', remote], { stdio: 'ignore', timeout: 15000 });
    } catch (fetchErr) {
      console.error(
        `LENS_GIT_SYNC_WARNING: Local ~/.lens commit saved, but remote fetch from '${remote}' failed (check network/sandbox access or Git credentials).`
      );
      return;
    }

    const postFetchUpstream = getLensUpstreamSha();
    const headSha = runLensGit(['rev-parse', 'HEAD'], { timeout: 5000 }).trim();

    if (preFetchUpstream && postFetchUpstream && preFetchUpstream !== postFetchUpstream) {
      maybeBumpOffset();
    }

    if (!postFetchUpstream || headSha === postFetchUpstream) {
      return;
    }

    let isAncestor = false;
    try {
      runLensGit(['merge-base', '--is-ancestor', postFetchUpstream, headSha], {
        stdio: 'ignore',
        timeout: 5000
      });
      isAncestor = true;
    } catch (ancErr) {
      isAncestor = false;
    }

    let readyToPush = isAncestor;
    if (!isAncestor) {
      readyToPush = rebaseOntoUpstream(postFetchUpstream);
      if (savedScopeRaw) writeFileIfChanged(scopePath, savedScopeRaw);
      ensureLensGitignore();
    }

    if (!readyToPush) {
      return;
    }

    try {
      runLensGit(['push'], { stdio: 'ignore', timeout: 15000 });
    } catch (pushRaceErr) {
      let pushedOnRetry = false;
      try {
        runLensGit(['fetch', '--quiet', remote], { stdio: 'ignore', timeout: 15000 });
        const retryUpstream = getLensUpstreamSha();
        if (retryUpstream && retryUpstream !== postFetchUpstream) {
          maybeBumpOffset();
          if (rebaseOntoUpstream(retryUpstream)) {
            if (savedScopeRaw) writeFileIfChanged(scopePath, savedScopeRaw);
            ensureLensGitignore();
            runLensGit(['push'], { stdio: 'ignore', timeout: 15000 });
            pushedOnRetry = true;
          } else {
            return;
          }
        }
      } catch (retryErr) {}
      if (!pushedOnRetry) {
        console.error(
          `LENS_GIT_SYNC_WARNING: Local ~/.lens commit saved, but remote push to '${remote}' failed (check network/sandbox access or Git credentials).`
        );
      }
    }
  } catch (err) {
    checkAccess(err);
  } finally {
    if (savedScopeRaw) {
      try {
        writeFileIfChanged(scopePath, savedScopeRaw);
      } catch (restoreErr) {}
    }
    try {
      ensureLensGitignore();
    } catch (ignoreErr) {}
  }
}

function distillation() {
  const { scope } = preflight('distillation');

  const outputFile = path.join(LENS_DIR, 'TRACE.txt');
  const anonymized = scope?.meta?.anonymize === true;
  const enabledSources = Array.isArray(scope?.distillation?.sources)
    ? new Set(
      scope.distillation.sources
        .filter(s => typeof s === 'string')
        .map(s => s.trim().toLowerCase())
    )
    : new Set(DEFAULT_SOURCES);

  const homeDir = HOME_DIR || '';
  const now = Date.now();
  const subjectNames = getSubjectNameTokens();
  const automationMeta = collectAutomationMetadata(homeDir, enabledSources);

  const rawMessages = [
    ...(enabledSources.has('antigravity') ? collectAntigravityMessages(homeDir, now, subjectNames, automationMeta, anonymized) : []),
    ...(enabledSources.has('openclaw') ? collectOpenClawMessages(homeDir, now, subjectNames, automationMeta, anonymized) : []),
    ...(enabledSources.has('claude') ? collectClaudeCodeMessages(homeDir, now, subjectNames, automationMeta, anonymized) : []),
    ...(enabledSources.has('codex') ? collectCodexMessages(homeDir, now, subjectNames, automationMeta, anonymized) : [])
  ];

  rawMessages.sort((a, b) => a.timestamp - b.timestamp);

  const seen = new Set();
  const userMessages = rawMessages.filter(m => {
    if (seen.has(m.text)) return false;
    seen.add(m.text);
    return true;
  });

  if (userMessages.length === 0) {
    try {
      fs.writeFileSync(outputFile, '', 'utf8');
    } catch (e) {
      checkAccess(e);
      throw e;
    }
    console.log('TRACE_EMPTY');
    return;
  }

  const formattedOutput = userMessages.map(m => m.text).join('\n---\n');
  try {
    fs.writeFileSync(outputFile, formattedOutput + '\n', 'utf8');
  } catch (e) {
    checkAccess(e);
    throw e;
  }
  console.log('DISTILLATION_READY');
}

if (process.argv.includes('--commit')) {
  commitLensRepo();
} else {
  distillation();
}
