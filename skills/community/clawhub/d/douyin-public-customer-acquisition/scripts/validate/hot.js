const HOT_CATEGORIES = [
  "default",
  "seeding",
  "fun",
  "social",
  "challenge",
];

/**
 * 校验热榜类目。显式非法值直接失败，不改写成 default。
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
