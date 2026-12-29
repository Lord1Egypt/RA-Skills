/**
 * 端口监听表解析（纯函数，零依赖，不执行任何命令）
 *
 * 抽出来的原因：平台分支（macOS 的 lsof、Linux 的 ss、Windows 的 netstat）
 * 在单一开发机上只能跑到一个，靠"没在另一个平台试过"来交付等于没验证。
 * 把解析层做成纯函数后，可以直接喂真实命令输出样本做用例——
 * 解析正确性可测，剩下的只有"命令是否存在/参数是否被接受"这一层。
 *
 * pid 语义：
 *   > 0  该端口属主进程 PID
 *   = 0  端口在监听但归属不可见（非 root 跑 ss，别人的进程不显示 pid）
 *        —— 这是"占用"，不是"空闲"，绝不能当空闲放过
 *
 * 已实测踩到的两个真实 bug（都在旧实现里）：
 *   1. ss 分支要求 pid= 与端口同时匹配，非 root 时 pid 缺失 → 整条跳过 → 端口判空闲（假绿灯）
 *   2. lsof 分支用 /:(\d+)\b/ 取端口，IPv6 的 n[::1]:5173 会先匹配到 ::1 的 ":1" → 端口 1
 */

/** 从 "0.0.0.0:3000" / "[::1]:5173" / "*:3000" / "127.0.0.1:5432" 取端口号，取不到返回 0。 */
export function portFromAddr(addr) {
  const s = String(addr || '').trim();
  const i = s.lastIndexOf(':');
  if (i < 0) return 0;
  const tail = s.slice(i + 1);
  if (!/^\d+$/.test(tail)) return 0;
  const p = Number(tail);
  return p > 0 && p < 65536 ? p : 0;
}

/** netstat -ano -p TCP（Windows）→ Map<port, pid> */
export function parseNetstatListening(text) {
  const found = new Map();
  for (const raw of String(text || '').split(/\r?\n/)) {
    const line = raw.trim();
    if (!line) continue;
    const cols = line.split(/\s+/);
    if (cols.length < 5) continue;
    if (cols[0].toUpperCase() !== 'TCP' || cols[3].toUpperCase() !== 'LISTENING') continue;
    const port = portFromAddr(cols[1]);
    const pid = Number(cols[4]);
    if (port && Number.isInteger(pid) && pid > 0 && !found.has(port)) found.set(port, pid);
  }
  return found;
}

/** lsof -nP -iTCP -sTCP:LISTEN -Fpn（macOS / Linux）→ Map<port, pid> */
export function parseLsofListening(text) {
  const found = new Map();
  let pid = 0;
  for (const raw of String(text || '').split(/\r?\n/)) {
    const line = raw.replace(/\r$/, '');
    if (!line) continue;
    if (line[0] === 'p') { pid = Number(line.slice(1)); continue; }
    // 字段式输出里 n 行是网络地址；f 行是 fd，c 行是命令名，都忽略
    if (line[0] === 'n' && pid > 0) {
      const port = portFromAddr(line.slice(1));
      if (port && !found.has(port)) found.set(port, pid);
    }
  }
  return found;
}

/** ss -ltnp（Linux）→ Map<port, pid>；无权限时 pid 记 0 */
export function parseSsListening(text) {
  const found = new Map();
  for (const raw of String(text || '').split(/\r?\n/)) {
    const line = raw.trim();
    if (!/^LISTEN/.test(line)) continue;
    // State Recv-Q Send-Q Local:Port Peer:Port [Process]
    const cols = line.split(/\s+/);
    const port = portFromAddr(cols[3]);
    if (!port) continue;
    const pm = line.match(/pid=(\d+)/);
    if (!found.has(port)) found.set(port, pm ? Number(pm[1]) : 0);
  }
  return found;
}

/** ps -p <pid> -o comm=（POSIX）→ 进程名 */
export function parsePsComm(text) {
  const first = String(text || '').trim().split(/\r?\n/)[0];
  return first ? first.trim() : '';
}

/** tasklist /FI "PID eq N" /FO CSV /NH（Windows）→ 进程名 */
export function parseTasklistCsv(text, pid) {
  for (const raw of String(text || '').split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || /^\s*$/.test(line)) continue;
    // 无匹配时中文/英文表头都会打印提示串，形如 "信息: 没有运行的任务匹配指定标准。"
    const cols = line.split(',');
    if (cols.length < 2) continue;
    if (pid !== undefined && !line.includes(("" + "\"" + (pid) + "\""))) continue;
    return cols[0].replace(/"/g, '').trim();
  }
  return '';
}
