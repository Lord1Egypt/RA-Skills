"""Extractive and bounded handoff view. Only for an already selected snapshot."""
import re

SECTIONS = {
    'next': ('next', '下一步', '接下来'),
    'goal': ('goal', 'scope', '目标', '范围'),
    'decisions': ('decision', '决策', '决定', '约定'),
    'progress': ('progress', 'status', '进度', '现状'),
    'evidence': ('evidence', 'verification', '证据', '验证'),
    'implementation': ('implementation', '实现', '变更'),
}


def summarize(text, budget):
    current = 'other'
    blocks = {}
    for line in text.splitlines():
        match = re.match(r'^\s*(?:#{1,6}\s+([^:：]+)|([^:：]{1,32})[:：])(.*)$', line)
        if match:
            heading = (match[1] or match[2]).strip().casefold()
            current = next((key for key, starts in SECTIONS.items()
                            if heading.startswith(starts)), 'other')
            if current != 'other':
                line = match[3].lstrip(':： ')
        if line.strip():
            blocks.setdefault(current, []).append(line.strip())
    ordered = [k for k in (*SECTIONS, 'other') if k in blocks]
    fields = {}
    remaining = budget
    # Every section gets space, even when the implementation is very long.
    for pos, key in enumerate(ordered):
        passage = '\n'.join(blocks[key])
        available = remaining // (len(ordered) - pos)
        fields[key] = passage[:available]
        remaining -= len(fields[key])
    return {'sections': fields, 'missing': [k for k in SECTIONS if k not in fields],
            'truncated': any(len('\n'.join(blocks[k])) > len(v) for k, v in fields.items()),
            'characters': budget - remaining, 'authority': 'notes_only'}
