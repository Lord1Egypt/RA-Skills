/**
 * 从 REST 取数响应中提取可选 cost（与 errcode/data 同级）。
 * @param {object} [response]
 * @returns {number|undefined}
 */
function pickCost(response) {
  if (!response || typeof response !== "object") return undefined;
  const c = response.cost;
  if (typeof c === "number" && Number.isFinite(c)) return c;
  return undefined;
}

/** 标准 UUID 字符串（8-4-4-4-12，共 36 字符，含连字符） */
const TASK_UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * 规范化任务 uuid。非法或空则返回空串。
 * @param {unknown} raw
 * @returns {string}
 */
function normalizeTaskId(raw) {
  const id = typeof raw === "string" ? raw.trim() : "";
  if (!id || !TASK_UUID_RE.test(id)) return "";
  return id;
}

/**
 * 从 Create 成功响应提取任务 id（uuid）。缺失或形态不符返回空串。
 * @param {object} [response]
 * @returns {string}
 */
function pickTaskId(response) {
  if (!response || typeof response !== "object") return "";
  return normalizeTaskId(response.id);
}

/**
 * Create 成功后必须拿到合法 uuid；否则立即失败，禁止回落业务字段查询。
 * @param {object} [response]
 * @returns {string}
 */
function requireTaskId(response) {
  const { SkillError } = require("./errors");
  const id = pickTaskId(response);
  if (!id) {
    throw new SkillError(
      "API_ERROR",
      "创建任务成功但未返回合法任务 id，已中止查询",
      true,
    );
  }
  return id;
}

module.exports = {
  pickCost,
  pickTaskId,
  normalizeTaskId,
  requireTaskId,
  TASK_UUID_RE,
};
