#!/usr/bin/env python3
"""OceanSeek deployment through OCP CE 4.6.0. Read-only unless explicitly managing resources."""
import argparse
import base64
import http.client
import ipaddress
import json
import os
import re
import stat
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

LS = 'ob/logservice/clusters'
DB = 'ob/clusters'
TYPES = {
    'oblogservice-ce': 'LOG_SERVICE_INSTALL_PACKAGE',
    'oceanseek': 'OB_AI_SERVER_INSTALL_PACKAGE',
    'oceanseek-libs': 'OB_AI_CE_LIBS_PACKAGE',
    'oceanseek-utils': 'OB_AI_CE_UTILS_PACKAGE',
}


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def password(path):
    with open(path, encoding='utf8') as f:
        mode = os.fstat(f.fileno()).st_mode
        require(stat.S_ISREG(mode) and not mode & 0o077, '密码文件必须是私有普通文件 (0600)')
        value = f.read().rstrip('\r\n')
        require(value and '\n' not in value, '需要单行非空密码')
        return value


class OCP:
    def __init__(self, cfg, secret):
        self.url = urlsplit(cfg['url'])
        u = self.url
        require(u.hostname and not (u.username or u.password or u.query or u.fragment)
                and u.path in ('', '/') and (u.scheme == 'https' or
                (u.scheme == 'http' and u.hostname in ('127.0.0.1', '::1'))),
                '请用 HTTPS 或本机回环地址，URL 不含凭据、路径和查询串')
        auth = base64.b64encode((cfg['user'] + ':' + secret).encode()).decode()
        self.headers = {'Authorization': 'Basic ' + auth, 'Content-Type': 'application/json',
                        'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'}

    def call(self, path, body=None, *, method=None):
        conn = (http.client.HTTPSConnection if self.url.scheme == 'https'
                else http.client.HTTPConnection)(self.url.hostname, self.url.port, timeout=90)
        try:
            conn.request(method or ('GET' if body is None else 'POST'), '/api/v2/' + path,
                         None if body is None else json.dumps(body), self.headers)
            res = conn.getresponse()
            require(200 <= res.status < 300, '{} HTTP {}，检查 OCP 权限和任务中心'.format(path, res.status))
            obj = json.load(res)
            require(obj.get('successful', True) is True and not obj.get('error'),
                    path + ' 返回业务错误，检查 OCP 任务中心和请求参数')
            return obj.get('data', obj)
        finally:
            conn.close()

    def items(self, path):
        result = []
        for page in range(1, 1001):
            sep = '&' if '?' in path else '?'
            batch = self.call('{}{}page={}&size=100'.format(path, sep, page))
            meta = batch['page']
            require(meta['number'] == page, '分页序号异常')
            result.extend(batch['contents'])
            if page >= meta['totalPages']:
                require(len(result) == meta['totalElements'] == len({x['id'] for x in result}),
                        path + ' 分页期间资源有变动，请重新核对')
                return result
        raise SystemExit('分页过多，改用控制台核对')


def unique(rows, desc, **match):
    found = [r for r in rows if all(r.get(k) == v for k, v in match.items())]
    require(len(found) == 1, desc + ' 未找到或不唯一')
    return found[0]


def validate(cfg):
    require(all(cfg['storage'].get(k) for k in ('name', 'endpoint', 'region')),
            '请指定存储名称、endpoint 和 region')
    require(re.fullmatch(r'[a-z_][a-z0-9_.-]{0,31}', cfg.get('run_user', 'admin')),
            '运行用户不合法')
    require(type(cfg['oceanseek']['cgroup_enabled']) is bool, '请明确配置 cgroup_enabled 布尔值')
    zones = cfg['zones']
    require(len(zones) == 3 and all(type(z['observer']) is bool for z in zones)
            and any(z['observer'] for z in zones), '需三个 LogService Zone 和至少一个 Observer')
    for k in ('name', 'ip'):
        require(len({z[k] for z in zones}) == 3, 'Zone 名和主机不能重复')
    for zone in zones:
        ipaddress.IPv4Address(zone['ip'])
    paths = []
    for spec in (cfg['logservice'], cfg['oceanseek']):
        require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,30}[A-Za-z0-9]', spec['name']), '集群名不合法')
        p = spec['object_path']
        require(re.fullmatch(r'[a-z0-9][a-z0-9.-]+/[A-Za-z0-9_./-]+', p)
                and not set(p.split('/')) & {'', '.', '..'}, '对象路径应为 bucket/prefix')
        paths.append(p + '/')
        for k in ('install_path', 'local_path'):
            p = spec[k]
            require(p.startswith('/') and not set(p.split('/')[1:]) & {'', '.', '..'}, '本地路径不合法')
            paths.append(p + '/')
    require(not any(a.startswith(b) for i, a in enumerate(paths)
                    for j, b in enumerate(paths) if i != j), '存储或安装目录重叠')


