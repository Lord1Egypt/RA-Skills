const URL_STOP_CLASS =
  '\\s"\'<>`' +
  "\\u4e00-\\u9fff" +
  "，。！？、；：（）【】" +
  "「」『』“”‘’《》〈〉" +
  "［］〔〕〖〗…—～·";

const DOUYIN_URL_RE = new RegExp(
  `(?:https?:\\/\\/)?(?:www\\.|v\\.)?(?:douyin\\.com|iesdouyin\\.com)\\/[^${URL_STOP_CLASS}]+`,
  "i",
);

const URL_TRAIL_STRIP_RE = new RegExp(
  `[\\/.,;:!?\"'，。！？；：、）】》「」『』“”‘’《》〈〉［］〔〕〖〗…—～·]+$`,
  "g",
);

function extractDouyinUrl(raw) {
  if (typeof raw !== "string") return "";
  const matched = raw.match(DOUYIN_URL_RE);
  if (!matched) return "";
  let url = matched[0].split("?")[0].split("#")[0];
  url = url.replace(URL_TRAIL_STRIP_RE, "");
  return url;
}

function parseDouyinUser(url) {
  const extracted = extractDouyinUrl(url);
  if (extracted) {
    if (/\/user\//i.test(extracted) || /v\.douyin\.com\//i.test(extracted)) return extracted;
    return "";
  }
  const cleaned = String(url ?? "")
    .trim()
    .replace(/[^a-zA-Z0-9_-]/g, "");
  if (!cleaned || !/^MS4wLjA/.test(cleaned)) return "";
  return cleaned;
}

function parseDouyinAweme(url) {
  const extracted = extractDouyinUrl(url);
  if (extracted) {
    if (/\/(video|note)\//i.test(extracted) || /v\.douyin\.com\//i.test(extracted)) return extracted;
    return "";
  }
  const cleaned = String(url ?? "")
    .trim()
    .replace(/[^0-9a-zA-Z_-]/g, "");
  if (!cleaned || !/^\d+$/.test(cleaned)) return "";
  return cleaned;
}

const USER_URL_MESSAGE =
  "无法识别博主主页链接或 sec_uid。支持 https://www.douyin.com/user/xxx、https://v.douyin.com/xxx，或 MS4wLjA 开头的 sec_uid。视频和图文链接请改用详情或评论";

const AWEME_URL_MESSAGE =
  "无法识别视频或图文链接。支持 https://www.douyin.com/video/xxx、https://www.douyin.com/note/xxx、https://www.iesdouyin.com/share/video/xxx、https://www.iesdouyin.com/share/note/xxx、https://v.douyin.com/xxx，或纯数字 aweme_id。主页链接请改用作品命令";

module.exports = {
  extractDouyinUrl,
  parseDouyinUser,
  parseDouyinAweme,
  USER_URL_MESSAGE,
  AWEME_URL_MESSAGE,
};
