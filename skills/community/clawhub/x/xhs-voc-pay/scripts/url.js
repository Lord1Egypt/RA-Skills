const { COMMENT_EXPIRED_AT_MAX_DAYS } = require("./config");

const NOTE_ID_RE = /^[0-9a-f]{24}$/i;
const USER_ID_RE = /^(?:[0-9a-f]{24}|[0-9a-f]{29})$/i;

const SHORT_PREFIXES = [
  "https://xhslink.com/m/",
  "https://xhslink.com/o/",
  "https://xhslink.cn/m/",
  "https://xhslink.cn/o/",
];

const EXPLORE_PREFIX = "https://www.xiaohongshu.com/explore/";
const DISCOVERY_PREFIX = "https://www.xiaohongshu.com/discovery/item/";
const PROFILE_PREFIX = "https://www.xiaohongshu.com/user/profile/";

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

const XHS_URL_RE = new RegExp(
  `(?:https?:\\/\\/)?(?:(?:www\\.)?xiaohongshu\\.com\\/(?:explore|discovery\\/item|user\\/profile)\\/|xhslink\\.(?:com|cn)\\/(?:m|o)\\/)[^${URL_STOP_CLASS}]+`,
  "i",
);

function extractXiaohongshuUrl(raw) {
  if (typeof raw !== "string") return null;
  const m = raw.match(XHS_URL_RE);
  if (!m) return null;
  let url = m[0].replace(TRAILING_PUNCT, "");
  if (!url) return null;
  if (!/^https?:\/\//i.test(url)) url = "https://" + url;
  return url;
}

function isShortLink(url) {
  return SHORT_PREFIXES.some((prefix) => {
    const id = idAfter(url, prefix);
    return id !== null && /^[0-9A-Za-z_-]{1,128}$/.test(id);
  });
}

function isNoteId(value) {
  return NOTE_ID_RE.test(value);
}

function isUserId(value) {
  return USER_ID_RE.test(value);
}

function idAfter(url, prefix) {
  if (!url.startsWith(prefix)) return null;
  const rest = url.slice(prefix.length);
  return rest.split(/[/?#]/)[0];
}

function scrubUrlDecorators(url) {
  let text = String(url).trim().replace(LEADING_PUNCT, "");
  const cut = text.search(INLINE_CUT);
  if (cut >= 0) text = text.slice(0, cut);
  return text.replace(TRAILING_PUNCT, "").trim();
}

function normalizeUrl(url) {
  if (typeof url !== "string") return "";
  const extracted = extractXiaohongshuUrl(url);
  url = extracted || scrubUrlDecorators(url);
  if (url === "") return "";
  if (isNoteId(url) || isUserId(url)) return url;
  url = url.replace(/^https?:\/\//i, "https://");
  url = url.replace(/^https:\/\/([^/?#]+)/i, (_, host) => "https://" + host.toLowerCase());
  url = url.replace(/^https:\/\/xiaohongshu\.com\//, "https://www.xiaohongshu.com/");
  url = url.replace(
    /^https:\/\/www\.xiaohongshu\.com(\/(?:explore|discovery\/item|user\/profile))(?=\/)/i,
    (_, pathPrefix) => "https://www.xiaohongshu.com" + pathPrefix.toLowerCase(),
  );
  url = url.replace(
    /^https:\/\/xhslink\.(com|cn)(\/(?:m|o))(?=\/)/i,
    (_, tld, pathPrefix) => "https://xhslink." + tld + pathPrefix.toLowerCase(),
  );
  if (!url.startsWith("https://") || url.includes(" ")) return "";
  return url;
}

function isDetailUrl(url) {
  url = normalizeUrl(url);
  if (!url) return false;
  if (isNoteId(url)) return true;
  const exploreId = idAfter(url, EXPLORE_PREFIX);
  if (exploreId !== null) return isNoteId(exploreId);
  const discoveryId = idAfter(url, DISCOVERY_PREFIX);
  if (discoveryId !== null) return isNoteId(discoveryId);
  return isShortLink(url);
}

function isCommentUrl(url) {
  return isDetailUrl(url);
}

function isProfileUrl(url) {
  url = normalizeUrl(url);
  if (!url) return false;
  if (isUserId(url)) return true;
  const profileId = idAfter(url, PROFILE_PREFIX);
  if (profileId !== null) return isUserId(profileId);
  return isShortLink(url);
}

/** 裸 24 位 hex 既可能是笔记也可能是博主，付费试错成本高，要求完整链接或 29 位博主 id。 */
function isBareAmbiguous24Id(url) {
  const normalized = normalizeUrl(url);
  return Boolean(normalized && isNoteId(normalized));
}

const BARE_24_ID_MESSAGE =
  "裸 24 位 id 无法区分笔记与博主。请提供完整链接（https://www.xiaohongshu.com/explore/…、…/discovery/item/… 或 …/user/profile/…），或说明用途后再查；博主也可用 29 位 user_id";

function parseNoteUrl(url) {
  if (isBareAmbiguous24Id(url)) return "";
  if (!isDetailUrl(url)) return "";
  return normalizeUrl(url);
}

function parseProfileUrl(url) {
  if (isBareAmbiguous24Id(url)) return "";
  if (!isProfileUrl(url)) return "";
  return normalizeUrl(url);
}

function defaultExpiredAt() {
  const shifted = new Date(Date.now() + 8 * 60 * 60 * 1000);
  const probe = new Date(
    Date.UTC(shifted.getUTCFullYear() - 6, shifted.getUTCMonth(), shifted.getUTCDate()),
  );
  const year = probe.getUTCFullYear();
  const month = String(probe.getUTCMonth() + 1).padStart(2, "0");
  const day = String(probe.getUTCDate()).padStart(2, "0");
  return `${year}-${month}-${day} 00:00:00`;
}

function assertExpiredAt(value) {
  if (value === undefined || value === null || value === "") return undefined;
  const text = String(value).trim();
  if (/^\d+$/.test(text)) {
    const days = Number(text);
    if (!Number.isInteger(days) || days < 1) {
      const error = new Error(
        `expired_at ${value} 无效, 天数须为 1-${COMMENT_EXPIRED_AT_MAX_DAYS} 的整数, 或 YYYY-MM-DD HH:mm:ss`,
      );
      error.code = "INVALID_ARGS";
      throw error;
    }
    if (days > COMMENT_EXPIRED_AT_MAX_DAYS) {
      const error = new Error(
        `expired_at ${value} 天数过大, 最多约6年(${COMMENT_EXPIRED_AT_MAX_DAYS}天), 勿传Unix时间戳`,
      );
      error.code = "INVALID_ARGS";
      throw error;
    }
    return String(days);
  }
  const matched = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})$/.exec(text);
  if (!matched) {
    const error = new Error(
      `expired_at ${value} 无效, 天数须为 1-${COMMENT_EXPIRED_AT_MAX_DAYS} 的整数, 或 YYYY-MM-DD HH:mm:ss`,
    );
    error.code = "INVALID_ARGS";
    throw error;
  }
  const year = Number(matched[1]);
  const month = Number(matched[2]);
  const day = Number(matched[3]);
  const hour = Number(matched[4]);
  const minute = Number(matched[5]);
  const second = Number(matched[6]);
  const daysInMonth = new Date(Date.UTC(year, month, 0)).getUTCDate();
  if (
    month < 1 ||
    month > 12 ||
    day < 1 ||
    day > daysInMonth ||
    hour > 23 ||
    minute > 59 ||
    second > 59
  ) {
    const error = new Error(`expired_at ${value} 不是有效的日期时间`);
    error.code = "INVALID_ARGS";
    throw error;
  }
  if (year < 2000) {
    const error = new Error(`expired_at ${value} 不能早于2000-01-01`);
    error.code = "INVALID_ARGS";
    throw error;
  }
  const shiftedNow = new Date(Date.now() + 8 * 60 * 60 * 1000);
  const expireProbe = Date.UTC(year, month - 1, day, hour, minute, second);
  const nowProbe = Date.UTC(
    shiftedNow.getUTCFullYear(),
    shiftedNow.getUTCMonth(),
    shiftedNow.getUTCDate(),
    shiftedNow.getUTCHours(),
    shiftedNow.getUTCMinutes(),
    shiftedNow.getUTCSeconds(),
  );
  if (expireProbe > nowProbe) {
    const error = new Error(`expired_at ${value} 不能是未来时间`);
    error.code = "INVALID_ARGS";
    throw error;
  }
  return text;
}

const NOTE_URL_MESSAGE =
  "无法识别笔记链接。支持 https://www.xiaohongshu.com/explore/{id}、https://www.xiaohongshu.com/discovery/item/{id}、https://xhslink.com/o/*、https://xhslink.cn/o/*、https://xhslink.com/m/*、https://xhslink.cn/m/*。不要只传裸 24 位 id。博主主页请改用作品命令";

const PROFILE_URL_MESSAGE =
  "无法识别博主主页链接或 user_id。支持 https://www.xiaohongshu.com/user/profile/{user_id}、短链，或 29 位十六进制 user_id。不要只传裸 24 位 id。笔记链接请改用详情或评论";

module.exports = {
  extractXiaohongshuUrl,
  normalizeUrl,
  isDetailUrl,
  isCommentUrl,
  isProfileUrl,
  isBareAmbiguous24Id,
  parseNoteUrl,
  parseProfileUrl,
  assertExpiredAt,
  defaultExpiredAt,
  NOTE_URL_MESSAGE,
  PROFILE_URL_MESSAGE,
  BARE_24_ID_MESSAGE,
};