def prepare(api, cfg):
    ls, db = cfg['logservice'], cfg['oceanseek']
    store = unique(api.items('integration/objectStorage'), 'S3 存储', objectStorageType='S3',
                   **cfg['storage'])
    run_user = cfg.get('run_user', 'admin')
    key = 'ocp.operation.default.os.user'
    setting = unique(api.items('config/properties?keyLike=' + key), 'OCP 运行用户', key=key)
    require(setting['runningValue'] == setting['value'] == run_user,
            'OCP 的默认运行用户或生效值和配置不一致，请核对 ' + key)
    hosts = api.items('compute/hosts')
    packages = api.items('software-packages')
    rpms = {}
    for name, kind in TYPES.items():
        spec = ls if name == 'oblogservice-ce' else db
        rpms[name] = unique(packages, name, name=name, type=kind, fullVersion=spec['version'],
                            architecture='x86_64', operatingSystem='el7', sha256=cfg['sha256'][name])
    lzones, dzones = [], []
    for z in cfg['zones']:
        h = unique(hosts, '主机 ' + z['ip'], innerIpAddress=z['ip'])
        require(h['status'] in ('AVAILABLE', 'ONLINE') and h['hostAgentStatus'] == 'AVAILABLE'
                and h['architecture'] == 'x86_64', z['ip'] + ' 主机状态、Agent 或架构不符合要求')
        common = dict(name=z['name'], servers=[h['id']], architecture=h['architecture'])
        lzones.append(dict(common, regionName=h['regionName'],
                           packageOperatingSystem=rpms['oblogservice-ce']['operatingSystem']))
        if z['observer']:
            dzones.append(dict(common, idcName=h['idcName'], rootServer=h['id'],
                               rpmName=rpms['oceanseek']['fileName']))

    def params(spec):
        return [dict(name=k, value=v) for k, v in spec['parameters'].items()]

    advanced = dict(addressingModel='path_style')
    log = dict(name=ls['name'], version=ls['version'], credentialId=store['id'],
               zones=lzones, startupParameters=params(ls), installAttributes=dict(
                   installPath=ls['install_path'], runUser=run_user, rpcPort=7890, webPort=7891,
                   localStoragePath=ls['local_path'], objectStoragePath=ls['object_path'],
                   objectStorageAdvancedConfig=advanced))
    seek = dict(name=db['name'], type='PRIMARY', clusterMode='DISTRIBUTED_SHARED_STORAGE',
                cgroupEnabled=db['cgroup_enabled'], fullVersion=db['version'],
                zones=dzones, startupParameters=params(db),
                objectStorageCredentialId=store['id'], objectStoragePath=db['object_path'],
                objectStorageAdvancedConfig=advanced, attributes=dict(
                    InstallPath=db['install_path'], DataDiskPath=db['local_path'],
                    SqlPort=2881, SvrPort=2882))
    return log, seek, store


def running(resource, body, cfg):
    ips = {z['name']: z['ip'] for z in cfg['zones']}
    require(resource['status'] == 'RUNNING', '{} 状态 {}'.format(resource['name'], resource['status']))
    require(len(resource['zones']) == len(body['zones']), 'Zone 数量不匹配')
    for z in body['zones']:
        zone = unique(resource['zones'], z['name'], name=z['name'], status='RUNNING')
        require(len(zone['servers']) == 1, 'Zone 内节点数不匹配')
        server = unique(zone['servers'], z['name'] + ' 节点', hostId=z['servers'][0],
                        ip=ips[z['name']], status='RUNNING')
        if 'attributes' in body:
            require(server['sqlPort'] == body['attributes']['SqlPort'], 'SQL 端口不匹配')


