const constants = require("../config/constants");
const { currentDeadline } = require("./waitBudget");

/**
 * 重试执行函数。error.noRetry 为 true 时立即抛出。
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

module.exports = { withRetry };
