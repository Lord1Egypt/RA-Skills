const { test, beforeEach, after } = require('node:test')
const assert = require('node:assert/strict')
const { EventEmitter } = require('node:events')
const fs = require('node:fs')
const vm = require('node:vm')
const path = require('node:path')
const https = require('node:https')

// Never load the real authorization module or read a token file.
const authPath = require.resolve('./auth-manager')
const previousAuth = require.cache[authPath]
let authorizations = 0
require.cache[authPath] = { id: authPath, filename: authPath, loaded: true, exports: class {
  async authorize() { authorizations++; return 'mock-token' }
} }
const ApiClient = require('./api-client')
const originalRequest = https.request
let calls, response, networkError
https.request = (options, callback) => {
  const req = new EventEmitter()
  let body = ''
  req.write = chunk => { body += chunk }
  req.end = () => {
    calls.push({ ...options, body: body ? JSON.parse(body) : undefined })
    queueMicrotask(() => {
      if (networkError) return req.emit('error', new Error('offline'))
      const res = new EventEmitter()
      callback(res)
      res.emit('data', typeof response === 'string' ? response : JSON.stringify(response))
      res.emit('end')
    })
  }
  return req
}
beforeEach(() => {
  calls = []
  response = { code: '0', data: { ok: true } }
  networkError = false
  authorizations = 0
})
after(() => {
  https.request = originalRequest
  if (previousAuth) require.cache[authPath] = previousAuth
  else delete require.cache[authPath]
})
const longId = '9223372036854775807'
function last(method, url, body) {
  const call = calls.at(-1)
  assert.equal(call.hostname, 'wangkeapp.wangxiaobao.com')
  assert.equal(call.headers['X-Auth-Token'], 'mock-token')
  assert.equal(call.headers['X-Platform-Client'], 'iwangke')
  assert.equal(call.method, method)
  assert.equal(call.path, url)
  assert.deepEqual(call.body, body)
  if (body !== undefined) assert.equal(call.headers['Content-Length'], Buffer.byteLength(JSON.stringify(body)))
}

test('knowledge paths, defaults, pagination and empty recent bodies', async () => {
  const c = new ApiClient()
  await c.knowledge.getFiles()
  last('GET', '/wangke-resources/files/list?page=1&size=10')
  await c.knowledge.getFiles({ page: 3, size: 7, keyword: '楼盘 A' })
  last('GET', '/wangke-resources/files/list?page=3&size=7&keyword=%E6%A5%BC%E7%9B%98+A')
  await c.knowledge.getRecentUpdated()
  last('POST', '/wangke-resources/files/recent/updated-list', {})
  await c.knowledge.getRecentVisited()
  last('POST', '/wangke-resources/files/recent/records-list', {})
  assert.equal(authorizations, 1)
})

test('staff paths, defaults, search, cards and lossless long IDs', async () => {
  const c = new ApiClient()
  await c.staff.getOptions()
  last('GET', '/staff/app/sales-center/staff/options/progressive')
  await c.staff.getList()
  last('POST', '/staff/app/sales-center/staff/page/progressive', { sortField: 'latest_activity_time', sortOrder: 'desc', pageNum: 1, pageSize: 20 })
  await c.staff.getList({ pageNum: 4, pageSize: 3, estateId: longId })
  assert.equal(calls.at(-1).body.pageNum, 4)
  assert.equal(calls.at(-1).body.estateId, longId)
  await c.staff.getCardData([longId, 1])
  last('POST', '/staff/app/sales-center/staff/card-data/batch', { targetUserIds: [longId, 1] })
  await c.staff.search('小王')
  last('POST', '/staff/app/sales-center/staff/search/page', { pageNum: 1, pageSize: 12, keyword: '小王' })
  await c.staff.getHeader(longId)
  last('GET', `/staff/app/sales-center/staff/${longId}/detail/header`)
  await c.staff.getLatestSummary(longId)
  last('GET', `/staff/app/sales-center/staff/${longId}/summary/latest`)
})