def task(api, number, timeout=0):
    deadline = time.monotonic() + timeout
    previous = None
    while True:
        t = api.call('tasks/instances/' + str(number))
        require(t['id'] == number, '任务 ID 不匹配')
        steps = t['subtasks']
        state = (t['operation'], t['status'], sum(s['status'] == 'SUCCESSFUL' for s in steps))
        if previous != state:
            print('task', number, t['name'], *state, '/', len(steps), flush=True)
            previous = state
        require(t['operation'] == 'EXECUTE', '任务存在非首次执行操作，停止部署')
        for step in steps:
            if step.get('operation') not in ('EXECUTE', None) or step['status'] in (
                    'FAILED', 'CANCELLED', 'TIMEOUT', 'SKIPPED'):
                print('subtask', step['id'], step['name'], step.get('operation'), step['status'])
                raise SystemExit('子任务失败或存在跳过、重试等操作，停止部署')
        if t['status'] == 'SUCCESSFUL':
            require(steps and all(s.get('operation') == 'EXECUTE' and s['status'] == 'SUCCESSFUL'
                                  for s in steps), '子任务未全部成功执行')
            return
        require(t['status'] in ('PENDING', 'RUNNING', 'WAITING'),
                '任务未成功执行，检查任务中心，勿重复创建')
        remaining = deadline - time.monotonic()
        require(remaining > 0, '任务尚未完成，请根据任务 ID 查询进度，勿重复创建')
        time.sleep(min(10, remaining))


CGROUP_KEY = 'ocp.operation.cgroup.minimum-ob-version'
CGROUP_MIN = '4.6.4.0'


def configure_dedicated_site(api, cfg, site):
    require(site == cfg['url'] and cfg['build'] == '4.6.0-20261204123521'
            and cfg['oceanseek']['version'] == '4.6.3.0-482026112114'
            and cfg['oceanseek']['cgroup_enabled'] is False,
            '仅适用于指定的专用测试站点和明确关闭 cgroup 的已验证版本')

    def setting():
        path = 'config/properties?visibleLevel=PRIVATE&keyLike=' + CGROUP_KEY
        return unique(api.items(path), 'OCP cgroup 版本参数', key=CGROUP_KEY)

    prop = setting()
    require(prop['value'] == prop['runningValue'] and prop['value'] in ('4.0.0.0', CGROUP_MIN)
            and prop['readonly'] is False and prop['needRestart'] is False,
            '站点已有自定义设置、待生效变更或不可在线修改，拒绝覆盖')
    if prop['value'] != CGROUP_MIN:
        print('专用站点', site, CGROUP_KEY, prop['value'], '->', CGROUP_MIN, flush=True)
        api.call('config/properties/{}?newValue={}'.format(prop['id'], CGROUP_MIN), method='PUT')
        deadline = time.monotonic() + 300
        while True:
            current = setting()
            require(current['id'] == prop['id'] and current['value'] == CGROUP_MIN,
                    '站点参数未按计划写入')
            if current['runningValue'] == CGROUP_MIN:
                break
            require(time.monotonic() < deadline, '站点参数尚未生效，未提交创建任务')
            time.sleep(5)
    print(CGROUP_KEY, '生效值', CGROUP_MIN, flush=True)


def deploy(api, cfg, args):
    if args.action != 'deploy':
        secret = None
        if args.action == 'create-db':
            require(args.db_password_file, '缺少数据库密码文件')
            secret = password(args.db_password_file)
        return stage(api, cfg, args.action, args.ls_id, args.confirm, secret)
    ls, db = cfg['logservice'], cfg['oceanseek']
    require(args.confirm == ls['name'] + '/' + db['name'], '--confirm 需匹配 LogService名/数据库名')
    require(args.timeout > 0 and args.db_password_file, '需要正数超时和数据库密码文件')
    secret = password(args.db_password_file)
    ls_task = stage(api, cfg, 'create-ls', confirm=ls['name'], dedicated_site=args.dedicated_site)
    task(api, ls_task, args.timeout)
    ls_id = unique(api.items(LS), '新建 LogService', name=ls['name'], version=ls['version'])['id']
    print('LogService ID', ls_id, flush=True)
    db_task = stage(api, cfg, 'create-db', ls_id, db['name'], secret)
    task(api, db_task, args.timeout)
    stage(api, cfg, 'verify', ls_id)


def logservice_path(api, resource_id):
    # OCP list rows omit the path. Do not log the signed URL from the detail.
    return logservice_detail_path(api.call('{}/{}'.format(LS, resource_id)), resource_id)


def logservice_detail_path(detail, resource_id):
    url = urlsplit(detail['objectStoreUrl'])
    prefix = url.path.rstrip('/')
    require(detail['id'] == resource_id and url.scheme == 's3' and url.hostname
            and prefix.startswith('/') and not set(prefix.split('/')[1:]) & {'', '.', '..'},
            '无法确认 LogService 对象目录，请核对存储使用情况')
    return url.hostname + prefix


