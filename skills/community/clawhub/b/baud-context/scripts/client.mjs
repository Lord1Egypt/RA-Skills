// baud-context 客户端共用的部分：找到 Baud、申请授权、调工具。MCP 服务用它，不依赖任何包。
//
// 一条命令或一次工具调用进来，要用户授权时就在这一次调用里等：Baud 会弹出确认，用户点了同意，
// 调用接着做完把结果带回去。调用方不用自己去要链接、也不用重试。
import { readFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

const HEADERS = { 'content-type': 'application/json' }

export const defaultDataDir = () => process.env.EVERROOM_DATA_DIR || (process.platform === 'win32'
  ? join(process.env.APPDATA || homedir(), 'everroom-v2-demo/v2-demo/data')
  : join(homedir(), 'Library/Application Support/everroom-v2-demo/v2-demo/data'))

export const readJson = (file) => {
  try { return JSON.parse(readFileSync(file, 'utf8')) } catch { return null }
}

/** Baud 启动时写下、退出时删掉的一份地址，不含口令。没有它，才是 Baud 真的没在运行。 */
export const gatewayOf = (dataDir) => readJson(join(dataDir, 'baud-local.json'))?.url || null

/** 用户点了同意之后才有的连接：地址 + 只读授权。 */
export const connectionOf = (dataDir) => {
  const value = readJson(join(dataDir, 'agent-context.json'))
  return value?.url && value?.token ? value : null
}

/** 每种失败该跟 Agent 说什么。它照着这段话转告用户，所以写清楚下一步做什么。 */
export const failureText = {
  baud_not_running: 'Baud 桌面端没有运行。请用户打开 Baud，然后重试同一个调用。',
  authorization_denied: '用户没有同意这次访问。不要自己重试，先问用户是否允许读取 Baud 的上下文。',
  authorization_timeout: '用户还没在 Baud 的弹窗里做决定。提醒用户看一下 Baud 的窗口，然后重试同一个调用。',
  authorization_expired: '这次授权申请已经过期。重试同一个调用会重新弹出确认。',
  authorization_failed: '授权没有完成。重试同一个调用会重新弹出确认。',
  network_blocked: '当前环境不允许访问本机网络，例如 Agent 给命令加的沙箱。请把这一限制告诉用户，由用户决定是否改用 baud 的 MCP 工具。',
  gateway_unreachable: '连不上 Baud，它可能正在重启。请稍后重试同一个调用。',
  network_failed: '和 Baud 通信失败。请稍后重试同一个调用。',
  timeout: 'Baud 这次没有及时回应。请稍后重试同一个调用。',
}

export class BaudError extends Error {
  constructor(code, detail, extra = {}) {
    super(code)
    this.code = code
    this.detail = detail || failureText[code] || code
    this.extra = extra
  }
}

/** 连不上的时候，分清是「这个环境不让连」还是「Baud 没在」——两者的下一步完全不同。 */
function networkError(err) {
  const code = err?.cause?.code || err?.code
  if (code === 'EPERM' || code === 'EACCES') return new BaudError('network_blocked')
  if (err?.name === 'TimeoutError' || err?.name === 'AbortError') return new BaudError('timeout')
  return new BaudError(code === 'ECONNREFUSED' ? 'gateway_unreachable' : 'network_failed')
}

async function post(base, path, body, timeout = 8000) {
  let response
  try {
    response = await fetch(`${base}${path}`, {
      method: 'POST', headers: HEADERS, body: JSON.stringify(body || {}), signal: AbortSignal.timeout(timeout),
    })
  } catch (err) { throw networkError(err) }
  return { ok: response.ok, status: response.status, body: await response.json().catch(() => null) }
}

/** 向 Baud 要一次授权申请。申请本身不含任何权限，只是让 Baud 弹出确认。 */
export async function requestAuthorization(dataDir, agent) {
  const base = gatewayOf(dataDir)
  if (!base) throw new BaudError('baud_not_running')
  const result = await post(base, '/v1/agent-context/authorize-request', { agentId: agent })
  if (!result.ok || !result.body?.requestId) throw new BaudError('gateway_unreachable')
  return result.body
}

/** 等用户在 Baud 的弹窗里做决定。请求挂在 Baud 那边，直到有结果或者等够了。 */
export async function waitForDecision(dataDir, requestId, timeoutMs = 170_000) {
  const base = gatewayOf(dataDir)
  if (!base) return 'expired'
  const seconds = Math.max(1, Math.floor(timeoutMs / 1000) - 5)
  try {
    const response = await fetch(`${base}/v1/agent-context/authorize-wait?request=${encodeURIComponent(requestId)}&timeout=${seconds}`, {
      signal: AbortSignal.timeout(timeoutMs),
    })
    const body = await response.json().catch(() => null)
    return body?.status || 'timeout'
  } catch (err) {
    throw networkError(err)
  }
}

/**
 * 有授权就做事；没有就发起申请，等用户点了同意，再接着做。授权被撤销或过期时重新走一遍。
 * onWait 在开始等的时候被调一次，调用方可以借此告诉用户「看一下 Baud」。
 */
export async function withAuthorization(dataDir, agent, run, { onWait = () => {}, timeoutMs = 170_000 } = {}) {
  const base = gatewayOf(dataDir)
  if (!base) throw new BaudError('baud_not_running')
  let connection = connectionOf(dataDir)
  for (let attempt = 0; attempt < 2; attempt += 1) {
    if (!connection) {
      const request = await requestAuthorization(dataDir, agent)
      onWait(request)
      const status = await waitForDecision(dataDir, request.requestId, timeoutMs)
      if (status !== 'approved') {
        throw new BaudError(`authorization_${status}`, undefined, status === 'timeout' ? { authorizationUrl: request.authorizationUrl } : {})
      }
      connection = connectionOf(dataDir)
      if (!connection) throw new BaudError('authorization_failed')
    }
    try { return await run(connection) }
    catch (err) {
      if (err?.status === 401) { connection = null; continue }
      throw err
    }
  }
  throw new BaudError('authorization_failed')
}

/** 调一个工具，拿到它返回的对象。 */
export async function callTool(dataDir, agent, name, args, options = {}) {
  return withAuthorization(dataDir, agent, async (connection) => {
    let response
    try {
      response = await fetch(`${connection.url.replace(/\/+$/, '')}/mcp`, {
        method: 'POST', headers: { ...HEADERS, 'x-everroom-agent-context': connection.token },
        body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name, arguments: args || {} } }),
        signal: AbortSignal.timeout(20_000),
      })
    } catch (err) { throw networkError(err) }
    if (response.status === 401) { const err = new Error('unauthorized'); err.status = 401; throw err }
    const payload = await response.json().catch(() => null)
    if (!response.ok) throw new BaudError(payload?.error || `gateway_${response.status}`)
    if (payload?.error) throw new BaudError('tool_failed', payload.error.message)
    const text = payload?.result?.content?.[0]?.text
    try { return JSON.parse(text) } catch { return { ok: true, text } }
  }, options)
}

/** Baud 提供哪些工具。只要 Baud 在运行就问它；不在就返回 null，调用方用自己的缓存。 */
/** 工具清单和跨工具的用法说明；Baud 没开时返回 null，调用方用上次缓存的那份。 */
export async function toolSpecs(dataDir) {
  const base = gatewayOf(dataDir)
  if (!base) return null
  try {
    const response = await fetch(`${base}/v1/agent-context/tool-specs`, { signal: AbortSignal.timeout(5000) })
    if (!response.ok) return null
    const value = await response.json()
    const tools = value?.tools
    if (!Array.isArray(tools) || !tools.length) return null
    return { tools, instructions: typeof value?.instructions === 'string' ? value.instructions : '' }
  } catch { return null }
}

/** 这份 skill 装在哪个 Agent 的目录下，授权弹窗就写谁在请求。只用于显示和留痕。 */
export function agentId() {
  const here = import.meta.dirname || ''
  if (/[\\/]\.codex[\\/]/.test(here)) return 'codex'
  if (/[\\/]\.claude[\\/]/.test(here)) return 'claude'
  if (/[\\/]\.agents[\\/]/.test(here)) return 'shared-skills'
  return 'local-agent'
}
