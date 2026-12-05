const { object, pagination, text } = require('./validation')

class KnowledgeApi {
  #request

  constructor(request) {
    this.#request = request
  }

  async getFiles(params = {}) {
    object(params)
    const { page = 1, size = 10, keyword } = params
    const query = pagination({ page, size })
    if (keyword !== undefined) query.keyword = text(keyword, 'keyword')
    return this.#request({ method: 'GET', path: '/wangke-resources/files/list', params: query })
  }

  async getRecentUpdated() {
    return this.#request({ method: 'POST', path: '/wangke-resources/files/recent/updated-list', params: {} })
  }

  async getRecentVisited() {
    return this.#request({ method: 'POST', path: '/wangke-resources/files/recent/records-list', params: {} })
  }
}

module.exports = KnowledgeApi