def check_prefix(used, targets):
    used = used.rstrip('/') + '/'
    for target in targets:
        require(not (used.startswith(target + '/') or (target + '/').startswith(used)),
                '已有集群使用了对象目录')


def stage(api, cfg, action, ls_id=None, confirm=None, secret=None, dedicated_site=None):
    log, seek, store = prepare(api, cfg)
    logs, clusters = api.items(LS), api.items(DB)
    existing = [x for x in logs if x['name'] == log['name']]
    databases = [x for x in clusters if x['name'] == seek['name']]
    if action == 'plan':
        print(json.dumps({'logservice': log, 'oceanseek': seek,
                          'same_name': [(x['name'], x['id'], x['status'])
                                        for x in existing + databases]}, indent=2))
        return
    if action != 'verify':
        require(not databases, '已存在同名数据库集群，请查看任务或核验资源')
        require(not any(x['name'].lower() == seek['name'].lower() for x in clusters),
                '集群名大小写冲突')
        targets = [log['installAttributes']['objectStoragePath'], seek['objectStoragePath']]
        for other in clusters:
            attrs = other.get('attributes') or {}
            ref = attrs.get('ObjectStorageRef') or {}
            if ref.get('path'):
                check_prefix(ref['path'], targets)
        for other in logs:
            # create-db reuses the selected LogService, verified separately below.
            if action == 'create-db' and other['id'] == ls_id:
                continue
            check_prefix(logservice_path(api, other['id']), targets)
    if action == 'create-ls':
        require(not any(x['name'].lower() == log['name'].lower() for x in logs),
                '已存在同名 LogService，请查看原任务')
        path, body = LS, log
    else:
        ls = unique(existing, 'LogService', id=ls_id, version=log['version'])
        running(ls, log, cfg)
        unique(store['credentialUsages'], 'LogService 存储绑定', resourceId=ls['id'],
               resourceType='LOG_SERVICE_CLUSTER', resourceName=ls['name'])
        require(logservice_path(api, ls['id']) == cfg['logservice']['object_path'],
                'LogService 对象目录不匹配')
        attrs = ls['installAttributes']
        require(all(attrs[k] == log['installAttributes'][k] for k in
                    ('runUser', 'installPath', 'localStoragePath', 'rpcPort', 'webPort')),
                'LogService 安装属性不匹配')
        seek['logserviceClusterId'] = ls['id']
        if action == 'verify':
            db = unique(databases, 'OceanSeek', type='PRIMARY', clusterMode=seek['clusterMode'])
            running(db, seek, cfg)
            unique(store['credentialUsages'], 'OceanSeek 存储绑定', resourceId=db['id'],
                   resourceType='SHARED_STORAGE_CLUSTER', resourceName=db['name'])
            # The cluster summary flag can differ from the effective per-server parameter.
            settings = api.call('{}/{}/parameters'.format(DB, db['id']))['contents']
            values = unique(settings, 'cgroup 参数', name='enable_cgroup')['currentValue']['serverValues']
            require(len(values) == len(db['zones']), 'cgroup 参数缺少节点')
            for zone in db['zones']:
                item = unique(values, 'cgroup 节点', svrIp=zone['servers'][0]['ip'],
                              svrPort=seek['attributes']['SvrPort'])
                require(item['value'].lower() == str(seek['cgroupEnabled']).lower(),
                        '数据库 cgroup 设置与计划不符')
            print('enable_cgroup', seek['cgroupEnabled'], 'nodes', len(values))
            attrs = db['attributes']
            require(attrs['OperatingSystemUser'] == log['installAttributes']['runUser']
                    and all(attrs[k] == v for k, v in seek['attributes'].items()),
                    '数据库运行用户、目录或端口与计划不符')
            require(db['minObBuildVersion'] == seek['fullVersion'], '数据库版本不匹配')
            require(attrs['ObjectStorageRef']['path'] == seek['objectStoragePath'],
                    '数据库对象目录不匹配')
            unique(ls.get('associatedObClusters') or [], 'LogService 关联集群', id=db['id'], name=db['name'])
            print('RUNNING LogService', ls['id'], 'OceanSeek', db['id'], db['clusterMode'],
                  db['minObBuildVersion'])
            for z in db['zones']:
                for server in z['servers']:
                    print(z['name'], server['ip'], server['sqlPort'])
            return
        require(not ls.get('associatedObClusters'), '此 LogService 已关联其他数据库')
        path, body = DB, seek
    require(confirm == body['name'], '--confirm 需匹配目标名称')
    if path == DB:
        require(secret, '缺少数据库密码文件')
        body['password'] = secret
    if dedicated_site is not None:
        configure_dedicated_site(api, cfg, dedicated_site)
    print('提交', path, body['name'], '如响应中断，先查看原任务', flush=True)
    result = api.call(path, body)
    print('task', result['id'], result['status'], flush=True)
    return result['id']