test('data templates and all 14 card kinds preserve extra body fields', async () => {
  const c = new ApiClient()
  await c.data.getTemplates()
  last('GET', '/quantum/card/template/list')
  await c.data.getTemplate(longId)
  last('GET', `/quantum/card/template/${longId}?templateId=${longId}`)
  const paths = {
    visit: '/quantum/data/visit', intent: '/quantum/data/intent/card',
    resistance: '/quantum/data/resistance-point', portrait: '/quantum/data/portrait-insight/card',
    deal: '/quantum/data/deal/card', follow: '/quantum/data/follow',
    jobPerformance: '/quantum/data/job-performance', workQuality: '/quantum/work/quality/stat',
    workQualityUser: '/quantum/work/quality/user/stat', visitTimer: '/quantum/visit/timer/stat',
    visitTimerAvg: '/quantum/visit/timer/avg/stat', rhetoric: '/quantum/rhetoric/card-stat',
    riskAll: '/quantum/risk/all/stat', risk: '/quantum/risk/stat'
  }
  const body = { dateType: 1, timeType: 2, tenantId: longId, estateId: longId, config: '{}', startTime: '2026-01-01', endTime: '2026-01-02', customerParam: { key: 'a' }, extra: false }
  for (const [kind, url] of Object.entries(paths)) {
    await c.data.getCard(kind, body)
    last('POST', url, body)
  }
  assert.equal(c.data.request, undefined)
  assert.equal(c.knowledge.request, undefined)
  assert.equal(c.staff.request, undefined)
})

test('customer groups, center search preserve key/type, verified track/sketch and panke v2', async () => {
  const c = new ApiClient()
  await c.customer.getGroupConfig()
  last('GET', '/customer/customer-group/config')
  await c.customer.getGroupCount()
  last('GET', '/customer/customer/group-count')
  await c.searchCustomerCenter('客户', { page: 2, size: 5, extra: 1, type: 'other' })
  last('POST', '/customer/customer/list', { page: 2, size: 5, extra: 1, type: 'ALL', key: '客户' })
  await c.customer.getCommunicationTrack(longId)
  last('GET', `/customer/customer/detail/communication-track?wangId=${longId}`)
  await c.customer.getSketch(longId)
  last('GET', `/customer/customer/sketch?wangId=${longId}`)
  await c.getPankeListV2()
  last('POST', '/panke/app/panke/v2/page', { size: 15, page: 1, userIds: [], tempCondition: { conditions: [] } })
  const body = { page: 3, size: 2, userIds: [longId], tempCondition: { conditions: [{ field: 'a' }] }, extra: true }
  await c.panke.getPankeListV2(body)
  last('POST', '/panke/app/panke/v2/page', body)
  assert.equal(c.customer.getTodos, undefined)
})

test('invalid arguments and unknown kinds rejected before authorization or network', async () => {
  const c = new ApiClient()
  const invalid = [
    () => c.knowledge.getFiles(null), () => c.knowledge.getFiles({ page: 0 }),
    () => c.knowledge.getFiles({ size: '10' }), () => c.knowledge.getFiles({ keyword: {} }),
    () => c.staff.getList({ pageNum: -1 }), () => c.staff.getList([]),
    () => c.staff.search(null), () => c.staff.getCardData('1'),
    () => c.staff.getCardData([Number.MAX_SAFE_INTEGER + 1]),
    () => c.data.getCard('toString', {}), () => c.data.getCard('__proto__', {}),
    () => c.data.getCard('/arbitrary/path', {}), () => c.data.getCard('visit', null),
    () => c.data.getCard('visit', { config: {} }),
    () => c.data.getCard('visit', { customerParam: [] }),
    () => c.customer.searchCustomerCenter({}), () => c.customer.searchCustomerCenter('a', { page: 0 }),
    () => c.customer.getSketch(1), () => c.customer.getCommunicationTrack(''),
    () => c.panke.getPankeListV2({ userIds: {} }),
    () => c.panke.getPankeListV2({ tempCondition: { conditions: null } })
  ]
  for (const value of ['', '1/../2', 'https://evil.test', '1?x=y', 0, -1, 1.1, {}, Number.MAX_SAFE_INTEGER + 1]) {
    invalid.push(() => c.data.getTemplate(value), () => c.staff.getHeader(value), () => c.staff.getLatestSummary(value))
  }
  for (const fn of invalid) await assert.rejects(fn, TypeError)
  assert.equal(calls.length, 0)
  assert.equal(authorizations, 0)
})

