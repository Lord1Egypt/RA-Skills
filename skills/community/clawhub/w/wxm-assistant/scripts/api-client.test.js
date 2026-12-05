const test = require('node:test')
const assert = require('node:assert/strict')
const https = require('https')
// 在加载客户端前替换授权模块，禁止读取真实凭证或发起授权。
const authPath = require.resolve('./auth-manager')
require.cache[authPath] = { id: authPath, filename: authPath, loaded: true, exports: class {
  async authorize() { return 'test-token' }
} }
const ApiClient = require('./api-client')

function captureClient() {
  const client = new ApiClient()
  const calls = []
  client.request = async options => { calls.push(options); return options }
  return { client, calls }
}

const longId = '2047293627490025473'

test('盘客和客户分组使用已确认路径及 body', async () => {
  const { client, calls } = captureClient()
  await client.getPankeCounts()
  await client.getPankeList()
  await client.getPendingPankeList({ page: 2, size: 5 })
  await client.getPankeTask(longId)
  await client.getPankeTaskRecords(longId)
  await client.getCustomerGroupConfig()
  await client.getCustomerGroupCount()
  assert.deepEqual(calls, [
    { method: 'GET', path: '/beautx-ai-voice/app/panke/counts' },
    { method: 'POST', path: '/beautx-ai-voice/app/panke/page', params: { page: 1, size: 20, tempCondition: { conditions: [] } } },
    { method: 'POST', path: '/beautx-ai-voice/app/panke/page', params: { page: 2, size: 5, tempCondition: { conditions: [{ fieldCode: 'complete_status', values: ['0'] }] } } },
    { method: 'GET', path: `/beautx-ai-voice/app/panke/tasks/${longId}` },
    { method: 'GET', path: `/beautx-ai-voice/app/panke/tasks/${longId}/records` },
    { method: 'GET', path: '/customer/customer-group/config' },
    { method: 'GET', path: '/customer/customer/group-count' }
  ])
})

test('盘客 status 映射和全部查询不改变调用方条件', async () => {
  const { client, calls } = captureClient()
  const tempCondition = { conditions: [{ fieldCode: 'complete_status', values: ['0'] }, { fieldCode: 'other', values: ['x'] }] }
  for (const [status, value] of [['pending', '0'], ['completed', '1'], ['revoked', '2'], ['all', undefined]]) {
    await client.getPankeList({ status, tempCondition })
    assert.deepEqual(calls.at(-1).params.tempCondition.conditions, [
      { fieldCode: 'other', values: ['x'] },
      ...(value === undefined ? [] : [{ fieldCode: 'complete_status', values: [value] }])
    ])
  }
  assert.equal(tempCondition.conditions.length, 2)
  await assert.rejects(() => client.getPankeList({ status: 'unknown' }), /status/)
  assert.equal(calls.length, 4)
})

test('组织查询默认 body、透传参数与字符串 ID', async () => {
  const { client, calls } = captureClient()
  await client.getStaffOptions()
  await client.getStaffList()
  await client.getStaffList({ pageNum: 2, pageSize: 5, targetUserId: longId })
  await client.getStaffCardData([longId, 123])
  assert.deepEqual(calls[0], { method: 'GET', path: '/staff/app/sales-center/staff/options/progressive' })
  assert.deepEqual(calls[1], { method: 'POST', path: '/staff/app/sales-center/staff/page/progressive', params: { sortField: 'latest_activity_time', sortOrder: 'desc', pageNum: 1, pageSize: 20 } })
  assert.deepEqual(calls[2].params, { sortField: 'latest_activity_time', sortOrder: 'desc', pageNum: 2, pageSize: 5, targetUserId: longId })
  assert.deepEqual(calls[3], { method: 'POST', path: '/staff/app/sales-center/staff/card-data/batch', params: { targetUserIds: [longId, '123'] } })
})

