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
 * 从 Create 成功响应提取任务 id。
 * 与 guaikei `CreateTaskResponse` / `ResolveTaskByUUID` 对齐：仅接受标准 36 位 UUID。
 * @param {object} [response]
 * @returns {string|undefined}
 */
function pickTaskId(response) {
  if (!response || typeof response !== "object") return undefined;
  const raw = response.id;
  const id =
    typeof raw === "string"
      ? raw.trim()
      : raw != null && typeof raw === "number" && Number.isFinite(raw)
        ? String(raw)
        : "";
  if (!id || !TASK_UUID_RE.test(id)) return undefined;
  return id;
}

/**
 * 规范化 CLI --id。
 * @param {unknown} raw
 * @returns {string|undefined}
 */
function normalizeTaskId(raw) {
  if (typeof raw !== "string") return undefined;
  const id = raw.trim();
  return TASK_UUID_RE.test(id) ? id : undefined;
}

module.exports = { pickCost, pickTaskId, normalizeTaskId };
