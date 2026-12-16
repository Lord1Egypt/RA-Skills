"""Find short luma excursions and still holds in local video exports."""
import argparse
from collections import deque
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Timer

from video_frame_review import ReviewError, dependencies, positive_float, run

SIZE = (160, 90)
MAX_STRIPS = 20
LOCAL = ['-protocol_whitelist', 'file', '-format_whitelist', 'mov,matroska,avi,mpegts,flv,ogg,mpeg,webm']


def timestamps(stream):
    for line in stream:
        if line.strip():
            value = float(line.split(',')[0])
            if not math.isfinite(value):
                raise ReviewError('Missing presentation timestamp')
            yield value


def scan(path, output, timeout):
    from PIL import Image, ImageChops, ImageStat

    def delta(a, b):
        return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]

    path = path.resolve(strict=True)
    if not path.is_file():
        raise ReviewError('Expected a local video file')
    before = path.stat()
    digest = hashlib.sha256()
    recent = deque(maxlen=4)
    signals, holds = [], []
    count = 0
    start = previous = first = last_data = None
    hold_start = 0

    def finish_hold():
        if previous - start >= 1:
            holds.append(dict(frame=hold_start, pts=start, last_pts=previous))

    probe = ['ffprobe', '-v', 'error', *LOCAL, '-select_streams', 'v:0', '-show_frames',
             '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'csv=p=0', str(path)]
    decode = ['ffmpeg', '-v', 'error', '-nostdin', '-xerror', *LOCAL, '-i', str(path),
              '-map', '0:v:0', '-vf', 'scale=160:90:force_original_aspect_ratio=decrease,pad=160:90:(ow-iw)/2:(oh-ih)/2',
              '-fps_mode', 'passthrough', '-pix_fmt', 'gray', '-f', 'rawvideo', 'pipe:1']
    with tempfile.TemporaryFile(mode='w+') as pts, tempfile.TemporaryFile() as errors:
        run(probe, timeout, stdout=pts)
        pts.seek(0)
        clock = timestamps(pts)
        with subprocess.Popen(decode, stdout=subprocess.PIPE, stderr=errors) as proc:
            timer = Timer(timeout, proc.kill)
            timer.start()
            try:
                while data := proc.stdout.read(math.prod(SIZE)):
                    t = next(clock, None)
                    if len(data) != math.prod(SIZE) or t is None or (previous is not None and t <= previous):
                        raise ReviewError('Incomplete frame or invalid timestamp sequence')
                    if count == 0:
                        first = t
                    frame = Image.frombytes('L', SIZE, data)
                    digest.update(t.hex().encode() + b'\n')
                    if data != last_data:
                        if recent:
                            finish_hold()
                        hold_start, start = count, t
                    previous, last_data = t, data
                    recent.append((t, frame))
                    count += 1
                    if len(recent) < 3 or delta(recent[-2][1], frame) < 45:
                        continue
                    for width in range(1, len(recent) - 1):
                        window = list(recent)[-width-2:]
                        left = window[0][1]
                        if delta(left, frame) > 20:
                            continue
                        if any(min(delta(left, f), delta(f, frame)) < 45 for _, f in window[1:-1]):
                            continue
                        index = count - width - 1
                        strip = None
                        if output and len(signals) < MAX_STRIPS:
                            strip = f'frame-{index}.png'
                            sheet = Image.new('L', (162 * len(window) - 2, SIZE[1]), 120)
                            for k, (_, f) in enumerate(window):
                                sheet.paste(f, (162 * k, 0))
                            sheet.save(output / strip)
                        signals.append(dict(frame=index, pts=window[1][0], width=width, strip=strip))
                        break
                if proc.wait() or next(clock, None) is not None:
                    raise ReviewError('ffmpeg failed, timed out or decoded a different frame count')
            finally:
                timer.cancel()
                if proc.poll() is None:
                    proc.kill()
    if count < 3:
        raise ReviewError('Need at least three frames')
    if before.st_size != path.stat().st_size or before.st_mtime_ns != path.stat().st_mtime_ns:
        raise ReviewError('Input changed during audit')
    finish_hold()
    return dict(source=path.name, decoded=count, timeline=digest.hexdigest(), signals=signals,
                holds=holds, audio_reviewed=False, first_pts=first,
                last_pts=previous)


def compare(old, new):
    if old['timeline'] != new['timeline']:
        return dict(status='unaligned')
    result = dict(status='same timestamps', before=old['source'])
    for field, key in [('signals', 'pulses'), ('holds', 'holds')]:
        extent = 'width' if field == 'signals' else 'last_pts'
        a, b = [{s['frame']: s[extent] for s in report[field]} for report in (old, new)]
        shared = a.keys() & b.keys()
        result[key] = dict(added=sorted(b.keys() - a.keys()), absent=sorted(a.keys() - b.keys()),
                           retained=sorted(i for i in shared if a[i] == b[i]),
                           changed=sorted(i for i in shared if a[i] != b[i]))
    result['before_events'] = {key: old[key] for key in ('signals', 'holds')}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timeout', type=positive_float, default=300)
    args = parser.parse_args()
    try:
        dependencies()
        if args.output.exists() or args.output.is_symlink():
            raise ReviewError('Output exists. Choose a new directory.')
        with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
            folder = Path(temp)
            result = scan(args.video, folder, args.timeout)
            if args.before:
                result['comparison'] = compare(scan(args.before, None, args.timeout), result)
            (folder/'audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            args.output.mkdir()
            for item in sorted(folder.iterdir(), key=lambda p: p.name == 'audit.json'):
                item.rename(args.output/item.name)
        print(f"{result['decoded']} frames, {len(result['signals'])} pulses, {len(result['holds'])} holds. Inspect audit.json. Audio not reviewed.")
    except (OSError, ValueError, ReviewError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
