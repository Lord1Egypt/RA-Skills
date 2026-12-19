# -*- coding: utf-8 -*-
"""Read-only extraction of Garmin FIT data from a USB mass-storage mount.

Usage:
    python garmin_read.py [GARMIN_ROOT] [OUTPUT_DIR]

Defaults: GARMIN_ROOT=D:/GARMIN  OUTPUT_DIR=. (current directory)
Writes <OUTPUT_DIR>/garmin_data.json. Never writes to the watch.
Requires: pip install fitdecode
"""
import json, glob, os, sys
import fitdecode

D = sys.argv[1] if len(sys.argv) > 1 else 'D:/GARMIN'
OUT = sys.argv[2] if len(sys.argv) > 2 else '.'


def msg_dict(frame):
    return {f.name: f.value for f in frame.fields
            if f.name and not f.name.startswith('unknown_') and f.value is not None}


def safe(v):
    try:
        json.dumps(v)
        return v
    except Exception:
        return str(v)


activities, errors = [], []
for path in sorted(glob.glob(os.path.join(D, 'ACTIVITY', '*.FIT'))):
    info = {'file': os.path.basename(path)}
    try:
        sess, fid, act = {}, {}, {}
        nrec = nlaps = 0
        with fitdecode.FitReader(path) as fit:
            for frame in fit:
                if frame.frame_type != fitdecode.FIT_FRAME_DATA:
                    continue
                n = frame.name
                if n == 'file_id':
                    fid = msg_dict(frame)
                elif n == 'session':
                    sess = msg_dict(frame)
                elif n == 'activity':
                    act = msg_dict(frame)
                elif n == 'record':
                    nrec += 1
                elif n == 'lap':
                    nlaps += 1
        info.update({
            'created': safe(fid.get('time_created')),
            'serial': fid.get('serial_number'),
            'sport': sess.get('sport'),
            'sub_sport': sess.get('sub_sport'),
            'start_time': safe(sess.get('start_time')),
            'local_start': safe(act.get('local_timestamp') or act.get('timestamp')),
            'elapsed_s': sess.get('total_elapsed_time'),
            'timer_s': sess.get('total_timer_time'),
            'distance_m': sess.get('total_distance'),
            'calories': sess.get('total_calories'),
            'avg_hr': sess.get('avg_heart_rate'),
            'max_hr': sess.get('max_heart_rate'),
            'ascent_m': sess.get('total_ascent'),
            'descent_m': sess.get('total_descent'),
            'avg_speed_ms': sess.get('avg_speed'),
            'avg_cadence': sess.get('avg_cadence'),
            'training_effect': sess.get('total_training_effect'),
            'n_records': nrec,
            'n_laps': nlaps,
        })
        activities.append(info)
    except Exception as e:
        errors.append({'file': os.path.basename(path), 'error': str(e)})


def dump_frames(path, wanted=None):
    rows = []
    try:
        with fitdecode.FitReader(path) as fit:
            for frame in fit:
                if frame.frame_type != fitdecode.FIT_FRAME_DATA:
                    continue
                if wanted is None or frame.name in wanted:
                    d = msg_dict(frame)
                    if d:
                        rows.append({'msg': frame.name, 'fields': {k: safe(v) for k, v in d.items()}})
    except Exception as e:
        rows.append({'msg': 'ERROR', 'fields': {'error': str(e)}})
    return rows


settings = dump_frames(os.path.join(D, 'SETTINGS', 'SETTINGS.FIT'),
                       {'settings', 'profile', 'user_data', 'device_settings'})
totals = dump_frames(os.path.join(D, 'TOTALS', 'TOTALS.FIT'))
records = dump_frames(os.path.join(D, 'RECORDS', 'RECORDS.FIT'))
monitor_files = sorted(glob.glob(os.path.join(D, 'MONITOR', 'G*.FIT')))
device = dump_frames(os.path.join(D, 'DEVICE.FIT'), {'file_id', 'device_info'})

result = {
    'activities': activities, 'errors': errors, 'settings': settings,
    'totals': totals, 'records': records, 'device': device,
    'monitor_file_count': len(monitor_files),
}
out_path = os.path.join(OUT, 'garmin_data.json')
with open(out_path, 'w', encoding='utf-8') as fp:
    json.dump(result, fp, ensure_ascii=False, indent=1, default=str)

ok = [a for a in activities if a.get('start_time')]
print('activities parsed:', len(activities), '| errors:', len(errors))
print('json ->', out_path)
if ok:
    print('date range:', min(a['start_time'] for a in ok), '->', max(a['start_time'] for a in ok))
    tot_km = sum(a['distance_m'] or 0 for a in ok) / 1000.0
    tot_h = sum(a['timer_s'] or 0 for a in ok) / 3600.0
    print('total: %.1f km, %.1f h' % (tot_km, tot_h))
print('monitor files:', len(monitor_files))
