(async () => {
  const bridge = window.mearl;
  const $ = id => document.getElementById(id);

  const copy = {
    zh: {
      heading: 'Host 管理',
      flushDns: '刷 DNS',
      newProfile: '新建分组',
      systemHosts: '系统 Hosts',
      readonly: '只读',
      profilesHeading: '分组',
      syncAll: '全部同步',
      emptyHint: '暂无分组，点右上角 + 新建',
      selectPrompt: '选择一个分组开始编辑，或查看当前系统 Hosts',
      copy: '复制',
      refresh: '刷新',
      typeLocal: '本地',
      typeRemote: '远程',
      syncNow: '同步',
      cancel: '取消',
      confirm: '确定',
      save: '保存',
      saveAndApply: '保存并应用',
      searchPlaceholder: '搜索…',
      namePlaceholder: '输入分组名称，例如：预发环境',
      contentPlaceholder: '# 支持标准 IP 映射、host:// 目标域名自动解析，以及 macOS 单域名 DNS：\n127.0.0.1 local.example.com\napi.example.com host://edge-us.ingress.example.net\n@resolver staging.example.com 1.1.1.1 8.8.8.8 timeout=4',
      summary: '{active}/{total}',
      entryCount: '{count} 条',
      aliasCount: '{count} 条 host://',
      resolverCount: '{count} 条 resolver',
      unresolvedWarn: '（{count} 条 host:// 解析失败）',
      skippedManualWarn: '（跳过 {count} 个手工 /etc/resolver 文件）',
      remoteTag: '远程',
      localTag: '本地',
      permGranted: '已免密',
      permDirect: '可直接写入',
      permGrant: '免密授权',
      permGrantTitle: '点击授予当前用户 /etc/hosts 写权限（macOS ACL），后续切换免输密码',
      permRevokeTitle: '已授予免密写入权限，点击可撤销 ACL 授权',
      conflictTitle: '检测到 {count} 个域名在多个已启用分组中存在冲突（靠前规则生效）',
      conflictEffective: '生效：{ip}（{profile}）',
      syncedAt: '同步于 {time}',
      syncError: '同步失败：{error}',
      saveHint: 'Cmd/Ctrl + S 保存',
      systemMeta: '{path} · {count} 条有效映射',
      msgSaved: '分组已保存',
      msgSavedApplied: '分组已保存并写入系统 Hosts',
      msgCreated: '已创建分组「{name}」',
      msgDeleted: '已删除分组「{name}」',
      msgEnabled: '已启用「{name}」并更新系统 Hosts',
      msgDisabled: '已禁用「{name}」并更新系统 Hosts',
      msgSynced: '远程订阅已同步（{count} 条规则）',
      msgSyncedAll: '已同步 {ok}/{total} 个远程订阅',
      msgFlushed: '已刷新系统 DNS 缓存',
      msgCopied: '已复制系统 Hosts 内容',
      msgPermGranted: '已开启免密写入授权（macOS ACL）',
      msgPermRevoked: '已撤销免密写入授权',
      errNameRequired: '请输入分组名称',
      errUrlRequired: '请输入有效的 http(s) 订阅链接',
      confirmDelete: '确定删除分组「{name}」吗？',
      confirmRevoke: '确定撤销 /etc/hosts 的免密 ACL 写入权限吗？撤销后修改需输入系统密码。',
    },
    en: {
      heading: 'Host Manager',
      flushDns: 'Flush DNS',
      newProfile: 'New profile',
      systemHosts: 'System Hosts',
      readonly: 'Read-only',
      profilesHeading: 'Profiles',
      syncAll: 'Sync all',
      emptyHint: 'No profiles yet. Click + to add one.',
      selectPrompt: 'Select a profile to edit, or inspect the active system hosts file',
      copy: 'Copy',
      refresh: 'Refresh',
      typeLocal: 'Local',
      typeRemote: 'Remote',
      syncNow: 'Sync',
      cancel: 'Cancel',
      confirm: 'Confirm',
      save: 'Save',
      saveAndApply: 'Save & Apply',
      searchPlaceholder: 'Search…',
      namePlaceholder: 'Profile name, e.g. Staging',
      contentPlaceholder: '# Supports IP mappings, host:// target resolution, and macOS /etc/resolver:\n127.0.0.1 local.example.com\napi.example.com host://edge-us.ingress.example.net\n@resolver staging.example.com 1.1.1.1 8.8.8.8 timeout=4',
      summary: '{active}/{total}',
      entryCount: '{count} rules',
      aliasCount: '{count} host://',
      resolverCount: '{count} resolver',
      unresolvedWarn: ' ({count} host:// unresolved)',
      skippedManualWarn: ' (skipped {count} manual /etc/resolver)',
      remoteTag: 'Remote',
      localTag: 'Local',
      permGranted: 'ACL ready',
      permDirect: 'Writable',
      permGrant: 'Grant ACL',
      permGrantTitle: 'Grant current user macOS ACL write permission to /etc/hosts so toggles need no password',
      permRevokeTitle: 'Passwordless ACL write permission is active. Click to revoke.',
      conflictTitle: '{count} domain conflict(s) across active profiles (first match wins)',
      conflictEffective: 'Active: {ip} ({profile})',
      syncedAt: 'Synced {time}',
      syncError: 'Sync failed: {error}',
      saveHint: 'Cmd/Ctrl + S to save',
      systemMeta: '{path} · {count} active entries',
      msgSaved: 'Profile saved',
      msgSavedApplied: 'Profile saved and applied to system hosts',
      msgCreated: 'Created profile "{name}"',
      msgDeleted: 'Deleted profile "{name}"',
      msgEnabled: 'Enabled "{name}" and updated system hosts',
      msgDisabled: 'Disabled "{name}" and updated system hosts',
      msgSynced: 'Remote profile synced ({count} rules)',
      msgSyncedAll: 'Synced {ok}/{total} remote profiles',
      msgFlushed: 'Flushed system DNS cache',
      msgCopied: 'Copied system hosts content',
      msgPermGranted: 'Passwordless macOS ACL permission granted',
      msgPermRevoked: 'Passwordless macOS ACL permission revoked',
      errNameRequired: 'Please enter a profile name',
      errUrlRequired: 'Please enter a valid http(s) URL',
      confirmDelete: 'Delete profile "{name}"?',
      confirmRevoke: 'Revoke passwordless ACL write access to /etc/hosts?',
    },
  };

  let lang = 'zh';
  let state = { profiles: [], conflicts: [], permission: null, activeCount: 0, activeEntriesCount: 0, hostsPath: '/etc/hosts' };
  let selection = { kind: 'none', id: null };
  let systemSnapshot = null;
  let dirty = false;
  let busy = false;
  let searchQuery = '';

  const t = (key, vars = {}) => (copy[lang][key] || key).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? '');

  function showFeedback(text, tone = 'info') {
    const type = tone === 'error' ? 'error' : tone === 'success' ? 'success' : 'info';
    void bridge?.invoke?.('host.toast', { message: text, type }).catch?.(() => {});
  }

  function showError(error) {
    const message = error?.message || String(error);
    showFeedback(message, 'error');
  }

  function setBusy(value) {
    busy = value;
    $('app').setAttribute('aria-busy', String(value));
    for (const id of ['permission-btn', 'flush-btn', 'new-btn', 'sync-all-btn', 'save-btn', 'delete-btn', 'sync-one-btn', 'refresh-system-btn']) {
      const el = $(id);
      if (el) el.disabled = value;
    }
    document.querySelectorAll('#profile-list input[type="checkbox"]').forEach(cb => {
      cb.disabled = value;
    });
  }

  let pendingConfirm = null;
  function confirmAction(message) {
    const dialog = $('confirm-dialog');
    $('confirm-message').textContent = message;
    return new Promise(resolve => {
      pendingConfirm = resolve;
      if (typeof dialog.showModal === 'function') {
        dialog.showModal();
      } else {
        dialog.setAttribute('open', '');
      }
      $('confirm-ok').focus();
    });
  }
  function closeConfirm(accepted) {
    const dialog = $('confirm-dialog');
    if (typeof dialog.close === 'function') {
      if (dialog.open) dialog.close();
    } else {
      dialog.removeAttribute('open');
    }
    const resolve = pendingConfirm;
    pendingConfirm = null;
    if (resolve) resolve(Boolean(accepted));
  }

  function formatTime(iso) {
    if (!iso) return '';
    try {
      const date = new Date(iso);
      return date.toLocaleTimeString(lang === 'en' ? 'en-US' : 'zh-CN', { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  }

  function setView(view) {
    $('app').dataset.view = view;
  }

  function updateGutter(textareaId, gutterId) {
    const textarea = $(textareaId);
    const gutter = $(gutterId);
    if (!textarea || !gutter) return;
    const count = Math.max(1, textarea.value.split('\n').length);
    const numbers = [];
    for (let i = 1; i <= count; i += 1) numbers.push(String(i));
    gutter.textContent = numbers.join('\n');
    gutter.scrollTop = textarea.scrollTop;
  }

  function insertSnippet(snippet) {
    const textarea = $('editor-content');
    const current = textarea.value;
    const prefix = current && !current.endsWith('\n') ? '\n' : '';
    textarea.value = `${current}${prefix}${snippet}\n`;
    textarea.focus();
    textarea.selectionStart = textarea.selectionEnd = textarea.value.length;
    dirty = true;
    $('dirty-dot').hidden = false;
    updateGutter('editor-content', 'editor-gutter');
  }

  function applyStaticCopy() {
    document.documentElement.lang = lang === 'en' ? 'en' : 'zh-CN';
    document.querySelectorAll('[data-i18n]').forEach(el => {
      el.textContent = t(el.dataset.i18n);
    });
    $('search-input').placeholder = t('searchPlaceholder');
    $('editor-name').placeholder = t('namePlaceholder');
    $('editor-content').placeholder = t('contentPlaceholder');
    $('editor-hint').textContent = t('saveHint');
  }

  function renderHeader() {
    $('summary-badge').textContent = state.profiles.length > 0
      ? t('summary', { active: state.activeCount ?? 0, total: state.profiles.length })
      : '';
    $('new-btn').title = t('newProfile');
    $('new-btn').setAttribute('aria-label', t('newProfile'));
    const perm = state.permission;
    const btn = $('permission-btn');
    if (!perm) {
      btn.hidden = true;
      return;
    }
    btn.hidden = false;
    btn.className = 'footer-status-btn';
    if (perm.hasAcl) {
      btn.classList.add('is-granted');
      $('permission-label').textContent = t('permGranted');
      btn.title = t('permRevokeTitle');
      btn.disabled = busy;
    } else if (perm.writable) {
      btn.classList.add('is-granted');
      $('permission-label').textContent = t('permDirect');
      btn.title = perm.hostsPath;
      btn.disabled = true;
    } else if (perm.canGrantAcl) {
      btn.classList.add('is-elevated');
      $('permission-label').textContent = t('permGrant');
      btn.title = t('permGrantTitle');
      btn.disabled = busy;
    } else {
      btn.classList.add('is-elevated');
      $('permission-label').textContent = perm.hostsPath;
      btn.disabled = true;
    }
  }

  function renderConflicts() {
    const conflicts = state.conflicts ?? [];
    const banner = $('conflict-banner');
    if (conflicts.length === 0) {
      banner.hidden = true;
      return;
    }
    banner.hidden = false;
    $('conflict-text').textContent = t('conflictTitle', { count: conflicts.length });
    const list = $('conflict-list');
    list.replaceChildren();
    for (const conflict of conflicts) {
      const li = document.createElement('li');
      const domain = document.createElement('span');
      domain.className = 'conflict-domain';
      domain.textContent = conflict.domain;
      const detail = document.createElement('span');
      detail.className = 'conflict-detail';
      detail.textContent = t('conflictEffective', {
        ip: conflict.effectiveIp,
        profile: conflict.effectiveProfile,
      });
      li.append(domain, detail);
      list.append(li);
    }
  }

  function renderSidebar() {
    $('system-item').classList.toggle('is-selected', selection.kind === 'system');

    const hasRemote = state.profiles.some(p => p.type === 'remote');
    $('sync-all-btn').hidden = !hasRemote;

    const query = searchQuery.trim().toLowerCase();
    const filtered = state.profiles.filter(profile => {
      if (!query) return true;
      return profile.name.toLowerCase().includes(query)
        || (profile.content || '').toLowerCase().includes(query)
        || (profile.url || '').toLowerCase().includes(query);
    });

    const listEl = $('profile-list');
    listEl.replaceChildren();
    $('empty-list').hidden = state.profiles.length > 0;

    for (const profile of filtered) {
      const row = document.createElement('div');
      row.className = 'list-item';
      row.setAttribute('role', 'listitem');
      if (profile.enabled) row.classList.add('is-active');
      if (selection.kind === 'profile' && selection.id === profile.id) {
        row.classList.add('is-selected');
      }

      const main = document.createElement('div');
      main.className = 'item-main';
      main.tabIndex = 0;
      main.title = `${profile.name} (${t('entryCount', { count: profile.entryCount ?? 0 })})`;
      main.addEventListener('click', () => selectProfile(profile.id));
      main.addEventListener('keydown', event => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          selectProfile(profile.id);
        }
      });

      const activeDot = document.createElement('span');
      activeDot.className = 'active-dot';
      activeDot.setAttribute('aria-hidden', 'true');
      const nameSpan = document.createElement('span');
      nameSpan.className = 'item-name';
      nameSpan.textContent = profile.name;
      main.append(activeDot, nameSpan);

      if (profile.type === 'remote') {
        const remoteSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        remoteSvg.setAttribute('class', 'remote-icon');
        remoteSvg.setAttribute('viewBox', '0 0 24 24');
        remoteSvg.setAttribute('aria-hidden', 'true');
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', 'M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z');
        remoteSvg.append(path);
        main.append(remoteSvg);
      }

      const toggleLabel = document.createElement('label');
      toggleLabel.className = 'switch-wrap';
      toggleLabel.addEventListener('click', event => event.stopPropagation());
      const checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.role = 'switch';
      checkbox.checked = Boolean(profile.enabled);
      checkbox.disabled = busy;
      checkbox.setAttribute('aria-label', profile.name);
      checkbox.addEventListener('change', () => handleToggle(profile, checkbox.checked, checkbox));
      const track = document.createElement('span');
      track.className = 'switch-track';
      track.setAttribute('aria-hidden', 'true');
      toggleLabel.append(checkbox, track);

      row.append(main, toggleLabel);
      listEl.append(row);
    }
  }

  function currentEditorType() {
    return document.querySelector('input[name="profile-type"]:checked')?.value || 'local';
  }

  function updateEditorTypeVisibility() {
    const isRemote = currentEditorType() === 'remote';
    $('remote-bar').hidden = !isRemote;
    $('sync-one-btn').hidden = !isRemote || selection.kind === 'create';
  }

  function renderDetail() {
    $('detail-empty').hidden = selection.kind !== 'none';
    $('system-view').hidden = selection.kind !== 'system';
    $('editor-form').hidden = selection.kind !== 'profile' && selection.kind !== 'create';

    if (selection.kind === 'system') {
      $('system-content').value = systemSnapshot?.content ?? '';
      updateGutter('system-content', 'system-gutter');
      $('system-detail-meta').textContent = t('systemMeta', {
        path: systemSnapshot?.hostsPath || state.hostsPath || '/etc/hosts',
        count: systemSnapshot?.entryCount ?? 0,
      });
      return;
    }

    if (selection.kind === 'create') {
      $('editor-switch-wrap').hidden = false;
      $('delete-btn').hidden = true;
      $('cancel-create-btn').hidden = false;
      $('save-btn').textContent = t('save');
      $('editor-meta').replaceChildren();
      updateEditorTypeVisibility();
      updateGutter('editor-content', 'editor-gutter');
      $('dirty-dot').hidden = !dirty;
      return;
    }

    if (selection.kind === 'profile') {
      const profile = state.profiles.find(item => item.id === selection.id);
      if (!profile) {
        selection = { kind: 'none', id: null };
        renderDetail();
        return;
      }
      $('editor-switch-wrap').hidden = false;
      $('delete-btn').hidden = false;
      $('cancel-create-btn').hidden = true;
      $('save-btn').textContent = profile.enabled ? t('saveAndApply') : t('save');
      const metaEl = $('editor-meta');
      metaEl.replaceChildren();
      const addChip = (text, tone = '') => {
        const chip = document.createElement('span');
        chip.className = `meta-chip${tone ? ` is-${tone}` : ''}`;
        chip.textContent = text;
        metaEl.append(chip);
      };
      addChip(t('entryCount', { count: profile.entryCount ?? 0 }));
      if (profile.aliasCount > 0) addChip(t('aliasCount', { count: profile.aliasCount }), 'accent');
      if (profile.resolverCount > 0) addChip(t('resolverCount', { count: profile.resolverCount }), 'accent');
      if (profile.type === 'remote') {
        if (profile.lastSyncError) addChip(t('syncError', { error: profile.lastSyncError }), 'error');
        else if (profile.lastSyncedAt) addChip(t('syncedAt', { time: formatTime(profile.lastSyncedAt) }));
      }
      updateEditorTypeVisibility();
      updateGutter('editor-content', 'editor-gutter');
      $('dirty-dot').hidden = !dirty;
    }
  }

  function populateEditorFromProfile(profile) {
    $('editor-name').value = profile.name || '';
    $('editor-enabled').checked = Boolean(profile.enabled);
    document.querySelector(`input[name="profile-type"][value="${profile.type === 'remote' ? 'remote' : 'local'}"]`).checked = true;
    $('editor-url').value = profile.url || '';
    $('editor-content').value = profile.content || '';
    dirty = false;
  }

  function selectProfile(id) {
    const profile = state.profiles.find(item => item.id === id);
    if (!profile) return;
    selection = { kind: 'profile', id: profile.id };
    populateEditorFromProfile(profile);
    setView('detail');
    renderSidebar();
    renderDetail();
  }

  function startCreate() {
    selection = { kind: 'create', id: null };
    $('editor-name').value = '';
    $('editor-enabled').checked = true;
    document.querySelector('input[name="profile-type"][value="local"]').checked = true;
    $('editor-url').value = '';
    $('editor-content').value = '';
    dirty = false;
    setView('detail');
    renderSidebar();
    renderDetail();
    $('editor-name').focus();
  }

  async function selectSystem() {
    selection = { kind: 'system', id: null };
    setView('detail');
    renderSidebar();
    renderDetail();
    await loadSystemHosts();
  }

  async function loadSystemHosts() {
    try {
      systemSnapshot = await bridge.invoke('system-read', {});
      renderDetail();
    } catch (error) {
      showError(error);
    }
  }

  async function refreshState() {
    state = await bridge.invoke('state-get', {});
    renderHeader();
    renderConflicts();
    renderSidebar();
    renderDetail();
  }

  function formatApplyWarnings(result) {
    let suffix = '';
    if (result?.unresolvedAliases?.length > 0) {
      suffix += t('unresolvedWarn', { count: result.unresolvedAliases.length });
    }
    if (result?.resolvers?.skippedManual?.length > 0) {
      suffix += t('skippedManualWarn', { count: result.resolvers.skippedManual.length });
    }
    return suffix;
  }

  async function handleToggle(profile, nextEnabled, checkbox) {
    if (busy) return;
    setBusy(true);
    try {
      const result = await bridge.invoke('profile-toggle', { id: profile.id, enabled: nextEnabled });
      state = result.state;
      if (selection.kind === 'profile' && selection.id === profile.id) {
        $('editor-enabled').checked = Boolean(result.profile.enabled);
      }
      showFeedback(t(nextEnabled ? 'msgEnabled' : 'msgDisabled', { name: profile.name }) + formatApplyWarnings(result), 'success');
      renderHeader();
      renderConflicts();
      renderSidebar();
      renderDetail();
    } catch (error) {
      if (checkbox) checkbox.checked = !nextEnabled;
      showError(error);
    } finally {
      setBusy(false);
      renderHeader();
      renderSidebar();
    }
  }

  async function handleSave(event) {
    if (event) event.preventDefault();
    if (busy) return;

    const name = $('editor-name').value.trim();
    const type = currentEditorType();
    const url = $('editor-url').value.trim();
    const content = $('editor-content').value;
    const enabled = $('editor-enabled').checked;

    if (!name) {
      showFeedback(t('errNameRequired'), 'error');
      $('editor-name').focus();
      return;
    }
    if (type === 'remote' && !/^https?:\/\//i.test(url)) {
      showFeedback(t('errUrlRequired'), 'error');
      $('editor-url').focus();
      return;
    }

    setBusy(true);
    try {
      if (selection.kind === 'create') {
        const result = await bridge.invoke('profile-create', { name, type, url, content, enabled });
        state = result.state;
        selection = { kind: 'profile', id: result.profile.id };
        populateEditorFromProfile(result.profile);
        showFeedback(t('msgCreated', { name: result.profile.name }) + formatApplyWarnings(result), 'success');
      } else if (selection.kind === 'profile') {
        const result = await bridge.invoke('profile-update', {
          id: selection.id,
          name,
          type,
          url,
          content,
          enabled,
        });
        state = result.state;
        populateEditorFromProfile(result.profile);
        showFeedback(t(result.applied ? 'msgSavedApplied' : 'msgSaved') + formatApplyWarnings(result), 'success');
      }
      renderHeader();
      renderConflicts();
      renderSidebar();
      renderDetail();
    } catch (error) {
      showError(error);
    } finally {
      setBusy(false);
      renderHeader();
      renderSidebar();
    }
  }

  async function handleDelete() {
    if (busy || selection.kind !== 'profile') return;
    const profile = state.profiles.find(item => item.id === selection.id);
    if (!profile) return;
    if (!(await confirmAction(t('confirmDelete', { name: profile.name })))) return;

    setBusy(true);
    try {
      const result = await bridge.invoke('profile-delete', { id: profile.id });
      state = result.state;
      selection = state.profiles[0] ? { kind: 'profile', id: state.profiles[0].id } : { kind: 'none', id: null };
      if (selection.kind === 'profile') {
        populateEditorFromProfile(state.profiles[0]);
      } else {
        setView('list');
      }
      showFeedback(t('msgDeleted', { name: profile.name }), 'success');
      renderHeader();
      renderConflicts();
      renderSidebar();
      renderDetail();
    } catch (error) {
      showError(error);
    } finally {
      setBusy(false);
      renderHeader();
      renderSidebar();
    }
  }

  async function handleSync(targetId = null) {
    if (busy) return;
    setBusy(true);
    try {
      const result = await bridge.invoke('profile-sync', targetId ? { id: targetId } : {});
      state = result.state;
      if (targetId && selection.kind === 'profile' && selection.id === targetId) {
        const updated = state.profiles.find(item => item.id === targetId);
        if (updated) populateEditorFromProfile(updated);
        const item = result.synced[0];
        showFeedback(t('msgSynced', { count: item?.entryCount ?? 0 }) + formatApplyWarnings(result), 'success');
      } else {
        if (selection.kind === 'profile' && !dirty) {
          const updated = state.profiles.find(item => item.id === selection.id);
          if (updated && updated.type === 'remote') populateEditorFromProfile(updated);
        }
        const ok = result.synced.filter(item => item.ok).length;
        showFeedback(t('msgSyncedAll', { ok, total: result.synced.length }) + formatApplyWarnings(result), 'success');
      }
      renderHeader();
      renderConflicts();
      renderSidebar();
      renderDetail();
    } catch (error) {
      showError(error);
    } finally {
      setBusy(false);
      renderHeader();
      renderSidebar();
    }
  }

  async function handlePermissionClick() {
    if (busy || !state.permission?.canGrantAcl) return;
    const isRevoke = Boolean(state.permission.hasAcl);
    if (isRevoke && !(await confirmAction(t('confirmRevoke')))) return;

    setBusy(true);
    try {
      await bridge.invoke(isRevoke ? 'permission-revoke' : 'permission-grant', {});
      await refreshState();
      showFeedback(t(isRevoke ? 'msgPermRevoked' : 'msgPermGranted'), 'success');
    } catch (error) {
      showError(error);
    } finally {
      setBusy(false);
      renderHeader();
      renderSidebar();
    }
  }

  async function handleFlushDns() {
    if (busy) return;
    setBusy(true);
    try {
      await bridge.invoke('dns-flush', {});
      showFeedback(t('msgFlushed'), 'success');
    } catch (error) {
      showError(error);
    } finally {
      setBusy(false);
      renderHeader();
      renderSidebar();
    }
  }

  $('new-btn').addEventListener('click', startCreate);
  $('system-item').addEventListener('click', selectSystem);
  $('refresh-system-btn').addEventListener('click', loadSystemHosts);
  $('copy-system-btn').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText($('system-content').value);
      showFeedback(t('msgCopied'), 'success');
    } catch {
      $('system-content').select();
      document.execCommand('copy');
      showFeedback(t('msgCopied'), 'success');
    }
  });
  $('insert-host-btn').addEventListener('click', () => {
    insertSnippet('example.com host://target.example.com');
  });
  $('insert-resolver-btn').addEventListener('click', () => {
    insertSnippet('@resolver example.com 1.1.1.1 8.8.8.8 timeout=4');
  });
  $('editor-content').addEventListener('scroll', () => {
    $('editor-gutter').scrollTop = $('editor-content').scrollTop;
  });
  $('system-content').addEventListener('scroll', () => {
    $('system-gutter').scrollTop = $('system-content').scrollTop;
  });
  $('permission-btn').addEventListener('click', handlePermissionClick);
  $('flush-btn').addEventListener('click', handleFlushDns);
  $('sync-all-btn').addEventListener('click', () => handleSync(null));
  $('sync-one-btn').addEventListener('click', () => {
    if (selection.kind === 'profile') handleSync(selection.id);
  });
  $('editor-form').addEventListener('submit', handleSave);
  $('delete-btn').addEventListener('click', handleDelete);
  $('cancel-create-btn').addEventListener('click', () => {
    selection = { kind: 'none', id: null };
    setView('list');
    renderSidebar();
    renderDetail();
  });
  $('confirm-ok').addEventListener('click', () => closeConfirm(true));
  $('confirm-cancel').addEventListener('click', () => closeConfirm(false));
  $('confirm-dialog').addEventListener('cancel', event => {
    event.preventDefault();
    closeConfirm(false);
  });
  $('conflict-toggle').addEventListener('click', () => {
    const expanded = $('conflict-toggle').getAttribute('aria-expanded') === 'true';
    $('conflict-toggle').setAttribute('aria-expanded', String(!expanded));
    $('conflict-list').hidden = expanded;
  });
  $('search-input').addEventListener('input', event => {
    searchQuery = event.currentTarget.value;
    renderSidebar();
  });
  document.querySelectorAll('[data-action="back"]').forEach(btn => {
    btn.addEventListener('click', () => setView('list'));
  });
  document.querySelectorAll('input[name="profile-type"]').forEach(radio => {
    radio.addEventListener('change', () => {
      dirty = true;
      updateEditorTypeVisibility();
      $('dirty-dot').hidden = false;
    });
  });
  for (const id of ['editor-name', 'editor-url', 'editor-content', 'editor-enabled']) {
    $(id).addEventListener('input', () => {
      dirty = true;
      $('dirty-dot').hidden = false;
      if (id === 'editor-content') updateGutter('editor-content', 'editor-gutter');
    });
  }
  window.addEventListener('keydown', event => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 's') {
      if (selection.kind === 'profile' || selection.kind === 'create') {
        event.preventDefault();
        handleSave();
      }
    }
  });

  setBusy(true);
  try {
    applyStaticCopy();
    await bridge.ready();
    bridge.onContextChange(context => {
      lang = context.locale?.startsWith('en') ? 'en' : 'zh';
      applyStaticCopy();
      renderHeader();
      renderConflicts();
      renderSidebar();
      renderDetail();
    });
    await refreshState();
    if (window.innerWidth > 620) {
      if (state.profiles.length > 0) {
        selection = { kind: 'profile', id: state.profiles[0].id };
        populateEditorFromProfile(state.profiles[0]);
        renderSidebar();
        renderDetail();
      } else {
        await selectSystem();
      }
    }
  } catch (error) {
    showError(error);
  } finally {
    setBusy(false);
    renderHeader();
    renderSidebar();
  }
})();
