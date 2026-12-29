#!/usr/bin/env node
/**
 * 冒烟测试：探测服务是否真正可用
 *
 * 用法:
 *   node smoke-test.mjs                          # http://localhost:3000
 *   node smoke-test.mjs http://localhost:5173
 *   node smoke-test.mjs --base http://localhost:3000 --paths /,/health,/api/health
 *   node smoke-test.mjs --expect 200             # 所有端点必须 200（默认 2xx/3xx 通过）
 */
import {
  report,
  flag,
  args,
  httpRequest,
  jsonOut,
  c,
} from './_lib.mjs';

// --port 必须生效：deliver / doctor --with-server 传的就是端口，
// 忽略它就会去连默认 3000，把“服务其实好好的”测成不可达。
// 显式目标只认命令行：--base / 位置参数优先于项目 fda.config.json（配置里的基址不能盖掉用户给的目标）
const portFlag = typeof args.flags.port === 'string' ? args.flags.port : flag('port');
const portBase = portFlag && portFlag !== true ? ("" + "http://localhost:" + (portFlag)) : null;
const cliTarget =
  (typeof args.flags.base === 'string' && args.flags.base) ||
  args.positional[0];
const base = (
  cliTarget ||
  flag('base') ||
  process.env.BASE_URL ||
  portBase ||
  'http://localhost:3000'
).replace(/\/$/, '');
const paths = (flag('paths') || '/,/health,/api/health')
  .split(',')
  .map((p) => p.trim())
  .filter(Boolean);
const expected = flag('expect') ? Number(flag('expect')) : null;
// --timeout 非法值会被算成 NaN 传给 httpRequest，Node 在 timers 层崩栈；
// 参数写错按"工具没用对"处理，exit 2（与"服务不可达"同码，但提示明确）。
const timeoutSeconds = Number(flag('timeout', 8));
if (!Number.isFinite(timeoutSeconds) || timeoutSeconds <= 0) {
  console.error(("" + "❌ --timeout 需要正数秒，收到: " + (flag('timeout'))));
  console.error('用法: node scripts/smoke-test.mjs --timeout 8');
  process.exit(2);
}
const timeout = timeoutSeconds * 1000;

const r = report(("" + "🔥 冒烟测试: " + (base)));

if (!/^https?:\/\//.test(base)) {
  // 参数写错是“工具没用对”，不是被测服务的缺陷：exit 2 让 CI 与“接口 404”区分开。
  r.fail(("" + "地址必须以 http:// 或 https:// 开头，当前: " + (base)));
  r.done({ toolError: true });
  process.exit(2);
}

let unreachable = 0;
let responded = 0;
const detail = [];
// 统一走 emit：人读用 r.ok/warn/fail，机读用 detail[].msg（两者文案一致，避免“报告说通过、JSON 说 404”）
const emit = (route, state, message, extra = {}) => {
  detail.push({ path: route, state, msg: message, ...extra });
};
for (const route of paths) {
  const url = ("" + (base.replace(/\/$/, '')) + (route.startsWith('/') ? route : ("" + "/" + (route))));
  const result = await httpRequest(url, { timeout });

  if (!result.ok) {
    // 连接被拒/超时=服务没起来，属“未验证”而不是“接口有缺陷”，退出码应为 2
    unreachable++;
    r.fail(("" + (route) + " → " + (result.error)));
    emit(route, 'unreachable', ("" + (route) + " → " + (result.error)), { error: result.error });
    continue;
  }
  responded++;
  if (expected !== null) {
    if (result.status === expected) {
      r.ok(("" + (route) + " → " + (result.status) + " (" + (result.time) + "ms)"));
      emit(route, 'passed', ("" + (route) + " → " + (result.status)), { status: result.status, time: result.time });
    } else {
      r.fail(("" + (route) + " → " + (result.status) + "（期望 " + (expected) + "）"));
      emit(route, 'failed', ("" + (route) + " → " + (result.status) + "（期望 " + (expected) + "）"), { status: result.status, time: result.time });
    }
    continue;
  }
  if (result.status >= 200 && result.status < 400) {
    r.ok(("" + (route) + " → " + (result.status) + " (" + (result.time) + "ms)"));
    emit(route, 'passed', ("" + (route) + " → " + (result.status)), { status: result.status, time: result.time });
  } else if (result.status === 401 || result.status === 403) {
    r.warn(("" + (route) + " → " + (result.status) + "（端点可达，但需要认证）"));
    emit(route, 'auth', ("" + (route) + " → " + (result.status) + "（端点可达，但需要认证）"), { status: result.status });
  } else if (result.status === 404) {
    r.fail(("" + (route) + " → HTTP 404（端点不存在，检查路由或路径拼写）"));
    emit(route, 'failed', ("" + (route) + " → HTTP 404（端点不存在，检查路由或路径拼写）"), { status: 404 });
  } else if (result.status >= 500) {
    r.fail(("" + (route) + " → " + (result.status) + "（服务端错误）"));
    emit(route, 'failed', ("" + (route) + " → " + (result.status) + "（服务端错误）"), { status: result.status });
  } else {
    r.fail(("" + (route) + " → " + (result.status) + "（4xx 非预期）"));
    emit(route, 'failed', ("" + (route) + " → " + (result.status) + "（4xx 非预期）"), { status: result.status });
  }
}

// --json 必须给出机读结果：否则 CI 拿到空 stdout，只能靠猜
jsonOut({
  title: '冒烟测试',
  base,
  responded,
  unreachable,
  counts: r.counts,
  paths: detail,
});

// 一个端点都没通过（全不可达，或全是 401/403 这种需要认证的警告）= 没拿到通过证据
const nothingPassed = r.counts.fail === 0 && r.counts.pass === 0;

r.done({
  // 一个端点都没连上：服务没起或地址不对，属于未验证
  toolError: (responded === 0 && unreachable > 0) || nothingPassed,
  extra: [
    '',
    c.gray('提示：404 不算通过；需要认证的接口用 api-smoke.mjs --token 测试。'),
  ],
});