test('员工详情路径与首屏默认参数，不生成游标', async () => {
  const { client, calls } = captureClient()
  const prefix = `/staff/app/sales-center/staff/${longId}/detail`
  await client.getStaffDetailHeader(longId)
  await client.getStaffLatestSummary(longId)
  await client.getStaffJourneyOptions(longId)
  await client.getStaffAbilitiesCompare(longId)
  await client.getStaffDealCapability(longId)
  await client.getStaffJourneyList(longId)
  await client.getStaffSummaryHistory(longId)
  assert.deepEqual(calls, [
    { method: 'GET', path: `${prefix}/header` },
    { method: 'GET', path: `${prefix}/summary/latest` },
    { method: 'GET', path: `${prefix}/journey/options` },
    { method: 'POST', path: `${prefix}/abilities/compare`, params: { period: 'LAST_30_DAYS' } },
    { method: 'POST', path: `${prefix}/deal-capability`, params: { period: 'LAST_30_DAYS' } },
    { method: 'POST', path: `${prefix}/journey/page`, params: { period: 'ALL', eventTypes: [], intentLevels: [], visitStageIds: [], pageSize: 20 } },
    { method: 'POST', path: `${prefix}/summary/history/page`, params: { pageSize: 20 } }
  ])
  const filters = { period: 'ALL', eventTypes: ['synthetic-event'], intentLevels: ['synthetic-intent'], visitStageIds: [longId], pageSize: 3 }
  await client.getStaffJourneyList(longId, filters)
  assert.deepEqual(calls.at(-1).params, filters)
  await client.getStaffSummaryHistory(longId, { pageSize: 3, cursor: 'unconfirmed' })
  assert.deepEqual(calls.at(-1).params, { pageSize: 3 })
})

function businessContext() {
  return { dateType: 0, timeType: 'synthetic', tenantId: longId, estateId: '2047293627490025474', config: '{"synthetic":true}', startTime: '2026-01-01', endTime: '2026-01-02', customerParam: { targetUserIds: [longId] } }
}

test('业务卡片严格白名单与完整上下文，模板双传 ID', async () => {
  const { client, calls } = captureClient()
  const params = businessContext()
  const paths = { visit: '/quantum/data/beautx/visit', intent: '/quantum/data/intent/card' }
  for (const kind of ['visit', 'deal', 'focus', 'untraded', 'recording', 'plan', 'panke', 'special', 'risk', 'intent']) {
    await client.getBusinessDataCard(kind, params)
    assert.deepEqual(calls.at(-1), { method: 'POST', path: paths[kind] || `/quantum/data/beautx/${kind}/card`, params })
  }
  await client.getCardTemplateList()
  await client.getCardTemplate(longId)
  assert.deepEqual(calls.at(-2), { method: 'GET', path: '/quantum/card/template/list' })
  assert.deepEqual(calls.at(-1), { method: 'GET', path: `/quantum/card/template/${longId}`, params: { templateId: longId } })
})

test('新增方法在请求前拒绝非法 ID、缺失上下文及未知 kind', async () => {
  const { client, calls } = captureClient()
  for (const method of ['getPankeTask', 'getPankeTaskRecords', 'getStaffDetailHeader', 'getStaffLatestSummary', 'getStaffJourneyOptions', 'getStaffAbilitiesCompare', 'getStaffDealCapability', 'getStaffJourneyList', 'getStaffSummaryHistory', 'getCardTemplate']) {
    for (const id of [undefined, '1/2', Number.MAX_SAFE_INTEGER + 1]) {
      await assert.rejects(() => client[method](id), TypeError)
    }
  }
  await assert.rejects(() => client.getStaffCardData('1'), /数组/)
  await assert.rejects(() => client.getStaffCardData([Number.MAX_SAFE_INTEGER + 1]), /安全整数/)
  for (const kind of ['unknown', '__proto__', 'constructor', '../visit', null]) {
    await assert.rejects(() => client.getBusinessDataCard(kind, businessContext()), /kind/)
  }
  for (const field of Object.keys(businessContext())) {
    const params = businessContext()
    delete params[field]
    await assert.rejects(() => client.getBusinessDataCard('visit', params), new RegExp(field))
  }
  for (const patch of [{ config: {} }, { customerParam: [] }, { customerParam: 'x' }, { tenantId: Number.MAX_SAFE_INTEGER + 1 }, { estateId: 'x' }]) {
    await assert.rejects(() => client.getBusinessDataCard('visit', { ...businessContext(), ...patch }), TypeError)
  }
  assert.equal(calls.length, 0)
})

test('客户中心方法使用正确端点、参数和长 ID', async () => {
  const client = new ApiClient()
  const calls = []
  client.request = async (options) => { calls.push(options); return { content: [], total: 0 } }

  await client.getCustomerCenterList({ page: 2, size: 10, groupId: 'g', tempCondition: { level: 1 } })
  await client.searchCustomerCenter('张三', { page: 3 })
  await client.getCustomerCenterDetail('2047293627490025473')
  await client.getCustomerCommunicationTrack('123')
  await client.getCustomerSketch('123')
  await client.getCustomerTodos('123')
  await client.getCustomerFocusPoints('456')
  await client.getCustomerResistancePoints('456')
  await client.getCustomerBoundAudios('789')
  await client.getCustomerCenterVisitDetail('987')

  assert.deepEqual(calls[0], { method: 'POST', path: '/customer/customer/list', params: { page: 2, size: 10, groupId: 'g', tempCondition: { level: 1 } } })
  assert.deepEqual(calls[1].params, { page: 3, size: 20, key: '张三', type: 'ALL' })
  assert.equal(calls[2].path, '/customer/customer/detail/2047293627490025473')
  assert.equal(calls[9].path, '/beautx-ai-voice/app/visit/987')
})

