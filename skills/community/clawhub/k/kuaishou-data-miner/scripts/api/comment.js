const constants = require("../config/constants");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, requireTaskId } = require("../utils/cost");
const { SkillError } = require("../utils/errors");
const { keepObjectItems } = require("../utils/results");

/**
 * @returns {Promise<string>} Create 成功时的任务 uuid
 */
async function createCommentTask(token, url, limit) {
  const response = await requestApi(
    "POST",
    "/api/kuaishou/comment/url",
    { _: Date.now() },
    { url, limit },
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
  );
  return requireTaskId(response);
}

/**
 * 按任务 id 获取评论结果
 * @param {string} token
 * @param {string} taskId
 * @returns {Promise<{ results: Array, cost?: number }>}
 */
async function getCommentTask(token, taskId) {
  const response = await pollTaskResult(
    "/api/kuaishou/comment/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);
  if (!Array.isArray(response.data)) {
    throw new SkillError("API_ERROR", "评论结果格式错误: data 不是数组", true);
  }
  return { results: keepObjectItems(response.data), cost };
}

module.exports = {
  createCommentTask,
  getCommentTask,
};
