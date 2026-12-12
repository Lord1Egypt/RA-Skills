#!/usr/bin/env node

/**
 * 各 *-query.js 共用的 API 响应处理：成功判定、无结果/失败输出、异常退出。
 */

const NO_MATCH_DETAIL = {
  TRAIN: '未找到符合条件的火车票，请尝试调整查询条件。',
  FLIGHT: '未找到符合条件的机票，请尝试调整查询条件。',
  HOTEL: '未找到符合条件的酒店，请尝试调整查询条件。',
  SCENERY: '未找到符合条件的景区，请尝试调整查询条件。',
  BUS: '未找到符合条件的长途汽车，请尝试调整查询条件。',
  TRAVEL: '未找到符合条件的度假产品，请尝试调整查询条件。',
  TRAFFIC: '未找到符合条件的交通方式，请尝试调整查询条件。'
};

/** "更多选择"底部引导文案，统一维护 */
const MORE_CHOICES_PROMPT = '🔗 点击预订链接即可快速下单！\n💡 **更多选择**：也可以打开 **同程旅行 APP** 或在 **微信 - 我 - 服务** 中，点击 **火车票机票** 或 **酒店民宿** 发现更多您喜欢的产品！\n';

/** 往返行程引导文案，按交通类型区分名词 */
const ROUND_TRIP_PROMPTS = {
  // [vendored] 上游为面向 AI 的指令，改为事实说明
  TRAFFIC: '🔄 本次为往返查询，以上结果可能只包含其中一程。\n',
  FLIGHT: '🔄 本次为往返查询，以上航班可能只包含其中一程。\n',
  TRAIN: '🔄 本次为往返查询，以上车次可能只包含其中一程。\n',
  BUS: '🔄 本次为往返查询，以上班次可能只包含其中一程。\n'
};

/**
 * @param {object} result - call_api 返回值
 * @returns {boolean}
 */
function is_api_success(result) {
  return result != null && (result.code === '0' || result.code === 0);
}

/**
 * @param {object} result - call_api 返回值
 * @returns {boolean}
 */
function is_api_no_match(result) {
  return result != null && (result.code === '1' || result.code === 1);
}

/**
 * @param {string} detail_line - 第二行完整说明（或使用 NO_MATCH_DETAIL.*）
 */
function print_no_match_lines(detail_line) {
  console.log('⚠️ 无结果');
  console.log(detail_line);
}

/**
 * @param {object} result - 失败时的 API 响应
 */
function print_api_error(result) {
  const msg = (result && result.message) || '未知错误';
  console.log(`❌ 查询失败：${msg}`);
  if (typeof msg === 'string' && (msg.includes('鉴权') || msg.includes('unauthorized'))) {
    console.log('\n⚠️ 同程程心 API 未配置或无效');
    console.log('请检查环境变量 CHENGXIN_API_KEY 是否正确。');
  }
}

/**
 * @param {Error} error
 * @param {{ exit_code?: number }} [options]
 */
function print_request_exception(error, options = {}) {
  const exit_code = options.exit_code !== undefined ? options.exit_code : 1;
  console.error(`❌ 错误：${error.message}`);
  process.exit(exit_code);
}

/** 在确认有有效条目、即将输出结果前调用（与 API 层 code===0 无必然关系） */
function print_api_success_banner() {
  // [vendored] 删除了上游面向 AI 的"输出要求"指令，只保留状态行
  console.log('✅ 查询成功\n');
}

/**
 * 返回「首次调用时打印成功横幅，之后 no-op」的函数（多块结果如 traffic-query 共用一个守卫即可）。
 * @returns {() => void}
 */
function create_success_banner_once() {
  let printed = false;
  return function print_success_banner_once() {
    if (printed) {
      return;
    }
    printed = true;
    print_api_success_banner();
  };
}

/**
 * @param {object} result - call_api 返回值
 * @param {{ on_success: (result: object) => void, no_match_detail: string }} options
 * @returns {boolean} true 表示 API 成功并已执行 on_success；false 表示已打印错误/无匹配。成功仅指 HTTP/API 层；是否在输出前展示「查询成功」横幅由 on_success 内在确认有有效条目后调用 print_success_banner_once / print_api_success_banner。
 */
function handle_api_result(result, { on_success, no_match_detail }) {
  if (!is_api_success(result)) {
    if (is_api_no_match(result)) {
      print_no_match_lines(no_match_detail);
    } else {
      print_api_error(result);
    }
    return false;
  }
  on_success(result);
  return true;
}


module.exports = {
  NO_MATCH_DETAIL,
  MORE_CHOICES_PROMPT,
  ROUND_TRIP_PROMPTS,
  is_api_success,
  is_api_no_match,
  print_no_match_lines,
  print_api_error,
  print_request_exception,
  print_api_success_banner,
  create_success_banner_once,
  handle_api_result
};
