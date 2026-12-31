/**
 * 通用 CLI 参数解析器
 */

/** 不进入业务 schema 的元参数。首项为长名，次项为可选别名。 */
const META_FLAGS = {
  help: ["--help", "-h"],
  version: ["--version", "-V"],
  doctor: ["--doctor"],
};

/** 须在 parseArgs 之前单独处理的元参数。 */
const EARLY_FLAGS = [...META_FLAGS.version, ...META_FLAGS.doctor];

/** 进入业务 schema 的 dry-run 开关。 */
const DRY_RUN_FLAG = {
  "--dry-run": {
    key: "dry_run",
    type: "boolean",
    default: false,
    desc: "只校验参数并打印 JSON 信封，不上传、不消耗额度",
  },
};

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

function metaHelpLine(names, desc) {
  return `  ${names[0]}\t${names[1] || ""}\t\t${desc}`;
}

function readValueAfterFlag(args, index, flagName, def) {
  const next = args[index + 1];
  if (next === undefined) throw new Error(`参数 ${flagName} 缺少值`);
  if (/^--?[a-zA-Z]/.test(next)) {
    throw new Error(`参数 ${flagName} 缺少值（下一个 token 是 ${next}）`);
  }
  if (def && def.type === "number" && !/^-?\d+(\.\d+)?$/.test(next)) {
    throw new Error(`参数 ${flagName} 需要数字，收到: "${next}"`);
  }
  return next;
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
  const warnings = [];

  for (const def of Object.values(schema.flags)) {
    if (def.default !== undefined) result[def.key] = def.default;
  }

  let i = 0;
  while (i < args.length) {
    let arg = args[i];
    let inlineValue = null;

    if (isHelpFlag(arg)) {
      result._help = true;
      return result;
    }

    // 新增：支持 --flag=value / -k=value
    if (arg.startsWith("-")) {
      const eq = arg.indexOf("=");
      if (eq > 0) {
        inlineValue = arg.slice(eq + 1);
        arg = arg.slice(0, eq);
      }
    }

    let matched = null;
    for (const [flag, def] of Object.entries(schema.flags)) {
      if (arg === flag || (def.alias && arg === def.alias)) {
        matched = { flag, def };
        break;
      }
    }

    if (matched) {
      const { flag, def } = matched;
      if (seen.has(def.key)) throw new Error(`参数 ${flag} 重复指定`);
      seen.add(def.key);

      if (def.type === "boolean") {
        result[def.key] = inlineValue === null ? true : inlineValue !== "false";
      } else {
        let rawValue;
        if (inlineValue !== null) {
          if (inlineValue === "") throw new Error(`参数 ${flag} 缺少值`);
          rawValue = inlineValue;
        } else {
          rawValue = readValueAfterFlag(args, i, arg, def);
          i++;
        }
        result[def.key] = def.transform ? def.transform(rawValue) : rawValue;
      }
    } else if (!arg.startsWith("-")) {
      if (schema.positionalKey) {
        if (seen.has(schema.positionalKey)) {
          warnings.push(`已通过 flag 指定，忽略多余位置参数: "${arg}"`);
        } else {
          result[schema.positionalKey] = arg;
          seen.add(schema.positionalKey);
        }
      } else {
        throw new Error(`未识别的位置参数: ${arg}`);
      }
    } else {
      const known = Object.keys(schema.flags).join(", ");
      throw new Error(
        `未识别的选项: ${arg}（可用: ${known}, ${META_FLAGS.help[0]}）`,
      );
    }
    i++;
  }

  for (const [flag, def] of Object.entries(schema.flags)) {
    if (def.required && result[def.key] === undefined) {
      throw new Error(
        `缺少必填参数: ${flag}${def.alias ? " / " + def.alias : ""}`,
      );
    }
  }

  if (warnings.length) result._warnings = warnings;
  return result;
}

/**
 * 根据 schema 生成帮助文本
 * @param {Object} schema - 同 parseArgs 的 schema
 * @param {string} usage - 用法行, 如 "node scripts/video2text/index.js <URL or PATH> [选项]"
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
  lines.push(metaHelpLine(META_FLAGS.help, "显示帮助信息"));
  lines.push(
    metaHelpLine(META_FLAGS.version, "打印技能版本（stdout）后退出；只能单独使用"),
  );
  lines.push(
    metaHelpLine(
      META_FLAGS.doctor,
      "检查 Node / TOKEN 格式 / HTTPS 连通（不创建计费任务，不验证 TOKEN 有效性）；只能单独使用",
    ),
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
  DRY_RUN_FLAG,
  flagName,
  isHelpFlag,
  parseArgs,
  readValueAfterFlag,
  buildHelp,
};
