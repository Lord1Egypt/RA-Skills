/**
 * 关键词校验。长度按 Unicode 码点，与 Go 端 utf8.RuneCount 一致。
 * 保留 emoji（TikTok 搜索常用）；不剥 emoji。
 */

function codePointLength(value) {
  return Array.from(value).length;
}

function normalizeKeyword(keyword) {
  if (typeof keyword !== "string") return "";
  return keyword
    .replace(/[\u0000-\u001f\u007f\u200b-\u200f\ufeff]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function keywordError(keyword) {
  if (typeof keyword !== "string" || keyword.trim() === "") {
    return "搜索关键词不能为空";
  }
  const text = keyword.trim();
  const length = codePointLength(text);
  if (length < 1 || length > 100) {
    return "搜索关键词长度须为 1-100 个字符";
  }
  if (/[<>"']/.test(text)) {
    return "搜索关键词不能包含 < > \" '";
  }
  if (
    /https?:\/\//i.test(text) ||
    /tiktok\.com/i.test(text) ||
    /www\./i.test(text)
  ) {
    return "搜索关键词不能是链接。博主主页请用 post-cli，视频评论请用 comment-cli";
  }
  return "";
}

module.exports = {
  normalizeKeyword,
  keywordError,
};