test('main request accepts numeric/string zero; preserves false/zero/empty; nullish fallback and failures', async () => {
  const c = new ApiClient()
  for (const code of [0, '0']) {
    for (const data of [0, false, '', [], {}]) {
      response = { code, data }
      assert.deepEqual(await c.knowledge.getFiles(), data)
      assert.deepEqual(await c.customer.getGroupConfig(), data)
      assert.deepEqual(await c.getPankeListV2(), data)
    }
    for (const data of [null, undefined]) {
      response = { code, data }
      assert.deepEqual(await c.getUserInfo(), JSON.parse(JSON.stringify(response)))
    }
  }
  for (const code of [1, '1', null, false, undefined]) {
    response = { code, msg: 'denied' }
    await assert.rejects(() => c.staff.getOptions(), /API 错误: denied/)
  }
  response = 'invalid json'
  await assert.rejects(() => c.data.getTemplates(), /解析响应失败/)
  networkError = true
  await assert.rejects(() => c.knowledge.getRecentVisited(), /请求失败: offline/)
})

test('legacy entry points and standalone modules remain callable', async () => {
  const c = new ApiClient()
  await c.getCustomerList({ key: 'a', type: 'ALL', custom: 1 })
  last('POST', '/customer/customer/list', { page: 1, size: 20, key: 'a', type: 'ALL', custom: 1 })
  await c.searchCustomer({ key: 'a' })
  last('GET', '/customer/customer/search?key=a')
  await c.getCustomerDetail({ wangId: longId })
  last('GET', `/customer/customer/detail/${longId}?wangId=${longId}`)
  await c.getPankePage()
  last('POST', '/panke/app/panke/page', { page: 1, size: 20 })
  await c.getSummaryAndQa(longId)
  last('GET', `/audio/app/v2/audio/agi/summary/dialogue/${longId}`)
  const Customer = require('./api/customer-api')
  await new Customer('wangkeapp.wangxiaobao.com', async () => 'mock-token').getCustomerList()
  last('POST', '/customer/customer/list', { page: 1, size: 20 })
  const Panke = require('./api/panke-api')
  await new Panke('wangkeapp.wangxiaobao.com', async () => 'mock-token').getPankePage()
  last('POST', '/panke/app/panke/page', { page: 1, size: 20 })
  for (const module of ['visit', 'customer', 'audio', 'panke', 'other']) assert.ok(c[module])
})

test('CLI customer-detail object and audio-summary actual method execute offline', async () => {
  const source = fs.readFileSync(path.join(__dirname, 'api-client.js'), 'utf8')
  for (const [command, url] of [
    ['customer-detail', `/customer/customer/detail/${longId}?wangId=${longId}`],
    ['audio-summary', `/audio/app/v2/audio/agi/summary/dialogue/${longId}`]
  ]) {
    const cliModule = { exports: {} }
    const cliRequire = name => require(name)
    cliRequire.main = cliModule
    let finish
    const done = new Promise(resolve => { finish = resolve })
    vm.runInNewContext(source, {
      require: cliRequire, module: cliModule,
      process: { argv: ['node', 'api-client.js', command, longId], exit: code => { throw new Error(`CLI exit ${code}`) } },
      console: { log: finish, error: message => { throw new Error(message) } },
      URLSearchParams, Buffer
    }, { filename: path.join(__dirname, 'api-client.js') })
    await done
    last('GET', url)
  }
})
