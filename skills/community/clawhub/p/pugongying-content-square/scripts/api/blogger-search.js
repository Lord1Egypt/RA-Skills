const constants = require("../config/constants");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, pickTaskId } = require("../utils/cost");
const { SkillError } = require("../utils/errors");
const { keepObjectItems } = require("../utils/results");

/**
 * 规范化参数 → POST /api/pugongying/blogger-search/find 请求体。
 * 保留合法的 0 值（如 search_type=0、signed=0、marital_status=0、consumption_level=0、child_age=[0]、min=0）；
 * 省略空字符串 keyword、未设 limit 及空筛选组。
 */
function buildBloggerSearchBody(params) {
  const body = {};
  if (typeof params.keyword === "string" && params.keyword !== "") {
    body.keyword = params.keyword;
  }
  body.search_type = params.search_type === 0 ? 0 : 1;
  body.column = params.column || "comprehensiverank";
  body.sort = params.sort === "asc" ? "asc" : "desc";
  if (typeof params.limit === "number" && params.limit > 0) {
    body.limit = params.limit;
  }
  for (const group of [
    "goal",
    "blogger",
    "fans",
    "note",
    "coop",
    "live",
    "flags",
  ]) {
    const val = params[group];
    if (val && typeof val === "object" && Object.keys(val).length > 0) {
      body[group] = val;
    }
  }
  return body;
}

async function createBloggerSearchTask(token, params) {
  const body = buildBloggerSearchBody(params);
  const response = await requestApi(
    "POST",
    "/api/pugongying/blogger-search/find",
    { _: Date.now() },
    body,
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建找博主任务",
  );
  const taskId = pickTaskId(response);
  if (!taskId) {
    const raw = response && response.id;
    throw new SkillError(
      "API_ERROR",
      `创建任务未返回有效 UUID（收到: ${raw == null ? "无" : JSON.stringify(raw)}）；查询仅支持任务 uuid`,
      true,
    );
  }
  return taskId;
}

async function getBloggerSearchTask(token, _params, taskId) {
  if (!taskId) {
    throw new SkillError("API_ERROR", "缺少任务 uuid，无法查询结果", true);
  }
  const response = await pollTaskResult(
    "/api/pugongying/blogger-search/info",
    { id: taskId },
    token,
    "查询找博主任务",
  );
  const cost = pickCost(response);
  if (response.data == null) {
    return { results: [], cost };
  }
  if (!Array.isArray(response.data)) {
    throw new SkillError("API_ERROR", "找博主结果格式错误: data 不是数组", true);
  }
  return { results: keepObjectItems(response.data), cost };
}

async function fetchBloggerFilters(token, keys) {
  const query = {};
  if (Array.isArray(keys) && keys.length > 0) {
    query.key = keys.join(",");
  }
  const response = await requestApi(
    "GET",
    "/api/pugongying/blogger-search/filters",
    query,
    null,
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "查询筛选字典",
  );
  if (
    response.data != null &&
    (typeof response.data !== "object" || Array.isArray(response.data))
  ) {
    throw new SkillError("API_ERROR", "筛选字典格式错误: data 不是对象", true);
  }
  return {
    data: response.data || {},
    keys: Array.isArray(response.keys) ? response.keys : [],
    syncedAt: typeof response.synced_at === "string" ? response.synced_at : "",
  };
}

module.exports = {
  buildBloggerSearchBody,
  createBloggerSearchTask,
  getBloggerSearchTask,
  fetchBloggerFilters,
};
