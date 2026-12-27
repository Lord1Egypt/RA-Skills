/**
 * TikTok 链接归一。
 * 作品：主页 / @用户名 / 整段 MS4w sec_uid。
 * 评论：/video/数字id 或纯数字 aweme_id。
 * 短链 vm/vt/t、图文 /photo/ 本地拒绝。
 * parse* 失败返回空串，由 run.js 用 PROFILE_MESSAGE / VIDEO_MESSAGE 提示。
 */

const PROFILE_MESSAGE =
  "无法识别博主主页。支持 https://www.tiktok.com/@用户名 、@用户名，或整段 MS4w 开头的 sec_uid。视频链接请交给评论命令。vm、vt、/t/ 短链请先换成标准主页链接；/photo/ 图文不支持";
const VIDEO_MESSAGE =
  "无法识别视频。支持 https://www.tiktok.com/@用户名/video/数字id ，或纯数字 aweme_id。主页和 sec_uid 请交给作品命令。vm、vt、/t/ 短链请先换成标准视频链接或数字 id；/photo/ 图文不支持";

const SEC_UID_RE = /^MS4w[A-Za-z0-9_\-=+]{8,}$/;
const BARE_UNIQUE_ID_RE = /^@?[A-Za-z0-9._]{2,24}$/;
const PATH_UNIQUE_ID_RE = /^[A-Za-z0-9._]{1,64}$/;
const AWEME_ID_RE = /^\d{1,64}$/;

const LEADING_PUNCT = /^[<("'`「『“”‘’【《〈［〔\[]+/u;
const INLINE_CUT = /[「」『』“”‘’《》〈〉]/u;
const TRAILING_PUNCT =
  /[\/.,;:!?"'，。！？；：、）】》>「」『』“”‘’《》〈〉［］〔〕〖〗…—～·]+$/u;

const URL_STOP_CLASS =
  '\\s"\'<>`' +
  "\\u4e00-\\u9fff" +
  "，。！？、；：（）【】" +
  "「」『』“”‘’《》〈〉" +
  "［］〔〕〖〗…—～·";

const TT_URL_RE = new RegExp(
  `(?:https?:\\/\\/)?(?:(?:www\\.|m\\.)?tiktok\\.com\\/)[^${URL_STOP_CLASS}]+`,
  "i",
);

function codePointLength(value) {
  return Array.from(value).length;
}

function scrubUrlDecorators(raw) {
  let text = String(raw).trim().replace(LEADING_PUNCT, "");
  const cut = text.search(INLINE_CUT);
  if (cut >= 0) text = text.slice(0, cut);
  return text.replace(TRAILING_PUNCT, "").trim();
}

function maybeDecode(text) {
  if (!text.includes("%")) return text;
  try {
    return decodeURIComponent(text);
  } catch (_) {
    return text;
  }
}

function extractTiktokUrl(raw) {
  if (typeof raw !== "string") return null;
  const m = raw.match(TT_URL_RE);
  if (!m) return null;
  let url = m[0].replace(TRAILING_PUNCT, "");
  if (!url) return null;
  if (!/^https?:\/\//i.test(url)) url = "https://" + url;
  return url;
}

function toUrl(text) {
  let value = text;
  if (!/^https?:\/\//i.test(value)) {
    if (/^(?:www\.|m\.|vm\.|vt\.)?tiktok\.com\//i.test(value)) {
      value = "https://" + value;
    } else {
      return null;
    }
  }
  value = value.replace(/^http:\/\//i, "https://");
  let parsed;
  try {
    parsed = new URL(value);
  } catch (_) {
    return null;
  }
  parsed.protocol = "https:";
  let host = parsed.hostname.toLowerCase();
  if (host === "tiktok.com" || host === "m.tiktok.com") host = "www.tiktok.com";
  parsed.hostname = host;
  return parsed;
}

function isShortHost(host) {
  return host === "vm.tiktok.com" || host === "vt.tiktok.com";
}

function hasLetterOrDigit(value) {
  return /[A-Za-z0-9]/.test(value);
}

function canonicalProfile(uniqueId) {
  return "https://www.tiktok.com/@" + uniqueId;
}

function canonicalVideo(uniqueId, awemeId) {
  return `https://www.tiktok.com/@${uniqueId}/video/${awemeId}`;
}

function prepareInput(raw) {
  if (typeof raw !== "string") return "";
  const extracted = extractTiktokUrl(raw);
  return maybeDecode(scrubUrlDecorators(extracted || raw));
}

function parseProfileUrl(raw) {
  const text = prepareInput(raw);
  if (!text || /\s/.test(text)) return "";
  if (AWEME_ID_RE.test(text)) return "";
  if (text.startsWith("MS4w")) {
    if (!SEC_UID_RE.test(text)) return "";
    if (codePointLength(text) > 255) return "";
    return text;
  }

  const bareUniqueId = text.replace(/^@/, "");
  if (
    BARE_UNIQUE_ID_RE.test(text) &&
    hasLetterOrDigit(bareUniqueId) &&
    !/tiktok\.com/i.test(text)
  ) {
    const url = canonicalProfile(bareUniqueId);
    return codePointLength(url) <= 255 ? url : "";
  }

  const parsed = toUrl(text);
  if (!parsed) return "";
  if (isShortHost(parsed.hostname) || /^\/t\//i.test(parsed.pathname)) return "";
  if (parsed.hostname !== "www.tiktok.com") return "";
  if (/\/photo\//i.test(parsed.pathname)) return "";
  if (/\/video\//i.test(parsed.pathname)) return "";

  const matched = parsed.pathname.match(/^\/@([^/]+)\/?$/);
  if (!matched || !PATH_UNIQUE_ID_RE.test(matched[1]) || !hasLetterOrDigit(matched[1])) {
    return "";
  }
  const url = canonicalProfile(matched[1]);
  return codePointLength(url) <= 255 ? url : "";
}

function parseVideoUrl(raw) {
  const text = prepareInput(raw);
  if (!text || /\s/.test(text)) return "";
  if (text.startsWith("MS4w")) return "";
  if (AWEME_ID_RE.test(text)) {
    return codePointLength(text) <= 255 ? text : "";
  }
  if (BARE_UNIQUE_ID_RE.test(text) && !/tiktok\.com/i.test(text)) return "";

  const parsed = toUrl(text);
  if (!parsed) return "";
  if (isShortHost(parsed.hostname) || /^\/t\//i.test(parsed.pathname)) return "";
  if (parsed.hostname !== "www.tiktok.com") return "";
  if (/\/photo\//i.test(parsed.pathname)) return "";

  const matched = parsed.pathname.match(/^\/@([^/]+)\/video\/([^/]+)\/?$/i);
  if (!matched) return "";
  const uniqueId = matched[1];
  const awemeId = matched[2];
  if (!AWEME_ID_RE.test(awemeId)) return "";
  if (PATH_UNIQUE_ID_RE.test(uniqueId) && hasLetterOrDigit(uniqueId)) {
    const url = canonicalVideo(uniqueId, awemeId);
    return codePointLength(url) <= 255 ? url : "";
  }
  return awemeId;
}

module.exports = {
  extractTiktokUrl,
  parseProfileUrl,
  parseVideoUrl,
  PROFILE_MESSAGE,
  VIDEO_MESSAGE,
};
