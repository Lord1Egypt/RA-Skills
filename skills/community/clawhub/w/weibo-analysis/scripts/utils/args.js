/**
 * 通用 CLI 参数解析器
 */

/** 不进入业务 schema 的元参数。 */
const META_FLAGS = {
  help: ["--help", "-h"],
  version: ["--version", "-V"],
  doctor: ["--doctor"],
  jsonArgs: ["--json-args"],
};

/** 须在 parseArgs 之前单独处理的元参数。 */
const EARLY_FLAGS = [...META_FLAGS.version, ...META_FLAGS.doctor];

/**
 * 取 `--flag=value` 中的 flag 名。
 * @param {string} arg
 * @returns {string}
 */
function flagName(arg) {
  const eq = arg.indexOf("=");
  return eq > 0 ? arg.slice(0, eq) : arg;
}

function isHelpFlag(name) {
  return META_FLAGS.help.includes(name);
}

function isJsonArgsFlag(name) {
  return META_FLAGS.jsonArgs.includes(name);
}

/**
 * 读取 flag 后面的值, 若缺失或为另一个 flag 则报错
 * @param {string[]} args - 参数数组
 * @param {number} index - 当前 flag 的索引
 * @param {string} flagName - flag 名称 (用于错误提示)
 * @returns {string} 解析到的值
 * @throws {Error} 若值缺失或为另一个 flag
 */
/**
 * 只接受十进制整数字符串。拒绝 0x10、1e4、空白这类会被 Number() 悄悄改写的写法。
 * @param {string} raw
 * @returns {number}
 */
function parseDecimalInteger(raw) {
  const s = String(raw).trim();
  if (!/^[0-9]+$/.test(s)) {
    throw new Error(`须为十进制整数, 收到: "${raw}"`);
  }
  const n = Number(s);
  if (!Number.isSafeInteger(n)) {
    throw new Error(`须为十进制整数, 收到: "${raw}"`);
  }
  return n;
}

/**
 * 布尔 flag：无 `=` 赋值 → true；有赋值须为 true/false/1/0（大小写不敏感）；其它值报错。
 * @param {string|undefined|null} raw - undefined/null 表示仅出现 flag（如 `--save`）
 * @param {string} flagName
 * @returns {boolean}
 */
function parseBooleanFlagValue(raw, flagName) {
  if (raw === undefined || raw === null) return true;
  const s = String(raw).trim().toLowerCase();
  if (s === "") {
    throw new Error(`参数 ${flagName} 缺少有效布尔值（可用 true/false）`);
  }
  if (s === "true" || s === "1") return true;
  if (s === "false" || s === "0") return false;
  throw new Error(
    `参数 ${flagName} 须为 true/false（或 1/0），收到: "${raw}"；省略该 flag 表示关闭`,
  );
}

function readValueAfterFlag(args, index, flagName) {
  const next = args[index + 1];
  if (next === undefined) {
    throw new Error(`参数 ${flagName} 缺少值`);
  }
  if (next.startsWith("-")) {
    throw new Error(`参数 ${flagName} 的值不能以 "-" 开头, 收到: "${next}"`);
  }
  return next;
}

/**
 * 从 JSON 对象按 schema 填结果（与 flag 路径同一套 default / required / transform）
 * @param {Object} obj
 * @param {Object} schema
 * @returns {Object}
 */
function applySchemaFromObject(obj, schema) {
  if (obj === null || typeof obj !== "object" || Array.isArray(obj)) {
    throw new Error("--json-args 须为 JSON 对象");
  }

  const allowed = new Map();
  for (const def of Object.values(schema.flags)) {
    allowed.set(def.key, def);
  }

  for (const key of Object.keys(obj)) {
    if (!allowed.has(key)) {
      throw new Error(`--json-args 含未知字段: ${key}`);
    }
  }

  const result = {};
  for (const [flag, def] of Object.entries(schema.flags)) {
    const key = def.key;
    if (!Object.prototype.hasOwnProperty.call(obj, key)) {
      if (def.default !== undefined) {
        result[key] = def.default;
      }
      continue;
    }
    const value = obj[key];
    if (def.type === "boolean") {
      if (typeof value !== "boolean") {
        throw new Error(`参数 ${key} 须为布尔值 true/false`);
      }
      result[key] = value;
      continue;
    }
    if (def.type === "number") {
      let raw;
      if (typeof value === "number") {
        if (!Number.isFinite(value)) {
          throw new Error(`参数 ${key} 须为有限数字`);
        }
        raw = String(value);
      } else if (typeof value === "string") {
        raw = value;
      } else {
        throw new Error(`参数 ${key} 须为数字或数字字符串`);
      }
      result[key] = def.transform ? def.transform(raw) : parseDecimalInteger(raw);
      continue;
    }
    // string（及未标明 type 时）
    if (typeof value !== "string") {
      throw new Error(`参数 ${key} 须为字符串`);
    }
    result[key] = def.transform ? def.transform(value) : value;
  }

  for (const [flag, def] of Object.entries(schema.flags)) {
    if (def.required && result[def.key] === undefined) {
      throw new Error(`缺少必填参数: ${flag} (${def.alias || "无别名"})；JSON 字段名用 "${def.key}"`);
    }
  }

  return result;
}

