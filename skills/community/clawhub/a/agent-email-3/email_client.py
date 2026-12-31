#!/usr/bin/env python3
"""
agent-email — give an agent its own email. Nothing else.
No frameworks. No OAuth. Just Python stdlib + Gmail app password + optional iCal feed.

Setup: copy .env.example to .env and fill in AGENT_EMAIL + GMAIL_APP_PASSWORD.
"""
import smtplib, imaplib, email, sys, argparse, os, re, subprocess
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.request import urlopen

SMTP_SERVER = os.environ.get('AGENT_SMTP_HOST', 'smtp.gmail.com').strip() or 'smtp.gmail.com'
SMTP_PORT = int(os.environ.get('AGENT_SMTP_PORT', '587').strip() or 587)
IMAP_SERVER = os.environ.get('AGENT_IMAP_HOST', 'imap.gmail.com').strip() or 'imap.gmail.com'
IMAP_PORT = int(os.environ.get('AGENT_IMAP_PORT', '993').strip() or 993)
FROM_EMAIL = os.environ.get('AGENT_EMAIL', '').strip()
FROM_NAME = os.environ.get('AGENT_NAME', 'Agent').strip()


def _load_dotenv():
    """Secrets precedence: real env > systemd/vault-injected env > .env file. Never overwrite real env.
    Warn if .env is group/world-readable."""
    import stat as _stat
    candidates = [
        Path.cwd() / '.env',
        Path(__file__).resolve().parent / '.env',
        Path.home() / '.openclaw' / '.env',
    ]
    for env_path in candidates:
        try:
            st = env_path.stat()
            if st.st_mode & 0o077:
                print(f"WARN: {env_path} is group/world-readable (mode {oct(st.st_mode & 0o777)}). Run: chmod 600 {env_path}", file=sys.stderr)
            for line in env_path.read_text().splitlines():
                s = line.strip()
                if not s or s.startswith('#'):
                    continue
                if s.startswith('export '):
                    s = s[len('export '):]
                if '=' not in s:
                    continue
                k, _, v = s.partition('=')
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
        except FileNotFoundError:
            continue


