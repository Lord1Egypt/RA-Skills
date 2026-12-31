/**
 * 结果数组只保留普通对象。null / 字符串 / 数组元素跳过，避免违反信封 schema。
 * @param {unknown} data
 * @returns {object[]}
 */
function keepObjectItems(data) {
  if (!Array.isArray(data)) return [];
  return data.filter(
    (item) => item && typeof item === "object" && !Array.isArray(item),
  );
}

module.exports = { keepObjectItems };
