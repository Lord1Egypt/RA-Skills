const constants = require("../config/constants");
const { SkillError } = require("../utils/errors");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, pickTaskId } = require("../utils/cost");

async function createPostTask(token, url, limit) {
  const response = await requestApi(
    "POST",
    "/api/weibo/post/url",
    { _: Date.now() },
    { url, limit },
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
  );
  return pickTaskId(response);
}

async function getPostTask(token, url, limit, taskId) {
  const params = taskId ? { id: taskId } : { url, limit };
  const response = await pollTaskResult(
    "/api/weibo/post/info",
    params,
    token,
    "查询任务",
  );
  const cost = pickCost(response);
  if (
    typeof response.data !== "object" ||
    response.data === null ||
    Array.isArray(response.data)
  ) {
    throw new SkillError("API_SCHEMA_CHANGED", "作品结果格式异常", true);
  }
  return { results: response.data, cost };
}

module.exports = { createPostTask, getPostTask };
