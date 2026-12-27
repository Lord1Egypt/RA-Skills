#!/usr/bin/env python3
# printf-style formats are kept on purpose: '%d' prints a float duration as a whole number, where format's ':d'
# would raise, and the script stays readable on Python 3.8.
# ruff: noqa: UP031, B905 (zip has no strict= before Python 3.10)
"""Join audio files into one .m4b audiobook with chapters, cover and tags.

  m4b.py plan  FOLDER                 show parts in order, chapters, cover, settings
  m4b.py build FOLDER -o OUT.m4b [options]
  m4b.py check OUT.m4b [--parts N]    read the result back and report problems
  m4b.py pauses FILE [--min SECONDS]  long silences in one file: where chapters may begin

Needs ffmpeg and ffprobe on PATH. Python 3.8+, standard library only.
Exit codes: 0 ok, 1 problem found by check, 2 bad arguments or input,
3 ffmpeg/ffprobe missing, 4 ffmpeg failed.
"""
# ffmpeg and ffprobe run by name from PATH, each with a fixed argument list and no shell; the only variable
# parts are the paths of the person's own files (bandit B404, B603, B607 below).
import argparse
import json
import os
import re
import shutil
import signal
import subprocess  # nosec B404
import sys
import tempfile

AUDIO = ('.mp3', '.m4a', '.m4b', '.aac', '.ogg', '.opus', '.flac', '.wav', '.wma', '.aif', '.aiff')
COVERS = ('cover', 'folder', 'front', 'album')


def die(msg, code=2):
    print('error: ' + msg, file=sys.stderr)
    sys.exit(code)


def need_tools():
    for t in ('ffmpeg', 'ffprobe'):
        if not shutil.which(t):
            die(t + ' not found. Install ffmpeg (macOS: brew install ffmpeg; Windows: winget install ffmpeg; '
                'Linux: the ffmpeg package), then run again.', 3)


def natkey(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams',  # nosec B603 B607
                        '-show_chapters', os.path.abspath(path)], capture_output=True, encoding='utf-8', errors='replace', check=False)
    if r.returncode:
        die('ffprobe cannot read ' + path + ': ' + r.stderr.strip()[:200])
    return json.loads(r.stdout)


def tags_of(d):
    t = {k.lower(): v for k, v in d.get('format', {}).get('tags', {}).items()}
    for s in d.get('streams', []):
        for k, v in s.get('tags', {}).items():
            t.setdefault(k.lower(), v)
    return t


def tracknum(t):
    m = re.match(r'\s*(\d+)', t.get('track', ''))
    return int(m.group(1)) if m else None


NUMBER = r'^\s*\d{1,4}(?![\d,])'  # «01 - Name», but not «20,000 Leagues»


def clean_title(s, numbered):
    """NUMBERED: most titles begin with a number, so it is the track's; else only one set off by a mark
    is cut («01 - Name»), and «12 Angry Men» keeps its own."""
    s = re.sub(r'[_]+', ' ', s)
    s = re.sub(NUMBER + (r'\s*[-.:)]?\s*' if numbered else r'\s*[-.:)]\s+'), '', s)
    return re.sub(r'\s+', ' ', s).strip(' -.')


SEPS = {'-', '–', '—', ':', '|', '/'}


def strip_common(titles):
    """Remove a part every title shares at the start or end ('Moby Dick - ', ' - Herman Melville'),
    cut only at a separator, so 'Chapter 1' keeps its word."""
    if len(titles) < 2:
        return titles
    w = [t.split(' ') for t in titles]
    pre = 0
    while all(len(x) > pre + 1 for x in w) and len({x[pre] for x in w}) == 1:
        pre += 1
    cut = max([i + 1 for i in range(pre) if w[0][i] in SEPS] or [0])
    suf = 0
    while all(len(x) > cut + suf + 1 for x in w) and len({x[-1 - suf] for x in w}) == 1:
        suf += 1
    tail = max([i + 1 for i in range(suf) if w[0][-1 - i] in SEPS] or [0])
    out = [' '.join(x[cut:len(x) - tail]).strip(' -.') for x in w]
    return out if all(out) else titles


