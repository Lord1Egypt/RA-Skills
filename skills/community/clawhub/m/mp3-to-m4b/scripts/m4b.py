#!/usr/bin/env python3
# printf-style formats are kept on purpose: '%d' prints a float duration as a whole number, where format's ':d'
# would raise, and the script stays readable on Python 3.8.
# ruff: noqa: UP031, B905 (zip has no strict= before Python 3.10)
"""Join audio files into one .m4b audiobook with chapters, cover and tags.

  m4b.py plan  FOLDER [options]       show what build would make: parts in order, chapters, cover, tags, sound
  m4b.py build FOLDER -o OUT.m4b [options]
  m4b.py check OUT.m4b [--chapters N] read the result back and report problems
  m4b.py pauses FILE [--min SECONDS]  long silences in one file: where chapters may begin

Where a folder leaves open which files make the book, plan and build stop and say what they saw, and
--order FILE names the parts.
Needs ffmpeg and ffprobe on PATH. Python 3.8+, standard library only.
Exit codes: 0 ok, 1 problem (found by check, or build wrote the book but a part came out shorter than it
says it is), 2 bad arguments or input, 3 ffmpeg/ffprobe missing, 4 ffmpeg failed.
"""
# ffmpeg and ffprobe run by their full path, each with a fixed argument list and no shell; the only variable
# parts are the paths of the person's own files (bandit B404, B603 below).
import argparse
import filecmp
import json
import os
import re
import shutil
import signal
import subprocess  # nosec B404
import sys
import tempfile

AUDIO = ('.mp3', '.m4a', '.m4b', '.aac', '.ogg', '.oga', '.opus', '.flac', '.wav', '.wma', '.aif', '.aiff',
         '.mka', '.mp2', '.ape', '.wv', '.caf')
# not taken, but named, since a part may be in it: a video, a locked or packed file, an unfinished download
OTHER = ('.mp4', '.webm', '.mkv', '.mov', '.avi', '.m4p', '.aa', '.aax', '.aaxc', '.zip', '.rar', '.7z', '.tar',
         '.part', '.partial', '.crdownload', '.download', '.!ut', '.!qb')
COVERS = ('cover', 'folder', 'front', 'album')
BY_HAND = ('write the parts into a text file, one file or subfolder a line, in the order of the book, '
           'and pass it as --order FILE')
UNSEEN = re.compile('[\x00-\x1f\x7f-\x9f\u200e\u200f\u2028-\u202e\u2066-\u2069]')
TOOLS = {}


def say(line, file=None):
    """One call, one line: names and tags are strangers' text, and a line break or an escape code in them
    must not pass for a line of this script."""
    print(UNSEEN.sub('?', line), file=file or sys.stdout, flush=True)


def die(msg, code=2):
    say('error: ' + msg, sys.stderr)
    sys.exit(code)


def need_tools():
    """Looked up in PATH alone: Windows also tries the current folder, which may be the downloaded one."""
    for t in ('ffmpeg', 'ffprobe'):
        for d in os.environ.get('PATH', os.defpath).split(os.pathsep):
            p = os.path.join(d.strip('"'), t + ('.exe' if os.name == 'nt' else ''))
            if os.path.isabs(p) and os.path.isfile(p) and os.access(p, os.X_OK):
                TOOLS[t] = p
                break
        else:
            die(t + ' not found. Install ffmpeg (macOS: brew install ffmpeg; Windows: winget install ffmpeg; '
                'Linux: the ffmpeg package), then run again.', 3)


def run(tool, *args):
    """A run to its end, without the keyboard and the caller's input: ffmpeg would read both."""
    return subprocess.run([TOOLS[tool], *args], stdin=subprocess.DEVNULL, capture_output=True,  # nosec B603
                          encoding='utf-8', errors='replace', check=False)


def ffmpeg(*args):
    return run('ffmpeg', '-nostdin', '-hide_banner', *args)


UNITS = 'one two three four five six seven eight nine'.split()
TEENS = 'ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()
COUNT = {**dict(zip(UNITS + TEENS, range(1, 20))), **dict(zip(TENS, range(20, 100, 10)))}
SPELLED = r'(?:(?:%s)(?:[\s_-]?(?:%s))?|%s)(?![^\W_])' % ('|'.join(TENS), '|'.join(UNITS), '|'.join(TEENS + UNITS))
# a number word counts after a word that is numbered, or as the whole name: «Part Two», not «The Two Towers»
NUM = re.compile(r'(\d+|(?:%s)[\s_-]+%s|\A%s\Z)' % ('|'.join(r'(?<=(?<![^\W\d_])%s)' % w for w in (
    'part', 'chapter', 'book', 'volume', 'disc', 'disk', 'cd', 'side', 'tape', 'stave', 'act', 'section', 'episode',
    'letter', 'lesson', 'canto')), SPELLED, SPELLED), re.I)


def number(t):
    return int(t) if t.isdecimal() else sum(COUNT[w] for w in re.findall('|'.join(TENS + TEENS + UNITS), t.lower()))


def natkey(s):
    """Text and numbers in turn, so 10 comes after 9 and «Part Two» after «Part 1»."""
    return [number(t) if i % 2 else t.lower().replace('_', ' ').strip(' -.') for i, t in enumerate(NUM.split(s))]


def home(n):
    return os.path.dirname(n)


def stem(n):
    return os.path.splitext(os.path.basename(n))[0]


