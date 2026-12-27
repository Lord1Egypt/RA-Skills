// Everything framecraft asks ffmpeg to do: encode frames, join parts, mix audio, make GIFs.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export function ffmpegPath() {
  const env = process.env.FRAMECRAFT_FFMPEG || process.env.FFMPEG_PATH;
  if (env && existsSync(env)) return env;
  const r = spawnSync(process.platform === 'win32' ? 'where' : 'which', ['ffmpeg'], { encoding: 'utf8' });
  const p = r.status === 0 ? r.stdout.split(/\r?\n/)[0].trim() : '';
  return p || null;
}

export function run(args, { input } = {}) {
  const ff = ffmpegPath();
  if (!ff) throw new Error('ffmpeg not found. Install it (https://ffmpeg.org/download.html) or set FRAMECRAFT_FFMPEG.');
  return new Promise((resolve, reject) => {
    const p = spawn(ff, ['-hide_banner', '-loglevel', 'error', '-y', ...args], { stdio: [input ? 'pipe' : 'ignore', 'ignore', 'pipe'] });
    let err = '';
    p.stderr.on('data', (d) => { err = (err + d).slice(-6000); });
    p.on('error', reject);
    p.on('exit', (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg failed (${code}): ${err.trim()}`))));
    if (input) input(p.stdin);
  });
}

// Video codec settings for each output kind. `alpha` keeps transparency.
export function codecArgs(kind, { alpha = false, crf } = {}) {
  const even = ['-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2'];
  if (kind === 'webm') return [...even, '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', String(crf ?? 30), '-row-mt', '1', '-pix_fmt', alpha ? 'yuva420p' : 'yuv420p'];
  if (kind === 'mov') return ['-c:v', 'prores_ks', '-profile:v', alpha ? '4444' : '3', '-pix_fmt', alpha ? 'yuva444p10le' : 'yuv422p10le', '-vendor', 'apl0'];
  return [...even, '-c:v', 'libx264', '-preset', 'medium', '-crf', String(crf ?? 18), '-pix_fmt', 'yuv420p', '-movflags', '+faststart'];
}

// Opens an encoder that takes still images (PNG or JPEG) one by one.
export function frameEncoder({ fps, out, kind, alpha, crf }) {
  let stdin;
  const done = run(['-f', 'image2pipe', '-framerate', String(fps), '-i', '-', ...codecArgs(kind, { alpha, crf }), '-an', out], {
    input: (s) => { stdin = s; },
  });
  return {
    async write(buf) {
      if (!stdin.write(buf)) await new Promise((r) => stdin.once('drain', r));
    },
    async end() { stdin.end(); await done; },
    done,
  };
}

export async function concat(parts, out, listFile) {
  const { writeFileSync } = await import('node:fs');
  writeFileSync(listFile, parts.map((p) => `file '${p.replace(/'/g, "'\\''")}'`).join('\n'));
  await run(['-f', 'concat', '-safe', '0', '-i', listFile, '-c', 'copy', out]);
}

const srcPath = (src) => (src.startsWith('file:') ? fileURLToPath(src) : src);

// Mixes every <audio> clip onto the silent video.
export async function muxAudio(video, media, duration, out, kind) {
  const inputs = ['-i', video];
  const chains = [];
  media.forEach((m, i) => {
    if (m.loop) inputs.push('-stream_loop', '-1');
    inputs.push('-i', srcPath(m.src));
    const len = (m.end != null ? Math.min(m.end, duration) : duration) - m.start;
    if (len <= 0) return;
    const f = [`atrim=start=${m.trim.toFixed(3)}:duration=${len.toFixed(3)}`, 'asetpts=PTS-STARTPTS', 'aresample=48000', 'aformat=channel_layouts=stereo'];
    if (m.fadeIn > 0) f.push(`afade=t=in:st=0:d=${m.fadeIn.toFixed(3)}`);
    if (m.fadeOut > 0) f.push(`afade=t=out:st=${Math.max(0, len - m.fadeOut).toFixed(3)}:d=${m.fadeOut.toFixed(3)}`);
    if (m.volume !== 1) f.push(`volume=${m.volume}`);
    const ms = Math.round(m.start * 1000);
    if (ms > 0) f.push(`adelay=${ms}|${ms}`);
    chains.push(`[${i + 1}:a]${f.join(',')}[a${i}]`);
  });
  if (!chains.length) return false;
  const labels = chains.map((c) => c.slice(c.lastIndexOf('[')));
  const graph = `${chains.join(';')};${labels.join('')}amix=inputs=${labels.length}:normalize=0:dropout_transition=0,apad,atrim=duration=${duration.toFixed(3)}[mix]`;
  const acodec = kind === 'webm' ? ['-c:a', 'libopus', '-b:a', '160k'] : kind === 'mov' ? ['-c:a', 'pcm_s16le'] : ['-c:a', 'aac', '-b:a', '192k'];
  await run([...inputs, '-filter_complex', graph, '-map', '0:v', '-map', '[mix]', '-c:v', 'copy', ...acodec, '-t', duration.toFixed(3), out]);
  return true;
}

export async function toGif(video, out, { fps = 15, width = 720 } = {}) {
  await run(['-i', video, '-filter_complex',
    `fps=${fps},scale=${width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=200:stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle`, out]);
}

export async function tile(images, out, cols) {
  const rows = Math.ceil(images.length / cols);
  const inputs = images.flatMap((p) => ['-i', p]);
  const pads = images.map((_, i) => `[${i}:v]`).join('');
  await run([...inputs, '-filter_complex', `${pads}concat=n=${images.length}:v=1:a=0,tile=${cols}x${rows}:padding=8:margin=8:color=0x222222`, '-frames:v', '1', out]);
}
