import { readFile } from 'node:fs/promises';
import {
  applyHostsProfiles,
  createHostProfile,
  deleteHostProfile,
  flushHostsDns,
  getHostsState,
  handleHostsPermission,
  readSystemHostsSnapshot,
  setHostProfileEnabled,
  showHostsTarget,
  syncRemoteProfiles,
  updateHostProfile,
} from './service.mjs';

export const name = 'hosts';
export const description = '分组管理本机 /etc/hosts，支持远程订阅、一键切换、免密 ACL 授权与 DNS 缓存刷新';

export const toolbox = {
  version: 1,
  displayMode: 'both',
  title: 'Host 管理',
  description: '分组管理本机 /etc/hosts，支持远程订阅、一键切换与 DNS 缓存刷新',
  icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect width="16" height="6.5" x="4" y="4.5" rx="1.75"/><rect width="16" height="6.5" x="4" y="13" rx="1.75"/><line x1="7.5" x2="7.51" y1="7.75" y2="7.75"/><line x1="7.5" x2="7.51" y1="16.25" y2="16.25"/><line x1="11" x2="16.5" y1="7.75" y2="7.75"/><line x1="11" x2="16.5" y1="16.25" y2="16.25"/></svg>',
  locales: {
    en: {
      title: 'Host Manager',
      description: 'Manage local /etc/hosts profiles, remote subscriptions, quick switching, and DNS cache flush',
    },
  },
  page: {
    type: 'sandbox',
    entry: 'assets/toolbox/index.html',
    commands: [
      'state-get',
      'system-read',
      'profile-create',
      'profile-update',
      'profile-delete',
      'profile-toggle',
      'profile-sync',
      'permission-grant',
      'permission-revoke',
      'dns-flush',
    ],
  },
  order: 92,
};

function parseBooleanFlag(value, fallback = undefined) {
  if (value === undefined || value === null || value === '') return fallback;
  if (typeof value === 'boolean') return value;
  const normalized = String(value).trim().toLowerCase();
  if (['true', '1', 'yes', 'on'].includes(normalized)) return true;
  if (['false', '0', 'no', 'off'].includes(normalized)) return false;
  const error = new Error(`无效的布尔参数值：${value}，请传入 true 或 false。`);
  error.code = 'HOSTS_INVALID_BOOLEAN';
  throw error;
}

async function resolveContentInput(input) {
  if (typeof input?.file === 'string' && input.file.trim()) {
    return readFile(input.file.trim(), 'utf-8');
  }
  return input?.content;
}

export default function register(app) {
  app.command(
    'list',
    async () => getHostsState(),
    '列出所有 Host 分组、启用状态、域名冲突与系统写入权限',
  );

  app.command(
    'show [target]',
    async input => showHostsTarget(input?.target),
    '查看指定分组内容，或不传参数查看当前生效的系统 /etc/hosts',
  );

  app.command(
    'create <name>',
    async input => createHostProfile({
      name: input?.name,
      type: input?.type,
      url: input?.url,
      content: await resolveContentInput(input),
      enabled: parseBooleanFlag(input?.enabled, false),
      sync: parseBooleanFlag(input?.sync, true),
    }),
    '创建本地或远程订阅 Host 分组；支持 --content、--file、--url、--enabled=true|false',
  );

  app.command(
    'edit <target>',
    async input => updateHostProfile({
      target: input?.target,
      name: input?.name,
      type: input?.type,
      url: input?.url,
      content: await resolveContentInput(input),
      enabled: parseBooleanFlag(input?.enabled, undefined),
    }),
    '修改指定 Host 分组的名称、内容或远程 URL；支持 --name、--content、--file、--url、--enabled=true|false',
  );

  app.command(
    'delete <target>',
    async input => deleteHostProfile(input?.target),
    '删除指定 Host 分组；若已启用会自动从 /etc/hosts 移除对应规则',
  );

  app.command(
    'enable <target>',
    async input => setHostProfileEnabled(input?.target, true),
    '启用指定 Host 分组并写入 /etc/hosts',
  );

  app.command(
    'disable <target>',
    async input => setHostProfileEnabled(input?.target, false),
    '禁用指定 Host 分组并更新 /etc/hosts',
  );

  app.command(
    'toggle <target>',
    async input => setHostProfileEnabled(input?.target, undefined),
    '切换指定 Host 分组的启用状态并更新 /etc/hosts',
  );

  app.command(
    'sync [target]',
    async input => syncRemoteProfiles(input?.target),
    '拉取并同步指定或全部远程订阅 Host 分组',
  );

  app.command(
    'apply',
    async () => applyHostsProfiles(),
    '重新拼装所有已启用分组并写入 /etc/hosts',
  );

  app.command(
    'flush',
    async input => flushHostsDns({ elevated: parseBooleanFlag(input?.elevated, false) }),
    '刷新系统 DNS 缓存（可选 --elevated=true 强制重启 mDNSResponder）',
  );

  app.command(
    'permission [action]',
    async input => handleHostsPermission(input?.action ?? 'status'),
    '查看或管理 /etc/hosts 免密写入权限：status（默认）/ grant / revoke（macOS ACL）',
  );

  app.toolboxCommand('state-get', () => getHostsState());
  app.toolboxCommand('system-read', () => readSystemHostsSnapshot());
  app.toolboxCommand('profile-create', input => createHostProfile(input));
  app.toolboxCommand('profile-update', input => updateHostProfile(input));
  app.toolboxCommand('profile-delete', input => deleteHostProfile(input?.id ?? input?.target));
  app.toolboxCommand('profile-toggle', input => setHostProfileEnabled(input?.id ?? input?.target, input?.enabled));
  app.toolboxCommand('profile-sync', input => syncRemoteProfiles(input?.id ?? input?.target));
  app.toolboxCommand('permission-grant', () => handleHostsPermission('grant'));
  app.toolboxCommand('permission-revoke', () => handleHostsPermission('revoke'));
  app.toolboxCommand('dns-flush', input => flushHostsDns({ elevated: Boolean(input?.elevated) }));
}