def ext(n):
    return os.path.splitext(n)[1].lower()


def pathkey(n):
    """By folder, then by name; the extension last, or «Book 2.mp3» would come before «Book.mp3»."""
    return [natkey(d) for d in home(n).split(os.sep)], natkey(stem(n)), ext(n), n


def some(names, most=20):
    names = list(names)
    return ', '.join(names[:most]) + (' and %d more' % (len(names) - most) if len(names) > most else '')


def probe(path):
    r = run('ffprobe', '-v', 'warning', '-print_format', 'json', '-show_format', '-show_streams', '-show_chapters',
            os.path.abspath(path))
    if r.returncode:
        die('ffprobe cannot read ' + path + ': ' + (r.stderr.strip().splitlines() or [''])[-1][:200])
    d = json.loads(r.stdout)
    d['guessed'] = 'Estimating duration' in r.stderr or not float(d['format'].get('duration', 0))
    return d


def tags_of(d):
    t = {}
    for tags in [d.get('format', {}).get('tags', {})] + [s.get('tags', {}) for s in d.get('streams', [])]:
        for k, v in tags.items():
            t.setdefault(k.lower(), UNSEEN.sub(' ', v).strip())
    return t


def tagnum(t, key):
    m = re.match(r'\s*(\d+)', t.get(key, ''))
    return int(m.group(1)) if m else None


# «01 - Name», but not «20,000 Leagues», «1st Day» or «1-я глава»
NUMBER = r'^\s*\d{1,4}(?!\d|,|(?:st|nd|rd|th)\b|-?(?:й|я|е|а|го|ша|га)\b)'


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
        r = ffmpeg('-v', 'info', '-nostats', '-t', '300', '-i', path, '-af',
                   'pan=mono|c0=' + expr + ',volumedetect', '-f', 'null', '-')
        m = re.search(r'mean_volume: (-?[\d.]+|-inf) dB', r.stderr)
        return -200.0 if not m or m.group(1) == '-inf' else float(m.group(1))
    return level('0.5*c0-0.5*c1') < level('0.5*c0+0.5*c1') - 30


# ---- which files make the book


def audio_files(folder, but=()):
    """Names of the audio files under FOLDER, relative to it, and what the person should hear about the rest,
    BUT for those named already."""
    names, other, closed = [], [], []
    for root, dirs, files in os.walk(folder, onerror=lambda e: closed.append(os.path.relpath(e.filename, folder))):
        for n in sorted(dirs + files):
            rel = os.path.relpath(os.path.join(root, n), folder)
            if n.startswith('.') or rel in but:
                continue
            if n.lower().endswith(OTHER):
                other.append(rel)
            elif n in files and n.lower().endswith(AUDIO):
                names.append(rel)
        dirs[:] = [d for d in dirs if not d.startswith('.') and not d.lower().endswith(OTHER)]
    warn = []
    if other:
        warn.append('not taken, look whether a part is among them: ' + some(other))
    if closed:
        warn.append('cannot be opened, so not looked into: ' + some(closed))
    return sorted(names, key=pathkey), warn


def without_books(names):
    whole = [n for n in names if ext(n) == '.m4b']
    if 0 < len(whole) <= len(names) - len(whole):
        return [n for n in names if n not in whole], ['left out as a finished book, not a part: ' + some(whole)]
    return names, []


def one_level(names):
    """The parts lie side by side or in the discs' folders; both at once is a question for the person."""
    top, deep = [n for n in names if not home(n)], [n for n in names if home(n)]
    if top and deep:
        die('audio lies both in the folder itself (%d: %s) and in its subfolders (%d in %s); which of it is the book? '
            'Give the folder that holds only the book, or %s' % (len(top), some(top, 3), len(deep),
                                                                some(sorted({home(n) for n in deep}, key=pathkey)), BY_HAND))


def listed(path, folder):
    """The parts as the person's own list names them, line by line: a file, or a subfolder with all that is in it."""
    lines, names = [], []
    for l in lines_of(path):
        n = os.path.normpath(l.strip())
        full = os.path.join(folder, n)
        if os.path.isdir(full):
            inside = audio_files(full)[0]
            if not inside:
                die('--order: no audio files in ' + n)
            lines.append((n, inside))
            names += [os.path.normpath(os.path.join(n, x)) for x in inside]
        elif os.path.isfile(full):
            lines.append((n, None))
            names.append(n)
        else:
            die('--order: no such file or subfolder in %s: %s' % (folder, n))
    def same(n):  # by the file, not by the spelling: «cd1/01.mp3» is «CD1/01.mp3» on a Mac and on Windows
        st = os.stat(os.path.join(folder, n))
        return st.st_dev, st.st_ino
    ids = [same(n) for n in names]
    twice = [n for i, n in zip(ids, names) if ids.count(i) > 1]
    if twice:
        die('--order: named twice: ' + some(twice))
    rest, warn = audio_files(folder, but=names)
    rest = [n for n in rest if same(n) not in ids]
    return lines, warn + (['left out, not in the list: ' + some(rest)] if rest else [])


