const HOT_CATEGORIES = [
  "default",
  "fun",
  "social",
  "useful",
  "challenge",
];

/**
 * 校验热榜类目。省略时由 CLI 默认 default。
 * 显式非法值、中文别名、大小写变体直接失败，不改写成 default。
 * @param {string} category
 * @returns {string}
 */
function assertHotCategory(category) {
  const value = String(category ?? "").trim();
  if (!HOT_CATEGORIES.includes(value)) {
    throw new Error(
      `热榜类目 ${category} 无效, 允许: ${HOT_CATEGORIES.join(", ")}`,
    );
  }
  return value;
}

module.exports = { HOT_CATEGORIES, assertHotCategory };
