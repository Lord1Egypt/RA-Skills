const { object, id, text } = require('./validation')

const cards = Object.freeze({
  visit: '/quantum/data/visit',
  intent: '/quantum/data/intent/card',
  resistance: '/quantum/data/resistance-point',
  portrait: '/quantum/data/portrait-insight/card',
  deal: '/quantum/data/deal/card',
  follow: '/quantum/data/follow',
  jobPerformance: '/quantum/data/job-performance',
  workQuality: '/quantum/work/quality/stat',
  workQualityUser: '/quantum/work/quality/user/stat',
  visitTimer: '/quantum/visit/timer/stat',
  visitTimerAvg: '/quantum/visit/timer/avg/stat',
  rhetoric: '/quantum/rhetoric/card-stat',
  riskAll: '/quantum/risk/all/stat',
  risk: '/quantum/risk/stat'
})

class DataApi {
  #request

  constructor(request) {
    this.#request = request
  }

  async getTemplates() {
    return this.#request({ method: 'GET', path: '/quantum/card/template/list' })
  }

  async getTemplate(templateId) {
    id(templateId, 'templateId')
    return this.#request({ method: 'GET', path: `/quantum/card/template/${templateId}`, params: { templateId } })
  }

  async getCard(kind, params) {
    if (typeof kind !== 'string' || !Object.hasOwn(cards, kind)) throw new TypeError('未知卡片 kind')
    object(params)
    for (const field of ['tenantId', 'estateId']) {
      if (params[field] !== undefined) id(params[field], field)
    }
    if (params.config !== undefined) text(params.config, 'config')
    if (params.customerParam !== undefined) object(params.customerParam, 'customerParam')
    return this.#request({ method: 'POST', path: cards[kind], params })
  }
}

module.exports = DataApi