def read_part(folder, n):
    p = os.path.join(folder, n)
    d = probe(p)
    a = next((s for s in d.get('streams', []) if s.get('codec_type') == 'audio'), None)
    if not a:
        die('no audio stream in ' + n)
    t = tags_of(d)
    seconds = float(a.get('duration') or d['format'].get('duration') or 0)  # of the sound: a chapter track may be longer
    return {'file': p, 'name': n, 'seconds': seconds, 'guessed': d['guessed'],
            'rate': int(a.get('sample_rate', 0)), 'channels': int(a.get('channels', 0)),
            'kbps': round(int(a.get('bit_rate') or d['format'].get('bit_rate') or 0) / 1000),
            'tags': t, 'track': tagnum(t, 'track'), 'disc': tagnum(t, 'disc'),
            'art': any(s.get('disposition', {}).get('attached_pic') for s in d['streams']),
            'inner_chapters': [(float(c.get('start_time', 0)), UNSEEN.sub(' ', c.get('tags', {}).get('title', '')).strip())
                               for c in d.get('chapters', [])]}


# «05 (1)», «05 copy 2», «05 - Copy (2)»: what a browser, macOS and Windows add to a second copy
COPY = re.compile(r'(?:\s*\(\d{1,2}\)|\s*-?\s*\b(?:copy|копия|копія|kopie|copie|copia)(?:\s*\(?\d+\)?)?)+$', re.I)


def without_doubles(parts):
    """The same part in two formats, or copied: one stays. What only looks the same is asked about."""
    left, warn, groups = [], [], {}
    for p in parts:
        groups.setdefault((home(p['name']), stem(p['name']).lower()), []).append(p)
    kinds = [ext(p['name']) for p in parts]
    for g in (g for g in groups.values() if len(g) > 1):
        long = [p['seconds'] for p in g]
        if max(long) - min(long) > max(2.0, 0.01 * max(long)):
            die('one name, but not one length: %s; which is the part? %s' % (
                some('%s (%s)' % (p['name'], hms(p['seconds'])) for p in g), BY_HAND[0].upper() + BY_HAND[1:]))
        # the format most parts have, or the book would jump between two; then the better sound
        stays = max(g, key=lambda p: (kinds.count(ext(p['name'])),
                                      sum(q['kbps'] for q in parts if ext(q['name']) == ext(p['name']))))
        left += [p for p in g if p is not stays]
    if left:
        warn.append('left out, the same part in another format: ' + some(p['name'] for p in left))
    parts = [p for p in parts if p not in left]
    seen, copies = {}, []
    for p in sorted(parts, key=lambda p: (len(p['name']), pathkey(p['name']))):  # the shortest name is the original's
        same = seen.setdefault(os.path.getsize(p['file']), [])
        twins = next((g for g in same if filecmp.cmp(p['file'], g[0]['file'], shallow=False)), None)
        if not twins:
            same.append([p])
            continue
        twin = twins[0]
        if home(p['name']) == home(twin['name']) and COPY.sub('', stem(p['name'])) == COPY.sub('', stem(twin['name'])):
            copies.append(p)
        else:
            twins.append(p)
    for g in (g for same in seen.values() for g in same if len(g) > 1):
        warn.append('one sound under different names, all are taken: ' + some(p['name'] for p in g))
    if copies:
        warn.append('left out as copies: ' + some(p['name'] for p in copies))
    parts = [p for p in parts if p not in copies]
    bases = {}
    for p in parts:
        bases.setdefault((home(p['name']), COPY.sub('', stem(p['name']))), []).append(p['name'])
    again = [n for (_, base), g in bases.items() if len(g) > 1 and base in map(stem, g) for n in g]
    if again and len(bases) > 1:  # «Book», «Book (1)», «Book (2)» alone are three parts
        die('one part downloaded twice, or two parts? %s; %s' % (some(again), BY_HAND))
    return parts, warn


def without_whole(parts):
    """A file as long as all the others together is the whole book beside its parts, often an older result."""
    total = sum(p['seconds'] for p in parts)
    for p in parts:
        rest = total - p['seconds']
        if len(parts) > 2 and rest > 0 and abs(p['seconds'] - rest) <= 0.3 + 0.005 * rest:
            if ext(p['name']) != '.m4b' or len(p['inner_chapters']) < 2:  # a book has chapters, a part of it none
                die('%s is as long as all the other files together: the whole book beside its parts? %s' % (
                    p['name'], BY_HAND[0].upper() + BY_HAND[1:]))
            return [q for q in parts if q is not p], ['left out as a finished book, not a part: ' + p['name']]
    return parts, []


def sift(folder, names):
    """NAMES as they lie in a folder, without what is there twice."""
    names, warn = without_books(names)
    parts = [read_part(folder, n) for n in names]
    for f in (without_doubles, without_whole):
        parts, more = f(parts)
        warn += more
    return parts, warn


DISC = r'(?<![^\W\d_])(?:cd|disc|disk|part|side|tape|cassette|диск|часть|частина|кассета|касета)'
ON_DISC = re.compile(r'%s[\s_.#№-]*(%s)' % (DISC, NUM.pattern.replace('(', '(?:', 1)), re.I)
DISC_LAST = re.compile(r'(\d+)[\s_.-]*%s\W*$' % DISC, re.I)  # «1 диск»


def albums_of(parts):
    """The album names, without «(Disc 1)»."""
    return {re.sub(r'[\W_]+', ' ', ON_DISC.sub(' ', p['tags'].get('album', '').lower())).strip() for p in parts} - {''}


