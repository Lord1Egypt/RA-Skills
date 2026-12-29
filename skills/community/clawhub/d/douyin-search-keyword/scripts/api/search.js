/**
 * 抖音搜索模块
 */
const constants = require("../config/constants");
const { SkillError } = require("../utils/errors");
const { requestApi, pollTaskResult } = require("../utils/request");
const { formatUnixSeconds } = require("../utils/time");
const { pickCost, requireTaskId } = require("../utils/cost");

/**
 * 处理搜索结果数据
 * @param {Array} data - 原始搜索结果数组
 * @returns {Array} 处理后的结果数组
 */
function processSearchResults(data) {
  if (!Array.isArray(data)) {
    throw new SkillError("API_SCHEMA_CHANGED", "搜索结果格式异常", true);
  }

  return data
    .filter((item) => item && typeof item === "object" && !Array.isArray(item))
    .map((item) => {
      const processedItem = { ...item };

      if (item.author_sec_uid) {
        processedItem.author_url = `https://www.douyin.com/user/${item.author_sec_uid}`;
      }

      if (
        typeof item.create_time === "number" &&
        item.create_time &&
        !item.create_time_str
      ) {
        processedItem.create_time_str = formatUnixSeconds(item.create_time);
      }

      return processedItem;
    });
}

/**
 * 创建抖音搜索任务
 * @returns {Promise<string>} Create 成功时的任务 uuid
 */
async function createSearchTask(
  token,
  keyword,
  sort,
  time,
  duration,
  content,
  limit,
) {
  const response = await requestApi(
    "POST",
    "/api/douyin/general-search/keyword",
    { _: Date.now() },
    {
      keyword,
      sort_type: sort,
      publish_time: time,
      filter_duration: duration,
      content_type: content,
      limit: limit,
    },
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
  );
  return requireTaskId(response);
}

/**
 * 按任务 id 获取搜索结果
 * @param {string} token
 * @param {string} taskId
 * @returns {Promise<{ results: Array, cost?: number }>}
 */
async function getSearchTask(token, taskId) {
  const response = await pollTaskResult(
    "/api/douyin/general-search/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);

  if (response.data) {
    return { results: processSearchResults(response.data), cost };
  }

  return { results: [], cost };
}

module.exports = {
  createSearchTask,
  getSearchTask,
  processSearchResults,
};
