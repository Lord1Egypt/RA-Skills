/**
 * 抖音作品详情模块
 */
const constants = require("../config/constants");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, requireTaskId } = require("../utils/cost");

function isEmptyValue(value) {
  if (value == null) return true;
  if (typeof value === "string") return value === "";
  if (typeof value === "number") return value === 0;
  if (typeof value === "boolean") return !value;
  if (Array.isArray(value)) return value.every(isEmptyValue);
  if (typeof value === "object") {
    return Object.keys(value).every((key) => isEmptyValue(value[key]));
  }
  return false;
}

function isEmptyDetail(result) {
  if (!result || typeof result !== "object") return true;
  if (result.aweme_id) return false;
  return Object.keys(result).every((key) => {
    if (key === "aweme_id" || key === "error") return true;
    return isEmptyValue(result[key]);
  });
}

function processDetailResult(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return null;
  }

  const result = { ...data };
  if (result.author_sec_uid && !result.author_url) {
    result.author_url = `https://www.douyin.com/user/${result.author_sec_uid}`;
  }
  if (isEmptyDetail(result)) return null;
  return result;
}

/**
 * 创建抖音作品详情任务
 * @returns {Promise<string>}
 */
async function createDetailTask(token, url) {
  const response = await requestApi(
    "POST",
    "/api/douyin/detail/url",
    { _: Date.now() },
    { url },
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
  );
  return requireTaskId(response);
}

/**
 * 按任务 id 获取作品详情
 * @param {string} token
 * @param {string} taskId
 * @returns {Promise<{ results: Object|null, cost?: number }>}
 */
async function getDetailTask(token, taskId) {
  const response = await pollTaskResult(
    "/api/douyin/detail/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);

  if (response.data) {
    return { results: processDetailResult(response.data), cost };
  }

  return { results: null, cost };
}

module.exports = {
  createDetailTask,
  getDetailTask,
};
