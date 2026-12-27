const PROFILE_PREFIX = "https://www.kuaishou.com/profile/";
const VIDEO_PREFIX = "https://www.kuaishou.com/short-video/";
const SHORT_PREFIX = "https://v.kuaishou.com/";
const ID_RE = /^[A-Za-z0-9_-]+$/;
const VIDEO_ID_RE = /^3x[A-Za-z0-9_-]+$/;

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

const KS_URL_RE = new RegExp(
  `(?:https?:\\/\\/)?(?:(?:www\\.)?kuaishou\\.com\\/(?:profile|short-video)\\/|v\\.kuaishou\\.com\\/)[^${URL_STOP_CLASS}]+`,
  "i",
);

const PROFILE_MESSAGE =
  "无法识别博主主页。支持 https://www.kuaishou.com/profile/{id}，或纯数字 user_id。裸的 3x 视频 id 请交给评论命令";
const VIDEO_MESSAGE =
  "无法识别视频链接。支持 https://www.kuaishou.com/short-video/{id}、https://v.kuaishou.com/*，或 3x 开头的视频 id。博主主页和纯数字 user_id 请交给作品命令";
const BARE_3X_MESSAGE =
  "裸的 3x id 可能是视频也可能来自主页路径。请说明是要看评论还是博主作品，或发完整链接（…/short-video/… 或 …/profile/…）";

function codePointLength(value) {
  return Array.from(value).length;
}

function extractKuaishouUrl(raw) {
  if (typeof raw !== "string") return null;
  const m = raw.match(KS_URL_RE);
  if (!m) return null;
  let url = m[0].replace(TRAILING_PUNCT, "");
  if (!url) return null;
  if (!/^https?:\/\//i.test(url)) url = "https://" + url;
  return url;
}

function scrubUrlDecorators(raw) {
  let text = String(raw).trim().replace(LEADING_PUNCT, "");
  const cut = text.search(INLINE_CUT);
  if (cut >= 0) text = text.slice(0, cut);
  return text.replace(TRAILING_PUNCT, "").trim();
}

function normalizeUrl(raw) {
  if (typeof raw !== "string") return "";
  const extracted = extractKuaishouUrl(raw);
  let url = scrubUrlDecorators(extracted || raw);
  if (!url || /\s/.test(url)) return "";
  if (/^\d+$/.test(url)) return url;
  if (VIDEO_ID_RE.test(url)) return url;

  url = url.replace(/^https?:\/\//i, "https://");
  url = url.replace(/^https:\/\/([^/?#]+)/i, (_, host) => "https://" + host.toLowerCase());
  url = url.replace(/^https:\/\/kuaishou\.com\//, "https://www.kuaishou.com/");
  url = url.replace(
    /^https:\/\/www\.kuaishou\.com\/(profile|short-video)(?=\/)/i,
    (_, pathPrefix) => "https://www.kuaishou.com/" + pathPrefix.toLowerCase(),
  );
  url = url.split("#")[0].split("?")[0].replace(/\/+$/, "");
  if (!url.startsWith("https://")) return "";
  return url;
}

function idAfter(url, prefix) {
  if (!url.startsWith(prefix)) return "";
  return url.slice(prefix.length).split(/[/?#]/)[0];
}

function isProfileUrl(raw) {
  const url = normalizeUrl(raw);
  if (!url) return false;
  if (/^\d+$/.test(url)) return codePointLength(url) <= 255;
  const id = idAfter(url, PROFILE_PREFIX);
  return ID_RE.test(id) && codePointLength(url) <= 255;
}

function isVideoUrl(raw) {
  const url = normalizeUrl(raw);
  if (!url || codePointLength(url) > 255) return false;
  if (VIDEO_ID_RE.test(url)) return true;
  if (ID_RE.test(idAfter(url, VIDEO_PREFIX))) return true;
  if (url.startsWith(SHORT_PREFIX)) {
    const rest = url.slice(SHORT_PREFIX.length);
    return /^[A-Za-z0-9_-]+(?:\/[A-Za-z0-9_-]+)*$/.test(rest);
  }
  return false;
}

/** 裸 3x 既可能是视频 id，也可能从主页路径拆出；付费试错成本高，要求说明用途或完整链接。 */
function isBareAmbiguous3x(raw) {
  if (typeof raw !== "string") return false;
  const text = scrubUrlDecorators(raw);
  if (!VIDEO_ID_RE.test(text)) return false;
  if (extractKuaishouUrl(raw)) return false;
  return true;
}

function parseProfileUrl(raw) {
  if (isBareAmbiguous3x(raw)) return "";
  if (!isProfileUrl(raw)) return "";
  const url = normalizeUrl(raw);
  if (codePointLength(url) > 255) return "";
  if (/^\d+$/.test(url)) return url;
  return PROFILE_PREFIX + idAfter(url, PROFILE_PREFIX);
}

function parseVideoUrl(raw) {
  // 路由已选定评论时允许裸 3x 视频 id
  if (!isVideoUrl(raw)) return "";
  const url = normalizeUrl(raw);
  if (codePointLength(url) > 255) return "";
  if (VIDEO_ID_RE.test(url)) return url;
  const videoId = idAfter(url, VIDEO_PREFIX);
  if (videoId) return VIDEO_PREFIX + videoId;
  return url;
}

module.exports = {
  extractKuaishouUrl,
  normalizeUrl,
  isProfileUrl,
  isVideoUrl,
  isBareAmbiguous3x,
  parseProfileUrl,
  parseVideoUrl,
  PROFILE_MESSAGE,
  VIDEO_MESSAGE,
  BARE_3X_MESSAGE,
};