test('综合和单次总结使用不同接口并保留 type=0', async () => {
  const client = new ApiClient()
  const calls = []
  client.request = async (options) => { calls.push(options); return [{ question: '原文', status: 1, reply: null }] }

  const overview = await client.getCustomerOverviewSummary('123')
  const visit = await client.getCustomerVisitSummary({ id: '2047293627490025473', type: 0 })

  assert.deepEqual(overview, [{ question: '原文', status: 1, reply: null }])
  assert.equal(calls[0].path, '/template-center/api/template/customer-overview/history')
  assert.deepEqual(calls[0].params, { wangId: '123' })
  assert.equal(calls[1].path, '/template-center/app/aide/v2/customer/page')
  assert.deepEqual(calls[1].params, { id: '2047293627490025473', type: 0 })
})

test('必填 ID/type 校验发生在请求之前，旧方法不回退', async () => {
  const client = new ApiClient()
  let requests = 0
  client.request = async () => { requests++ }
  await assert.rejects(() => client.getCustomerOverviewSummary('1.2'), /数字字符串/)
  await assert.rejects(() => client.getCustomerVisitSummary({ id: '1' }), /type 必须提供/)
  await assert.rejects(() => client.getCustomerVisitSummary({ id: Number.MAX_SAFE_INTEGER + 1, type: 1 }), /安全整数/)
  await assert.rejects(() => client.getConsultationSummary('123'), /已迁移/)
  assert.equal(requests, 0)
})

test('request 序列化 GET/POST 参数并带授权和 HTTPS', async () => {
  const originalRequest = https.request
  let captured
  https.request = (options, callback) => {
    captured = { options, body: '' }
    const response = { setEncoding() {}, on(event, handler) { if (event === 'data') handler('{"code":"0","data":[1]}'); if (event === 'end') handler() } }
    const req = { on() {}, write(body) { captured.body += body }, end() { callback(response) } }
    return req
  }
  try {
    const client = new ApiClient()
    client.getToken = async () => 'test-token'
    assert.deepEqual(await client.request({ method: 'GET', path: '/x', params: { id: '1', type: 0 } }), [1])
    assert.equal(captured.options.hostname, 'wangkeapp.wangxiaobao.com')
    assert.equal(captured.options.path, '/x?id=1&type=0')
    assert.equal(captured.options.headers['X-Auth-Token'], 'test-token')
    await client.request({ method: 'POST', path: '/x', params: { key: '张三' } })
    assert.equal(captured.body, '{"key":"张三"}')
    assert.equal(captured.options.headers['X-Platform-Client'], 'iwangke')
    await client.getBusinessDataCard('visit', businessContext())
    assert.equal(captured.options.hostname, 'wangkeapp.wangxiaobao.com')
    assert.equal(captured.options.path, '/quantum/data/beautx/visit')
    assert.deepEqual(JSON.parse(captured.body), businessContext())
    assert.equal(JSON.parse(captured.body).tenantId, longId)
    await client.getCardTemplate(longId)
    assert.equal(captured.options.hostname, 'wangkeapp.wangxiaobao.com')
    assert.equal(captured.options.path, `/quantum/card/template/${longId}?templateId=${longId}`)
  } finally {
    https.request = originalRequest
  }
})

test('request 兼容数字和字符串成功码，仍拒绝失败码', async () => {
  const originalRequest = https.request
  let code = 0
  https.request = (options, callback) => ({
    on() {},
    end() {
      const response = { setEncoding() {}, on(event, handler) {
        if (event === 'data') handler(JSON.stringify({ code, msg: 'test', data: [1] }))
        if (event === 'end') handler()
      } }
      callback(response)
    }
  })
  try {
    const client = new ApiClient()
    for (code of [0, '0']) assert.deepEqual(await client.request({ path: '/test' }), [1])
    for (code of [1, '1', null]) await assert.rejects(() => client.request({ path: '/test' }), /API 错误/)
  } finally {
    https.request = originalRequest
  }
})