def discs(parts):
    """Subfolders are joined when their names say they are the discs of one book: «CD1», «Dune - Disc Two», bare
    1, 2, 3, or «Dune 1», «Dune 2» under one album name. Everything else may be several books, or one in two
    qualities, and stops here. Returns a warning when a number is missing."""
    homes = sorted({home(p['name']) for p in parts}, key=pathkey)
    if len(homes) < 2:
        return []
    def stop(why):
        die('the subfolders %s: %s; give the folder of one book, or %s' % (why, some(homes), BY_HAND))
    rows, warn = [h.split(os.sep) for h in homes], []
    if len({len(r) for r in rows}) > 1:
        stop('do not lie side by side')
    albums = albums_of(parts)
    for level in zip(*rows):  # «Dune/CD1» and «Messiah/CD1» differ a level higher
        level = sorted(set(level), key=natkey)
        if len(level) < 2:
            continue
        on = next((m for m in ([r.search(n) for n in level] for r in (ON_DISC, DISC_LAST)) if all(m)), None)
        if on:  # «01 - Dune CD1»: a number at the start only counts the folders
            before = {re.sub(r'^\d+', '', n[:m.start()]).strip(' -_.').lower() for n, m in zip(level, on)}
            nums = [number(m.group(1).strip(' -_')) for m in on]
        else:
            keys = [natkey(n) for n in level]
            if any(len(k) != 3 or k[2].strip(' -_.') for k in keys):
                stop('do not say that they are the discs of one book')
            before, nums = {k[0].strip(' -_.') for k in keys}, [k[1] for k in keys]
            if sorted(nums) != list(range(min(nums), min(nums) + len(nums))) or min(nums) > 1 or \
                    (before != {''} and len(albums) != 1):
                stop('may be several books')
        if len(before) > 1 or len(set(nums)) < len(nums):
            stop('do not say that they are the discs of one book')
        gone = [str(x) for x in range(min(nums) if min(nums) != 2 else 1, max(nums)) if x not in nums]
        if gone:
            warn.append('no number %s among the subfolders: is a disc missing?' % some(gone))
    if len(albums) > 1:
        stop('carry the album names of different books (%s)' % some(sorted(albums), 3))
    return warn


