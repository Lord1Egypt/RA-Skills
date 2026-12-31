const constants = require("../config/constants");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, requireTaskId } = require("../utils/cost");
const { SkillError } = require("../utils/errors");
const { keepObjectItems } = require("../utils/results");

/**
 * @returns {Promise<string>} Create 成功时的任务 uuid
 */
async function createPostTask(token, url, sort, limit) {
  const response = await requestApi(
    "POST",
    "/api/kuaishou/post/url",
    { _: Date.now() },
    { url, sort, limit },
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
 * @returns {Promise<{ results: object, cost?: number }>}
 */
async function getPostTask(token, taskId) {
  const response = await pollTaskResult(
    "/api/kuaishou/post/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);
  if (
    typeof response.data !== "object" ||
    response.data === null ||
    Array.isArray(response.data)
  ) {
    throw new SkillError("API_ERROR", "作品结果格式错误: data 不是对象", true);
  }
  const results = { ...response.data };
  if (Array.isArray(results.post)) {
    results.post = keepObjectItems(results.post);
  }
  return { results, cost };
}

module.exports = {
  createPostTask,
  getPostTask,
};
