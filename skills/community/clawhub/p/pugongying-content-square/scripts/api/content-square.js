const constants = require("../config/constants");
const { requestApi, pollTaskResult } = require("../utils/request");
const { pickCost, pickTaskId } = require("../utils/cost");
const { SkillError } = require("../utils/errors");
const { keepObjectItems } = require("../utils/results");

function buildBody(params) {
  const body = {};
  const keys = [
    "type",
    "keyword",
    "sort",
    "time",
    "category",
    "industry",
    "note_type",
    "content_type",
    "author_type",
    "placement",
    "marketing_target",
    "theme",
    "sub_biz_type",
    "price_kind",
    "price_min",
    "price_max",
    "fans_min",
    "fans_max",
    "limit",
  ];
  for (const k of keys) {
    const v = params[k];
    if (v === undefined || v === null) continue;
    if (typeof v === "string" && v === "") continue;
    if (typeof v === "number" && v === 0 && k !== "type") continue;
    body[k] = v;
  }
  // type 省略时服务端默认 1；显式传更清晰
  if (body.type == null) body.type = 1;
  return body;
}

async function createContentSquareTask(token, params) {
  const body = buildBody(params);
  const response = await requestApi(
    "POST",
    "/api/pugongying/content-square/hot",
    { _: Date.now() },
    body,
    token,
    constants.CREATE_MAX_ATTEMPTS,
    "创建任务",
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

async function getContentSquareTask(token, _params, taskId) {
  if (!taskId) {
    throw new SkillError(
      "API_ERROR",
      "缺少任务 uuid，无法查询结果",
      true,
    );
  }
  const response = await pollTaskResult(
    "/api/pugongying/content-square/info",
    { id: taskId },
    token,
    "查询任务",
  );
  const cost = pickCost(response);
  // 后端成功时空列表为 []；若偶发 null/undefined，按空结果走 NO_MATCH（exit 0）
  if (response.data == null) {
    return { results: [], cost };
  }
  if (!Array.isArray(response.data)) {
    throw new SkillError(
      "API_ERROR",
      "内容广场结果格式错误: data 不是数组",
      true,
    );
  }
  return { results: keepObjectItems(response.data), cost };
}

module.exports = {
  buildBody,
  createContentSquareTask,
  getContentSquareTask,
};
