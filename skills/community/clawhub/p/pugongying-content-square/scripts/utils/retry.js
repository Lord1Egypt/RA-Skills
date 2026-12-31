const { AsyncLocalStorage } = require("async_hooks");
const constants = require("../config/constants");

const waitBudget = new AsyncLocalStorage();

/**
 * 在单次命令的等待预算内执行；请求层按截止时间停止重试与轮询。
 * @template T
 * @param {number} deadline 截止时间戳（毫秒）
 * @param {() => Promise<T>} fn
 * @returns {Promise<T>}
 */
function withWaitBudget(deadline, fn) {
  return waitBudget.run({ deadline }, fn);
}

/** @returns {number|undefined} */
function currentDeadline() {
  const store = waitBudget.getStore();
  return store ? store.deadline : undefined;
}

/**
 * 重试执行函数。error.noRetry 为 true 时立即抛出。
 * 进行中的请求不截断；剩余预算不足一次完整请求时不再重试。
 * @param {function} fn
 * @param {number} maxAttempts
 * @param {function} [errorHandler]
 * @returns {Promise<*>}
 */
async function withRetry(fn, maxAttempts, errorHandler) {
  let lastError;
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    try {
      return await fn(attempt);
    } catch (error) {
      lastError = error;
      if (error && error.noRetry) throw error;
      if (attempt < maxAttempts - 1) {
        const delay = Math.min(
          Math.pow(2, attempt) * constants.RETRY_INTERVAL,
          60000,
        );
        const deadline = currentDeadline();
        // 下一次重试须能在预算内完整跑完，避免重试把总耗时拖过 deadline
        if (
          deadline !== undefined &&
          Date.now() + delay + constants.REQUEST_TIMEOUT > deadline
        ) {
          throw error;
        }
        if (errorHandler) errorHandler(attempt, error);
        await new Promise((resolve) => setTimeout(resolve, delay));
      }
    }
  }
  throw lastError || new Error(`重试${maxAttempts}次后失败`);
}

module.exports = { withRetry, withWaitBudget, currentDeadline };
