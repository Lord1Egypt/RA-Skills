const { assertIntegerRange } = require("./keyword");

const POST_URL_MESSAGE =
  "无法识别微博博主主页或 UID。支持纯数字 UID（至少 5 位）、https://weibo.com/u/{uid}、https://m.weibo.cn/u/{uid}、https://weibo.com/{uid}。花名主页和正文链接不支持";

/**
 * 对齐后端 PostUID：纯数字 UID、weibo.com/u/{uid}、m.weibo.cn/u/{uid}、weibo.com/{uid}。
 * @returns {string} 抽出的数字 uid；无法识别时为空串
 */
function extractPostUid(input) {
  let source = String(input ?? "").trim();
  if (!source || Array.from(source).length > 255) {
    return "";
  }
  if (/^\d{5,}$/.test(source)) {
    return source;
  }
  if (source.startsWith("//")) {
    source = "https:" + source;
  } else if (
    !source.includes("://") &&
    (source.includes("weibo.com") || source.includes("weibo.cn"))
  ) {
    source = "https://" + source.replace(/^\/+/, "");
  }
  let u;
  try {
    u = new URL(source);
  } catch {
    return "";
  }
  const host = String(u.hostname || "").toLowerCase();
  if (!host.endsWith("weibo.cn") && !host.endsWith("weibo.com")) {
    return "";
  }
  const parts = String(u.pathname || "")
    .split("/")
    .filter(Boolean);
  if (
    parts.length === 2 &&
    parts[0].toLowerCase() === "u" &&
    /^\d{5,}$/.test(parts[1])
  ) {
    return parts[1];
  }
  if (parts.length === 1 && /^\d{5,}$/.test(parts[0])) {
    return parts[0];
  }
  return "";
}

/** @returns {string} 校验通过返回 trim 后的原始入参（原样提交上游）；失败返回空串 */
function parsePostUrl(input) {
  const raw = String(input ?? "").trim();
  if (!extractPostUid(raw)) {
    return "";
  }
  return raw;
}

function assertPostOptions(limit) {
  return assertIntegerRange(limit, 0, 10000, "作品数量 limit");
}

function postUrlToName(url) {
  const uid = extractPostUid(url);
  if (uid) return uid;
  return (
    String(url ?? "")
      .replace(/[^a-zA-Z0-9._-]+/g, "_")
      .slice(0, 64) || "post"
  );
}

module.exports = {
  POST_URL_MESSAGE,
  extractPostUid,
  parsePostUrl,
  assertPostOptions,
  postUrlToName,
};
