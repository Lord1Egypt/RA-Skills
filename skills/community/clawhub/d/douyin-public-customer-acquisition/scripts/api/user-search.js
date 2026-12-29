/**
 * 抖音用户搜索模块
 */
const constants = require("../config/constants");
const { SkillError } = require("../utils/errors");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, requireTaskId } = require("../utils/cost");

/**
 * 处理用户搜索结果。字段原样透出（含 uid / unique_id / gender / verification_* / live_status / room_id 等），有 sec_uid 时补 author_url。
 * @param {Array} data
 * @returns {Array}
 */
function processUserSearchResults(data) {
  if (!Array.isArray(data)) {
    throw new SkillError("API_SCHEMA_CHANGED", "用户搜索结果格式异常", true);
  }

  return data
    .filter((item) => item && typeof item === "object" && !Array.isArray(item))
    .map((item) => {
      const processedItem = { ...item };
      if (item.sec_uid) {
        processedItem.author_url = `https://www.douyin.com/user/${item.sec_uid}`;
      }
      return processedItem;
    });
}

/**
 * 创建抖音用户搜索任务
 * @returns {Promise<string>}
 */
async function createUserSearchTask(token, keyword, limit, fans = 0, type = 0) {
  const response = await requestApi(
    "POST",
    "/api/douyin/user-search/keyword",
    { _: Date.now() },
    {
      keyword,
      fans,
      type,
      limit,
    },
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
  );
  return requireTaskId(response);
}

/**
 * 按任务 id 获取用户搜索结果
 * @param {string} token
 * @param {string} taskId
 * @returns {Promise<{ results: Array, cost?: number }>}
 */
async function getUserSearchTask(token, taskId) {
  const response = await pollTaskResult(
    "/api/douyin/user-search/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);

  if (response.data) {
    return { results: processUserSearchResults(response.data), cost };
  }

  return { results: [], cost };
}

module.exports = {
  createUserSearchTask,
  getUserSearchTask,
  processUserSearchResults,
};
