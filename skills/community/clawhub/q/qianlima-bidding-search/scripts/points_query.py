"""Points query contracts and deterministic views. No credentials or paging state on disk."""
from __future__ import annotations
import calendar
import datetime as dt
import re
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Asia/Shanghai')
STAT_PATH = '/api/user/points/consumption'
DETAIL_PATH = STAT_PATH + '/details'
CAPABILITIES = {
    'BID_SEARCH': '标讯搜索', 'BID_DETAIL': '标讯详情',
    'SEARCH_COMPANY': '公司搜索', 'BID_FULL_TEXT': '标讯正文',
    'BID_ATTACHMENTS': '标讯附件', 'BID_TIMELINE': '项目进展时间线',
    'PUBLIC_BID_DETAIL': '标讯可视化页面', 'SOURCE_URL': '公告原文链接',
    'PURCHASE_SEARCH': '采购意向搜索', 'PURCHASE_DETAIL': '采购意向详情',
    'EXPIRING_SEARCH': '临期项目搜索', 'EXPIRING_DETAIL': '临期项目详情',
    'ENTERPRISE_BUSINESS_INFO': '企业工商信息', 'ENTERPRISE_PARTNERS': '企业合作供应商',
    'ENTERPRISE_AREA_DISTRIBUTION': '企业采购地区分布',
    'ENTERPRISE_PRINCIPALS': '企业合作甲方',
    'ENTERPRISE_WINNING_AREA_DISTRIBUTION': '企业中标地区分布',
    'ENTERPRISE_CO_BIDDER_COMPETITORS': '企业同项目竞标对手',
    'ENTERPRISE_POTENTIAL_COMPETITORS': '企业潜在竞争对手',
    'ENTERPRISE_CONTACTS': '企业联系电话',
}


def mask_key(value):
    if value is None:
        return '历史密钥（无法还原）'
    if not isinstance(value, str):
        return '密钥信息不可用'
    return value[:8] + '****' + value[-4:] if len(value) > 12 else '****'


def _date(value, detailed=False):
    pattern = r'\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?' if detailed else r'\d{4}-\d{2}-\d{2}'
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError('时间格式不正确；统计使用 YYYY-MM-DD，明细使用日期或 YYYY-MM-DD HH:mm。')
    try:
        return dt.datetime.strptime(value, '%Y-%m-%d %H:%M' if len(value) > 10 else '%Y-%m-%d').replace(tzinfo=TZ)
    except ValueError as exc:
        raise ValueError('日期或时间无效。') from exc


def query_window(query, detailed=False, now=None):
    """Return exact half-open coverage; end minutes/days are included, future is capped."""
    now = (now or dt.datetime.now(TZ)).astimezone(TZ)
    start = _date(query['beginTime'], detailed) if query.get('beginTime') is not None else None
    end_raw = query.get('endTime')
    end = _date(end_raw, detailed) if end_raw is not None else None
    if detailed:
        if start is None and end is None:
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + dt.timedelta(days=1)
        elif end is None:
            end = start.replace(hour=0, minute=0) + dt.timedelta(days=1)
        else:
            if start is None:
                start = end.replace(hour=0, minute=0)
            end += dt.timedelta(minutes=1) if len(end_raw) > 10 else dt.timedelta(days=1)
        if start >= end:
            raise ValueError('结束时间不能早于开始时间。')
        if start > now:
            raise ValueError('开始时间不能晚于当前时间。')
        end = min(end, now)
        if end - start > dt.timedelta(hours=24):
            raise ValueError('单次明细查询跨度不能超过 24 小时；结束分钟包含在内。')
    else:
        if start is None and end is None:
            end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            start = end - dt.timedelta(days=6)
        elif start is None:
            start = end - dt.timedelta(days=6)
        elif end is None:
            end = start + dt.timedelta(days=6)
        end += dt.timedelta(days=1)
        if start >= end:
            raise ValueError('结束日期不能早于开始日期。')
        if start.date() > now.date():
            raise ValueError('开始日期不能晚于今天。')
        max_end = start.replace(year=start.year + 1,
                                day=min(start.day, calendar.monthrange(start.year + 1, start.month)[1]))
        if end > max_end:
            raise ValueError('单次最多查询 1 个日历年，请缩小时间范围；不自动拆分。')
    end = min(end, now)
    return {'beginTime': start.isoformat(), 'endExclusive': end.isoformat(),
            'timezone': 'Asia/Shanghai', 'asOf': now.isoformat()}


def prepare_query(query, detailed=False, current_key=None, now=None):
    if not isinstance(query, dict):
        raise ValueError('请求体必须是 JSON 对象。')
    allowed = {'beginTime', 'endTime', 'apiKeys', 'capabilityCodes'} | ({'pageToken'} if detailed else {'allKeys'})
    extra = set(query) - allowed
    if extra:
        raise ValueError('不支持的积分查询参数：' + ', '.join(sorted(extra)))
    q = {k: v for k, v in query.items() if v is not None}
    for field, limit in [('apiKeys', 100), ('capabilityCodes', 20)]:
        if field not in q:
            continue
        items = q[field]
        if not isinstance(items, list) or len(items) > limit:
            raise ValueError(f'{field} 必须是数组，最多 {limit} 项。')
        normalized = []
        for value in items:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'{field} 每项必须是非空字符串。')
            if field == 'apiKeys':
                value = value.strip()
                if len(value) > 64:
                    raise ValueError('完整 Key 最长 64 个字符。')
            elif value not in CAPABILITIES:
                raise ValueError('不支持的消耗能力编码；请使用积分消耗类型字典，公开详情页统一使用 PUBLIC_BID_DETAIL。')
            if value not in normalized:
                normalized.append(value)
        q[field] = normalized
    if 'allKeys' in q and type(q['allKeys']) is not bool:
        raise ValueError('allKeys 必须是 boolean。')
    if current_key is not None:
        if q.get('apiKeys') or q.get('allKeys') or q.get('pageToken'):
            raise ValueError('--current-key 不能与指定 apiKeys、allKeys=true 或分页凭据一起使用。')
        q['apiKeys'] = [current_key]
    if 'pageToken' in q:
        if not isinstance(q['pageToken'], str) or not q['pageToken'].strip():
            raise ValueError('pageToken 必须是后端返回的非空分页凭据。')
        # Snapshot's original dates are held by the server, never replace with today's defaults.
        if q.get('beginTime') is not None or q.get('endTime') is not None:
            query_window(q, detailed, now)
        return q, None
    return q, query_window(q, detailed, now)


