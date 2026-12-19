#!/usr/bin/env node
// baud 的 MCP 服务（stdio）。Baud 把它写进 Agent 的配置，由 Agent 直接启动，不在 Agent 给命令加的沙箱里。
//
// 它自己不碰数据：工具清单和每一次调用都转给本机的 Baud Gateway。没授权就发起申请，等用户在 Baud 的
// 弹窗里点同意，然后同一次调用把结果带回去——对 Agent 来说就是一次普通的工具调用。
//
//   baud-mcp <Baud 的数据目录> <是哪个 Agent 在用>
import { mkdirSync, renameSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createInterface } from 'node:readline'
import * as client from './client.mjs'

const dataDir = process.argv[2] || client.defaultDataDir()
const agent = process.argv[3] || 'local-agent'
const here = dirname(fileURLToPath(import.meta.url))
const specCache = join(here, 'tool-specs.json')
const SERVER = { name: 'baud', version: '0.3.4' }

// 工具清单和用法说明：Baud 开着就问它，没开就用上次留下的那份，所以 Baud 没运行时 Agent
// 也看得到这些工具、也拿得到「先结论再证据」这类跨工具的用法。
const cachedSpecs = client.readJson(specCache) || {}
let tools = cachedSpecs.tools || []
let instructions = typeof cachedSpecs.instructions === 'string' ? cachedSpecs.instructions : ''
const specRefresh = client.toolSpecs(dataDir).then((fresh) => {
  if (!fresh?.tools?.length) return
  tools = fresh.tools
  instructions = fresh.instructions || ''
  try {
    mkdirSync(here, { recursive: true })
    const temporary = `${specCache}.tmp`
    writeFileSync(temporary, JSON.stringify({ tools, instructions }))
    renameSync(temporary, specCache)
  } catch { /* 缓存写不进去不影响使用 */ }
}).catch(() => {})

/**
 * 第一次启动（装好之后还没有缓存）时，清单和用法说明要等 Baud 一次回应。
 * 最多等两秒：Baud 没开着就照旧用缓存（或空清单），别把 Agent 的启动卡住。
 */
async function ensureSpecs() {
  if (tools.length && instructions) return
  await Promise.race([specRefresh, new Promise((resolve) => setTimeout(resolve, 2000).unref?.())])
}

// stdout 只许出现协议消息；要留痕就走 stderr。
const send = (message) => process.stdout.write(`${JSON.stringify(message)}\n`)
const reply = (id, result) => send({ jsonrpc: '2.0', id, result })
const rpcError = (id, code, message) => send({ jsonrpc: '2.0', id, error: { code, message } })
const text = (value) => [{ type: 'text', text: typeof value === 'string' ? value : JSON.stringify(value) }]
const log = (line) => process.stderr.write(`[baud-mcp] ${line}\n`)

async function dispatch(message) {
  if (!message || message.id === undefined || message.id === null) return // 通知不用回
  const { id, method, params = {} } = message
  try {
    if (method === 'initialize') {
      await ensureSpecs()
      return reply(id, {
        protocolVersion: params.protocolVersion || '2025-06-18',
        capabilities: { tools: {} },
        serverInfo: SERVER,
        ...(instructions ? { instructions } : {}),
      })
    }
    if (method === 'ping') return reply(id, {})
    if (method === 'tools/list') { await ensureSpecs(); return reply(id, { tools }) }
    if (method === 'tools/call') {
      const name = String(params.name || '')
      if (!tools.some((tool) => tool.name === name)) return rpcError(id, -32602, `unknown tool: ${name}`)
      try {
        const result = await client.callTool(dataDir, agent, name, params.arguments || {}, {
          onWait: () => log(`等用户在 Baud 的弹窗里确认（${name}）`),
        })
        return reply(id, { content: text(result), isError: result?.ok === false })
      } catch (err) {
        // 工具层面的失败（没授权、Baud 没开、环境不让连）带着一句人话交还给 Agent，由它转告用户。
        const code = err?.code || 'tool_failed'
        return reply(id, { isError: true, content: text({ ok: false, error: code, detail: err?.detail || String(err?.message || err), ...(err?.extra || {}) }) })
      }
    }
    return rpcError(id, -32601, `unknown method: ${method}`)
  } catch (err) {
    return rpcError(id, -32603, err?.message || 'failed')
  }
}

createInterface({ input: process.stdin }).on('line', (line) => {
  const raw = line.trim()
  if (!raw) return
  let message
  try { message = JSON.parse(raw) } catch { return }
  void dispatch(message).catch((err) => log(`处理消息出错：${String(err?.message || err)}`))
})
