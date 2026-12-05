function object(value, name = 'params') {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new TypeError(`${name} 必须是对象`)
  }
  return value
}

function id(value, name = 'id') {
  if ((typeof value === 'string' && /^[1-9]\d*$/.test(value)) ||
      (Number.isSafeInteger(value) && value > 0)) return value
  throw new TypeError(`${name} 必须是正整数或十进制 ID 字符串（长 ID 请用字符串）`)
}

function ids(value, name = 'targetUserIds') {
  if (!Array.isArray(value)) throw new TypeError(`${name} 必须是数组`)
  value.forEach(item => id(item, name))
  return value
}

function pagination(params, page = 'page', size = 'size') {
  for (const key of [page, size]) {
    if (!Number.isSafeInteger(params[key]) || params[key] < 1) {
      throw new TypeError(`${key} 必须是正整数`)
    }
  }
  return params
}

function text(value, name) {
  if (typeof value !== 'string') throw new TypeError(`${name} 必须是字符串`)
  return value
}

module.exports = { object, id, ids, pagination, text }
