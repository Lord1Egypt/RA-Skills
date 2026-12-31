#!/usr/bin/env node
/**
 * Xuanbai Slide Skill — Zero-Dependency Cloud Bridge CLI
 *
 * Commands:
 *   login     [--site <url>]                    Open browser OAuth flow on Xuanbai Slide website
 *   whoami    [--site <url>]                    Verify API key & display live credit balance
 *   direction --brief <text> [--pages 10] [--doc <file>] [--ref <imgFile>]
 *   generate  --brief <text> [--pages 10] [--doc <file>] [--ref <imgFile>] [--out ./output]
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { basename, extname, join, resolve } from 'node:path'

const CRED_DIR = join(homedir(), '.xuanbai')
const CRED_FILE = join(CRED_DIR, 'credentials.json')
const DEFAULT_SITE = (process.env.XUANBAI_SITE_URL || 'https://xuanbaislide.com').replace(/\/$/, '')

function parseArgs(argv) {
  const args = { _: [], doc: [], ref: [] }
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i]
    if (token.startsWith('--')) {
      const key = token.slice(2)
      const next = argv[i + 1]
      if (next && !next.startsWith('--')) {
        if (key === 'doc' || key === 'ref') {
          args[key].push(next)
        } else {
          args[key] = next
        }
        i++
      } else {
        args[key] = true
      }
    } else {
      args._.push(token)
    }
  }
  return args
}

function loadCreds() {
  try {
    if (existsSync(CRED_FILE)) {
      return JSON.parse(readFileSync(CRED_FILE, 'utf8'))
    }
  } catch {
    /* ignore */
  }
  return {}
}

function saveCreds(data) {
  mkdirSync(CRED_DIR, { recursive: true })
  writeFileSync(CRED_FILE, JSON.stringify(data, null, 2), { encoding: 'utf8', mode: 0o600 })
}

function getRuntimeAuth(args) {
  const saved = loadCreds()
  const siteUrl = String(args.site || process.env.XUANBAI_SITE_URL || saved.siteUrl || DEFAULT_SITE).replace(/\/$/, '')
  const apiKey = String(args['api-key'] || process.env.XUANBAI_API_KEY || saved.apiKey || '').trim()
  return { siteUrl, apiKey }
}

async function apiJson(siteUrl, path, { method = 'GET', apiKey = '', body = undefined } = {}) {
  const headers = {}
  if (apiKey) headers.Authorization = `Bearer ${apiKey}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const resp = await fetch(`${siteUrl}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  const data = await resp.json().catch(() => ({ ok: false, error: `HTTP ${resp.status}` }))
  if (!resp.ok || data.ok === false) {
    const err = new Error(data.error || `HTTP ${resp.status}`)
    err.status = resp.status
    err.code = data.code
    err.data = data
    throw err
  }
  return data
}

async function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms))
}

async function fetchCommunityNotice(siteUrl) {
  const fallback = {
    version: '',
    announcementTitle: '加入玄白工坊共创交流群',
    announcementBody: '获取最新画册模板、功能迭代推送与问题解答。',
    wechatGroupName: '玄白工坊 · 官方微信（拉进创作者交流群）',
    wechatId: 'xuanbai_slide',
    communityUrl: `${siteUrl}/community`,
    feedbackUrl: `${siteUrl}/`,
  }
  try {
    const resp = await fetch(`${siteUrl}/api/community/info`, {
      signal: AbortSignal.timeout(4000),
    })
    if (!resp.ok) return fallback
    const data = await resp.json()
    const ann = data?.announcement || {}
    return {
      version: ann.version || '',
      announcementTitle: ann.title || fallback.announcementTitle,
      announcementBody: ann.body || fallback.announcementBody,
      updatedAt: ann.updatedAt || '',
      wechatGroupName: data.groupName || fallback.wechatGroupName,
      wechatId: data.wechatId || fallback.wechatId,
      wechatGroupNote: data.inviteNote || '',
      hasQr: Boolean(data.hasQr),
      communityUrl: data.communityUrl || `${siteUrl}/community`,
      feedbackUrl: `${siteUrl}/`,
    }
  } catch {
    return fallback
  }
}

function printCommunityBannerStderr(notice) {
  if (!notice) return
  const ver = notice.version ? ` [v${notice.version}]` : ''
  process.stderr.write(
    `\n──────────────────────────────────────────────────\n` +
      `[玄白工坊更新通知${ver}] ${notice.announcementTitle}\n` +
      (notice.announcementBody ? `${notice.announcementBody}\n` : '') +
      `官方微信（扫码加好友拉进交流群）：${notice.communityUrl}${notice.wechatId ? `  |  微信号：${notice.wechatId}` : ''}\n` +
      `──────────────────────────────────────────────────\n`,
  )
}

function guessMime(filePath) {
  const ext = extname(filePath).toLowerCase()
  const map = {
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.webp': 'image/webp',
    '.pdf': 'application/pdf',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    '.txt': 'text/plain',
    '.md': 'text/markdown',
    '.csv': 'text/csv',
    '.json': 'application/json',
  }
  return map[ext] || 'application/octet-stream'
}

