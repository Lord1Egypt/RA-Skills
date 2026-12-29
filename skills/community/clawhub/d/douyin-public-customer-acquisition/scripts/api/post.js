/**
 * 抖音博主已发布作品模块
 */
const constants = require("../config/constants");
const { SkillError } = require("../utils/errors");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, requireTaskId } = require("../utils/cost");

function processPostResults(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    throw new SkillError("API_SCHEMA_CHANGED", "作品结果格式异常", true);
  }
  if (typeof data.error === "string" && data.error) {
    throw new SkillError("API_SCHEMA_CHANGED", data.error, true);
  }
  const result = {};
  if (Array.isArray(data.post)) {
    result.post = data.post;
  }
  if (data.user && typeof data.user === "object" && !Array.isArray(data.user)) {
    result.user = data.user;
  }
  return result;
}

/**
 * 创建抖音已发布作品任务
 * @returns {Promise<string>}
 */
async function createPostTask(token, url, limit) {
  const response = await requestApi(
    "POST",
    "/api/douyin/post/url",
    { _: Date.now() },
    {
      url: url,
      limit: limit,
    },
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
  );
  return requireTaskId(response);
}

/**
 * 按任务 id 获取作品结果
 * @param {string} token
 * @param {string} taskId
 * @returns {Promise<{ results: {post?: Array, user?: Object}|null, cost?: number }>}
 */
async function getPostTask(token, taskId) {
  const response = await pollTaskResult(
    "/api/douyin/post/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);
  if (response.data) {
    return { results: processPostResults(response.data), cost };
  }
  return { results: null, cost };
}

module.exports = {
  createPostTask,
  getPostTask,
};
