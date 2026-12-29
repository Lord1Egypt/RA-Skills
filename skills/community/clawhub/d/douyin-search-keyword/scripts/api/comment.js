/**
 * 抖音评论模块
 */
const constants = require("../config/constants");
const { SkillError } = require("../utils/errors");
const { requestApi, pollTaskResult } = require("../utils/request");
const { formatUnixSeconds } = require("../utils/time");
const { pickCost, requireTaskId } = require("../utils/cost");

function isResultObject(item) {
  return !!item && typeof item === "object" && !Array.isArray(item);
}

function enrichCommentItem(item) {
  const processedItem = { ...item };

  if (item.user_sec_uid) {
    processedItem.user_url = `https://www.douyin.com/user/${item.user_sec_uid}`;
  }

  if (
    typeof item.create_time === "number" &&
    item.create_time &&
    !item.create_time_str
  ) {
    processedItem.create_time_str = formatUnixSeconds(item.create_time);
  }

  if (Array.isArray(item.reply_comment)) {
    processedItem.reply_comment = item.reply_comment
      .filter(isResultObject)
      .map(enrichCommentItem);
  }

  return processedItem;
}

function processCommentResults(data) {
  if (!Array.isArray(data)) {
    throw new SkillError("API_SCHEMA_CHANGED", "评论结果格式异常", true);
  }
  return data.filter(isResultObject).map(enrichCommentItem);
}

/**
 * 创建抖音评论任务
 * @returns {Promise<string>}
 */
async function createCommentTask(token, url, limit) {
  const response = await requestApi(
    "POST",
    "/api/douyin/comment/url",
    { _: Date.now() },
    {
      url,
      limit,
    },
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
    "/api/douyin/comment/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);

  if (response.data) {
    return { results: processCommentResults(response.data), cost };
  }

  return { results: [], cost };
}

module.exports = {
  createCommentTask,
  getCommentTask,
  processCommentResults,
};
