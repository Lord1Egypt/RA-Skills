/**
 * 摄像头诊断模块。
 *
 * 目标：把「摄像头打不开」从一句模糊的失败，变成一条能照着做的指引。
 * 检查项（按命中率排序）：
 *   1. 安全上下文 —— file:// 与部分内嵌浏览器直接不给 getUserMedia
 *   2. API 是否存在 —— 非安全上下文 / 旧浏览器
 *   3. 权限状态 —— Permissions API 查 camera：granted / prompt / denied
 *   4. 设备枚举 —— 有没有摄像头；标签为空说明权限还没给
 *   5. 实际拉流 —— 前面都通过后再 getUserMedia，捕获具体错误名
 */

/** 返回诊断结果，UI 直接展示 */
export async function diagnoseCamera() {
  const steps = [];

  steps.push({
    name: '安全上下文',
    ok: window.isSecureContext === true,
    detail: window.isSecureContext
      ? `${location.protocol}//${location.host}`
      : `${location.protocol} 不允许访问摄像头，必须用 http://127.0.0.1 或 https://`,
  });

  const hasApi = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  steps.push({
    name: '摄像头 API',
    ok: hasApi,
    detail: hasApi ? 'navigator.mediaDevices.getUserMedia 可用' : 'API 不存在：换用系统 Chrome/Safari，或确认地址是 localhost/https',
  });

  // 权限状态（Safari 旧版本不支持 permissions.query({name:'camera'})）
  let permission = 'unknown';
  try {
    if (navigator.permissions?.query) {
      const st = await navigator.permissions.query({ name: 'camera' });
      permission = st.state;   // granted | prompt | denied
    }
  } catch { /* 不支持就跳过 */ }
  steps.push({
    name: '权限状态',
    ok: permission !== 'denied',
    detail: permission === 'denied'
      ? '已被拒绝：点地址栏左侧的锁/相机图标 → 把摄像头改为「允许」，再点重试'
      : permission === 'prompt'
        ? '尚未授权：点「授权并开始」时浏览器会弹权限框，选「允许」'
        : permission === 'granted' ? '已授权' : '浏览器不支持查询权限状态',
    permission,
  });

  // 设备枚举
  let deviceCount = 0;
  let hasLabel = false;
  try {
    if (navigator.mediaDevices?.enumerateDevices) {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const cams = devices.filter((d) => d.kind === 'videoinput');
      deviceCount = cams.length;
      hasLabel = cams.some((d) => d.label && d.label.length > 0);
    }
  } catch { /* 忽略 */ }
  steps.push({
    name: '摄像头设备',
    ok: deviceCount > 0,
    detail: deviceCount === 0
      ? '未检测到摄像头设备（笔记本请确认没有被物理开关/隐私挡板关掉）'
      : `${deviceCount} 个视频输入${hasLabel ? '' : '（名称为空通常表示还没授权）'}`,
    deviceCount,
  });

  const failed = steps.filter((s) => !s.ok);
  return {
    ok: failed.length === 0,
    steps,
    failed,
    /** 给用户看的一句话结论 */
    summary: failed.length
      ? `${failed[0].name}未通过：${failed[0].detail}`
      : '环境检查全部通过',
  };
}

/** 把 getUserMedia 的错误名翻成可操作的话 */
export function explainCameraError(err) {
  const name = err?.name ?? '';
  const map = {
    NotAllowedError: '摄像头权限被拒绝。点地址栏左侧的锁/相机图标，把摄像头改为「允许」，然后点重试；macOS 还需在「系统设置 → 隐私与安全性 → 相机」里勾选当前浏览器。',
    PermissionDeniedError: '摄像头权限被拒绝。点地址栏左侧的锁/相机图标，把摄像头改为「允许」，然后点重试。',
    NotFoundError: '未检测到摄像头设备。请确认摄像头没被物理开关关掉、也没被其他程序独占。',
    NotReadableError: '摄像头被其他程序占用（视频会议、直播软件常见）。关掉占用摄像头的软件后重试。',
    OverconstrainedError: '当前摄像头不支持请求的分辨率。已自动改用默认分辨率重试。',
    SecurityError: '当前页面不是安全上下文（file:// 打开的），浏览器禁止访问摄像头。请用「启动仙侠手影.command」从本地服务器打开。',
    AbortError: '摄像头启动被中断（常见于系统正在被其他程序调用）。稍等 2 秒再点重试。',
  };
  return map[name] ?? `摄像头启动失败：${err?.message ?? name ?? '未知错误'}`;
}
