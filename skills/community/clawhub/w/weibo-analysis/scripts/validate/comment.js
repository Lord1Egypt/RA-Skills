const { assertChoice, assertIntegerRange } = require("./keyword");

const COMMENT_URL_MESSAGE =
  "无法识别微博评论入参。支持数字 mid、https://t.cn/*，以及 weibo.com/uid/mid、weibo.com/detail/mid、weibo.com/status/mid、m.weibo.cn/detail/mid、m.weibo.cn/status/mid";

const COMMENT_URL_PATTERNS = [
  /^(?:https?:\/\/)?(?:www\.)?weibo\.com\/\d+\/[A-Za-z0-9]+(?:[/?#].*)?$/i,
  /^(?:https?:\/\/)?(?:www\.)?weibo\.com\/(?:detail|status)\/[A-Za-z0-9]+(?:[/?#].*)?$/i,
  /^(?:https?:\/\/)?m\.weibo\.cn\/(?:detail|status)\/[A-Za-z0-9]+(?:[/?#].*)?$/i,
  /^(?:https?:\/\/)?t\.cn\/\S+$/i,
];

/**
 * 对齐用户端评论文档：数字 mid、t.cn 短链、列出的正文链接。
 * 主页 /u/{uid}、花名主页、站点根路径拒绝。
 * @param {unknown} input
 * @returns {string} 通过则返回 trim 后原文；否则空串
 */
function parseWeiboUrl(input) {
  const url = String(input ?? "").trim();
  const length = Array.from(url).length;
  if (length < 1 || length > 255) {
    return "";
  }
  if (/^\d+$/.test(url)) {
    return url;
  }
  if (COMMENT_URL_PATTERNS.some((re) => re.test(url))) {
    return url;
  }
  return "";
}

function assertCommentOptions(sort, limit) {
  sort = assertChoice(sort, [0, 1], "排序 sort");
  limit = assertIntegerRange(limit, 1, 10000, "评论数量 limit");
  return [sort, limit];
}

module.exports = { parseWeiboUrl, assertCommentOptions, COMMENT_URL_MESSAGE };