def side_is_silent(path, ch):
    """True when a 'stereo' file carries the same sound in both channels (L-R far below L+R)."""
    if ch != 2:
        return False
    def level(expr):
        r = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-t', '300', '-i', path, '-af',  # nosec B603 B607
                            'pan=mono|c0=' + expr + ',volumedetect', '-f', 'null', '-'],
                           capture_output=True, encoding='utf-8', errors='replace', check=False)
        m = re.search(r'mean_volume: (-?[\d.]+|-inf) dB', r.stderr)
        return -200.0 if not m or m.group(1) == '-inf' else float(m.group(1))
    return level('0.5*c0-0.5*c1') < level('0.5*c0+0.5*c1') - 30


def audio_files(folder):
    """Names of the parts, relative to FOLDER, and what the person should hear about the choice."""
    top, deep, warn = [], [], []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for n in files:
            if n.lower().endswith(AUDIO) and not n.startswith('.'):
                rel = os.path.relpath(os.path.join(root, n), folder)
                (deep if os.path.dirname(rel) else top).append(rel)
    if top and deep:
        warn.append('%d audio files in subfolders are left out: %s' % (len(deep), ', '.join(
            sorted({os.path.dirname(n) for n in deep}, key=natkey)[:5])))
    names = top or deep  # CD1, CD2, ... with nothing beside them: the discs in order
    homes = sorted({os.path.dirname(n) for n in names}, key=natkey)
    if len(homes) > 1 and not all(re.search(r'\d', os.path.basename(h)) for h in homes):
        die('several folders that do not look like the discs of one book: %s; give the folder of one book' % ', '.join(homes[:6]))
    whole = [n for n in names if n.lower().endswith('.m4b')]
    if 0 < len(whole) <= len(names) - len(whole):
        warn.append('left out as a finished book, not a part: ' + ', '.join(whole))
        names = [n for n in names if n not in whole]
    return names, warn


def scan(folder, order):
    folder = os.path.abspath(folder)  # ffmpeg reads a bare «Dune: One/01.mp3» as a protocol
    if os.path.isfile(folder):  # one long file
        folder, names, warn = os.path.dirname(folder), [os.path.basename(folder)], []
    elif os.path.isdir(folder):
        names, warn = audio_files(folder)
    else:
        die('no such folder or file: ' + folder)
    if not names:
        die('no audio files in ' + folder + ' (looked for ' + ' '.join(AUDIO) + ')')
    parts = []
    for n in names:
        p = os.path.join(folder, n)
        d = probe(p)
        a = next((s for s in d.get('streams', []) if s.get('codec_type') == 'audio'), None)
        if not a:
            die('no audio stream in ' + n)
        t = tags_of(d)
        art = any(s.get('disposition', {}).get('attached_pic') for s in d['streams'])
        parts.append({'file': p, 'name': n, 'seconds': float(d['format'].get('duration', 0)),
                      'rate': int(a.get('sample_rate', 0)), 'channels': int(a.get('channels', 0)),
                      'kbps': round(int(a.get('bit_rate') or d['format'].get('bit_rate') or 0) / 1000),
                      'codec': a.get('codec_name'), 'tags': t, 'track': tracknum(t), 'art': art,
                      'inner_chapters': [(float(c.get('start_time', 0)), c.get('tags', {}).get('title', '').strip())
                                         for c in d.get('chapters', [])]})
    by_name = sorted(parts, key=lambda x: natkey(x['name']))
    tr = [x['track'] for x in parts]
    tags_usable = None not in tr and len(set(tr)) == len(tr)
    by_tag = sorted(parts, key=lambda x: (x['track'], natkey(x['name']))) if tags_usable else None
    if order == 'tags':
        if not tags_usable:
            die('--order tags: not every file has its own track number; use --order names')
        parts = by_tag
    else:
        parts = by_name
        if by_tag and [x['name'] for x in by_tag] != [x['name'] for x in by_name]:
            warn.append('file names and track numbers give different orders; shown by names. '
                        'Compare with --order tags and pick the one that matches the book.')
    return parts, warn