def _points(value):
    if type(value) is not int or value < 0:
        raise ValueError('消费金额缺失或格式异常，不能按 0 处理。')
    return value


def statistics_views(data, expanded=False):
    """Eight projections from complete backend aggregates, never from paged detail rows."""
    if not isinstance(data, dict) or not isinstance(data.get('capabilityDetails'), list):
        raise ValueError('统计小计不完整。')
    total = _points(data.get('consumedPoints'))
    views = {name: [] for name in ('byCapability', 'byMonth', 'byKey', 'byKeyCapability',
                                  'byKeyMonth', 'byCapabilityMonth', 'byKeyCapabilityMonth')}
    months = {}

    def month_rows(parent):
        rows = parent.get('monthDetails')
        if not isinstance(rows, list):
            raise ValueError('月份小计缺失。')
        seen = set()
        for row in rows:
            month = row.get('month')
            if not isinstance(month, str) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', month) or month in seen:
                raise ValueError('月份小计格式异常或重复。')
            seen.add(month)
            _points(row.get('consumedPoints'))
        if sum(r['consumedPoints'] for r in rows) != _points(parent.get('consumedPoints')):
            raise ValueError('月份小计与所属消费合计不一致。')
        return rows

    def key_rows(parent):
        rows = parent.get('keyDetails')
        if not isinstance(rows, list):
            raise ValueError('所需 Key 小计缺失。')
        for r in rows:
            if 'apiKey' not in r or (r['apiKey'] is not None and not isinstance(r['apiKey'], str)):
                raise ValueError('Key 小计归属缺失。')
            _points(r.get('consumedPoints'))
        if sum(r['consumedPoints'] for r in rows) != _points(parent.get('consumedPoints')):
            raise ValueError('Key 小计与所属消费合计不一致。')
        return rows

    caps = data['capabilityDetails']
    if sum(_points(c.get('consumedPoints')) for c in caps) != total:
        raise ValueError('能力小计与消费合计不一致。')
    for c in caps:
        if not isinstance(c.get('capabilityName'), str) or not isinstance(c.get('capabilityCode'), str):
            raise ValueError('能力小计归属缺失。')
        identity = {k: c[k] for k in ('capabilityCode', 'capabilityName')}
        views['byCapability'].append({**identity, 'consumedPoints': c['consumedPoints']})
        for m in month_rows(c):
            views['byCapabilityMonth'].append({**identity, **m})
            months[m['month']] = months.get(m['month'], 0) + m['consumedPoints']
        if expanded:
            for key in key_rows(c):
                ki = {'apiKey': key['apiKey'], 'keyDisplay': mask_key(key['apiKey'])}
                views['byKeyCapability'].append({**identity, **ki, 'consumedPoints': key['consumedPoints']})
                for m in month_rows(key):
                    views['byKeyCapabilityMonth'].append({**identity, **ki, **m})
    for month, amount in sorted(months.items()):
        views['byMonth'].append({'month': month, 'consumedPoints': amount})
    if expanded:
        for key in key_rows(data):
            ki = {'apiKey': key['apiKey'], 'keyDisplay': mask_key(key['apiKey'])}
            views['byKey'].append({**ki, 'consumedPoints': key['consumedPoints']})
            for m in month_rows(key):
                views['byKeyMonth'].append({**ki, **m})
    return {'consumedPoints': total, 'keyBreakdownAvailable': expanded, **views}


def detail_view(data):
    if not isinstance(data, dict) or not isinstance(data.get('list'), list):
        raise ValueError('明细列表缺失。')
    for field in ('consumedPoints', 'rowCount', 'pageCount', 'currentPage'):
        _points(data.get(field))
    if 'nextToken' not in data or (data['nextToken'] is not None and not isinstance(data['nextToken'], str)):
        raise ValueError('分页凭据缺失或格式异常，不能判断是否到末页。')
    if len(data['list']) > 30 or data['pageCount'] != (data['rowCount'] + 29) // 30:
        raise ValueError('分页结果不一致，不能继续猜测页码。')
    if data['currentPage'] < 1 or data['currentPage'] > max(1, data['pageCount']):
        raise ValueError('返回页码异常。')
    rows = []
    for row in data['list']:
        if any(k not in row for k in ('callTime', 'capabilityName', 'apiKey', 'callStatus', 'changePoints')):
            raise ValueError('明细字段缺失，不能用 0 补齐。')
        if type(row['changePoints']) is not int or row['changePoints'] > 0:
            raise ValueError('交易积分格式异常。')
        rows.append({'callTime': row['callTime'], 'capabilityName': row['capabilityName'],
                     'keyDisplay': mask_key(row['apiKey']),
                     'callStatus': {'SUCCESS': '调用成功', 'FAILED': '调用失败'}.get(row['callStatus'], row['callStatus']),
                     'changePoints': row['changePoints']})
    return {k: data[k] for k in ('consumedPoints', 'rowCount', 'pageCount', 'currentPage', 'nextToken')} | {'rows': rows}
