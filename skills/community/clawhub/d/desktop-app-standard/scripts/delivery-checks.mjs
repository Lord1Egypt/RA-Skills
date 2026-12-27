// Read-only source clues. Dynamic configuration and delegated helpers need review.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';

const defaultLanguage = Object.freeze({tauri: 'English', electron: 'en_US', innoMessagesFile: 'compiler:Default.isl'});

export function installerLanguage(policy) {
  const settings = policy?.installerLanguage;
  if (settings === undefined) return defaultLanguage;
  if (!settings || typeof settings !== 'object' || Array.isArray(settings))
    throw new Error('installerLanguage must be an object with tauri, electron, or innoMessagesFile');
  for (const [key, value] of Object.entries(settings)) {
    if (!Object.hasOwn(defaultLanguage, key) || typeof value !== 'string' || !value.trim())
      throw new Error('Invalid installerLanguage setting: ' + key);
  }
  return {...defaultLanguage, ...settings};
}

function mergePatch(original, patch) {
  if (!patch || typeof patch !== 'object' || Array.isArray(patch)) return patch;
  const result = original && typeof original === 'object' && !Array.isArray(original) ? {...original} : {};
  for (const [key, value] of Object.entries(patch)) {
    if (value === null) delete result[key];
    else result[key] = mergePatch(result[key], value);
  }
  return result;
}

function tauriUsesNsis(bundle) {
  const targets = [bundle?.targets ?? 'all'].flat();
  return targets.some(target => target === 'all' || target === 'nsis');
}

function matchesTauriNsisLanguage(bundle, expected) {
  const nsis = bundle?.windows?.nsis;
  const languages = nsis?.languages ?? [defaultLanguage.tauri];
  return Array.isArray(languages) && languages.length === 1
    && languages[0] === expected && (nsis?.displayLanguageSelector ?? false) === false
    && (nsis?.['display-language-selector'] ?? false) === false;
}

// Tauri selects the base file and the Windows overlay independently, in this order.
const tauriBaseFiles = ['tauri.conf.json', 'tauri.conf.json5', 'Tauri.toml'];
const tauriWindowsFiles = ['tauri.windows.conf.json', 'tauri.windows.conf.json5', 'Tauri.windows.toml'];

function parseTauriConfig(file, text) {
  if (file.endsWith('.json')) {
    try {
      const config = JSON.parse(String(text).replace(/^\uFEFF/, ''));
      if (config && typeof config === 'object' && !Array.isArray(config)) return config;
    } catch (cause) {
      throw new Error(file + ': invalid JSON; provide the resolved JSON configuration', {cause});
    }
  }
  throw new Error(file + ': provide the resolved JSON configuration');
}

export function assertTauriNsisLanguage(file, text, expected = defaultLanguage.tauri) {
  const parsed = parseTauriConfig(file, text);
  const dir = path.dirname(file);
  const isOverlay = tauriWindowsFiles.includes(path.basename(file));
  const companion = (isOverlay ? tauriBaseFiles : tauriWindowsFiles)
    .map(name => path.join(dir, name)).find(name => fs.existsSync(name));
  let merged = parsed;
  if (companion) {
    const other = parseTauriConfig(companion, fs.readFileSync(companion, 'utf8'));
    merged = isOverlay ? mergePatch(other, parsed) : mergePatch(parsed, other);
  }
  if (tauriUsesNsis(merged?.bundle) && !matchesTauriNsisLanguage(merged?.bundle, expected)) {
    throw new Error('Tauri NSIS requires bundle.windows.nsis.languages: ["' + expected + '"] and displayLanguageSelector: false');
  }
}

function matchesNsisLanguage(nsis, expected) {
  return Array.isArray(nsis?.installerLanguages) && nsis.installerLanguages.length === 1
    && nsis.installerLanguages[0] === expected && nsis.displayLanguageSelector === false;
}

export function assertNsisLanguage(file, text, expected = defaultLanguage.electron) {
  let options;
  if (/\.json$/.test(file)) {
    const data = JSON.parse(text);
    const config = file.endsWith('package.json') ? data.build : data;
    options = config?.nsis;
  } else {
    // Use the application's parser, including electron-builder's nested dependency.
    // The Skill itself remains dependency-free; never approximate YAML with regexes.
    const require = createRequire(path.resolve(file));
    let yaml;
    try { yaml = require('js-yaml'); }
    catch {
      try {
        const builder = createRequire(require.resolve('electron-builder'));
        yaml = createRequire(builder.resolve('app-builder-lib'))('js-yaml');
      } catch {
        throw new Error('YAML parser unavailable: install the application dependencies or pass its effective builder JSON');
      }
    }
    // js-yaml 5 uses Core by default; retain the merge keys supported by builder
    // configurations under v4 without enabling YAML 1.1 boolean coercion.
    const schema = yaml.CORE_SCHEMA?.withTags && yaml.mergeTag
      ? yaml.CORE_SCHEMA.withTags([yaml.mergeTag]) : yaml.DEFAULT_SCHEMA;
    options = yaml.load(text, {schema})?.nsis;
  }
  if (!matchesNsisLanguage(options, expected))
    throw new Error('NSIS requires installerLanguages: [' + expected + '] and displayLanguageSelector: false in the effective builder config');
}
// Keep the English-only API for existing importers.
export function assertNsisEnglish(file, text) { assertNsisLanguage(file, text); }