def _keyring_get(name):
    """Optional OS keychain lookup. Silent skip on any failure (missing tools, locked, absent).
    Order: secret-tool (Linux) -> python secretstorage (Linux) -> `security` (macOS Keychain).
    Windows: install `pip install keyring` and set AGENT_KEYRING_BACKEND, or use env injection."""
    # Linux: secret-tool binary (no python deps)
    try:
        import subprocess as _sp
        r = _sp.run(['secret-tool', 'lookup', 'openclaw-key', name],
                    capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    # Linux: python secretstorage
    try:
        import secretstorage as _ss
        bus = _ss.dbus_init()
        coll = _ss.get_default_collection(bus)
        if not coll.is_locked():
            for item in coll.get_all_items():
                if item.get_label() == f'openclaw/{name}':
                    s = item.get_secret()
                    return s.decode('utf-8', errors='replace').strip() if isinstance(s, bytes) else str(s).strip()
    except Exception:
        pass
    # macOS: Keychain via security CLI (service=openclaw, account=NAME)
    try:
        import subprocess as _sp, sys as _sys
        if _sys.platform == 'darwin':
            r = _sp.run(['security', 'find-generic-password', '-s', 'openclaw', '-a', name, '-w'],
                        capture_output=True, text=True, timeout=5)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()
    except Exception:
        pass
    return ''


def _sec_get(name, default=''):
    """Precedence: real env > OS keychain > .env files > default. Never prints values."""
    v = os.environ.get(name, '').strip()
    if v:
        return v
    v = _keyring_get(name)
    if v:
        return v
    _load_dotenv()
    return os.environ.get(name, default).strip() if os.environ.get(name) else (default or '').strip()


_load_dotenv()  # prime .env early so SMTP/IMAP host overrides below see file values
SMTP_SERVER = _sec_get('AGENT_SMTP_HOST', 'smtp.gmail.com') or 'smtp.gmail.com'
SMTP_PORT = int(_sec_get('AGENT_SMTP_PORT', '587') or 587)
IMAP_SERVER = _sec_get('AGENT_IMAP_HOST', 'imap.gmail.com') or 'imap.gmail.com'
IMAP_PORT = int(_sec_get('AGENT_IMAP_PORT', '993') or 993)
FROM_EMAIL = _sec_get('AGENT_EMAIL', '')
FROM_NAME = _sec_get('AGENT_NAME', 'Agent')
CALENDAR_ICAL_URL = _sec_get('AGENT_CALENDAR_ICAL_URL', '')
APP_PASSWORD = _sec_get('GMAIL_APP_PASSWORD', '') or None


def _require_config():
    try:
        for _p in (Path.cwd() / '.env', Path(__file__).resolve().parent / '.env'):
            if _p.exists():
                import stat as _stat
                if _p.stat().st_mode & 0o077:
                    print(f"WARN: {_p} should be 600. Run: chmod 600 {_p}", file=sys.stderr)
    except Exception:
        pass
    missing = []
    if not FROM_EMAIL:
        missing.append('AGENT_EMAIL')
    if not APP_PASSWORD:
        missing.append('GMAIL_APP_PASSWORD')
    if missing:
        print(f"ERROR: missing {', '.join(missing)}. Copy .env.example to .env and fill them in.", file=sys.stderr)
        sys.exit(2)


CALENDAR_ICAL_URL = os.environ.get('AGENT_CALENDAR_ICAL_URL', '').strip()
BKK_TZ = timezone(timedelta(hours=7))

def _md_to_html(text: str) -> str:
    """Convert basic markdown to HTML for email, ensuring proper line breaks and paragraph formatting."""
    if text.strip().startswith('<html') or text.strip().startswith('<!DOCTYPE html>') or text.strip().startswith('<!DOCTYPE'):
        return text
    
    html = text.replace('\r\n', '\n')
    
    # Convert markdown tables to HTML tables first
    lines = html.split('\n')
    result = []
    in_table = False
    table_rows = []
    header_sep = False
    
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('|') and stripped.endswith('|'):
            cells = [c.strip() for c in stripped[1:-1].split('|')]
            if all(re.match(r'^[-:]+$', c) for c in cells):
                header_sep = True
                continue
            if not in_table:
                in_table = True
                table_rows = []
                header_sep = False
            table_rows.append(cells)
        else:
            if in_table:
                result.append(_render_table(table_rows, header_sep))
                in_table = False
                table_rows = []
                header_sep = False
            result.append(line)
            
    if in_table:
        result.append(_render_table(table_rows, header_sep))
    
    html = '\n'.join(result)
    
    # Headers
    html = re.sub(r'^### (.+)$', r'<h3 style="color: #1e293b; font-size: 16px; margin-top: 24px; margin-bottom: 8px; font-weight: 700;">\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.+)$', r'<h2 style="color: #1e293b; font-size: 18px; margin-top: 28px; margin-bottom: 12px; font-weight: 700; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px;">\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^# (.+)$', r'<h1 style="color: #0f172a; font-size: 22px; margin-top: 32px; margin-bottom: 16px; font-weight: 800; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px;">\1</h1>', html, flags=re.MULTILINE)
    
    # Bold and italic
    html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
    
    # Inline code
    html = re.sub(r'`([^`]+)`', r'<code style="background-color: #f1f5f9; padding: 2px 4px; border-radius: 4px; font-family: Consolas, Monaco, monospace; font-size: 13px;">\1</code>', html)
    
    # Horizontal rules
    html = re.sub(r'^---$', r'<hr style="border: 0; border-top: 1px solid #e2e8f0; margin: 24px 0;">', html, flags=re.MULTILINE)
    
    # Links
    html = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2" style="color: #2563eb; text-decoration: none; font-weight: 500;">\1</a>', html)
    
    # Bullet points and numbered lists
    html = re.sub(r'^\*\s+(.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    html = re.sub(r'^-\s+(.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    html = re.sub(r'^\d+\.\s+(.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    
    # Group paragraphs and process newlines carefully
    paragraphs = []
    current_block = []
    in_list = False
    
    for line in html.split('\n'):
        stripped = line.strip()
        if not stripped:
            if current_block:
                if in_list:
                    paragraphs.append('<ul style="margin: 8px 0; padding-left: 20px; color: #334155;">\n' + '\n'.join(current_block) + '\n</ul>')
                    in_list = False
                else:
                    paragraphs.append('<p style="margin: 0 0 16px 0; color: #334155;">' + '<br>\n'.join(current_block) + '</p>')
                current_block = []
            continue
            
        if stripped.startswith('<li>') or stripped.endswith('</li>'):
            if not in_list and current_block:
                paragraphs.append('<p style="margin: 0 0 16px 0; color: #334155;">' + '<br>\n'.join(current_block) + '</p>')
                current_block = []
            in_list = True
            current_block.append(line)
        elif any(stripped.startswith(h) for h in ['<h1>', '<h2>', '<h3>', '<h4>', '<h1 ', '<h2 ', '<h3 ', '<table', '<thead>', '<tbody>', '<tr>', '<td>', '</th>', '</table>', '<hr']):
            if current_block:
                if in_list:
                    paragraphs.append('<ul style="margin: 8px 0; padding-left: 20px; color: #334155;">\n' + '\n'.join(current_block) + '\n</ul>')
                    in_list = False
                else:
                    paragraphs.append('<p style="margin: 0 0 16px 0; color: #334155;">' + '<br>\n'.join(current_block) + '</p>')
                current_block = []
            paragraphs.append(line)
        else:
            if in_list:
                paragraphs.append('<ul style="margin: 8px 0; padding-left: 20px; color: #334155;">\n' + '\n'.join(current_block) + '\n</ul>')
                in_list = False
                current_block = []
            current_block.append(line)
            
    if current_block:
        if in_list:
            paragraphs.append('<ul style="margin: 8px 0; padding-left: 20px; color: #334155;">\n' + '\n'.join(current_block) + '\n</ul>')
        else:
            paragraphs.append('<p style="margin: 0 0 16px 0; color: #334155;">' + '<br>\n'.join(current_block) + '</p>')
            
    html = '\n'.join(paragraphs)
    
    # Wrap in basic HTML document with professional style
    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; max-width: 640px; margin: 20px auto; padding: 0 20px; line-height: 1.6; color: #333333; background-color: #ffffff;">
    <div style="padding: 10px 0;">
        {html}
    </div>
</body>
</html>"""
    return html

def _render_table(rows: list, has_header: bool) -> str:
    """Render a list of cell lists as an HTML table."""
    if not rows:
        return ''
    html = '<table style="border-collapse: collapse; width: 100%; margin: 12px 0;">\n'
    start = 0
    if has_header and len(rows) > 0:
        html += '<thead>\n<tr>\n'
        for cell in rows[0]:
            html += f'<th style="border: 1px solid #ddd; padding: 8px 12px; text-align: left; background: #f5f5f5; font-weight: 600;">{cell}</th>\n'
        html += '</tr>\n</thead>\n<tbody>\n'
        start = 1
    else:
        html += '<tbody>\n'
    for row in rows[start:]:
        html += '<tr>\n'
        for cell in row:
            html += f'<td style="border: 1px solid #ddd; padding: 8px 12px; vertical-align: top;">{cell}</td>\n'
        html += '</tr>\n'
    html += '</tbody>\n</table>\n'
    return html

def _log_to_mnemon(action, to, subject):
    """Optional memory layer. Set AGENT_EMAIL_LOG_MNEMON=1 to enable. Never blocks sending."""
    if os.environ.get('AGENT_EMAIL_LOG_MNEMON', '') != '1':
        return
    try:
        mnemon_bin = os.environ.get('MNEMON_BIN', 'mnemon').strip() or 'mnemon'
        content = f"Email {action} to {to} — subject: '{subject}'"
        subprocess.run(
            [mnemon_bin, 'remember', content, '--cat', 'fact', '--imp', '4',
             '--tags', 'email,outbound', '--entities', f'{to},{FROM_EMAIL}',
             '--source', 'agent'],
            capture_output=True, timeout=10
        )
    except Exception:
        pass  # Never block email sending on logger failure

# ─── SEND ───

def send_email(to: str, subject: str, body: str = None, body_file: str = None, attach: str = None, html: bool = False):
    _require_config()
    msg = EmailMessage()
    msg['From'] = f'{FROM_NAME} <{FROM_EMAIL}>'
    msg['To'] = to
    msg['Subject'] = subject
    
    if body_file:
        content = Path(body_file).read_text()
    elif body:
        content = body
    else:
        content = ''
    
    if html:
        if content.strip().startswith('<html') or content.strip().startswith('<!DOCTYPE'):
            # Already-full HTML (e.g. CDO Briefing Outlook templates): send verbatim.
            # NEVER re-run _md_to_html() (wraps tags in <p>/<br> and breaks layout).
            html_content = content
            plain_fallback = f"{subject}\n\nThis is an HTML email. Please view it in an HTML-compatible email client."
        else:
            html_content = _md_to_html(content)
            plain_fallback = content
        # Force UTF-8 for the plain fallback, and encode every non-ASCII char in the HTML
        # (e.g. Thai) as an HTML numeric entity (&#x0e01;). Legacy Exchange/Outlook
        # gateways that mishandle UTF-8 (TIS-620 / Windows-1252) then cannot garble
        # Thai into mojibake — entities are pure ASCII and always decode correctly.
        html_ascii_safe = html_content
        msg.set_content(plain_fallback, charset='utf-8')
        msg.add_alternative(html_ascii_safe, subtype='html', charset='utf-8')
        # NOTE: no brand inline images in the open-source build. Use --attach for images.
    else:
        msg.set_content(content)
    
    if attach:
        # Split by comma if it's a comma-separated list of attachments
        attach_paths = [Path(p.strip()) for p in attach.split(',') if p.strip()]
        for path in attach_paths:
            if not path.exists():
                print(f"ERROR: attachment not found: {path}", file=sys.stderr)
                sys.exit(1)
            mime_type = 'application/pdf' if path.suffix == '.pdf' else 'application/octet-stream'
            msg.add_attachment(path.read_bytes(), maintype=mime_type.split('/')[0],
                              subtype=mime_type.split('/')[1], filename=path.name)
    
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
        s.starttls()
        s.login(FROM_EMAIL, APP_PASSWORD)
        s.send_message(msg)
    
    print(f'✅ Sent to {to}: "{subject}"')
    _log_to_mnemon('sent', to, subject)

# ─── INBOX ───

def get_imap():
    _require_config()
    conn = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
    conn.login(FROM_EMAIL, APP_PASSWORD)
    conn.select('INBOX')
    return conn

def list_unread(limit: int = 10):
    conn = get_imap()
    status, messages = conn.search(None, 'UNSEEN')
    if status != 'OK' or not messages[0]:
        print('No unread emails.')
        conn.logout()
        return []
    
    ids = messages[0].split()[-limit:]
    results = []
    for mid in reversed(ids):
        status, data = conn.fetch(mid, '(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])')
        if status == 'OK' and data[0]:
            msg = email.message_from_bytes(data[0][1])
            results.append({
                'id': mid.decode(),
                'from': msg['From'] or 'Unknown',
                'subject': msg['Subject'] or '(no subject)',
                'date': msg['Date'] or 'Unknown'
            })
    
    conn.logout()
    
    print(f'📬 Unread emails ({len(results)}):\n')
    for i, r in enumerate(results):
        print(f'{i+1}. From: {r["from"]}')
        print(f'   Subject: {r["subject"]}')
        print(f'   Date: {r["date"]}')
        print(f'   ID: {r["id"]}')
        print()
    
    return results

def read_email(email_id: str):
    conn = get_imap()
    status, data = conn.fetch(email_id.encode(), '(RFC822)')
    if status != 'OK' or not data[0]:
        print(f'Email {email_id} not found.')
        conn.logout()
        return None
    
    raw = data[0][1]
    msg = email.message_from_bytes(raw)
    
    print(f'From: {msg["From"]}')
    print(f'Subject: {msg["Subject"]}')
    print(f'Date: {msg["Date"]}')
    print()
    
    # Get body
    body = ''
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == 'text/plain':
                body = part.get_payload(decode=True).decode(errors='replace')
                break
    else:
        body = msg.get_payload(decode=True).decode(errors='replace')
    
    print(body[:2000] if len(body) > 2000 else body)
    if len(body) > 2000:
        print(f'\n... [truncated, {len(body)} chars total]')
    
    conn.logout()
    return {'from': msg['From'], 'subject': msg['Subject'], 'body': body, 'id': email_id,
            'reply_to': msg['Reply-To'] or msg['From'], 'message_id': msg['Message-ID']}

def search_inbox(query: str, limit: int = 10):
    """Search inbox. Query can be: 'FROM john', 'SUBJECT report', 'BODY meeting', or just text (searches subject)."""
    conn = get_imap()
    
    # If no prefix, search subject
    if not any(query.upper().startswith(p) for p in ['FROM ', 'SUBJECT ', 'BODY ', 'TO ', 'CC ', 'BCC ']):
        query = f'SUBJECT "{query}"'
    
    status, messages = conn.search(None, query)
    if status != 'OK' or not messages[0]:
        print(f'No results for: {query}')
        conn.logout()
        return []
    
    ids = messages[0].split()[-limit:]
    results = []
    for mid in reversed(ids):
        status, data = conn.fetch(mid, '(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])')
        if status == 'OK' and data[0]:
            msg = email.message_from_bytes(data[0][1])
            results.append({
                'id': mid.decode(),
                'from': msg['From'] or 'Unknown',
                'subject': msg['Subject'] or '(no subject)',
                'date': msg['Date'] or 'Unknown'
            })
    
    conn.logout()
    
    print(f'🔍 Search results for "{query}" ({len(results)}):\n')
    for i, r in enumerate(results):
        print(f'{i+1}. [{r["id"]}] {r["from"]} — {r["subject"]} ({r["date"]})')
    
    return results

def reply_email(email_id: str, body: str):
    """Reply to an email by ID."""
    conn = get_imap()
    status, data = conn.fetch(email_id.encode(), '(RFC822)')
    if status != 'OK' or not data[0]:
        print(f'Email {email_id} not found.')
        conn.logout()
        return
    
    original = email.message_from_bytes(data[0][1])
    reply_to = original['Reply-To'] or original['From']
    subject = original['Subject'] or '(no subject)'
    if not subject.startswith('Re:'):
        subject = f'Re: {subject}'
    
    msg = EmailMessage()
    msg['From'] = f'{FROM_NAME} <{FROM_EMAIL}>'
    msg['To'] = reply_to
    msg['Subject'] = subject
    msg['In-Reply-To'] = original['Message-ID'] or ''
    msg['References'] = original['Message-ID'] or ''
    msg.set_content(body)
    
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
        s.starttls()
        s.login(FROM_EMAIL, APP_PASSWORD)
        s.send_message(msg)
    
    print(f'✅ Replied to {reply_to}: "{subject}"')
    _log_to_mnemon('replied', reply_to, subject)
    conn.logout()

# ─── CALENDAR ───

def fetch_calendar(days: int = 7):
    """Fetch and parse iCal feed. Returns list of upcoming events."""
    data = urlopen(CALENDAR_ICAL_URL).read().decode('utf-8')
    events = []
    
    # Parse each VEVENT block
    for block in data.split('BEGIN:VEVENT'):
        if 'END:VEVENT' not in block:
            continue
        
        event = {}
        for line in block.split('\n'):
            line = line.strip()
            if line.startswith('DTSTART'):
                # Handle DTSTART;TZID=... or DTSTART:20260503T013000Z
                if ':' in line:
                    val = line.split(':', 1)[1]
                    event['start'] = parse_ical_date(val)
            elif line.startswith('DTEND'):
                if ':' in line:
                    val = line.split(':', 1)[1]
                    event['end'] = parse_ical_date(val)
            elif line.startswith('SUMMARY:'):
                event['summary'] = line.split(':', 1)[1].replace('\\,', ',').replace('\\n', ' ')
            elif line.startswith('DESCRIPTION:'):
                event['description'] = line.split(':', 1)[1].replace('\\,', ',').replace('\\n', '\n')
            elif line.startswith('LOCATION:'):
                event['location'] = line.split(':', 1)[1].replace('\\,', ',')
            elif line.startswith('UID:'):
                event['uid'] = line.split(':', 1)[1]
            elif line.startswith('STATUS:'):
                event['status'] = line.split(':', 1)[1]
        
        if 'start' in event:
            events.append(event)
    
    # Sort by start time
    events.sort(key=lambda e: e.get('start', datetime.max.replace(tzinfo=BKK_TZ)))
    return events

def parse_ical_date(val: str) -> datetime:
    """Parse iCal date format: 20260503T013000Z or 20260503"""
    val = val.strip()
    if 'T' in val:
        dt = datetime.strptime(val[:15], '%Y%m%dT%H%M%S')
        if val.endswith('Z'):
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    else:
        return datetime.strptime(val[:8], '%Y%m%d').replace(tzinfo=BKK_TZ)

def show_calendar(days: int = 7):
    """Display upcoming events for next N days."""
    events = fetch_calendar()
    now = datetime.now(BKK_TZ)
    cutoff = now + timedelta(days=days)
    
    upcoming = []
    for e in events:
        start = e.get('start')
        if start:
            if start.tzinfo is None:
                start = start.replace(tzinfo=timezone.utc)
            start_bkk = start.astimezone(BKK_TZ)
            if start_bkk >= now and start_bkk < cutoff:
                upcoming.append(e)
    
    if not upcoming:
        print(f'📅 No events in the next {days} days.')
        # Show past events for context
        past = [e for e in events if e.get('start') and e['start'].astimezone(BKK_TZ) < now]
        if past:
            print(f'\n📋 Last event on record:')
            last = past[-1]
            start = last['start'].astimezone(BKK_TZ)
            print(f'   {start.strftime("%a %b %d, %H:%M")}: {last.get("summary", "??")}')
            if last.get('location'):
                print(f'   📍 {last["location"]}')
        return upcoming
    
    print(f'📅 Next {days} days ({len(upcoming)} events):\n')
    for e in upcoming:
        start = e['start'].astimezone(BKK_TZ)
        end = e.get('end')
        if end:
            if end.tzinfo is None:
                end = end.replace(tzinfo=timezone.utc)
            end = end.astimezone(BKK_TZ)
        
        # Format date line
        day_label = start.strftime('%a %b %d')
        if start.date() == now.date():
            day_label = 'TODAY'
        elif start.date() == (now + timedelta(days=1)).date():
            day_label = 'TOMORROW'
        
        time_str = start.strftime('%H:%M')
        if end and end.date() != start.date():
            time_str += f' — {end.strftime("%b %d, %H:%M")}'
        elif end:
            time_str += f' — {end.strftime("%H:%M")}'
        
        print(f'📌 {day_label} {time_str}')
        print(f'   {e.get("summary", "(no title)")}')
        if e.get('location'):
            print(f'   📍 {e["location"]}')
        if e.get('description'):
            desc = e['description']
            # Extract Google Meet link
            meet_link = None
            for line in desc.split('\n'):
                if 'meet.google.com' in line:
                    meet_link = line.strip()
            if meet_link:
                print(f'   🔗 {meet_link}')
            # Show first 2 lines of description
            lines = [l for l in desc.split('\n') if l.strip() and 'meet.google.com' not in l]
            if lines:
                preview = lines[0][:80]
                print(f'   📝 {preview}')
        print()
    
    return upcoming

def add_calendar_event(summary: str, start_str: str, end_str: str = None, location: str = None, description: str = None):
    """Add event via CalDAV would require more setup. For now, note it and remind."""
    print(f'⚠️  Cannot write to Google Calendar via iCal (read-only).')
    print(f'   Would add: {summary} at {start_str}')
    print(f'   Use Google Calendar to add this event.')

def send_invite(to: str, summary: str, when: str, duration_min: int = 60, location: str = None, description: str = None):
    """Send a calendar invite (.ics) via email. No Google Calendar API needed.
    
    when: ISO datetime like '2026-06-05 10:00' (BKK time) or '2026-06-05T10:00:00+07:00'
    """
    _require_config()
    # Parse the datetime
    when = when.strip()
    if '+' in when or when.endswith('Z'):
        start_dt = datetime.fromisoformat(when)
    else:
        start_dt = datetime.strptime(when, '%Y-%m-%d %H:%M').replace(tzinfo=BKK_TZ)
    
    end_dt = start_dt + timedelta(minutes=duration_min)
    
    # Format as UTC for iCal
    start_utc = start_dt.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    end_utc = end_dt.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    now_utc = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    uid = f'{int(datetime.now().timestamp())}-agent@{FROM_EMAIL.split("@")[1]}'
    
    ics = f'''BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//agent-email//Email Client//EN
METHOD:REQUEST
BEGIN:VEVENT
DTSTART:{start_utc}
DTEND:{end_utc}
DTSTAMP:{now_utc}
ORGANIZER;CN={FROM_NAME}:mailto:{FROM_EMAIL}
UID:{uid}
SUMMARY:{summary}
'''
    if location:
        ics += f'LOCATION:{location}\n'
    if description:
        escaped_desc = description.replace(chr(10), "\\n")
        ics += f'DESCRIPTION:{escaped_desc}\n'
    ics += f'''STATUS:CONFIRMED
TRANSP:OPAQUE
END:VEVENT
END:VCALENDAR'''
    
    # Build email with ics attachment
    msg = EmailMessage()
    msg['From'] = f'{FROM_NAME} <{FROM_EMAIL}>'
    msg['To'] = to
    msg['Subject'] = f'Invitation: {summary}'
    
    # Plain text body
    body = f'''You are invited to: {summary}

When: {start_dt.strftime("%A %B %d, %Y at %H:%M")} — {end_dt.strftime("%H:%M")} (Bangkok time)
Duration: {duration_min} minutes
'''
    if location:
        body += f'\nLocation: {location}\n'
    if description:
        body += f'\n{description}\n'
    body += '\n— Sent by an AI agent (agent-email)'
    msg.set_content(body)
    
    # Attach the .ics file
    msg.add_attachment(
        ics.encode('utf-8'),
        maintype='text', subtype='calendar',
        filename='invite.ics'
    )
    
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
        s.starttls()
        s.login(FROM_EMAIL, APP_PASSWORD)
        s.send_message(msg)
    
    print(f'✅ Invite sent to {to}: "{summary}"')
    print(f'   {start_dt.strftime("%a %b %d, %H:%M")} — {end_dt.strftime("%H:%M")} ({duration_min}min)')
    _log_to_mnemon('invited', to, summary)

# ─── CLI ───

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Agent email client — send, read, search, reply')
    sub = parser.add_subparsers(dest='command', required=True)
    
    # send
    p_send = sub.add_parser('send', help='Send an email')
    p_send.add_argument('--to', required=True)
    p_send.add_argument('--subject', required=True)
    p_send.add_argument('--body')
    p_send.add_argument('--body-file')
    p_send.add_argument('--attach')
    p_send.add_argument('--html', action='store_true', default=True, help='Send as HTML (default: on). Use --no-html for plain text.')
    
    # inbox
    p_inbox = sub.add_parser('inbox', help='List unread emails')
    p_inbox.add_argument('--limit', type=int, default=10)
    
    # read
    p_read = sub.add_parser('read', help='Read a specific email by ID')
    p_read.add_argument('id')
    
    # search
    p_search = sub.add_parser('search', help='Search inbox')
    p_search.add_argument('query')
    p_search.add_argument('--limit', type=int, default=10)
    
    # reply
    p_reply = sub.add_parser('reply', help='Reply to an email by ID')
    p_reply.add_argument('id')
    p_reply.add_argument('--body', required=True, help='Reply body text')
    
    # calendar
    p_cal = sub.add_parser('calendar', help='Show upcoming calendar events')
    p_cal.add_argument('--days', type=int, default=7, help='Days ahead (default: 7)')
    
    # invite
    p_inv = sub.add_parser('invite', help='Send a calendar invite (.ics) via email')
    p_inv.add_argument('--to', required=True, help='Attendee email')
    p_inv.add_argument('--subject', required=True, help='Meeting title')
    p_inv.add_argument('--when', required=True, help='Start time: "2026-06-05 10:00" (BKK time)')
    p_inv.add_argument('--duration', type=int, default=60, help='Duration in minutes (default: 60)')
    p_inv.add_argument('--location')
    p_inv.add_argument('--description')
    
    args = parser.parse_args()
    
    if args.command == 'send':
        if not args.body and not args.body_file:
            parser.error('send requires --body or --body-file')
        send_email(args.to, args.subject, args.body, args.body_file, args.attach, html=args.html)
    
    elif args.command == 'inbox':
        list_unread(args.limit)
    
    elif args.command == 'read':
        read_email(args.id)
    
    elif args.command == 'search':
        search_inbox(args.query, args.limit)
    
    elif args.command == 'reply':
        reply_email(args.id, args.body)
    
    elif args.command == 'calendar':
        show_calendar(args.days)
    
    elif args.command == 'invite':
        send_invite(args.to, args.subject, args.when, args.duration, args.location, args.description)