def doubts_of_names(parts, tagged):
    """What the names leave open: a part with no number of its own, a number that is left out."""
    warn = []
    for i, h in enumerate(sorted({home(p['name']) for p in parts}, key=pathkey)):
        here = [stem(p['name']) for p in parts if home(p['name']) == h]
        nums = [tuple(natkey(s)[1::2]) for s in here]
        lost = [s for s, n in zip(here, nums) if nums.count(n) > 1 or
                (not n and not all(x.lower().startswith(s.lower()) for x in here))]  # «Book», «Book 2» are in order
        if len(here) > 1 and lost and not tagged:
            warn.append('the names do not tell the place of %s, the alphabet put them there: compare with the book, else %s'
                        % (some(lost, 3), BY_HAND))
        nums = [n for n in nums if n]
        for col in range(min(map(len, nums), default=0)):
            v = {n[col] for n in nums}
            if len(v) == len(nums) > 1:
                sets = {}
                for x in v:
                    sets.setdefault(x // 100 if min(v) > 100 else 0, []).append(x)  # 101... 201...: disc and track
                gone = [x for g in sets.values() for x in range(min(g), max(g)) if x not in g]
                if i == 0 and min(v) == 2 and len(nums) == len(here):
                    gone.append(1)
                if 0 < len(gone) < 2 * len(v):  # else the numbers are not a count of parts
                    warn.append('no number %s among the names%s: is a part missing?' % (
                        some(map(str, sorted(gone)), 5), ' in ' + h if h else ''))
                break
    return warn


def pick(folder, names, order='names'):
    """The parts among NAMES, as they lie in FOLDER, in order."""
    one_level(without_books(names)[0])
    parts, warn = sift(folder, names)
    warn += discs(parts)
    if len({home(p['name']) for p in parts}) == 1 and len(albums_of(parts)) > 1:
        warn.append('the tags name several books: %s; is it all one?' % some(sorted(albums_of(parts)), 3))
    homes = sorted({home(p['name']) for p in parts}, key=pathkey)
    place = [(homes.index(home(p['name'])), p['disc'] or 0, p['track']) for p in parts]
    usable = all(p['track'] is not None for p in parts) and len(set(place)) == len(place) and \
        len({p['disc'] is None for p in parts}) == 1  # a disc number on some parts only puts the rest before them
    by_tag = [p for _, p in sorted(zip(place, parts), key=lambda x: x[0])] if usable else None
    if order == 'tags':
        if not usable:
            die('--order tags: not every file has a track number (and disc number) of its own; use the names, or ' + BY_HAND)
        return by_tag, warn
    if by_tag and by_tag != parts:
        warn.append('file names and track numbers give different orders; shown by names. '
                    'Compare with --order tags and pick the one that matches the book.')
    return parts, warn + doubts_of_names(parts, usable)


def scan(folder, order):
    folder = os.path.abspath(folder)  # ffmpeg reads a bare «Dune: One/01.mp3» as a protocol
    if os.path.isfile(folder):  # one long file
        return [read_part(home(folder), os.path.basename(folder))], []
    if not os.path.isdir(folder):
        die('no such folder or file: ' + folder)
    if order in ('names', 'tags'):
        names, warn = audio_files(folder)
        if not names:
            die('no audio files in %s%s' % (folder, '; ' + warn[0] if warn else ' (looked for ' + ' '.join(AUDIO) + ')'))
        parts, more = pick(folder, names, order)
        return parts, warn + more
    lines, warn = listed(order, folder)
    parts = []
    for n, inside in lines:
        if inside is None:
            parts.append(read_part(folder, n))
            continue
        its, more = pick(os.path.join(folder, n), inside)  # a folder named in the list is looked at like any other
        parts += [dict(p, name=os.path.normpath(os.path.join(n, p['name']))) for p in its]
        warn += [n + ': ' + w for w in more]
    return parts, warn


# ---- chapters, tags, cover, sound


def default_titles(parts):
    tt = [p['tags'].get('title', '') for p in parts]
    tagged = len(set(tt) - {''}) * 2 > len(tt)  # else they name the book or the disc, not the chapters
    tt = [(t if tagged else '') or stem(p['name']).replace('_', ' ') for t, p in zip(tt, parts)]
    tt = [t[:-len(ext(t))] if ext(t) in AUDIO else t for t in tt]
    n = sum(bool(re.match(NUMBER, t)) for t in tt)
    numbered = n > 1 and n * 2 >= len(tt)  # one title that begins with a number keeps it
    titles = strip_common([clean_title(t, numbered) or (t if tagged and p['tags'].get('title') else '')
                           for t, p in zip(tt, parts)])
    titles = ['' if re.fullmatch(r'[\d\s._-]+', t) and t == stem(p['name']).replace('_', ' ') else t for t, p in zip(titles, parts)]
    named = [t for t in titles if t]
    def restarts(t):  # «Track 1» once more after others: the tracks of two discs; twice in a row, a chapter in two files
        at = [i for i, x in enumerate(titles) if x == t]
        return re.fullmatch(r'\D*\d+\W*', t) and at[-1] - at[0] >= len(at)
    # one name on most parts names the book, not its chapters
    if len(set(named)) * 2 <= len(named) or any(restarts(t) for t in set(named)):
        titles = [''] * len(titles)
    return [t or 'Chapter %d' % i for i, t in enumerate(titles, 1)]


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


def lines_of(path):
    try:
        with open(path, encoding='utf-8-sig') as f:
            lines = [l.rstrip('\n') for l in f if l.strip()]
    except OSError as e:
        die('cannot read %s: %s' % (path, e.strerror))
    except UnicodeDecodeError:
        die(path + ' is not UTF-8 text')
    return lines or die(path + ' is empty')


def read_chapters(path, parts):
    """Lines 'PART Title' or 'PART+SECONDS Title' (PART counts from 1). A part without a line
    continues the chapter before it. Plain lines without a number: one title per part, in order."""
    lines = lines_of(path)
    out = []
    row = [re.match(r'\s*(\d+)(?:\+(\d+(?:\.\d*)?|\.\d+))?\s+(\S.*)', l) for l in lines]
    if all(row):
        for l, m in zip(lines, row):
            k = int(m.group(1))
            if not 1 <= k <= len(parts):
                die('chapter line "%s": part %d does not exist (1..%d)' % (l, k, len(parts)))
            out.append((k - 1, float(m.group(2) or 0), m.group(3).strip()))
    else:
        wrong = next((l for l, m in zip(lines, row) if not m and re.match(r'\s*\d+\+', l)), None)
        if wrong:
            die('chapter line "%s" is not "PART+SECONDS Title"' % wrong)
        if len(lines) != len(parts):
            die('chapters file has %d lines for %d parts; give one title per part, or lines '
                '"PART Title" / "PART+SECONDS Title"' % (len(lines), len(parts)))
        out = [(i, 0.0, l.strip()) for i, l in enumerate(lines)]
    if out[0][:2] != (0, 0.0):
        die('the first chapter must start at part 1 (line "1 Title")')
    for k, off, t in out:
        if parts[k]['seconds'] and not parts[k]['guessed'] and off > parts[k]['seconds'] * 1.02 + 2:  # said now, not after the encoding
            die('chapter "%s": %.1f s is past the end of part %d' % (t, off, k + 1))
    if out != sorted(out, key=lambda x: x[:2]):
        die('chapters file: the lines are not in the order of time')
    return out


def tag(parts, *keys):
    """The value most parts carry: an intro may be tagged otherwise."""
    v = max(([p['tags'][k] for p in parts if p['tags'].get(k)] for k in keys), key=len)  # of the tag most parts have
    return max(v, key=v.count) if v else ''


def find_cover(folder, parts):
    folder = os.path.abspath(folder)
    # beside the parts, in the discs' folders too; around a single file named by itself the pictures are somebody else's
    homes = [] if os.path.isfile(folder) else ['.'] + sorted({home(p['name']) for p in parts} - {''}, key=pathkey)
    imgs = [os.path.normpath(os.path.join(h, n)) for h in homes for n in sorted(os.listdir(os.path.join(folder, h)))
            if n.lower().endswith(('.jpg', '.jpeg', '.png')) and not n.startswith('.')]
    for key in COVERS:
        for n in imgs:
            if os.path.basename(n).lower().startswith(key):
                return os.path.join(folder, n)
    art = next((p['file'] + '#embedded' for p in parts if p['art']), None)
    if len(imgs) > 1 and not art:
        return os.path.join(folder, max(imgs, key=lambda n: os.path.getsize(os.path.join(folder, n))))
    return os.path.join(folder, imgs[0]) if len(imgs) == 1 else art  # of several, none says it is the cover


def settings(parts, mono_check=True):
    rates = [p['rate'] for p in parts]
    rate = max(set(rates), key=rates.count)
    ch = max(p['channels'] for p in parts)
    fake = False
    if ch == 2 and mono_check:
        # spread over the book: the first parts can be plain speech and a later one real stereo
        two = [p for p in parts if p['channels'] == 2]
        few = [two[round(i * (len(two) - 1) / 5)] for i in range(6)] if len(two) > 6 else two
        fake = all(side_is_silent(p['file'], p['channels']) for p in few)
        if fake:
            ch = 1
    ch = min(ch, 2)
    src = max(p['kbps'] for p in parts) or 64
    kbps = min(src, 64 * ch)  # spoken word: 64k per channel is plenty; never above the source,
    kbps = max(kbps, 32)       # but for 32, below which AAC encoders refuse 44.1 kHz
    return rate, ch, kbps, fake


def encoder():
    r = ffmpeg('-encoders').stdout
    for e in ('aac_at', 'libfdk_aac'):
        if re.search(r'\s' + e + r'\s', r):
            return e
    return 'aac'


MANY = 'more than 255 chapters: some players show only the first 255; a list with fewer lines (--chapters) joins short parts'


def hms(s):
    return '%d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60)


def prepare(a):
    """All that build decides before it encodes, and plan shows; the missing tags in A are filled from the files."""
    parts, warn = scan(a.folder, a.order)
    album = tag(parts, 'album')
    if len(parts) > 1:  # «Dune (Disc 1)» is the name of a disc; «Dune: Part One» only when the parts name others too
        label = ON_DISC.pattern if len({p['tags'].get('album') for p in parts}) > 1 else r'(?<![^\W\d_])(?:cd|disc|disk|диск)\s*\d+'
        album = re.sub(r'[\s,:–-]*[\[(]?%s(?:\s*(?:of|из|/)\s*\d+)?[\])]?\s*$' % label, '', album, flags=re.I) or album
    # None is «not said»; an empty --narrator "" is an answer
    if a.title is None:
        a.title = album
    if a.author is None:
        a.author = tag(parts, 'album_artist', 'artist')
    words = lambda name: sorted(re.findall(r'\w+', name.lower()))  # «Tolkien, J.R.R.» is «J.R.R. Tolkien»
    a.reader = ''
    if a.narrator is None:  # audiobooks keep the reader as composer; there the author's name is only the author's
        a.narrator, composer = tag(parts, 'narrator'), tag(parts, 'composer')
        if not a.narrator and words(composer) not in (words(a.author), words(tag(parts, 'album_artist', 'artist'))):
            a.narrator, a.reader = composer, '  (from the composer tag: is it who reads?)' if composer else ''
    if a.year is None:
        a.year = (re.findall(r'(?<!\d)\d{4}(?!\d)', tag(parts, 'date', 'year')) or [''])[0]
    rate, ch, kbps, fake = settings(parts, mono_check=a.channels is None)
    if a.channels:
        ch = a.channels
        kbps = min(kbps, 64 * ch)
    if a.chapters:
        chaps = read_chapters(a.chapters, parts)
    elif a.single_chapter:
        chaps = [(0, 0.0, a.title or 'Chapter 1')]
    else:
        chaps = default_chapters(parts)
    if len(chaps) > 255:
        warn.append(MANY)
    if a.cover and not os.path.isfile(a.cover):
        die('no such cover file: ' + a.cover)
    cover = None if a.no_cover else os.path.abspath(a.cover) if a.cover else find_cover(a.folder, parts)
    return parts, chaps, cover, (rate, ch, a.bitrate or kbps, fake), warn


def cmd_plan(a):
    need_tools()
    parts, chaps, cover, (rate, ch, kbps, fake), warn = prepare(a)
    say('parts: %d, total %s, chapters: %d' % (len(parts), hms(sum(p['seconds'] for p in parts)), len(chaps)))
    for i, p in enumerate(parts):
        mine = [(off, t) for k, off, t in chaps if k == i]
        first = mine.pop(0)[1] if mine and not mine[0][0] else '(goes on)'
        own = '  [its own chapters are kept]' if mine and not a.chapters else ''
        say('%3d %s%s  %-40s <- %s%s' % (i + 1, '~' if p['guessed'] else ' ', hms(p['seconds']), first, p['name'], own))
        for off, t in mine:
            say('       +%s  %s' % (hms(off), t))
    for what, v in (('title', a.title), ('author', a.author), ('narrator', a.narrator and a.narrator + a.reader), ('year', a.year)):
        say('%s: %s' % (what, v or '-'))
    say('cover: %s' % (cover or 'none found'))
    say('audio out: AAC %d kbps, %d Hz, %s%s, encoder %s' % (kbps, rate, 'mono' if ch == 1 else 'stereo',
        ' (the stereo is the same in both channels)' if fake else '', encoder()))
    if any(p['guessed'] for p in parts):
        say('note: ~ is an estimate, the file does not say how long it is; a cut-off one would not be noticed')
    for w in warn:
        say('warning: ' + w)


def cmd_build(a):
    need_tools()
    out = os.path.abspath(a.output)
    if not out.lower().endswith('.m4b'):
        die('the output name must end in .m4b (Apple Books decides by the extension)')
    if not os.path.isdir(os.path.dirname(out)):
        die('no such folder: ' + os.path.dirname(out))
    if os.path.exists(out) and not a.overwrite:
        die(out + ' exists; choose another name or pass --overwrite')
    parts, chaps, cover, (rate, ch, kbps, _), warn = prepare(a)
    if any(os.path.exists(out) and os.path.samefile(out, p['file']) for p in parts):  # --overwrite is for an older result
        die(out + ' is one of the parts; the original is never written over, choose another name')
    for w in warn:
        say('warning: ' + w)
    enc, short = encoder(), []
    work = tempfile.mkdtemp(prefix='m4b-work-', dir=os.path.dirname(out))
    try:
        cimg = None
        if cover:  # before the encoding: a wrong image is found in a second, not after minutes
            inside = cover.endswith('#embedded')
            cimg = os.path.join(work, 'cover.jpg')
            r = ffmpeg('-v', 'error', '-y', '-i', cover[:-9] if inside else cover, *(['-map', '0:v:0'] if inside else []),
                       '-frames:v', '1', '-q:v', '2', '-vf', "scale='min(1400,iw)':-2", cimg)
            if r.returncode or not os.path.exists(cimg):
                die('the cover cannot be read: %s: %s' % (cover, r.stderr.strip()[-200:]))
        audio = os.path.join(work, 'audio.m4a')
        encp = subprocess.Popen([TOOLS['ffmpeg'], '-nostdin', '-v', 'error', '-y', '-f', 's16le', '-ar', str(rate),  # nosec B603
                                 '-ac', str(ch), '-i', '-', '-c:a', enc, '-b:a', '%dk' % kbps, audio], stdin=subprocess.PIPE)
        starts, total = [], 0
        say('encoding %d parts with %s, %d kbps %s %d Hz...' % (len(parts), enc, kbps, 'mono' if ch == 1 else 'stereo', rate))
        whole, told = sum(p['seconds'] for p in parts), 0
        for p in parts:
            starts.append(total // (2 * ch))  # bytes of s16 PCM -> samples
            with tempfile.TemporaryFile() as log:  # a pipe nobody reads would stop a decoder with much to complain of
                dec = subprocess.Popen([TOOLS['ffmpeg'], '-nostdin', '-v', 'error', '-i', p['file'], '-map', '0:a:0',  # nosec B603
                                        '-f', 's16le', '-ac', str(ch), '-ar', str(rate), '-'],
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=log)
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
                    done = total / (2 * ch * rate)
                    if whole > 1800 and done / whole >= told + 0.1:  # a silent hour looks like a hang
                        told = done / whole
                        say('  %d %%, %s of about %s' % (min(100, 100 * told), hms(done), hms(whole)))
                failed = dec.wait()
                log.seek(0)
                errors = [re.sub(r'^\[[^\]]*\]\s*', '', l) for l in log.read().decode('utf-8', 'replace').strip().splitlines()]
            if failed:
                encp.kill()
                die('ffmpeg could not decode %s: %s' % (p['name'], (errors or [''])[-1][:200]), 4)
            got = (total // (2 * ch) - starts[-1]) / rate
            # 2 s: the padding of the formats; 1 in 2000: a header that rounds. A guessed length proves nothing either way
            if not p['guessed'] and abs(got - p['seconds']) > max(2.0, p['seconds'] / 2000):
                said = '{} plays {}, but says it is {} long'.format(p['name'], hms(got), hms(p['seconds']))
                said += ' (ffmpeg: %s)' % errors[0][:120] if errors else ''
                if got < p['seconds']:
                    short.append(said + ': cut off, or its header is wrong')
                    say('problem: ' + short[-1])
                else:
                    warn.append(said + ': its header is wrong, the chapters follow the sound')
                    say('warning: ' + warn[-1])
            elif errors:
                say('note: %s is as long as it says, but ffmpeg met something odd in it: %s' % (p['name'], errors[0][:120]))
        encp.stdin.close()
        if encp.wait():
            die('the AAC encoder failed', 4)
        total //= 2 * ch  # samples
        marks = []
        for k, off, t in chaps:
            if off and off * rate >= (starts[k + 1] if k + 1 < len(parts) else total) - starts[k]:
                if not a.chapters:  # the part's own list goes further than its sound: a cut-off file, told of above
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
        # 1000 keeps the chapter track: with a cover, ffmpeg 9 otherwise drops it (issue 25317); ffmpeg 4 has no such option
        scale = ['-movie_timescale', '1000'] if 'movie_timescale' in ffmpeg('-h', 'muxer=mp4').stdout else []
        r = ffmpeg('-v', 'error', '-y', '-i', audio, '-i', mf,
                   *(['-i', cimg, '-map', '0:a', '-map', '2:v', '-disposition:v:0', 'attached_pic'] if cover else ['-map', '0:a']),
                   '-map_metadata', '1', '-map_chapters', '1', '-c', 'copy', '-metadata', 'media_type=2', *scale,
                   '-f', 'mp4', '-brand', 'M4B ', '-movflags', '+faststart', os.path.join(work, 'book.m4b'))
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
    say('wrote ' + out)
    say('title: %s, author: %s, narrator: %s, year: %s' % tuple(x or '-' for x in (a.title, a.author, a.narrator, a.year)))
    say('chapters: %d, length %s, cover: %s' % (len(marks), hms(total / rate), 'yes' if cover else 'no'))
    for m, t in marks:
        say(f'  {hms(m / rate)}  {t}')
    blind = [p['name'] for p in parts if p['guessed']]
    if blind:
        say('note: %d of %d parts do not say how long they are, so a cut-off one would not be noticed: %s' % (
            len(blind), len(parts), some(blind, 3)))
    for w in warn:  # once more at the end, where it is read
        say('warning: ' + w)
    for s in short:
        say('problem: ' + s)
    if short:
        say('problems: %d; the book is written, but not whole' % len(short))
        sys.exit(1)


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
    say('length %s, %d chapters, cover %s, audio %s %s Hz %s ch %s kbps, size %.1f MB' % (
        hms(float(f.get('duration', 0))), len(ch), 'yes' if pic else 'no',
        au[0].get('codec_name') if au else '-', au[0].get('sample_rate') if au else '-',
        au[0].get('channels') if au else '-', round(int(au[0].get('bit_rate', 0)) / 1000) if au else '-',
        int(f.get('size', 0)) / 1e6))
    say('brand {}, title {!r}, author {!r}, media_type {}'.format(t.get('major_brand'), t.get('title', ''),
          t.get('artist', ''), t.get('media_type', '-')))
    for c in ch:
        say('  {}  {}'.format(hms(float(c['start_time'])), c.get('tags', {}).get('title', '')))
    if not au:
        bad.append('no audio stream')
    if len(au) > 1:
        bad.append('more than one audio stream')
    if not ch:
        bad.append('no chapters')
    elif not txt:
        bad.append('no QuickTime chapter track: Apple Books and BookPlayer will show no chapters '
                   '(rebuild with -movie_timescale 1000, or without the cover)')
    if a.chapters and len(ch) != a.chapters:
        bad.append('%d chapters, expected %d' % (len(ch), a.chapters))
    if not a.file.lower().endswith('.m4b'):
        bad.append('the name does not end in .m4b')
    if len(ch) > 255:
        say('note: ' + MANY)
    for k, name in (('title', 'title'), ('artist', 'author')):
        if not t.get(k):
            say('note: no %s in the file; players will show none' % name)
    for b in bad:
        say('problem: ' + b)
    say('ok' if not bad else 'problems: %d' % len(bad))
    sys.exit(1 if bad else 0)


def cmd_pauses(a):
    need_tools()
    length = float(probe(a.file)['format'].get('duration', 0))
    r = ffmpeg('-v', 'info', '-nostats', '-i', os.path.abspath(a.file), '-map', '0:a:0', '-af',
               'silencedetect=noise=%gdB:d=%s' % (a.noise, a.min), '-f', 'null', '-')
    if r.returncode:
        die('ffmpeg could not read ' + a.file, 4)
    found = [(float(e), float(d)) for e, d in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', r.stderr)]
    found = [(e, d) for e, d in found if d < e and e < length - 5]  # not the silence before the first word or after the last
    say('%d pauses of %s s and longer; the sound goes on at:' % (len(found), a.min))
    if not found:
        say('  none; with a noisy recording try --noise -30, else a smaller --min')
    for e, d in found:
        say('  %s  %d+%.1f  after %.1f s of silence' % (hms(e), a.part, max(0, e - 0.5), d))


def main():
    for stream in (sys.stdout, sys.stderr):  # a name the console cannot print must not stop the work
        if hasattr(stream, 'reconfigure'):
            if stream.isatty():
                stream.reconfigure(errors='replace')
            else:
                stream.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description='Join audio files into one .m4b audiobook.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    book = argparse.ArgumentParser(add_help=False)
    book.add_argument('folder')
    book.add_argument('--order', default='names', metavar='names|tags|FILE',
                      help='by the file names (default), by the track numbers in the tags, or a text file that names '
                           'the parts, one file or subfolder a line; what it does not name is left out')
    book.add_argument('--title'); book.add_argument('--author'); book.add_argument('--narrator')
    book.add_argument('--year'); book.add_argument('--comment')
    book.add_argument('--genre', default='Audiobook')
    book.add_argument('--cover', help='image file; default: cover/folder image in the folder, else art inside the files')
    book.add_argument('--no-cover', action='store_true')
    book.add_argument('--chapters', help='text file: one title per part, or lines "PART Title" / "PART+SECONDS Title"')
    book.add_argument('--single-chapter', action='store_true', help='no chapter per file: the whole book is one chapter')
    book.add_argument('--bitrate', type=int, help='AAC kbps (default: the source, at most 64 per channel)')
    book.add_argument('--channels', type=int, choices=(1, 2), help='default: mono when both channels are the same')
    sub.add_parser('plan', parents=[book], help='show what build would make')
    b = sub.add_parser('build', parents=[book], help='make the .m4b')
    b.add_argument('-o', '--output', required=True, help='path of the .m4b to write')
    b.add_argument('--overwrite', action='store_true')
    c = sub.add_parser('check', help='read an .m4b back and report problems')
    c.add_argument('file')
    c.add_argument('--chapters', '--parts', type=int, help='expected number of chapters')
    s = sub.add_parser('pauses', help='list long silences in one file, where chapters may begin')
    s.add_argument('file')
    s.add_argument('--part', type=int, default=1, help='the number of this file among the parts (default 1)')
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
