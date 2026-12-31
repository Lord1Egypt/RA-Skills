/**
 * 结果数组只保留普通对象元素，丢掉 null / 字符串 / 数组等脏值。
 */

function isResultObject(item) {
  return Boolean(item) && typeof item === "object" && !Array.isArray(item);
}

/**
 * @param {unknown} list
 * @returns {object[]}
 */
function keepResultObjects(list) {
  if (!Array.isArray(list)) return [];
  return list.filter(isResultObject);
}

/**
 * 评论楼中楼同样只保留对象。
 * @param {unknown} list
 * @returns {object[]}
 */
function sanitizeCommentResults(list) {
  return keepResultObjects(list).map((item) => {
    if (!Array.isArray(item.comments)) return item;
    return { ...item, comments: sanitizeCommentResults(item.comments) };
  });
}

/**
 * 博主微博 results 是对象；只清洗 post 数组。
 * @param {object} data
 * @returns {object}
 */
function sanitizePostResults(data) {
  const results = { ...data };
  if (Array.isArray(results.post)) {
    results.post = keepResultObjects(results.post);
  }
  return results;
}

module.exports = {
  isResultObject,
  keepResultObjects,
  sanitizeCommentResults,
  sanitizePostResults,
};