def power(api, cfg, args):
    """Only change the pinned AI cluster. Never stop shared dependencies."""
    require(args.cluster_id and args.cluster_id > 0 and args.ls_id and args.ls_id > 0
            and args.timeout > 0, '需要正数 --cluster-id、--ls-id 和 --timeout')
    name = cfg['oceanseek']['name']
    require(args.confirm == name + '/' + str(args.cluster_id), '--confirm 需匹配数据库名/资源ID')

    def state():
        db = unique(api.items(DB), '目标 AI 集群', id=args.cluster_id, name=name,
                    type='PRIMARY', clusterMode='DISTRIBUTED_SHARED_STORAGE',
                    minObBuildVersion=cfg['oceanseek']['version'])
        ls = unique(api.items(LS), '关联 LogService', id=args.ls_id,
                    name=cfg['logservice']['name'], version=cfg['logservice']['version'],
                    status='RUNNING')
        unique(ls.get('associatedObClusters') or [], '关联数据库', id=args.cluster_id, name=name)
        expected = {z['ip'] for z in cfg['zones'] if z['observer']}
        actual = [srv['ip'] for zone in db['zones'] for srv in zone['servers']]
        require(expected and len(actual) == len(expected) and set(actual) == expected,
                'Observer 地址不匹配')
        return db['status']

    source, target = ('RUNNING', 'STOPPED') if args.action == 'stop' else ('STOPPED', 'RUNNING')
    current = state()
    if current != target:
        require(current == source, '当前状态 ' + current + '，请先核对任务')
        if args.action == 'stop':
            stage(api, cfg, 'verify', args.ls_id)
            require(state() == source, '提交前状态已改变')
        print(args.action, name, args.cluster_id, '响应中断请先核对任务中心', flush=True)
        job = api.call('{}/{}/{}'.format(DB, args.cluster_id, args.action), method='POST')
        print('task', job['id'], flush=True)
        task(api, job['id'], args.timeout)
        deadline = time.monotonic() + min(180, args.timeout)
        while state() != target:
            require(time.monotonic() < deadline, '任务后状态未收敛，请核对任务和节点')
            time.sleep(5)
    if target == 'RUNNING':
        stage(api, cfg, 'verify', args.ls_id)
    print(name, args.cluster_id, target, 'LogService', args.ls_id, 'RUNNING')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['plan', 'deploy', 'create-ls', 'create-db', 'task', 'verify', 'start', 'stop'])
    p.add_argument('--config', required=True, type=Path)
    p.add_argument('--password-file', required=True)
    p.add_argument('--db-password-file')
    p.add_argument('--confirm')
    p.add_argument('--timeout', type=int, default=3600, help='deploy 每个任务等待秒数')
    p.add_argument('--dedicated-site', metavar='URL',
                   help='仅限 deploy，确认允许修改此专用测试站点的整站 cgroup 版本门槛')
    p.add_argument('--task-id', type=int)
    p.add_argument('--ls-id', type=int)
    p.add_argument('--cluster-id', type=int)
    args = p.parse_args()
    require(args.dedicated_site is None or args.action == 'deploy', '--dedicated-site 仅用于 deploy')
    cfg = json.loads(args.config.read_text(encoding='utf8'))
    validate(cfg)
    api = OCP(cfg, password(args.password_file))
    info = api.call('info')
    require(info['buildVersion'] == cfg['build'] == '4.6.0-20261204123521'
            and info['edition'] == 'COMMUNITY', 'OCP 版本未适配，按控制台路径核对')
    profile = api.call('profiles/me')
    require((profile.get('username') or profile.get('name') or profile.get('userName')) == cfg['user'],
            '当前登录用户不匹配')
    if args.action in ('start', 'stop'):
        power(api, cfg, args)
    elif args.action == 'task':
        require(args.task_id, '缺少 --task-id')
        task(api, args.task_id)
    else:
        if args.action in ('create-db', 'verify'):
            require(args.ls_id, '缺少 --ls-id，请从 plan 或控制台核对实际 LogService ID')
        deploy(api, cfg, args)


if __name__ == '__main__':
    try:
        main()
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, AttributeError) as exc:
        sys.exit('请求、配置或响应异常 ({})，核对版本、权限及任务状态后再操作'.format(type(exc).__name__))
