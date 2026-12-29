/**
 * 单次命令的等待预算。runCommand 设定截止时间，请求层按它停止轮询。
 */
const { AsyncLocalStorage } = require("async_hooks");

const storage = new AsyncLocalStorage();

/**
 * @template T
 * @param {number} deadline 截止时间戳（毫秒）
 * @param {() => Promise<T>} fn
 * @returns {Promise<T>}
 */
function withWaitBudget(deadline, fn) {
  return storage.run({ deadline }, fn);
}

/** @returns {number|undefined} */
function currentDeadline() {
  const store = storage.getStore();
  return store ? store.deadline : undefined;
}

module.exports = { withWaitBudget, currentDeadline };
