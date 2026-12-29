function normalizeKeyword(keyword) {
  if (typeof keyword !== "string") return "";
  return keyword
    .replace(/[\u0000-\u001f\u007f\u200b-\u200f\ufeff]/g, "")
    .replace(/[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE00}-\u{FE0F}]/gu, "")
    .replace(/\s+/g, " ")
    .trim();
}

function keywordError(keyword) {
  if (typeof keyword !== "string" || keyword.trim() === "") {
    return "搜索关键词不能为空";
  }
  const text = keyword.trim();
  if ([...text].length < 1 || [...text].length > 50) {
    return "搜索关键词长度须为 1-50 个字符";
  }
  if (/[<>"'&]/.test(text)) {
    return "搜索关键词包含特殊字符, 请输入普通关键词, 例如: AI 教程";
  }
  if (
    /https?:\/\//i.test(text) ||
    /www\./i.test(text) ||
    /weibo\.com/i.test(text) ||
    /weibo\.cn/i.test(text)
  ) {
    return "搜索关键词不能是链接, 请输入普通关键词, 例如: AI 教程";
  }
  return "";
}

module.exports = {
  normalizeKeyword,
  keywordError,
};