test('request 保留跨数据块的中文和 emoji', async () => {
  const { PassThrough } = require('node:stream')
  const originalRequest = https.request
  const expected = [{ reply: '缩短决策周期。中文🙂' }]
  const payload = Buffer.from(JSON.stringify({ code: '0', data: expected }))
  https.request = (options, callback) => ({
    on() {},
    end() {
      const response = new PassThrough()
      callback(response)
      // 每字节一块，确保覆盖中文和 emoji 的所有跨块边界。
      for (const byte of payload) response.write(Buffer.from([byte]))
      response.end()
    }
  })
  try {
    const client = new ApiClient()
    assert.deepEqual(await client.request({ path: '/x' }), expected)
  } finally {
    https.request = originalRequest
  }
})

test('客户、计划历史定位与提醒保留当前契约', async () => {
  const client = new ApiClient()
  const calls = []
  client.request = async (options) => { calls.push(options); return options }
  await client.getCustomerList()
  await client.getCustomerDetail('1')
  await client.getBeautyPlanView('2')
  await client.getBeautyPlanListByCustomer('3')
  await client.getLatestBeautyPlanByCustomer('4')
  await client.getBeautyPlanReminderBatches({ pageNum: 1, pageSize: 20 })
  await client.getBeautyPlanReminderBatch('5')
  assert.equal(calls[0].path, '/beautx-ai-voice/app/customer/pageV2')
  assert.equal(calls[1].path, '/beautx-ai-voice/app/customer/detailV2')
  assert.deepEqual(calls[2], { method: 'GET', path: '/beautx-ai-voice/followupReport/result/view', params: { visitId: '2' } })
  assert.equal(calls[3].params.customerId, '3')
  assert.equal(calls[4].path, '/beautx-ai-voice/followupReport/result/latest/4')
  assert.equal(calls[5].path, '/beautx-ai-voice/followupReport/reminder/batches')
  assert.equal(calls[6].path, '/beautx-ai-voice/followupReport/reminder/batch/5')
  assert.deepEqual(calls[5].params, { pageNum: 1, pageSize: 20 })
})

test('当前计划详情和状态只读，旧详情方法已删除', async () => {
  const { client, calls } = captureClient()
  assert.equal(client['getBeautyPlan' + 'ByVisit'], undefined)
  await client.getBeautyPlanView(longId)
  await client.getBeautyPlanGeneration(longId)
  await client.getBeautyPlanClickList({ followupReportId: longId })
  assert.deepEqual(calls[0], { method: 'GET', path: '/beautx-ai-voice/followupReport/result/view', params: { visitId: longId } })
  assert.deepEqual(calls[1], { method: 'GET', path: '/beautx-ai-voice/followupReport/generation', params: { visitId: longId } })
  assert.deepEqual(calls[2].params, { followupReportId: longId, pageNum: 1, pageSize: 20 })
  const count = calls.length
  for (const method of ['getBeautyPlanView', 'getBeautyPlanGeneration', 'getBeautyPlanListByCustomer', 'getLatestBeautyPlanByCustomer', 'getBeautyPlanReminderBatch']) {
    await assert.rejects(() => client[method](), /数字字符串/)
    await assert.rejects(() => client[method](Number.MAX_SAFE_INTEGER + 1), /安全整数/)
  }
  await assert.rejects(() => client.getBeautyPlanClickList(), /数字字符串/)
  assert.equal(calls.length, count)
})

test('计划当前结构、生成状态、空结果和提醒原文不转换不触发写操作', async () => {
  const client = new ApiClient()
  const copyText = '  提醒原文\n请跟进\n '
  const report = { id: longId, visitId: '123', revision: 2, generationStatus: 'READY',
    presentation: { skin: 'rose', colorPreset: 'mist-purple' },
    sections: [{ items: [{ reportId: '9007199254740995', reportTag: '建议', answer: '<原文> **不解析**' }] }] }
  const calls = []
  let response = report
  client.request = async options => { calls.push(options); return response }
  assert.strictEqual(await client.getBeautyPlanView('123'), report)
  for (const status of ['READY', 'GENERATING', 'FAILED']) {
    response = { status, revision: 2 }
    assert.strictEqual(await client.getBeautyPlanGeneration('123'), response)
  }
  response = null
  assert.equal(await client.getBeautyPlanView('123'), null)
  response = { copyText }
  assert.equal((await client.getBeautyPlanReminderBatch('1')).copyText, copyText)
  assert.ok(calls.every(call => call.method === 'GET'))
})
