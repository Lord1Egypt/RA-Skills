#!/usr/bin/env python3
"""Verify candidate publication evidence from public article HTML.

PASS and RETITLED are evidence signals, not editorial approval. The parser does
not execute CSS or JavaScript. Review the rendered article before final inclusion.
"""
import argparse
from datetime import date
from html.parser import HTMLParser
import json
import re
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


LIMIT = 4 * 1024 * 1024
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
EXCLUDED = set('head header footer nav aside script style template noscript svg dialog iframe'.split())
BLOCK = set('p div section article br li blockquote h1 h2 h3 td'.split())
DATE = re.compile(r'^([0-9]{4}-[0-9]{2}-[0-9]{2})(?:$|[Tt ][0-9]{2}:[0-9]{2})')
PUBLICATION = {'article:published_time', 'og:release_date', 'datepublished'}


def parse_day(value):
    if not isinstance(value, str):
        return None
    m = DATE.match(value.strip())
    try:
        return date.fromisoformat(m[1]) if m else None
    except ValueError:
        return None


class Article(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.body = []
        self.title = []
        self.dates = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        attrs = {k: v or '' for k, v in attrs.items()}
        style = re.sub(r'\s+', '', attrs.get('style', '').lower())
        hidden = ('hidden' in attrs or 'inert' in attrs or attrs.get('aria-hidden', '').lower() == 'true'
                  or 'display:none' in style or 'visibility:hidden' in style)
        ancestor_blocked = any(blocked for _, blocked in self.stack)
        keys = {attrs.get(k, '').lower() for k in ('property', 'name', 'itemprop')}
        if not hidden and keys & PUBLICATION:
            if tag == 'meta' and any(t == 'head' for t, _ in self.stack):
                day = parse_day(attrs.get('content'))
            elif tag == 'time' and not ancestor_blocked and any(t == 'article' for t, _ in self.stack):
                day = parse_day(attrs.get('datetime'))
            else:
                day = None
            if day is not None:
                self.dates.add(day)
        if tag in BLOCK and self.visible_article() and not hidden:
            self.body.append(' ')
        if tag not in VOID:
            self.stack.append((tag, hidden or tag in EXCLUDED))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if tag in BLOCK and self.visible_article():
                    self.body.append(' ')
                del self.stack[i:]
                break

    def visible_article(self):
        return any(t == 'article' for t, _ in self.stack) and not any(blocked for _, blocked in self.stack)

    def handle_data(self, text):
        if self.stack and self.stack[-1][0] == 'title' and any(t == 'head' for t, _ in self.stack):
            self.title.append(text)
        elif self.visible_article():
            self.body.append(text)


def normalize(text):
    return ' '.join(re.sub('[\u200b\u200c\u200d\ufeff\u2060]', '', text).split()).casefold()


def verify(html, subject, window, fingerprints):
    p = Article()
    p.feed(html)
    p.close()
    title = ' '.join(''.join(p.title).split())
    body = normalize(''.join(p.body))
    in_title = bool(normalize(subject) and normalize(subject) in normalize(title))
    hits = {fp: 'HIT' if normalize(fp) and normalize(fp) in body else 'MISS' for fp in fingerprints}
    hits_count = sum(x == 'HIT' for x in hits.values())
    day = next(iter(p.dates)) if len(p.dates) == 1 else None
    date_hit = day if day and window and window[0] <= day <= window[1] else None
    if not body or not title or not date_hit or not normalize(subject):
        verdict = 'UNCERTAIN'
    elif not hits_count:
        verdict = 'FAIL'
    else:
        verdict = 'PASS' if in_title else 'RETITLED'
    return {'verdict': verdict, 'title': title, 'subject': subject,
            'subject_in_title': in_title, 'dates_found': [d.isoformat() for d in sorted(p.dates)],
            'date_hit': date_hit.isoformat() if date_hit else None,
            'fingerprints': hits, 'fingerprint_hits': f'{hits_count}/{len(hits)}'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True, help='Independently verified public HTTPS article URL')
    parser.add_argument('--subject', required=True)
    parser.add_argument('--window', help='Inclusive YYYY-MM-DD:YYYY-MM-DD')
    parser.add_argument('--fp', action='append', required=True)
    args = parser.parse_args()
    window = None
    if args.window:
        try:
            a, b = args.window.split(':')
            window = (date.fromisoformat(a), date.fromisoformat(b))
            if (a, b) != tuple(d.isoformat() for d in window) or window[0] > window[1]:
                raise ValueError
        except ValueError:
            parser.error('provide an ordered YYYY-MM-DD:YYYY-MM-DD window')
    if window is None:
        print(json.dumps({'verdict': 'UNCERTAIN', 'reason': 'Publication window required'}))
        return 1
    try:
        url = urlsplit(args.url)
        if url.scheme != 'https' or not url.hostname or url.username or url.password:
            raise ValueError('Not an approved article URL')
        request = Request(args.url, headers={'Accept': 'text/html,application/xhtml+xml'})
        with build_opener(NoRedirect()).open(request, timeout=20) as res:
            raw = res.read(LIMIT+1)
            result_url = res.geturl()
            if len(raw) > LIMIT or res.headers.get_content_type() not in ('text/html', 'application/xhtml+xml'):
                raise ValueError('Not bounded HTML')
            html = raw.decode(res.headers.get_content_charset() or 'utf-8', errors='strict')
        result = dict(verify(html, args.subject, window, args.fp), url=args.url, final_url=result_url)
    except (OSError, ValueError, LookupError) as error:
        print(json.dumps({'verdict': 'UNCERTAIN', 'error_class': type(error).__name__}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['verdict'] in ('PASS', 'RETITLED') else 1


if __name__ == '__main__':
    sys.exit(main())