def default_titles(parts):
    tt = [p['tags'].get('title', '').strip() for p in parts]
    tagged = all(tt) and len(set(tt)) == len(tt)
    if not tagged:
        tt = [os.path.splitext(os.path.basename(p['name']))[0].replace('_', ' ') for p in parts]
    tt = [t[:-len(x)] if (x := next((x for x in AUDIO if t.lower().endswith(x)), None)) else t for t in tt]
    n = sum(bool(re.match(NUMBER, t)) for t in tt)
    numbered = n > 1 and n * 2 >= len(tt)  # one title that begins with a number keeps it
    titles = [clean_title(t, numbered) or (t if tagged else '') for t in tt]  # «01.mp3» has no name: Chapter 1
    titles = strip_common(titles)
    if len(set(titles)) < len(titles) or not all(titles):
        titles = ['Chapter %d' % (i + 1) for i in range(len(parts))]
    return titles


def default_chapters(parts):
    """A chapter per part; a part that has chapters of its own (an m4a) keeps them."""
    out = []
    for i, (p, t) in enumerate(zip(parts, default_titles(parts))):
        inner = p['inner_chapters'] if len(p['inner_chapters']) > 1 else []
        if inner:
            out += [(i, off if k else 0.0, name or '%s, %d' % (t, k + 1)) for k, (off, name) in enumerate(inner)]
        else:
            out.append((i, 0.0, t))
    return out


def read_chapters(path, parts):
    """Lines 'PART Title' or 'PART+SECONDS Title' (PART counts from 1). A part without a line
    continues the chapter before it. Plain lines without a number: one title per part, in order."""
    with open(path, encoding='utf-8-sig') as f:
        lines = [l.rstrip('\n') for l in f if l.strip()]
    out = []
    if all(re.match(r'\s*\d+(\+[\d.]+)?\s+\S', l) for l in lines):
        for l in lines:
            m = re.match(r'\s*(\d+)(?:\+([\d.]+))?\s+(.*\S)', l)
            k = int(m.group(1))
            if not 1 <= k <= len(parts):
                die('chapter line "%s": part %d does not exist (1..%d)' % (l, k, len(parts)))
            out.append((k - 1, float(m.group(2) or 0), m.group(3)))
    else:
        if len(lines) != len(parts):
            die('chapters file has %d lines for %d parts; give one title per part, or lines '
                '"PART Title" / "PART+SECONDS Title"' % (len(lines), len(parts)))
        out = [(i, 0.0, l.strip()) for i, l in enumerate(lines)]
    if out[0][:2] != (0, 0.0):
        die('the first chapter must start at part 1 (line "1 Title")')
    return out


def find_cover(folder, parts):
    folder = os.path.abspath(folder)
    # beside the parts, in the discs' folders too; around a single file named by itself the pictures are somebody else's
    homes = [] if os.path.isfile(folder) else ['.'] + sorted({os.path.dirname(p['name']) for p in parts} - {''}, key=natkey)
    imgs = [os.path.normpath(os.path.join(h, n)) for h in homes for n in sorted(os.listdir(os.path.join(folder, h)))
            if n.lower().endswith(('.jpg', '.jpeg', '.png')) and not n.startswith('.')]
    for key in COVERS:
        for n in imgs:
            if os.path.basename(n).lower().startswith(key):
                return os.path.join(folder, n)
    if len(imgs) == 1:
        return os.path.join(folder, imgs[0])
    if imgs:
        big = max(imgs, key=lambda n: os.path.getsize(os.path.join(folder, n)))
        return os.path.join(folder, big)
    for p in parts:
        if p['art']:
            return p['file'] + '#embedded'
    return None