export function deliveryFindings(files, language = defaultLanguage) {
  const findings = [];
  const tauriDirs = new Map();
  for (const {file, text} of files) {
    if (/(^|\/)(?:tests?|fixtures|node_modules)\//i.test(file)) continue;
    const add = (id, match, detail, fix) => findings.push({id, file,
      line: match ? text.slice(0, match.index).split('\n').length : null,
      severity: 'P1', confidence: 'heuristic', detail, fix});
    if (/\.cs$/.test(file)) {
      const code = text.replace(/\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, comment => comment.replace(/[^\n]/g, ' '));
      const match = /Path\.Combine\(\s*(?:UpdatesRoot|updatesRoot|updateCacheRoot)\s*,\s*(?:version|tag)\s*\)/.exec(code);
      if (match) add('update-cache-architecture', match,
        '更新缓存仅按版本命名，新增 ARM64 后可能复用旧 x64 完成目录。',
        '按 ProcessArchitecture 选包，缓存键包含架构与版本；旧版无架构缓存不作为新架构的完成缓存。使用 wpf-desktop 的 UpdatePackage.cs 并补跨架构回归。');
    }
    if (/(?:release|publish)[^/]*\.[cm]?js$/i.test(file)) {
      const match = /Object\.keys\(manifests\)/.exec(text);
      if (match && /verifyAssets/.test(text)) add('release-manifest-inventory', match,
        '发布校验从实际读到的 manifests 枚举清单，整份平台清单缺失时可能完全跳过检查。',
        '从配置的必需清单/平台集合枚举，分别断言文件存在、版本、载体和摘要；增加整份清单缺失回归。');
      const skipped = /\.filter\([^\n]*\.digest\s*&&/.exec(text);
      if (skipped) add('release-digest-skipped', skipped,
        '生成摘要时过滤无 digest 的资产，可能生成不完整但成功的校验和。',
        '所有分发文件缺有效 SHA256 时失败；SHA256SUMS 自身排除，重跑仍覆盖同一份完整资产集合。');
    }
    if (/(?:release|publish)[^/]*\.ps1$/i.test(file)) {
      const match = /Get-ChildItem[^\n]*(?:\$artifacts|artifacts)[^\n]*['"]\*\.zip['"]/i.exec(text);
      if (match && /Get-FileHash/.test(text)) add('release-checksum-inventory', match,
        '发布摘要按 artifacts 下所有 ZIP 枚举，可能纳入旧版本或无关压缩包。', '从本次生成的明确资产列表计算摘要，核对文件集合与 CI 上传列表一致。');
      const archive = /Compress-Archive[^\n]*-Path[^\n]*\*/i.exec(text);
      if (archive) add('archive-incomplete-directory', archive, '本地发布脚本通过通配符压缩目录，隐藏文件可能遗漏。', '完整目录用 tar 打包；本地和 CI 调用同一脚本，并对解包内容运行 smoke。');
    }
    if (/\.iss$/i.test(file)) {
      const code = text.replace(/^\s*;.*$/gm, '');
      const languages = /^\[Languages\]\s*\n([\s\S]*?)(?=^\[|$(?![\s\S]))/mi.exec(code)?.[1] ?? '';
      const entries = languages.split(/\r?\n/).filter(line => /^\s*Name:/i.test(line));
      const messagesFile = entries[0]?.match(/(?:^|;)\s*MessagesFile:\s*"(.+?)"/i)?.[1];
      if (entries.length !== 1 || messagesFile?.toLowerCase() !== language.innoMessagesFile.toLowerCase() || !/^ShowLanguageDialog\s*=\s*no\s*$/mi.test(code))
        add('installer-ui-language', null, 'Inno 安装与卸载向导的配置与预期语言不符。',
          '仅保留 ' + language.innoMessagesFile + ' 并设置 ShowLanguageDialog=no，核对两个向导和自定义消息。');
    }
    if (/(^|\/)package\.json$/.test(file) || /electron-builder\.(?:json|json5|ya?ml)$/.test(file)) {
      let config;
      try { const data = JSON.parse(text); config = file.endsWith('package.json') ? data.build : data; } catch { /* YAML is checked as a source clue below. */ }
      const targets = config?.win?.target;
      const usesNsis = config?.nsis || (config?.win && (!targets || (Array.isArray(targets) ? targets : [targets]).some(target => /^(?:nsis|nsis-web)$/.test(typeof target === 'string' ? target : target?.target))));
      if (config && usesNsis) {
        if (!matchesNsisLanguage(config.nsis, language.electron))
          add('installer-ui-language', null, 'Electron NSIS 安装与卸载向导的配置与预期语言不符。',
            '配置 nsis.installerLanguages: [' + language.electron + '] 和 displayLanguageSelector: false，并在 tag 校验中运行配置检查。');
      } else if (/electron-builder\.ya?ml$/.test(file) && /^\s*(?:nsis|win):/m.test(text)) {
        // Static audits never load application dependencies or guess YAML semantics.
        findings.push({id: 'installer-config-unverified', file, line: null, severity: 'notice', confidence: 'unknown',
          detail: 'NSIS YAML 需在应用构建环境中解析并核对覆盖配置；静态扫描不判定安装语言错误。',
          fix: '在应用依赖安装后运行 delivery-checks.mjs --installer <配置路径>，动态配置需提供实际生效的 builder JSON。'});
      }
    }
    const name = path.posix.basename(file);
    if (tauriBaseFiles.includes(name) || tauriWindowsFiles.includes(name)) {
      const dir = path.posix.dirname(file);
      if (!tauriDirs.has(dir)) tauriDirs.set(dir, new Map());
      tauriDirs.get(dir).set(name, {file, text});
    }
  }
  for (const configs of tauriDirs.values()) {
    const base = configs.get(tauriBaseFiles.find(name => configs.has(name)));
    const windows = configs.get(tauriWindowsFiles.find(name => configs.has(name)));
    for (const entry of [base, windows].filter(Boolean)) {
      try { entry.data = parseTauriConfig(entry.file, entry.text); }
      catch {
        findings.push({id: 'installer-config-unverified', file: entry.file, line: null, severity: 'notice', confidence: 'unknown',
          detail: '无法解析此 Tauri 配置，合并后的 Windows 安装器语言未核验。',
          fix: '提供生效的 JSON，核对 bundle.windows.nsis.languages 与 displayLanguageSelector。'});
      }
    }
    if ((base && !base.data) || (windows && !windows.data)) continue;
    const merged = base && windows ? mergePatch(base.data, windows.data) : (base?.data ?? windows?.data);
    if (!merged || !tauriUsesNsis(merged.bundle) || matchesTauriNsisLanguage(merged.bundle, language.tauri)) continue;
    const targetFile = windows && (windows.data?.bundle?.windows?.nsis !== undefined || windows.data?.bundle?.targets !== undefined || !base)
      ? windows.file : base.file;
    findings.push({id: 'installer-ui-language', file: targetFile, line: null, severity: 'P1', confidence: 'heuristic',
      detail: 'Tauri NSIS 安装与卸载向导的配置与预期语言不符。',
      fix: '配置 bundle.windows.nsis.languages: ["' + language.tauri + '"]（英文可省略）并保持 displayLanguageSelector: false。'});
  }
  return findings;
}

const isMain = import.meta.main ?? (process.argv[1] && fs.existsSync(process.argv[1])
  && fs.realpathSync(process.argv[1]) === fs.realpathSync(import.meta.filename));
if (isMain) {
  try {
    const [option, file, policyOption, policyFile, ...extra] = process.argv.slice(2);
    if (option !== '--installer' || !file || extra.length || (policyOption !== undefined && (policyOption !== '--policy' || !policyFile)))
      throw new Error('Usage: delivery-checks.mjs --installer <builder or tauri config> [--policy <desktop policy JSON>]');
    const policyPath = policyFile ?? '.desktop-policy.json';
    const usePolicy = policyFile !== undefined || fs.existsSync(policyPath);
    const policy = usePolicy ? JSON.parse(fs.readFileSync(policyPath, 'utf8').replace(/^\uFEFF/, '')) : {};
    const expected = installerLanguage(policy);
    const text = fs.readFileSync(file, 'utf8');
    if (/(?:^|[\\/])(?:tauri(?:\.windows)?\.conf\.json5?|Tauri(?:\.windows)?\.toml)$/.test(file)) {
      assertTauriNsisLanguage(file, text, expected.tauri);
    } else {
      assertNsisLanguage(file, text, expected.electron);
    }
  } catch (error) { console.error(error.message); process.exitCode = 1; }
}
