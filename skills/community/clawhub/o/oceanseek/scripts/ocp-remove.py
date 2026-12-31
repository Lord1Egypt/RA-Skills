#!/usr/bin/env python3
"""Interactive removal of one verified ocp-lab.sh AI cluster and its dedicated LS."""
import argparse
import fcntl
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from manual_confirm import confirm
from ocp import DB, LS, OCP, logservice_detail_path, password, require, task, unique, validate
from ocp_lab.objects import inventory
from ocp_lab.destroy import destroy


class Removal:
    def __init__(self, api, cfg, ids, timeout):
        self.api, self.cfg, self.ids, self.timeout = api, cfg, ids, timeout
        self.ai, self.ls = ids['cluster_id'], ids['logservice_id']
        self.meta = ids['metadb_id']
        require(all(type(x) is int and x > 0 for x in (self.ai, self.ls, self.meta, ids['storage_id']))
                and self.ai != self.meta, '资源 ID 无效或与 MetaDB 冲突')
        self.db_name, self.ls_name = cfg['oceanseek']['name'], cfg['logservice']['name']
        self.identity = dict(site=cfg['url'], ids=ids, db=self.db_name, ls=self.ls_name,
                             paths=[cfg[k]['object_path'] for k in ('oceanseek', 'logservice')])
        self.record = Path('removal.json')
        self.state = dict(identity=self.identity, tasks={}, objects={})
        if self.record.exists():
            require(not self.record.is_symlink() and self.record.owner() == Path.cwd().owner()
                    and not self.record.stat().st_mode & 0o077, '卸载记录权限不安全')
            self.state = json.loads(self.record.read_text())
            require(self.state['identity'] == self.identity, '卸载记录与当前实例不符')
        require(not self.state.get('pending'), '存在结果未知的写请求，先核对任务中心，禁止重发')

    def save(self):
        temp = self.record.with_suffix('.tmp')
        with temp.open('x') as stream:
            json.dump(self.state, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(self.record)

    def check_nodes(self, resource, kind, status):
        expected = self.ids['host_ids_by_zone']
        zones = [z for z in self.cfg['zones'] if kind == 'logservice' or z['observer']]
        require(len(resource['zones']) == len(zones), 'Zone 数量异常')
        for zone in zones:
            servers = unique(resource['zones'], 'Zone', name=zone['name'])['servers']
            require(len(servers) == 1, '节点数量异常')
            unique(servers, '节点', hostId=expected[zone['name']], ip=zone['ip'])
        require(resource['status'] == status, '资源状态不是 ' + status)

    def expected_ls_status(self, requested):
        # After the AI cluster is gone, this OCP build reports the dedicated LS
        # as DEPRECATED even while every original node remains RUNNING.
        if requested != 'RUNNING' or 'delete-ai' not in self.state.get('tasks', {}):
            return requested
        current = unique(self.api.items(LS), '原 LS', id=self.ls).get('status')
        if current == 'RUNNING':
            return requested
        detail = self.api.call(LS + '/' + str(self.ls))
        listed = unique(self.api.items(LS), '原 LS', id=self.ls)
        require(detail.get('status') == listed.get('status'), 'LS 详情与列表状态不一致')
        servers = [server for zone in detail.get('zones') or []
                   for server in zone.get('servers') or []]
        expected = self.ids['host_ids_by_zone']
        require(detail.get('status') == 'DEPRECATED' and len(servers) == len(expected)
                and {server.get('hostId') for server in servers} == set(expected.values())
                and all(server.get('status') == 'RUNNING' for server in servers),
                'AI 已删除后 LS 不是可继续处理的 DEPRECATED 状态')
        return 'DEPRECATED'

    def inspect(self, ai_status, ls_status):
        # This tool is intentionally restricted to the four-host lab, not a shared site.
        clusters = self.api.items(DB)
        logs = self.api.items(LS)
        unique(clusters, '原 MetaDB', id=self.meta, name='ocpfinal', status='RUNNING')
        require(len(clusters) == (2 if ai_status else 1) and len(logs) == (1 if ls_status else 0),
                '站点上存在其他集群或资源尚未移除')
        store = unique(self.api.items('integration/objectStorage'), '原对象存储',
                       id=self.ids['storage_id'], objectStorageType='S3', **self.cfg['storage'])
        if ai_status:
            db = unique(clusters, '原 AI', id=self.ai, name=self.db_name, type='PRIMARY',
                        clusterMode='DISTRIBUTED_SHARED_STORAGE',
                        minObBuildVersion=self.cfg['oceanseek']['version'])
            self.check_nodes(db, 'oceanseek', ai_status)
            require(db['attributes']['ObjectStorageRef']['path'] == self.cfg['oceanseek']['object_path'],
                    'AI 对象目录不符')
            unique(store['credentialUsages'], 'AI 存储绑定', resourceId=self.ai,
                   resourceName=self.db_name, resourceType='SHARED_STORAGE_CLUSTER')
        else:
            require(all(r['id'] != self.ai and r['name'] != self.db_name for r in clusters),
                    'AI 仍存在或已同名重建')
        if ls_status:
            ls = unique(logs, '原 LS', id=self.ls, name=self.ls_name,
                        version=self.cfg['logservice']['version'])
            self.check_nodes(ls, 'logservice', ls_status)
            detail = self.api.call(LS + '/' + str(self.ls))
            require(all(detail[k] == ls[k] for k in ('id', 'name', 'version', 'status')),
                    'LS 详情与列表不一致')
            require(logservice_detail_path(detail, self.ls) == self.cfg['logservice']['object_path'],
                    'LS 对象目录不符')
            unique(store['credentialUsages'], 'LS 存储绑定', resourceId=self.ls,
                   resourceName=self.ls_name, resourceType='LOG_SERVICE_CLUSTER')
            # OCP omits empty associations in list rows. Only an explicit empty
            # array on the original detail, with no conflicting list row, is safe.
            refs = detail.get('associatedObClusters')
            require(isinstance(refs, list) and ls.get('associatedObClusters', refs) == refs,
                    'LS 关联缺失或与列表不一致')
            if ai_status:
                require(len(refs) == 1, 'LS 关联缺失或被共享')
                unique(refs, 'LS 关联 AI', id=self.ai, name=self.db_name)
            else:
                require(refs == [] and not any(x.get('type') == 'cluster'
                                               for row in (ls, detail)
                                               for x in row.get('relatedResourceList') or []),
                        'LS 关联未明确清空，保留 LS')
        print('AI', self.db_name, self.ai, ai_status or 'ABSENT',
              'LS', self.ls_name, self.ls, ls_status or 'ABSENT',
              'MetaDB', self.meta, 'RUNNING', 'storage', store['id'], flush=True)

    def submit(self, key, path, method, body=None):
        require(key not in self.state['tasks'], '不能重复提交 ' + key)
        self.state['pending'] = key
        self.save()
        job = self.api.call(path, body, method=method)
        number = job['id']
        require(type(number) is int and number > 0 and number not in self.state['tasks'].values(),
                '任务 ID 异常')
        print(key, 'task', number, flush=True)
        self.state['tasks'][key] = number
        del self.state['pending']
        self.save()
        self.wait(key)

    def wait(self, key):
        require(key in self.state['tasks'], '缺少已提交的任务 ' + key)
        task(self.api, self.state['tasks'][key], self.timeout)

    def verify_objects(self, kind):
        require(inventory(self.cfg, kind) == self.state['objects'][kind],
                '原对象清单或抽样回读不一致，停止后续操作')

    def remove_ai(self):
        if 'delete-ai' in self.state['tasks']:
            self.wait('delete-ai')
        else:
            self.inspect('STOPPED', 'RUNNING')
            print('保留对象目录', *self.identity['paths'], flush=True)
            confirm('AI/{}/{}/{}'.format(socket.gethostname(), self.db_name, self.ai),
                    '删除已停止的 AI 集群及本地数据，保留专用 LS 和 MetaDB')
            self.state['objects']['oceanseek'] = inventory(self.cfg, 'oceanseek')
            inventory(self.cfg, 'logservice')
            self.inspect('STOPPED', 'RUNNING')
            self.submit('delete-ai', DB + '/' + str(self.ai), 'DELETE')
        self.verify_objects('oceanseek')
        inventory(self.cfg, 'logservice')
        print('PASS AI removed, LS retained')

    def remove_ls(self):
        self.wait('delete-ai')
        self.verify_objects('oceanseek')
        if 'delete-ls' not in self.state['tasks']:
            stopped = 'stop-ls' in self.state['tasks']
            if stopped:
                self.wait('stop-ls')
            status = 'STOPPED' if stopped else self.expected_ls_status('RUNNING')
            inventory(self.cfg, 'logservice')
            self.inspect(None, status)
            print('保留对象目录', *self.identity['paths'], flush=True)
            confirm('LS/{}/{}/{}'.format(socket.gethostname(), self.ls_name, self.ls),
                    '停止并删除已无关联的专用 LS 和本地日志，保留 MetaDB')
            path = LS + '/' + str(self.ls)
            self.inspect(None, status)
            if not stopped and status != 'DEPRECATED':
                self.submit('stop-ls', path + '/stop', 'POST')
                self.inspect(None, 'STOPPED')
            self.state['objects']['logservice'] = inventory(self.cfg, 'logservice')
            self.inspect(None, 'STOPPED' if stopped or status != 'DEPRECATED' else 'DEPRECATED')
            self.submit('delete-ls', path, 'DELETE', {'force': False})
        self.verify()

    def verify(self):
        for key in ('delete-ai', 'delete-ls'):
            self.wait(key)
        if 'stop-ls' in self.state['tasks']:
            self.wait('stop-ls')
        self.inspect(None, None)
        for kind in ('oceanseek', 'logservice'):
            self.verify_objects(kind)
        print('PASS AI and LS removed, MetaDB and object storage retained')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('action', choices=('plan', 'delete-ai', 'delete-ls', 'verify',
                                           'plan-destroy', 'destroy'))
    parser.add_argument('--delete-object-storage', type=int, metavar='STORAGE_ID')
    parser.add_argument('--timeout', type=int, default=1800)
    args = parser.parse_args()
    require((args.action == 'destroy') == (args.delete_object_storage is not None),
            '仅 destroy 需要 --delete-object-storage 和原存储 ID')
    require(args.timeout > 0, '需要正数超时')
    os.umask(0o077)
    root = Path.home() / 'ocp-test'
    require(root.resolve() == root and root.stat().st_uid == os.getuid()
            and not root.stat().st_mode & 0o077, '请在本机原部署账号下执行')
    os.chdir(str(root))
    with open('.removal.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cfg = json.loads(Path('instance/config.json').read_text())
        ids = json.loads(Path('verified.json').read_text())
        validate(cfg)
        require(cfg['url'] == 'http://127.0.0.1:8080' and cfg['user'] == 'admin'
                and cfg['oceanseek']['name'] == 'finalseek20' and cfg['logservice']['name'] == 'finalls20',
                '仅支持 ocp-lab.sh 创建的专用站点')
        api = OCP(cfg, password('instance/ocp.pw'))
        info = api.call('info')
        require(info['buildVersion'] == cfg['build'] == '4.6.0-20261204123521'
                and info['edition'] == 'COMMUNITY', '站点版本不匹配')
        profile = api.call('profiles/me')
        require((profile.get('username') or profile.get('name') or profile.get('userName')) == cfg['user'],
                '站点账号不匹配')
        remove = Removal(api, cfg, ids, args.timeout)
        if args.action == 'plan-destroy':
            destroy(remove, ids['storage_id'], plan=True)
        elif args.action == 'destroy':
            destroy(remove, args.delete_object_storage)
        elif args.action == 'plan':
            remove.inspect('RUNNING', 'RUNNING')
            print('Object paths to retain', *remove.identity['paths'])
            for kind in ('oceanseek', 'logservice'):
                inventory(cfg, kind)
        elif args.action == 'delete-ai':
            remove.remove_ai()
        elif args.action == 'delete-ls':
            remove.remove_ls()
        else:
            remove.verify()


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, AttributeError, TypeError, http.client.HTTPException,
            subprocess.SubprocessError) as exc:
        sys.exit('核验或请求失败 ({})，检查原任务和 removal.json，不要重复提交'.format(type(exc).__name__))
