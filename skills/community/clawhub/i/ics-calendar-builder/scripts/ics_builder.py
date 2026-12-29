#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic RFC 5545 ICS builder with Asia/Shanghai VTIMEZONE.

Use as a library:
    from ics_builder import IcsCalendar
    cal = IcsCalendar("课程日历")
    cal.add_event("uid-1", "课程A", "20270315T140000", "20270315T160000",
                  description="地点：A307", location="建华楼 A307",
                  alarm_minutes=15)
    cal.save(r"D:/path/out.ics")

Or from a JSON spec (CLI):
    python ics_builder.py spec.json out.ics

JSON spec format:
{
  "name": "日历名称",
  "events": [
    {
      "uid": "unique-id",
      "summary": "事件标题",
      "start": "20270315T140000",       # 定时，本地时间
      "end": "20270315T160000",
      "all_day": false,                 # true 时 start/end 用 YYYYMMDD，end 不含当日
      "description": "说明",
      "location": "地点",
      "url": "https://...",
      "alarm_minutes": 15,              # 定时事件提前提醒分钟数
      "alarm_days": 1,                  # 全天事件提前提醒天数
      "transparent": false
    }
  ]
}
"""
import json
import sys
from datetime import datetime, timezone

TZID = "Asia/Shanghai"


def esc(s):
    """Escape text for ICS TEXT values."""
    return (str(s).replace('\\', '\\\\')
            .replace(';', '\\;')
            .replace(',', '\\,')
            .replace('\n', '\\n'))


def fold(line, limit=73):
    """Fold a content line per RFC 5545 without splitting UTF-8 characters."""
    out, cur, n = [], '', 0
    for ch in line:
        b = len(ch.encode('utf-8'))
        if n + b > limit:
            out.append(cur)
            cur = ' ' + ch
            n = 1 + b
        else:
            cur += ch
            n += b
    out.append(cur)
    return '\r\n'.join(out)


class IcsCalendar:
    def __init__(self, name="日历", prodid="-//WorkBuddy//ICS Calendar Builder//ZH"):
        self.name = name
        self.prodid = prodid
        self._lines = []
        self._stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        self._header()

    def _header(self):
        a = self._lines.append
        a(fold('BEGIN:VCALENDAR'))
        a(fold('VERSION:2.0'))
        a(fold(f'PRODID:{self.prodid}'))
        a(fold('CALSCALE:GREGORIAN'))
        a(fold('METHOD:PUBLISH'))
        a(fold(f'X-WR-CALNAME:{esc(self.name)}'))
        a(fold(f'X-WR-TIMEZONE:{TZID}'))
        a(fold('BEGIN:VTIMEZONE'))
        a(fold(f'TZID:{TZID}'))
        a(fold('X-LIC-LOCATION:{TZID}'))
        a(fold('BEGIN:STANDARD'))
        a(fold('TZOFFSETFROM:+0800'))
        a(fold('TZOFFSETTO:+0800'))
        a(fold('TZNAME:CST'))
        a(fold('DTSTART:19700101T000000'))
        a(fold('END:STANDARD'))
        a(fold('END:VTIMEZONE'))

    def add_event(self, uid, summary, start, end, description=None,
                  location=None, url=None, all_day=False,
                  alarm_minutes=None, alarm_days=None, transparent=False):
        a = self._lines.append
        a(fold('BEGIN:VEVENT'))
        a(fold(f'UID:{esc(uid)}@workbuddy-ics'))
        a(fold(f'DTSTAMP:{self._stamp}'))
        if all_day:
            a(fold(f'DTSTART;VALUE=DATE:{start}'))
            a(fold(f'DTEND;VALUE=DATE:{end}'))
        else:
            a(fold(f'DTSTART;TZID={TZID}:{start}'))
            a(fold(f'DTEND;TZID={TZID}:{end}'))
        a(fold(f'SUMMARY:{esc(summary)}'))
        if location:
            a(fold(f'LOCATION:{esc(location)}'))
        if description:
            a(fold(f'DESCRIPTION:{esc(description)}'))
        if url:
            a(fold(f'URL:{url}'))
        a(fold('STATUS:CONFIRMED'))
        a(fold('TRANSP:' + ('TRANSPARENT' if transparent or all_day else 'OPAQUE')))
        trigger = None
        if alarm_minutes is not None:
            trigger = f'-PT{int(alarm_minutes)}M'
        elif alarm_days is not None:
            trigger = f'-P{int(alarm_days)}D'
        if trigger:
            a(fold('BEGIN:VALARM'))
            a(fold(f'TRIGGER:{trigger}'))
            a(fold('ACTION:DISPLAY'))
            a(fold(f'DESCRIPTION:{esc("提醒：" + summary)}'))
            a(fold('END:VALARM'))
        a(fold('END:VEVENT'))

    def save(self, path):
        a = self._lines.append
        a(fold('END:VCALENDAR'))
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write('\r\n'.join(self._lines) + '\r\n')
        return path


def from_spec(spec, out_path):
    cal = IcsCalendar(spec.get('name', '日历'))
    for e in spec.get('events', []):
        cal.add_event(
            uid=e['uid'], summary=e['summary'], start=e['start'], end=e['end'],
            description=e.get('description'), location=e.get('location'),
            url=e.get('url'), all_day=bool(e.get('all_day', False)),
            alarm_minutes=e.get('alarm_minutes'), alarm_days=e.get('alarm_days'),
            transparent=bool(e.get('transparent', False)),
        )
    return cal.save(out_path)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('Usage: python ics_builder.py <spec.json> <out.ics>')
        sys.exit(1)
    with open(sys.argv[1], encoding='utf-8') as f:
        spec = json.load(f)
    print('WROTE', from_spec(spec, sys.argv[2]),
          'events:', len(spec.get('events', [])))
