const https = require("https");
const querystring = require("querystring");
const constants = require("../config/constants");
const { withRetry } = require("../utils/retry");
const {
  SkillError,
  ApiError,
  NetworkError,
  TimeoutError,
  AuthError,
} = require("./errors");
const { mapBackendApiError } = require("./backendCodes");
const utils = require("../utils/utils");
const { skillName } = require("../utils/name");
const { currentDeadline } = require("./waitBudget");

async function request(options, data = null, deadline) {
  let hardTimer;
  const pending = new Promise((resolve, reject) => {
    let timedOut = false;

    const req = https.request(
      { ...options, timeout: constants.REQUEST_TIMEOUT },
      (res) => {
        res.setEncoding("utf-8");
        let body = "";
        res.on("data", (chunk) => (body += chunk));
        res.on("end", () => {
          if (timedOut) return;
          if (res.statusCode === 200) {
            let jsonBody;
            try {
              jsonBody = JSON.parse(body);
            } catch (parseError) {
              reject(new NetworkError(`响应解析失败: ${parseError.message}`));
              return;
            }
            if (
              !jsonBody ||
              typeof jsonBody !== "object" ||
              typeof jsonBody.errcode !== "number"
            ) {
              const e = new ApiError(
                "API_ERROR",
                "接口响应缺少有效的 errcode",
                true,
              );
              reject(e);
            } else if (jsonBody.errcode === 0) {
              resolve(jsonBody);
            } else if (
              jsonBody.errcode === 401 ||
              jsonBody.errcode === 403
            ) {
              const e = new AuthError(
                "GUAIKEI_API_TOKEN 无效, 请检查环境变量 或 通过 www.guaikei.com 联系客服获取解决方案",
              );
              e.noRetry = true;
              reject(e);
            } else {
              try {
                reject(
                  mapBackendApiError(
                    jsonBody.errcode,
                    jsonBody.errmsg || "请求失败",
                  ),
                );
              } catch (mapError) {
                reject(mapError);
              }
            }
          } else if (res.statusCode === 401 || res.statusCode === 403) {
            const e = new AuthError(
              "GUAIKEI_API_TOKEN 无效, 请检查环境变量 或 通过 www.guaikei.com 联系客服获取解决方案",
            );
            e.noRetry = true;
            reject(e);
          } else {
            const status = res.statusCode;
            if (status === 429) {
              // 传输层 429：可退避重试；与业务裸 errcode 2（noRetry）区分
              reject(
                new ApiError(
                  "RATE_LIMITED",
                  `请求过于频繁 (HTTP 429)，请稍后重试`,
                  false,
                ),
              );
            } else if (status >= 500 && status <= 599) {
              reject(
                new ApiError(
                  "HTTP_5xx",
                  `请求失败, 状态码: ${status}`,
                  false,
                ),
              );
            } else if (status === 404) {
              reject(
                new ApiError(
                  "HTTP_404",
                  "请求的接口路径不存在 (HTTP 404)，请升级技能或联系 www.guaikei.com 客服",
                  true,
                ),
              );
            } else if (status === 410) {
              // 传输层 HTTP 410；业务 JSON errcode 410（TOKEN 停用）不走这里
              reject(
                new ApiError(
                  "HTTP_410",
                  "上游返回 HTTP 410 Gone（传输层）。若信封曾是业务码 Gone，多为 TOKEN 停用而非接口下线；请核对 TOKEN 或联系客服",
                  true,
                ),
              );
            } else {
              reject(
                new ApiError(
                  `HTTP_${status}`,
                  `请求失败, 状态码: ${status}`,
                  true,
                ),
              );
            }
          }
        });
      },
    );

    req.on("error", (err) => {
      if (timedOut) {
        return;
      }
      if (err.code === "ETIMEDOUT" || err.code === "ECONNRESET") {
        reject(new TimeoutError("请求超时或连接被重置"));
      } else {
        reject(new NetworkError(`网络错误: ${err.message}`));
      }
    });

    req.on("timeout", () => {
      timedOut = true;
      req.destroy();
      reject(new TimeoutError(`请求超时 (${constants.REQUEST_TIMEOUT}ms)`));
    });

    // socket timeout 只算空闲时间；这里按墙钟限制单次请求和等待预算
    const now = Date.now();
    const requestEnd = now + constants.REQUEST_TIMEOUT;
    const budgetFirst = deadline !== undefined && deadline < requestEnd;
    hardTimer = setTimeout(
      () => {
        timedOut = true;
        req.destroy();
        if (budgetFirst) {
          const e = new TimeoutError("等待时间已用尽");
          e.deadlineHit = true;
          reject(e);
        } else {
          reject(new TimeoutError(`请求超时 (${constants.REQUEST_TIMEOUT}ms)`));
        }
      },
      Math.max(0, (budgetFirst ? deadline : requestEnd) - now),
    );

    if (data) {
      req.write(data);
    }
    req.end();
  });
  return pending.finally(() => clearTimeout(hardTimer));
}

async function postJson(path, params, data, token) {
  if (!path || typeof path !== "string") {
    throw new SkillError("PATH_INVALID", "path 必须是非空字符串");
  }
  if (!params || typeof params !== "object") {
    throw new SkillError("PARAM_INVALID", "params 必须是对象");
  }
  if (!data || typeof data !== "object") {
    throw new SkillError("DATA_INVALID", "data 必须是对象");
  }
  params.skill_name = skillName();

  const fullPath = `${path}?${querystring.stringify(params)}`;
  const jsonData = JSON.stringify(data);

  const options = {
    host: constants.BASE_URL,
    path: fullPath,
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Accept-Encoding": "identity",
      "Content-Length": Buffer.byteLength(jsonData),
      TOKEN: token,
    },
  };

  return await request(options, jsonData);
}

