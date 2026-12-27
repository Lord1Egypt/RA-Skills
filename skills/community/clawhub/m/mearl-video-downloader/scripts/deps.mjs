import { execFile, spawn } from 'node:child_process';
import { chmodSync, createWriteStream, existsSync, mkdirSync, renameSync, unlinkSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { delimiter, dirname, join } from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { promisify } from 'node:util';
import { managedBinDir, pluginDataDir } from './store.mjs';

const execFileAsync = promisify(execFile);

const YTDLP_RELEASE_BASE = 'https://github.com/yt-dlp/yt-dlp/releases/latest/download';

export function buildAugmentedPath(currentPath = process.env.PATH || '') {
  const extraDirs = [managedBinDir()];
  if (process.platform === 'darwin') {
    extraDirs.push('/opt/homebrew/bin', '/usr/local/bin', join(homedir(), '.local', 'bin'));
  } else if (process.platform === 'linux') {
    extraDirs.push('/usr/local/bin', '/usr/bin', join(homedir(), '.local', 'bin'));
  } else if (process.platform === 'win32') {
    const localAppData = process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local');
    extraDirs.push(join(localAppData, 'Microsoft', 'WinGet', 'Links'));
  }
  const parts = [...extraDirs, ...currentPath.split(delimiter).filter(Boolean)];
  return [...new Set(parts)].join(delimiter);
}

export function binaryName(tool, platform = process.platform) {
  return platform === 'win32' ? `${tool}.exe` : tool;
}

export function ytdlpReleaseAsset(
  platform = process.platform,
  arch = process.arch,
  { hasPython3 = false } = {},
) {
  if (platform === 'darwin') return hasPython3 ? 'yt-dlp' : 'yt-dlp_macos';
  if (platform === 'win32') return 'yt-dlp.exe';
  if (platform === 'linux') {
    if (arch === 'arm64') return 'yt-dlp_linux_aarch64';
    if (arch === 'x64') return 'yt-dlp_linux';
  }
  return null;
}

export function findAllExecutables(tool) {
  const file = binaryName(tool);
  const dirs = buildAugmentedPath().split(delimiter).filter(Boolean);
  const matches = [];
  for (const dir of dirs) {
    const full = join(dir, file);
    if (existsSync(full)) matches.push(full);
  }
  return matches;
}

export function findExecutable(tool) {
  return findAllExecutables(tool)[0] || null;
}

async function readVersion(executable, args) {
  try {
    const { stdout } = await execFileAsync(executable, args, {
      timeout: 5_000,
      env: { ...process.env, PATH: buildAugmentedPath() },
    });
    const firstLine = stdout.split(/\r?\n/).find(line => line.trim()) || '';
    return firstLine.trim() || null;
  } catch {
    return null;
  }
}

export async function findWorkingExecutable(tool, versionArgs) {
  for (const candidate of findAllExecutables(tool)) {
    const version = await readVersion(candidate, versionArgs);
    if (version) return { path: candidate, version };
  }
  return { path: null, version: null };
}

export async function findSuitablePython3() {
  const names = ['python3', 'python3.15', 'python3.14', 'python3.13', 'python3.12', 'python3.11', 'python3.10'];
  const seen = new Set();
  for (const name of names) {
    for (const candidate of findAllExecutables(name)) {
      if (seen.has(candidate)) continue;
      seen.add(candidate);
      try {
        const { stdout } = await execFileAsync(
          candidate,
          ['-c', 'import sqlite3, sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")'],
          { timeout: 4_000, env: { ...process.env, PATH: buildAugmentedPath() } },
        );
        const match = stdout.trim().match(/^(\d+)\.(\d+)$/);
        if (match && (Number(match[1]) > 3 || (Number(match[1]) === 3 && Number(match[2]) >= 10))) {
          return candidate;
        }
      } catch {
        // Try next candidate.
      }
    }
  }
  return null;
}

export async function inspectDependencies() {
  const managedDir = managedBinDir();
  const [ytdlpFound, ffmpegFound] = await Promise.all([
    findWorkingExecutable('yt-dlp', ['--version']),
    findWorkingExecutable('ffmpeg', ['-version']),
  ]);
  const brewPath = process.platform !== 'win32' ? findExecutable('brew') : null;
  const wingetPath = process.platform === 'win32' ? findExecutable('winget') : null;

  const ffmpegVersion = ffmpegFound.version
    ? (ffmpegFound.version.match(/ffmpeg version\s+([^\s]+)/i)?.[1] ?? ffmpegFound.version)
    : null;

  // On macOS, Chrome's Native Host inherits browser quarantine propagation, so running `brew install`
  // inside the extension can taint downloaded `.dylib` bottles. Prefer pure-Python installation when
  // a working Python >= 3.10 is present; otherwise guide the user to run Homebrew in Terminal.
  const canAutoInstallYtdlp =
    process.platform === 'darwin'
      ? Boolean(await findSuitablePython3())
      : Boolean(ytdlpReleaseAsset() || brewPath || wingetPath);
  const canAutoInstallFfmpeg = process.platform !== 'darwin' && Boolean(brewPath || wingetPath);

  return {
    platform: process.platform,
    arch: process.arch,
    managedBinDir: managedDir,
    ytdlp: {
      installed: Boolean(ytdlpFound.path),
      path: ytdlpFound.path,
      version: ytdlpFound.version,
      managed: Boolean(ytdlpFound.path && dirname(ytdlpFound.path) === managedDir),
      canAutoInstall: canAutoInstallYtdlp,
    },
    ffmpeg: {
      installed: Boolean(ffmpegFound.path),
      path: ffmpegFound.path,
      version: ffmpegVersion,
      managed: Boolean(ffmpegFound.path && dirname(ffmpegFound.path) === managedDir),
      canAutoInstall: canAutoInstallFfmpeg,
    },
    packageManager: brewPath ? 'brew' : wingetPath ? 'winget' : null,
  };
}

function runCommandWithProgress(command, args, onProgress, signal) {
  return new Promise((resolvePromise, rejectPromise) => {
    const child = spawn(command, args, {
      env: { ...process.env, PATH: buildAugmentedPath(), HOMEBREW_NO_AUTO_UPDATE: '1' },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    const recent = [];
    const pushLine = chunk => {
      for (const raw of chunk.toString('utf8').split(/\r?\n/)) {
        const line = raw.trim();
        if (!line) continue;
        recent.push(line);
        if (recent.length > 12) recent.shift();
        onProgress?.(line);
      }
    };
    child.stdout.on('data', pushLine);
    child.stderr.on('data', pushLine);
    const onAbort = () => child.kill('SIGTERM');
    signal?.addEventListener('abort', onAbort, { once: true });
    child.on('error', error => {
      signal?.removeEventListener('abort', onAbort);
      rejectPromise(error);
    });
    child.on('close', code => {
      signal?.removeEventListener('abort', onAbort);
      if (signal?.aborted) {
        rejectPromise(new Error('Installation cancelled'));
        return;
      }
      if (code === 0) resolvePromise();
      else rejectPromise(new Error(recent.at(-1) || `${command} exited with code ${code}`));
    });
  });
}

async function downloadFile(url, destPath, onProgress, signal) {
  const response = await fetch(url, { redirect: 'follow', signal });
  if (!response.ok || !response.body) {
    throw new Error(`Download failed (HTTP ${response.status})`);
  }
  const totalBytes = Number(response.headers.get('content-length') || 0);
  mkdirSync(dirname(destPath), { recursive: true });
  const tmpPath = `${destPath}.${process.pid}.download`;
  let received = 0;
  let lastPercent = -1;

  const source = Readable.fromWeb(response.body);
  source.on('data', chunk => {
    received += chunk.length;
    if (totalBytes > 0) {
      const percent = Math.floor((received / totalBytes) * 100);
      if (percent >= lastPercent + 5 || percent === 100) {
        lastPercent = percent;
        const mb = (received / 1024 / 1024).toFixed(1);
        const totalMb = (totalBytes / 1024 / 1024).toFixed(1);
        onProgress?.(`Downloading yt-dlp ${percent}% (${mb} / ${totalMb} MB)`);
      }
    }
  });

  try {
    await pipeline(source, createWriteStream(tmpPath));
    if (process.platform !== 'win32') chmodSync(tmpPath, 0o755);
    renameSync(tmpPath, destPath);
  } catch (error) {
    try {
      if (existsSync(tmpPath)) unlinkSync(tmpPath);
    } catch {
      // Ignore cleanup errors.
    }
    throw error;
  }
}

async function installWithPythonVenv(python3Path, onProgress, signal) {
  const venvDir = join(pluginDataDir(), 'venv');
  const venvBin = join(venvDir, process.platform === 'win32' ? 'Scripts' : 'bin');
  const venvPip = join(venvBin, binaryName('pip'));
  const venvYtdlp = join(venvBin, binaryName('yt-dlp'));
  const binDir = managedBinDir();
  const wrapperPath = join(binDir, binaryName('yt-dlp'));

  if (!existsSync(venvPip)) {
    onProgress?.('Creating isolated Python environment...');
    await runCommandWithProgress(python3Path, ['-m', 'venv', venvDir], onProgress, signal);
  }
  onProgress?.('Installing yt-dlp[default] and pycryptodomex via pip...');
  await runCommandWithProgress(
    venvPip,
    [
      'install',
      '--upgrade',
      '--no-input',
      '--disable-pip-version-check',
      'yt-dlp[default]',
      'pycryptodomex',
    ],
    onProgress,
    signal,
  );
  mkdirSync(binDir, { recursive: true });
  const quote = value => `'${String(value).replaceAll("'", "'\\''")}'`;
  writeFileSync(wrapperPath, `#!/bin/sh\nexec ${quote(venvYtdlp)} "$@"\n`, 'utf8');
  chmodSync(wrapperPath, 0o755);
  const version = await readVersion(wrapperPath, ['--version']);
  if (!version) throw new Error('Installed yt-dlp failed to execute.');
  onProgress?.(`yt-dlp ${version} installed`);
  return wrapperPath;
}

async function installZipappWithPython(python3Path, onProgress, signal) {
  const dir = managedBinDir();
  const pyzPath = join(dir, 'yt-dlp.pyz');
  const wrapperPath = join(dir, binaryName('yt-dlp'));
  const url = `${YTDLP_RELEASE_BASE}/yt-dlp`;
  onProgress?.('Downloading yt-dlp Python package from GitHub Releases...');
  await downloadFile(url, pyzPath, onProgress, signal);
  const quote = value => `'${String(value).replaceAll("'", "'\\''")}'`;
  const wrapper = `#!/bin/sh\nexec ${quote(python3Path)} ${quote(pyzPath)} "$@"\n`;
  writeFileSync(wrapperPath, wrapper, 'utf8');
  chmodSync(wrapperPath, 0o755);
  const version = await readVersion(wrapperPath, ['--version']);
  if (!version) throw new Error('Downloaded yt-dlp failed to execute with local Python 3.');
  onProgress?.(`yt-dlp ${version} installed`);
  return wrapperPath;
}

export async function installYtdlp(onProgress, signal) {
  const brew = process.platform !== 'win32' ? findExecutable('brew') : null;
  const dest = join(managedBinDir(), binaryName('yt-dlp'));

  // On macOS, only install pure-Python yt-dlp into an isolated venv via a verified Python >= 3.10.
  // Never download Mach-O binaries or run `brew install` under Chrome's quarantine-propagating Native Host.
  if (process.platform === 'darwin') {
    const python3 = await findSuitablePython3();
    if (python3) {
      try {
        return await installWithPythonVenv(python3, onProgress, signal);
      } catch (venvError) {
        if (signal?.aborted) throw venvError;
        onProgress?.('pip install failed, falling back to official zipapp...');
        return installZipappWithPython(python3, onProgress, signal);
      }
    }
    throw new Error(
      'No working Python 3.10+ found. Please run `brew install yt-dlp` in Terminal to avoid macOS Gatekeeper warnings.',
    );
  }

  const asset = ytdlpReleaseAsset(process.platform, process.arch);
  if (asset) {
    const url = `${YTDLP_RELEASE_BASE}/${asset}`;
    onProgress?.(`Downloading ${asset} from GitHub Releases...`);
    try {
      await downloadFile(url, dest, onProgress, signal);
      onProgress?.('yt-dlp installed');
      return dest;
    } catch (downloadError) {
      if (signal?.aborted) throw downloadError;
      if (brew) {
        onProgress?.('Direct download failed, falling back to Homebrew...');
        await runCommandWithProgress(brew, ['install', 'yt-dlp'], onProgress, signal);
        return (await findWorkingExecutable('yt-dlp', ['--version'])).path;
      }
      throw downloadError;
    }
  }
  if (brew) {
    onProgress?.('Installing yt-dlp via Homebrew...');
    await runCommandWithProgress(brew, ['install', 'yt-dlp'], onProgress, signal);
    return (await findWorkingExecutable('yt-dlp', ['--version'])).path;
  }
  const winget = process.platform === 'win32' ? findExecutable('winget') : null;
  if (winget) {
    onProgress?.('Installing yt-dlp via winget...');
    await runCommandWithProgress(
      winget,
      ['install', '-e', '--id', 'yt-dlp.yt-dlp', '--accept-source-agreements', '--accept-package-agreements'],
      onProgress,
      signal,
    );
    return (await findWorkingExecutable('yt-dlp', ['--version'])).path;
  }
  throw new Error('Automatic yt-dlp installation is not supported on this platform. Please install yt-dlp manually.');
}

export async function installFfmpeg(onProgress, signal) {
  if (process.platform === 'darwin') {
    throw new Error(
      'Please run `brew install ffmpeg` in Terminal so macOS does not quarantine downloaded libraries.',
    );
  }
  const brew = process.platform !== 'win32' ? findExecutable('brew') : null;
  if (brew) {
    onProgress?.('Installing ffmpeg via Homebrew...');
    await runCommandWithProgress(brew, ['install', 'ffmpeg'], onProgress, signal);
    return findExecutable('ffmpeg');
  }
  const winget = process.platform === 'win32' ? findExecutable('winget') : null;
  if (winget) {
    onProgress?.('Installing ffmpeg via winget...');
    await runCommandWithProgress(
      winget,
      ['install', '-e', '--id', 'Gyan.FFmpeg', '--accept-source-agreements', '--accept-package-agreements'],
      onProgress,
      signal,
    );
    return findExecutable('ffmpeg');
  }
  throw new Error('Automatic ffmpeg installation requires winget on Windows. On Linux, install ffmpeg via your system package manager.');
}

export async function setupDependencies(target = 'all', onProgress, signal) {
  const normalized = ['all', 'yt-dlp', 'ffmpeg'].includes(target) ? target : 'all';
  const before = await inspectDependencies();
  const installed = [];

  if (
    (normalized === 'all' && !before.ytdlp.installed && before.ytdlp.canAutoInstall) ||
    normalized === 'yt-dlp'
  ) {
    await installYtdlp(onProgress, signal);
    installed.push('yt-dlp');
  }

  if (
    (normalized === 'all' && !before.ffmpeg.installed && before.ffmpeg.canAutoInstall) ||
    (normalized === 'ffmpeg' && !before.ffmpeg.installed)
  ) {
    await installFfmpeg(onProgress, signal);
    installed.push('ffmpeg');
  }

  const status = await inspectDependencies();
  return { installed, status };
}
