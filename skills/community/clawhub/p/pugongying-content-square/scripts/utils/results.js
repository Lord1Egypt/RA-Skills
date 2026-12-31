/**
 * 成功信封的 results 必须是对象数组（见 assets/output_envelope.schema.json）。
 * 上游数组若混入 null / 字符串 / 数组等非对象元素，跳过以免输出不合规。
 * @param {unknown} list
 * @returns {unknown}
 */
function keepObjectItems(list) {
  if (!Array.isArray(list)) return list;
  return list.filter(
    (item) => item != null && typeof item === "object" && !Array.isArray(item),
  );
}

module.exports = {
  keepObjectItems,
};