def settings(parts, mono_check=True):
    rates = [p['rate'] for p in parts]
    rate = max(set(rates), key=rates.count)
    ch = max(p['channels'] for p in parts)
    fake = False
    if ch == 2 and mono_check:
        # spread over the book: the first parts can be plain speech and a later one real stereo
        two = [p for p in parts if p['channels'] == 2]
        some = [two[round(i * (len(two) - 1) / 5)] for i in range(6)] if len(two) > 6 else two
        fake = all(side_is_silent(p['file'], p['channels']) for p in some)
        if fake:
            ch = 1
    ch = min(ch, 2)
    src = max(p['kbps'] for p in parts) or 64
    kbps = min(src, 64 * ch)  # spoken word: 64k per channel is plenty; never above the source,
    kbps = max(kbps, 32)       # but for 32, below which AAC encoders refuse 44.1 kHz
    return rate, ch, kbps, fake


def encoder():
    r = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], capture_output=True, encoding='utf-8', errors='replace', check=False).stdout  # nosec B603 B607
    for e in ('aac_at', 'libfdk_aac'):
        if re.search(r'\s' + e + r'\s', r):
            return e
    return 'aac'


MANY = 'more than 255 chapters: some players show only the first 255; a list with fewer lines (--chapters) joins short parts'


def hms(s):
    return '%d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60)


def cmd_plan(a):
    need_tools()
    parts, warn = scan(a.folder, a.order)
    titles = default_titles(parts)
    rate, ch, kbps, fake = settings(parts)
    total = sum(p['seconds'] for p in parts)
    print('parts: %d, total %s' % (len(parts), hms(total)))
    for i, (p, t) in enumerate(zip(parts, titles), 1):
        inner = len(p['inner_chapters'])
        extra = '  [its own %d chapters are kept]' % inner if inner > 1 else ''
        print('%3d  %s  %-40s <- %s%s' % (i, hms(p['seconds']), t, p['name'], extra))
        for off, name in p['inner_chapters'] if inner > 1 else []:
            print('          %s  %s' % (hms(off), name or '(no name)'))
    t0 = parts[0]['tags']
    print('book title (album tag): {!r}, author (artist tag): {!r}'.format(t0.get('album', ''), t0.get('album_artist') or t0.get('artist', '')))
    print('cover: %s' % (find_cover(a.folder, parts) or 'none found'))
    print('audio out: AAC %d kbps, %d Hz, %s%s, encoder %s' % (kbps, rate, 'mono' if ch == 1 else 'stereo',
          ' (the stereo is the same in both channels)' if fake else '', encoder()))
    if len(default_chapters(parts)) > 255:
        warn.append(MANY)
    for w in warn:
        print('warning: ' + w)


