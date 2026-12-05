const { object, id, ids, pagination, text } = require('./validation')
const base = '/staff/app/sales-center/staff'

class StaffApi {
  #request

  constructor(request) {
    this.#request = request
  }

  async getOptions() {
    return this.#request({ method: 'GET', path: `${base}/options/progressive` })
  }

  async getList(params = {}) {
    object(params)
    const body = pagination({ sortField: 'latest_activity_time', sortOrder: 'desc', pageNum: 1, pageSize: 20, ...params }, 'pageNum', 'pageSize')
    return this.#request({ method: 'POST', path: `${base}/page/progressive`, params: body })
  }

  async getCardData(targetUserIds) {
    return this.#request({ method: 'POST', path: `${base}/card-data/batch`, params: { targetUserIds: ids(targetUserIds) } })
  }

  async search(keyword, params = {}) {
    object(params)
    const body = pagination({ pageNum: 1, pageSize: 12, ...params, keyword: text(keyword, 'keyword') }, 'pageNum', 'pageSize')
    return this.#request({ method: 'POST', path: `${base}/search/page`, params: body })
  }

  async getHeader(targetUserId) {
    return this.#request({ method: 'GET', path: `${base}/${id(targetUserId, 'targetUserId')}/detail/header` })
  }

  async getLatestSummary(targetUserId) {
    return this.#request({ method: 'GET', path: `${base}/${id(targetUserId, 'targetUserId')}/summary/latest` })
  }
}

module.exports = StaffApi