async function getJson(path, params, token, deadline) {
  if (!path || typeof path !== "string") {
    throw new SkillError("PATH_INVALID", "path 必须是非空字符串");
  }
  if (!params || typeof params !== "object") {
    throw new SkillError("PARAM_INVALID", "params 必须是对象");
  }
  params._ = Date.now();
  params.skill_name = skillName();

  const fullPath = `${path}?${querystring.stringify(params)}`;
  const options = {
    host: constants.BASE_URL,
    path: fullPath,
    method: "GET",
    headers: { "Accept-Encoding": "identity", TOKEN: token },
  };

  return await request(options, null, deadline);
}

/**
 * 创建等一次性请求（withRetry）。是否重试看错误的 noRetry，不是「errcode < 10 一律重试」。
 * 会重试：网络/超时/HTTP 429（映射 RATE_LIMITED 且 noRetry=false）·HTTP 5xx；未标 noRetry 的瞬时失败（如裸 1、裸 3）。
 * 不重试：业务 RATE_LIMITED（后端裸 2）、PLAN_LIMIT、INSUFFICIENT_BALANCE、DAILY_LIMIT、AUTH_* 等（见 backendCodes）。
 * @param {string} method - HTTP 方法 (GET/POST)
 * @param {string} path - 请求路径
 * @param {object} params - URL 参数
 * @param {object} [data] - 请求体数据 (仅 POST)
 * @param {string} token - 令牌
 * @param {number} maxAttempts - 最大重试次数
 * @param {string} actionName - 操作名称（用于日志）
 * @returns {Promise<object>} API 响应
 */
async function requestApi(
  method,
  path,
  params,
  data,
  token,
  maxAttempts,
  actionName,
) {
  return await withRetry(
    async () => {
      let response;
      if (method === "POST") {
        response = await postJson(path, params, data, token);
      } else {
        response = await getJson(path, params, token);
      }
      return response;
    },
    maxAttempts,
    (attempt, err) => {
      utils.printError(
        `【${actionName}重试】 ${attempt + 1}/${maxAttempts} 次 - ${err.message}`,
      );
    },
  );
}

/**
 * 查询接口的轮询分类。
 * 后端在任务未完成时返回 errcode 1（处理中, 请稍后）；errcode 0 才表示已完成。
 * 稳定业务错误（noRetry）立即失败。网络/超时/HTTP 429·5xx（noRetry=false）继续查。
 * @param {Error} error
 * @returns {"pending"|"fail"|"retry"}
 */
function classifyPollError(error) {
  if (!error) return "retry";
  if (String(error.code) === "1") {
    return "pending";
  }
  if (error.noRetry || error.name === "AuthError") {
    return "fail";
  }
  return "retry";
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * 第 attempt 次查询后的等待时长。
 * @param {number} attempt
 * @returns {number}
 */
function pollDelay(attempt) {
  return Math.min(
    constants.RETRY_INTERVAL * 2 ** attempt,
    constants.POLL_INTERVAL_MAX,
  );
}

/**
 * 轮询任务结果。用于热搜、搜索、博主微博、评论的查询接口。截止时间取本次命令的等待预算（--max-wait）。
 * 两次查询之间从 RETRY_INTERVAL 起按 2、4、8 秒翻倍，单次最长 POLL_INTERVAL_MAX。
 * 预算用尽仍是「处理中」时抛出 TIMEOUT，不把未完成当成空结果。
 * @param {string} path
 * @param {object} params 查询参数；2.0 只传 `{ id }`
 * @param {string} token
 * @param {string} actionName
 * @returns {Promise<object>} errcode 为 0 的响应
 */
async function pollTaskResult(path, params, token, actionName) {
  const deadline =
    currentDeadline() ?? Date.now() + constants.MAX_WAIT_DEFAULT * 1000;
  let lastError;
  for (let attempt = 0; Date.now() < deadline; attempt++) {
    try {
      return await getJson(path, params, token, deadline);
    } catch (error) {
      if (error && error.deadlineHit) {
        // 被预算截断的请求不覆盖上一次真实结果
        lastError = lastError || error;
        break;
      }
      lastError = error;
      const kind = classifyPollError(error);
      if (kind === "fail") {
        throw error;
      }
      const left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      if (kind === "pending") {
        utils.printInfo(
          `【${actionName}】处理中 第 ${attempt + 1} 次, 剩余 ${left} 秒`,
        );
      } else {
        utils.printError(
          `【${actionName}重试】 第 ${attempt + 1} 次, 剩余 ${left} 秒 - ${error.message}`,
        );
      }
      const delay = pollDelay(attempt);
      const remaining = deadline - Date.now();
      if (delay < remaining) {
        await sleep(delay);
        continue;
      }
      // 预算将尽：留 1 秒做最后一次查询
      const finalDelay = remaining - 1000;
      if (finalDelay < 1000) break;
      await sleep(finalDelay);
    }
  }
  if (classifyPollError(lastError) === "pending") {
    throw new SkillError("TIMEOUT", "任务仍在处理中, 请稍后重试", true);
  }
  throw lastError || new SkillError("TIMEOUT", "任务仍在处理中, 请稍后重试", true);
}

module.exports = {
  getJson,
  postJson,
  requestApi,
  pollTaskResult,
  classifyPollError,
  pollDelay,
};