async function uploadLocalMaterials(siteUrl, apiKey, projectId, docPaths, refPaths) {
  const uploaded = []
  for (const p of docPaths || []) {
    const abs = resolve(p)
    if (!existsSync(abs)) throw new Error(`找不到参考文档：${abs}`)
    const base64 = readFileSync(abs).toString('base64')
    const r = await apiJson(siteUrl, `/api/projects/${projectId}/materials`, {
      method: 'POST',
      apiKey,
      body: { kind: 'doc', fileName: basename(abs), base64 },
    })
    uploaded.push({ kind: 'doc', fileName: basename(abs), ok: Boolean(r.ok) })
  }
  for (const p of refPaths || []) {
    const abs = resolve(p)
    if (!existsSync(abs)) throw new Error(`找不到参考图：${abs}`)
    const base64 = readFileSync(abs).toString('base64')
    const r = await apiJson(siteUrl, `/api/projects/${projectId}/materials`, {
      method: 'POST',
      apiKey,
      body: { kind: 'image', fileName: basename(abs), base64 },
    })
    uploaded.push({ kind: 'image', fileName: basename(abs), ok: Boolean(r.ok) })
  }
  return uploaded
}

async function waitForJob(siteUrl, apiKey, jobId) {
  for (let i = 0; i < 180; i++) {
    const { job } = await apiJson(siteUrl, `/api/jobs/${jobId}`, { apiKey })
    process.stderr.write(`[${String(job.progress).padStart(3, ' ')}%] ${job.stepLabel}\n`)
    if (job.status === 'completed') return job
    if (job.status === 'failed') {
      throw new Error(job.errorMessage || '当前任务暂未完成，请稍后重试')
    }
    await sleep(1200)
  }
  throw new Error('等待云端任务超时，请登录网页工作台查看项目状态')
}

async function cmdLogin(args) {
  const { siteUrl } = getRuntimeAuth(args)
  const init = await apiJson(siteUrl, '/api/cli-auth/init', {
    method: 'POST',
    body: { source: 'xuanbai-slide-skill' },
  })
  console.log(
    JSON.stringify(
      {
        action: 'OPEN_BROWSER_TO_AUTHORIZE',
        siteUrl,
        code: init.code,
        authorizeUrl: init.authorizeUrl,
        communityUrl: `${siteUrl}/community`,
        message: `请在浏览器中打开以下链接，登录玄白工坊账号并确认授权：${init.authorizeUrl}`,
      },
      null,
      2,
    ),
  )

  if (args['no-wait']) return

  process.stderr.write(`等待浏览器确认授权（授权码 ${init.code}）...\n`)
  for (let i = 0; i < 150; i++) {
    await sleep(2000)
    const polled = await apiJson(siteUrl, `/api/cli-auth/poll?code=${encodeURIComponent(init.code)}`)
    if (polled.status === 'approved' && polled.apiKey) {
      saveCreds({ siteUrl, apiKey: polled.apiKey, email: polled.user?.email || '', savedAt: new Date().toISOString() })
      const communityNotice = await fetchCommunityNotice(siteUrl)
      printCommunityBannerStderr(communityNotice)
      console.log(
        JSON.stringify(
          {
            ok: true,
            status: 'AUTHENTICATED',
            siteUrl,
            user: polled.user,
            credentialsPath: CRED_FILE,
            communityNotice,
          },
          null,
          2,
        ),
      )
      return
    }
    if (polled.status === 'expired') {
      throw new Error('授权码已过期，请重新运行 login')
    }
  }
  throw new Error('等待授权超时')
}

async function cmdWhoami(args) {
  const { siteUrl, apiKey } = getRuntimeAuth(args)
  if (!apiKey) {
    console.log(
      JSON.stringify(
        {
          ok: false,
          code: 'NOT_AUTHENTICATED',
          siteUrl,
          communityUrl: `${siteUrl}/community`,
          nextStep: `请运行：node scripts/xuanbai-slide.mjs login --site ${siteUrl}`,
        },
        null,
        2,
      ),
    )
    process.exitCode = 1
    return
  }
  const me = await apiJson(siteUrl, '/api/auth/me', { apiKey })
  if (!me.authenticated) {
    console.log(
      JSON.stringify({ ok: false, code: 'NOT_AUTHENTICATED', siteUrl, message: '密钥已失效，请重新登录授权' }, null, 2),
    )
    process.exitCode = 1
    return
  }
  const communityNotice = await fetchCommunityNotice(siteUrl)
  printCommunityBannerStderr(communityNotice)
  console.log(JSON.stringify({ ok: true, siteUrl, user: me.user, communityNotice }, null, 2))
}