/**
 * 解析 --json-args 模式；与传统 flag / 位置参数互斥。
 * @param {string[]} args
 * @returns {{ raw: string } | null} null 表示未使用 JSON 模式
 */
function extractJsonArgsPayload(args) {
  let hasJsonArgs = false;
  for (const arg of args) {
    if (isJsonArgsFlag(flagName(arg))) {
      hasJsonArgs = true;
      break;
    }
  }
  if (!hasJsonArgs) {
    return null;
  }

  let raw;
  let seen = false;
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    const eq = arg.indexOf("=");
    const name = eq > 0 ? arg.slice(0, eq) : arg;
    const inline = eq > 0 ? arg.slice(eq + 1) : undefined;

    if (!isJsonArgsFlag(name)) {
      throw new Error(
        "--json-args 不可与其它参数混用；请把全部业务字段放进 JSON，或改用传统 flag",
      );
    }
    if (seen) {
      throw new Error("参数 --json-args 重复指定");
    }
    seen = true;
    if (inline !== undefined) {
      if (inline === "") {
        throw new Error("参数 --json-args 缺少有效值");
      }
      raw = inline;
    } else {
      const next = args[i + 1];
      if (next === undefined || next.startsWith("-")) {
        throw new Error("参数 --json-args 缺少值");
      }
      raw = next;
      i++;
    }
  }

  return { raw };
}

/**
 * CLI 统一入口：有 --json-args 走 JSON；否则走传统 parseArgs（语义不变）。
 * @param {string[]} args - process.argv.slice(2)
 * @param {Object} schema
 * @returns {Object}
 */
function parseCliArgs(args, schema) {
  const jsonMode = extractJsonArgsPayload(args);
  if (!jsonMode) {
    return parseArgs(args, schema);
  }

  let obj;
  try {
    obj = JSON.parse(jsonMode.raw);
  } catch (e) {
    throw new Error(
      `--json-args JSON 无效: ${e.message}。PowerShell 建议外层单引号: --json-args '{"keyword":"AI"}'`,
    );
  }
  return applySchemaFromObject(obj, schema);
}

/**
 * 通用 CLI 参数解析
 * @param {string[]} args - process.argv.slice(2)
 * @param {Object} schema - 选项定义
 * @param {Object} schema.flags - flag 定义, 形如:
 *   { "--keyword": { alias: "-k", key: "keyword", type: "string",
 *                    required: true, desc: "搜索关键词" } }
 * @param {string} [schema.positionalKey] - 位置参数对应的 key
 * @returns {Object} 解析结果 { [key]: value, _help?: boolean }
 * @throws {Error} 参数错误时抛出
 */
