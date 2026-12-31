const LEADING_PUNCT = /^[<("'`「『“”‘’【《〈［〔\[]+/;
const INLINE_CUT = /[「」『』“”‘’《》〈〉]/;
const TRAILING_PUNCT =
  /[\/#.,;:!?"'，。！？；：、）】》「」『』“”‘’《》〈〉［］〔〕〖〗…—～·]+$/;

const URL_STOP_CLASS =
  '\\s"\'<>`' +
  "\\u4e00-\\u9fff" +
  "，。！？、；：（）【】" +
  "「」『』“”‘’《》〈〉" +
  "［］〔〕〖〗…—～·";

const WEIBO_URL_RE = new RegExp(
  `(?:https?:\\/\\/)?(?:(?:www\\.|m\\.)?weibo\\.(?:com|cn)\\/)[^${URL_STOP_CLASS}]+`,
  "i",
);

const WEIBO_MESSAGE =
  "请提供微博链接（含 weibo.com/ 或 weibo.cn/），例如 weibo.com/detail/…、weibo.com/<uid>/<mid>、m.weibo.cn/detail/…";

function extractWeiboUrl(raw) {
  if (typeof raw !== "string") return null;
  const m = raw.match(WEIBO_URL_RE);
  if (!m) return null;
  let url = m[0].replace(TRAILING_PUNCT, "");
  if (!url) return null;
  if (!/^https?:\/\//i.test(url)) url = "https://" + url;
  return url;
}

function scrubUrlDecorators(url) {
  let text = String(url).trim().replace(LEADING_PUNCT, "");
  const cut = text.search(INLINE_CUT);
  if (cut >= 0) text = text.slice(0, cut);
  return text.replace(TRAILING_PUNCT, "").trim();
}

function normalizeUrl(url) {
  if (typeof url !== "string") return "";
  const extracted = extractWeiboUrl(url);
  url = extracted || scrubUrlDecorators(url);
  if (url === "") return "";
  url = url.replace(/^https?:\/\//i, "https://");
  url = url.replace(/^https:\/\/([^/?#]+)/i, (_, host) => "https://" + host.toLowerCase());
  if (!url.startsWith("https://") || url.includes(" ")) return "";
  return url;
}

/** 微博评论链接：保留 query（与 TOKEN 版 / 后端 skillpay 一致），只校验主机路径。 */
function parseWeiboUrl(raw) {
  const url = normalizeUrl(raw);
  if (!url) return "";
  if ([...url].length > 255) return "";
  const lower = url.toLowerCase();
  if (!lower.includes("weibo.com/") && !lower.includes("weibo.cn/")) return "";
  return url;
}

const POST_URL_MESSAGE =
  "无法识别微博博主主页或 UID。支持纯数字 UID（至少 5 位）、https://weibo.com/u/{uid}、https://m.weibo.cn/u/{uid}、https://weibo.com/{uid}。花名主页和正文链接不支持";

/**
 * 对齐后端 PostUID / TOKEN 版：纯数字 UID、weibo.com/u/{uid}、m.weibo.cn/u/{uid}、weibo.com/{uid}。
 * @returns {string} 抽出的数字 uid；无法识别时为空串
 */
function extractPostUid(input) {
  let source = String(input ?? "").trim();
  if (!source || [...source].length > 255) {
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
  if (parts.length === 2 && parts[0].toLowerCase() === "u" && /^\d{5,}$/.test(parts[1])) {
    return parts[1];
  }
  if (parts.length === 1 && /^\d{5,}$/.test(parts[0])) {
    return parts[0];
  }
  return "";
}

/**
 * 校验通过返回要提交上游的 url（原样或从分享文案抽出的主页链接）；失败返回空串。
 * 与 TOKEN 版一致：校验通过后提交原始入参（trim），不改写成纯 UID。
 */
function parsePostUrl(input) {
  const raw = String(input ?? "").trim();
  if (extractPostUid(raw)) {
    return raw;
  }
  const extracted = extractWeiboUrl(raw);
  if (extracted && extractPostUid(extracted)) {
    return extracted;
  }
  return "";
}

module.exports = {
  extractWeiboUrl,
  normalizeUrl,
  parseWeiboUrl,
  WEIBO_MESSAGE,
  extractPostUid,
  parsePostUrl,
  POST_URL_MESSAGE,
};