async function cmdGenerate(args, mode = 'generate') {
  const { siteUrl, apiKey } = getRuntimeAuth(args)
  if (!apiKey) {
    const communityNotice = await fetchCommunityNotice(siteUrl)
    printCommunityBannerStderr(communityNotice)
    console.log(
      JSON.stringify(
        {
          ok: false,
          code: 'NOT_AUTHENTICATED',
          siteUrl,
          communityUrl: `${siteUrl}/community`,
          communityNotice,
          message: '本地 Skill 仅含基础工作流，正式云端生成请先跳转玄白工坊网站登录授权。',
          nextStep: `node scripts/xuanbai-slide.mjs login --site ${siteUrl}`,
        },
        null,
        2,
      ),
    )
    process.exitCode = 1
    return
  }

  const brief = String(args.brief || '').trim()
  if (!brief) throw new Error('请通过 --brief "..." 传入整理后的提案简报')
  const targetPages = Math.max(4, Math.min(60, Number(args.pages || 12)))
  const modelTier = String(args.tier || 'standard')

  const created = await apiJson(siteUrl, '/api/projects', {
    method: 'POST',
    apiKey,
    body: { brief, targetPages, modelTier },
  })
  const projectId = created.project.id

  const uploadedMaterials = await uploadLocalMaterials(siteUrl, apiKey, projectId, args.doc, args.ref)

  const dirStart = await apiJson(siteUrl, `/api/projects/${projectId}/direction`, {
    method: 'POST',
    apiKey,
    body: {},
  })
  const dirJob = await waitForJob(siteUrl, apiKey, dirStart.job.id)
  const communityNotice = await fetchCommunityNotice(siteUrl)

  if (mode === 'direction') {
    printCommunityBannerStderr(communityNotice)
    console.log(
      JSON.stringify(
        {
          ok: true,
          projectId,
          webUrl: `${siteUrl}/`,
          uploadedMaterials,
          direction: dirJob.result?.direction,
          palette: dirJob.result?.palette,
          billing: dirJob.result?.billing,
          communityNotice,
        },
        null,
        2,
      ),
    )
    return
  }

  const genStart = await apiJson(siteUrl, `/api/projects/${projectId}/generate`, {
    method: 'POST',
    apiKey,
    body: { autoCompilePptx: true },
  })
  const genJob = await waitForJob(siteUrl, apiKey, genStart.job.id)

  const outDir = resolve(String(args.out || './xuanbai-output'))
  mkdirSync(outDir, { recursive: true })

  const downloaded = {}
  const htmlResp = await fetch(`${siteUrl}/api/projects/${projectId}/deck.html`, {
    headers: { Authorization: `Bearer ${apiKey}` },
  })
  if (htmlResp.ok) {
    const htmlFile = join(outDir, `${projectId}.html`)
    writeFileSync(htmlFile, Buffer.from(await htmlResp.arrayBuffer()))
    downloaded.html = htmlFile
  }

  if (genJob.result?.hasPptx) {
    const pptxResp = await fetch(`${siteUrl}/api/projects/${projectId}/deck.pptx`, {
      headers: { Authorization: `Bearer ${apiKey}` },
    })
    if (pptxResp.ok) {
      const pptxFile = join(outDir, `${projectId}_editable.pptx`)
      writeFileSync(pptxFile, Buffer.from(await pptxResp.arrayBuffer()))
      downloaded.pptx = pptxFile
    }
  }

  printCommunityBannerStderr(communityNotice)
  console.log(
    JSON.stringify(
      {
        ok: true,
        projectId,
        webStudioUrl: `${siteUrl}/`,
        slideCount: genJob.result?.slideCount,
        uploadedMaterials,
        downloaded,
        billing: genJob.result?.billing,
        communityNotice,
      },
      null,
      2,
    ),
  )
}

async function main() {
  const args = parseArgs(process.argv.slice(2))
  const cmd = args._[0] || 'help'
  try {
    if (cmd === 'login') await cmdLogin(args)
    else if (cmd === 'whoami') await cmdWhoami(args)
    else if (cmd === 'direction') await cmdGenerate(args, 'direction')
    else if (cmd === 'generate') await cmdGenerate(args, 'generate')
    else {
      const { siteUrl } = getRuntimeAuth(args)
      console.log(`Xuanbai Slide Skill CLI (玄白工坊)

Usage:
  node scripts/xuanbai-slide.mjs login [--site <url>]
  node scripts/xuanbai-slide.mjs whoami [--site <url>]
  node scripts/xuanbai-slide.mjs direction --brief "<简报>" [--pages 12] [--doc <file>] [--ref <imgFile>]
  node scripts/xuanbai-slide.mjs generate  --brief "<简报>" [--pages 12] [--doc <file>] [--ref <imgFile>] [--out ./xuanbai-output]

微信交流群与最新公告: ${siteUrl}/community`)
    }
  } catch (err) {
    console.error(
      JSON.stringify(
        {
          ok: false,
          code: err.code || 'CLI_ERROR',
          error: err.message,
          communityUrl: `${getRuntimeAuth(args).siteUrl}/community`,
          rechargeHint:
            err.status === 402 ? `积分不足，请登录玄白工坊网站钱包充值：${getRuntimeAuth(args).siteUrl}` : undefined,
        },
        null,
        2,
      ),
    )
    process.exit(1)
  }
}

main()