function parseArgs(args, schema) {
  const result = {};
  const seen = new Set();

  // 初始化默认值
  for (const def of Object.values(schema.flags)) {
    if (def.default !== undefined) {
      result[def.key] = def.default;
    }
  }

  let i = 0;
  let noMoreFlags = false;
  while (i < args.length) {
    const arg = args[i];

    if (!noMoreFlags && arg === "--") {
      noMoreFlags = true;
      i++;
      continue;
    }

    const eq = !noMoreFlags ? arg.indexOf("=") : -1;
    const argName = eq > 0 ? arg.slice(0, eq) : arg;
    const inlineValue = eq > 0 ? arg.slice(eq + 1) : undefined;

    if (!noMoreFlags && isHelpFlag(argName)) {
      result._help = true;
      return result;
    }

    let matched = null;
    if (!noMoreFlags) {
      for (const [flag, def] of Object.entries(schema.flags)) {
        if (argName === flag || (def.alias && argName === def.alias)) {
          matched = { flag, def };
          break;
        }
      }
    }

    if (matched) {
      const { flag, def } = matched;
      if (seen.has(def.key)) {
        throw new Error(`参数 ${flag} 重复指定`);
      }
      seen.add(def.key);

      if (def.type === "boolean") {
        result[def.key] = parseBooleanFlagValue(inlineValue, argName);
      } else if (inlineValue !== undefined) {
        if (inlineValue === "") {
          throw new Error(`参数 ${argName} 缺少有效值`);
        }
        result[def.key] = def.transform ? def.transform(inlineValue) : inlineValue;
      } else {
        const rawValue = readValueAfterFlag(args, i, argName);
        result[def.key] = def.transform ? def.transform(rawValue) : rawValue;
        i++;
      }
    } else if (noMoreFlags || !arg.startsWith("-")) {
      if (noMoreFlags && arg.startsWith("--")) {
        throw new Error(
          `未识别的位置参数: ${arg}。\`--\` 之后不能再写选项，请把选项放在 \`--\` 之前`,
        );
      }
      if (schema.positionalKey && result[schema.positionalKey] === undefined) {
        result[schema.positionalKey] = arg;
      } else if (noMoreFlags && arg.startsWith("-")) {
        throw new Error(
          `未识别的位置参数: ${arg}。\`--\` 之后不能再写选项，请把选项放在 \`--\` 之前`,
        );
      } else {
        throw new Error(`未识别的位置参数: ${arg}`);
      }
    } else {
      throw new Error(`未识别的选项: ${arg}`);
    }

    i++;
  }

  // 检查必填项
  for (const [flag, def] of Object.entries(schema.flags)) {
    if (def.required && result[def.key] === undefined) {
      throw new Error(`缺少必填参数: ${flag} (${def.alias || "无别名"})`);
    }
  }

  return result;
}

/**
 * 根据 schema 生成帮助文本 (避免与解析逻辑漂移)
 * @param {Object} schema - 同 parseArgs 的 schema
 * @param {string} usage - 用法行, 如 "node scripts/weibo/search-cli.js <关键词> [选项]"
 * @param {string[]} [examples] - 示例数组
 * @returns {string} 帮助文本
 */
function buildHelp(schema, usage, examples = []) {
  const lines = [`用法: ${usage}\n`, "选项:"];
  for (const [flag, def] of Object.entries(schema.flags)) {
    const alias = def.alias || "";
    const placeholder = def.type === "boolean" ? "" : `<${def.key}>`;
    const defHint = def.default !== undefined ? ` (默认 ${def.default})` : "";
    lines.push(`  ${flag}\t${alias}\t${placeholder}\t${def.desc}${defHint}`);
  }
  lines.push(`  ${META_FLAGS.help[0]}\t${META_FLAGS.help[1]}\t\t显示帮助信息`);
  lines.push(
    `  ${META_FLAGS.version[0]}\t${META_FLAGS.version[1]}\t\t打印技能版本（stdout）后退出`,
  );
  lines.push(
    `  ${META_FLAGS.doctor[0]}\t\t\t检查 Node / TOKEN 格式 / 查询接口 HTTPS（GET，2xx/3xx 才通过；不创建计费任务，不验证 TOKEN 有效性）`,
  );
  if (!schema.flags || !schema.flags["--dry-run"]) {
    lines.push(
      "  --dry-run\t\t\t只校验参数并打印 request 信封，不创建任务、不消耗额度",
    );
  }
  lines.push(
    `  ${META_FLAGS.jsonArgs[0]}\t\t<json>\t一次性传入全部参数的 JSON 对象（与其它 flag 互斥；键名用 keyword/url/sort/id 等，不用 --keyword）`,
  );
  if (examples.length > 0) {
    lines.push("\n示例:");
    examples.forEach((ex) => lines.push(`  ${ex}`));
  }
  return lines.join("\n");
}

module.exports = {
  META_FLAGS,
  EARLY_FLAGS,
  flagName,
  isHelpFlag,
  isJsonArgsFlag,
  parseArgs,
  parseCliArgs,
  applySchemaFromObject,
  readValueAfterFlag,
  buildHelp,
  parseDecimalInteger,
  parseBooleanFlagValue,
};
