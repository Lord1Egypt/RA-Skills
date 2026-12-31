/**
 * 各命令共用的 CLI flag：续查 id、等待上限、落盘、dry-run。
 */
const constants = require("../config/constants");

/**
 * @param {string} raw
 * @returns {number}
 */
function parseMaxWait(raw) {
  const s = String(raw).trim();
  const n = /^[0-9]+$/.test(s) ? Number(s) : NaN;
  if (!(n >= constants.MAX_WAIT_MIN && n <= constants.MAX_WAIT_MAX)) {
    throw new Error(
      `--max-wait 须为 ${constants.MAX_WAIT_MIN}-${constants.MAX_WAIT_MAX} 的整数秒, 收到: "${raw}"`,
    );
  }
  return n;
}

function commonTaskFlags() {
  return {
    "--id": {
      key: "id",
      type: "string",
      desc: "续查已创建任务的 uuid。可单独出现；不可与 keyword/url/category 等业务参数混用",
    },
    "--max-wait": {
      key: "max_wait",
      type: "number",
      default: constants.MAX_WAIT_DEFAULT,
      transform: parseMaxWait,
      desc: `本次命令最长等待秒数, ${constants.MAX_WAIT_MIN}-${constants.MAX_WAIT_MAX}；到时返回 TIMEOUT 与任务 id。创建请求最多占 20 秒`,
    },
    "--save": {
      key: "save",
      type: "boolean",
      default: false,
      desc: "将成功或空结果写入本地日志（也可设 GUAIKEI_ENABLE_LOG=1）",
    },
    "--dry-run": {
      key: "dry_run",
      type: "boolean",
      default: false,
      desc: "只校验参数格式并打印 request，不创建任务",
    },
  };
}

module.exports = { commonTaskFlags, parseMaxWait };