def cmd_build(a):
    need_tools()
    out = os.path.abspath(a.output)
    if not out.lower().endswith('.m4b'):
        die('the output name must end in .m4b (Apple Books decides by the extension)')
    if os.path.exists(out) and not a.overwrite:
        die(out + ' exists; choose another name or pass --overwrite')
    parts, warn = scan(a.folder, a.order)
    if any(os.path.exists(out) and os.path.samefile(out, p['file']) for p in parts):  # --overwrite is for an older result
        die(out + ' is one of the parts; the original is never written over, choose another name')
    for w in warn:
        print('warning: ' + w)
    rate, ch, kbps, _ = settings(parts, mono_check=a.channels is None)
    if a.channels:
        ch = a.channels
        kbps = min(kbps, 64 * ch)
    if a.bitrate:
        kbps = a.bitrate
    if a.chapters:
        chaps = read_chapters(a.chapters, parts)
    elif a.one_chapter_per_file is False:
        chaps = [(0, 0.0, a.title or 'Chapter 1')]
    else:
        chaps = default_chapters(parts)
    for k, off, t in chaps if a.chapters else []:
        if parts[k]['seconds'] and off > parts[k]['seconds'] * 1.02 + 2:  # said now, not after the encoding
            die('chapter "%s": %.1f s is past the end of part %d' % (t, off, k + 1))
    if len(chaps) > 255:
        warn.append(MANY)
        print('warning: ' + MANY)
    t0 = parts[0]['tags']
    a.title = a.title or t0.get('album') or None
    a.author = a.author or t0.get('album_artist') or t0.get('artist') or None
    cover = os.path.abspath(a.cover) if a.cover else find_cover(a.folder, parts)
    if a.no_cover:
        cover = None
    enc = encoder()
    if not os.path.isdir(os.path.dirname(out)):
        die('no such folder: ' + os.path.dirname(out))
    work = tempfile.mkdtemp(prefix='m4b-work-', dir=os.path.dirname(out))
    try:
        cimg = None
        if cover:  # before the encoding: a wrong image is found in a second, not after minutes
            inside = cover.endswith('#embedded')
            cimg = os.path.join(work, 'cover.jpg')
            r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', cover[:-9] if inside else cover]  # nosec B603 B607
                               + (['-map', '0:v:0'] if inside else []) + ['-frames:v', '1', '-q:v', '2',
                               '-vf', "scale='min(1400,iw)':-2", cimg],
                               capture_output=True, encoding='utf-8', errors='replace', check=False)
            if r.returncode or not os.path.exists(cimg):
                die('the cover cannot be read: %s: %s' % (cover, r.stderr.strip()[-200:]))
        audio = os.path.join(work, 'audio.m4a')
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(rate), '-ac', str(ch), '-i', '-',
               '-c:a', enc, '-b:a', '%dk' % kbps, audio]
        encp = subprocess.Popen(cmd, stdin=subprocess.PIPE)  # nosec B603
        starts, total = [], 0
        print('encoding %d parts with %s, %d kbps %s %d Hz...' % (len(parts), enc, kbps,
              'mono' if ch == 1 else 'stereo', rate), flush=True)
        for p in parts:
            starts.append(total // (2 * ch))  # bytes of s16 PCM -> samples
            dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p['file'], '-map', '0:a:0', '-f', 's16le',  # nosec B603 B607
                                    '-ac', str(ch), '-ar', str(rate), '-'], stdout=subprocess.PIPE)
            while True:
                b = dec.stdout.read(1 << 20)
                if not b:
                    break
                try:
                    encp.stdin.write(b)
                except OSError:
                    dec.kill()
                    die('the AAC encoder stopped early', 4)
                total += len(b)
            if dec.wait():
                encp.kill()
                die('ffmpeg could not decode ' + p['name'], 4)
            got = (total // (2 * ch) - starts[-1]) / rate
            if p['seconds'] and abs(got - p['seconds']) > max(2.0, 0.01 * p['seconds']):
                # a cut-off download or a broken header: the sound is shorter or longer than the file claims
                warn.append('{} plays {}, but its header says {}; the file may be incomplete'.format(p['name'], hms(got), hms(p['seconds'])))
                print('warning: ' + warn[-1], flush=True)
        encp.stdin.close()
        if encp.wait():
            die('the AAC encoder failed', 4)
        total //= 2 * ch  # samples
        marks = []
        for k, off, t in chaps:
            if off and off * rate >= (starts[k + 1] if k + 1 < len(parts) else total) - starts[k]:
                if not a.chapters:  # the part's own list goes further than its sound: a cut-off file, warned of above
                    warn.append('chapter "%s" is left out: part %d ends before it' % (t, k + 1))
                    continue
                die('chapter "%s": %.1f s is past the end of part %d' % (t, off, k + 1))
            marks.append((starts[k] + round(off * rate), t))
        if [m for m, _ in marks] != sorted(m for m, _ in marks):
            die('chapter starts are not in time order')
        meta = [';FFMETADATA1']
        tags = {'title': a.title, 'album': a.title, 'artist': a.author, 'album_artist': a.author,
                'composer': a.narrator, 'date': a.year, 'genre': a.genre, 'comment': a.comment}
        for k, v in tags.items():
            if v:
                meta.append(f'{k}={esc(v)}')
        for i, (m, t) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else total
            meta += ['[CHAPTER]', 'TIMEBASE=1/%d' % rate, 'START=%d' % m, 'END=%d' % end, 'title=' + esc(t)]
        mf = os.path.join(work, 'meta.txt')
        with open(mf, 'w', encoding='utf-8') as f:
            f.write('\n'.join(meta) + '\n')
        cmd = ['ffmpeg', '-v', 'error', '-y', '-i', audio, '-i', mf]
        if cover:
            cmd += ['-i', cimg, '-map', '0:a', '-map', '2:v', '-disposition:v:0', 'attached_pic']
        else:
            cmd += ['-map', '0:a']
        cmd += ['-map_metadata', '1', '-map_chapters', '1', '-c', 'copy', '-metadata', 'media_type=2',
                # 1000 keeps the chapter track: with a cover, ffmpeg 9 otherwise drops it (issue 25317)
                '-movie_timescale', '1000', '-f', 'mp4', '-brand', 'M4B ', '-movflags', '+faststart', os.path.join(work, 'book.m4b')]
        r = subprocess.run(cmd, capture_output=True, encoding='utf-8', errors='replace', check=False)  # nosec B603
        if r.returncode:
            die('ffmpeg could not write the m4b: ' + r.stderr.strip()[-300:], 4)
        made = float(probe(os.path.join(work, 'book.m4b'))['format'].get('duration', 0))
        if abs(made - total / rate) > 1.0:
            die('the book came out %s long, the parts together are %s' % (hms(made), hms(total / rate)), 4)
        if os.path.exists(out) and not a.overwrite:
            die(out + ' exists by now; the book was not written')
        os.replace(os.path.join(work, 'book.m4b'), out)  # whole or not at all
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print('wrote ' + out)
    print('chapters: %d, length %s, cover: %s' % (len(marks), hms(total / rate), 'yes' if cover else 'no'))
    for m, t in marks:
        print(f'  {hms(m / rate)}  {t}')
    for w in warn:  # once more at the end, where it is read
        print('warning: ' + w)


def esc(s):
    return re.sub(r'([=;#\\\n])', r'\\\1', s)


def cmd_check(a):
    need_tools()
    d = probe(a.file)
    f = d['format']
    st = d.get('streams', [])
    au = [s for s in st if s.get('codec_type') == 'audio']
    pic = [s for s in st if s.get('disposition', {}).get('attached_pic')]
    txt = [s for s in st if s.get('codec_type') in ('data', 'subtitle') and
           s.get('codec_tag_string') == 'text']
    ch = d.get('chapters', [])
    t = {k.lower(): v for k, v in f.get('tags', {}).items()}
    bad = []
    print('length %s, %d chapters, cover %s, audio %s %s Hz %s ch %s kbps, size %.1f MB' % (
        hms(float(f.get('duration', 0))), len(ch), 'yes' if pic else 'no',
        au[0].get('codec_name') if au else '-', au[0].get('sample_rate') if au else '-',
        au[0].get('channels') if au else '-', round(int(au[0].get('bit_rate', 0)) / 1000) if au else '-',
        int(f.get('size', 0)) / 1e6))
    print('brand {}, title {!r}, author {!r}, media_type {}'.format(t.get('major_brand'), t.get('title', ''),
          t.get('artist', ''), t.get('media_type', '-')))
    for c in ch:
        print('  {}  {}'.format(hms(float(c['start_time'])), c.get('tags', {}).get('title', '')))
    if not au:
        bad.append('no audio stream')
    if len(au) > 1:
        bad.append('more than one audio stream')
    if not ch:
        bad.append('no chapters')
    elif not txt:
        bad.append('no QuickTime chapter track: Apple Books and BookPlayer will show no chapters '
                   '(rebuild with -movie_timescale 1000, or without the cover)')
    if a.parts and len(ch) != a.parts:
        bad.append('%d chapters, expected %d' % (len(ch), a.parts))
    if not a.file.lower().endswith('.m4b'):
        bad.append('the name does not end in .m4b')
    if len(ch) > 255:
        print('note: ' + MANY)
    for k, name in (('title', 'title'), ('artist', 'author')):
        if not t.get(k):
            print('note: no %s in the file; players will show none' % name)
    for b in bad:
        print('problem: ' + b)
    print('ok' if not bad else 'problems: %d' % len(bad))
    sys.exit(1 if bad else 0)


def cmd_pauses(a):
    need_tools()
    length = float(probe(a.file)['format'].get('duration', 0))
    r = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-i', os.path.abspath(a.file), '-map', '0:a:0', '-af',  # nosec B603 B607
                        'silencedetect=noise=%gdB:d=%s' % (a.noise, a.min), '-f', 'null', '-'],
                       capture_output=True, encoding='utf-8', errors='replace', check=False)
    if r.returncode:
        die('ffmpeg could not read ' + a.file, 4)
    found = [(float(e), float(d)) for e, d in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', r.stderr)]
    found = [(e, d) for e, d in found if d < e and e < length - 5]  # not the silence before the first word or after the last
    print('%d pauses of %s s and longer; the sound goes on at:' % (len(found), a.min))
    if not found:
        print('  none; with a noisy recording try --noise -30, else a smaller --min')
    for e, d in found:
        print('  %s  1+%.1f  after %.1f s of silence' % (hms(e), max(0, e - 0.5), d))


def main():
    for stream in (sys.stdout, sys.stderr):  # a name the console cannot print must not stop the work
        if hasattr(stream, 'reconfigure'):
            if stream.isatty():
                stream.reconfigure(errors='replace')
            else:
                stream.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description='Join audio files into one .m4b audiobook.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan', help='show what build would do')
    p.add_argument('folder')
    p.add_argument('--order', choices=('names', 'tags'), default='names')
    b = sub.add_parser('build', help='make the .m4b')
    b.add_argument('folder')
    b.add_argument('-o', '--output', required=True, help='path of the .m4b to write')
    b.add_argument('--title'); b.add_argument('--author'); b.add_argument('--narrator')
    b.add_argument('--year'); b.add_argument('--comment')
    b.add_argument('--genre', default='Audiobook')
    b.add_argument('--cover', help='image file; default: cover/folder image in the folder, else art inside the files')
    b.add_argument('--no-cover', action='store_true')
    b.add_argument('--chapters', help='text file: one title per part, or lines "PART Title" / "PART+SECONDS Title"')
    b.add_argument('--single-chapter', dest='one_chapter_per_file', action='store_false',
                   help='no chapter per file: the whole book is one chapter')
    b.add_argument('--order', choices=('names', 'tags'), default='names')
    b.add_argument('--bitrate', type=int, help='AAC kbps (default: the source, at most 64 per channel)')
    b.add_argument('--channels', type=int, choices=(1, 2), help='default: mono when both channels are the same')
    b.add_argument('--overwrite', action='store_true')
    c = sub.add_parser('check', help='read an .m4b back and report problems')
    c.add_argument('file')
    c.add_argument('--parts', type=int, help='expected number of chapters')
    s = sub.add_parser('pauses', help='list long silences in one file, where chapters may begin')
    s.add_argument('file')
    s.add_argument('--min', type=float, default=2.0, help='shortest silence to list, seconds (default 2)')
    s.add_argument('--noise', type=float, default=-38, help='what still counts as silence, dB (default -38)')
    a = ap.parse_args()
    {'plan': cmd_plan, 'build': cmd_build, 'check': cmd_check, 'pauses': cmd_pauses}[a.cmd](a)


if __name__ == '__main__':
    for name in ('SIGTERM', 'SIGHUP'):  # stopped by a time limit or a closed session: the work folder still goes
        # Windows has no SIGHUP; under nohup it is ignored, and the run is to outlive its terminal
        if hasattr(signal, name) and signal.getsignal(getattr(signal, name)) != signal.SIG_IGN:
            signal.signal(getattr(signal, name), lambda *_: sys.exit(143))
    main()
