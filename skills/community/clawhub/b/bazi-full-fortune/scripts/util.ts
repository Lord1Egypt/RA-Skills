export interface ParseArgsResult {
  time: string;
  gender: 0 | 1;
  sect: 1 | 2;
}

export function parseArgs(args: string[]): ParseArgsResult {
  const [, , time, genderString, sectString] = args;

  let gender: 0 | 1 = 1;
  if (genderString) {
    gender = Number.parseInt(genderString) as 0 | 1;
    if (isNaN(gender) || ![0, 1].includes(gender)) {
      throw new Error(`性别参数无效。男性传 1，女性传 0。`);
    }
  }

  let sect: 1 | 2 = 2;
  if (sectString) {
    sect = Number.parseInt(sectString) as 1 | 2;
    if (isNaN(sect) || ![1, 2].includes(sect)) {
      throw new Error(
        `早晚子时配置参数无效。传 1 表示 23:00-23:59 日干支为明天，传 2 表示 23:00-23:59 日干支为当天。`
      );
    }
  }

  return { time, gender, sect };
}

// ---------------------------------------------------------------------------
// 边界约定参数（新增，向后兼容：旧的位置参数用法完全不变）
// ---------------------------------------------------------------------------

export interface BoundaryCliOptions {
  /** IANA 时区名，默认 Asia/Shanghai（本项目历来假定输入为北京时间钟表读数） */
  zone: string;
  /** auto=能判定就自动扣夏令时；off=按钟表原样（数据集 bare-clock 口径）；on=强制扣 1 小时 */
  dst: 'auto' | 'off' | 'on';
  /** 出生地经度，东经为正。不传则不做真太阳时校正 */
  longitude?: number;
  /** 是否在经度校正上再叠加均时差（NOAA 近似式） */
  eot: boolean;
  /** 晚子时边界时是否额外打印另一种换日约定的完整命盘 */
  dual: boolean;
  /** 输出结构化 JSON（供测试/程序消费） */
  json: boolean;
}

export interface ParseSolarArgsResult extends ParseArgsResult {
  options: BoundaryCliOptions;
}

const DEFAULT_CLI_OPTIONS: BoundaryCliOptions = {
  zone: 'Asia/Shanghai',
  dst: 'auto',
  eot: false,
  dual: false,
  json: false,
};

/**
 * 解析阳历排盘参数。兼容两种写法：
 *   旧：node buildBaziFromSolar.ts "1995-06-20T10:00:00" 1 2
 *   新：node buildBaziFromSolar.ts "1995-06-20T10:00:00" 1 2 --dst off --longitude 75.9 --eot --dual --json
 * 也支持 --gender / --sect 显式写法。
 */
export function parseSolarArgs(args: string[]): ParseSolarArgsResult {
  const argv = args.slice(2);
  const positional: string[] = [];
  const options: BoundaryCliOptions = { ...DEFAULT_CLI_OPTIONS };
  let genderOverride: number | undefined;
  let sectOverride: number | undefined;

  const needValue = (flag: string, i: number): string => {
    const v = argv[i + 1];
    if (v === undefined || v.startsWith('--')) {
      throw new Error(`${flag} 需要一个值。`);
    }
    return v;
  };

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) {
      positional.push(a);
      continue;
    }
    switch (a) {
      case '--zone':
        options.zone = needValue(a, i); i++; break;
      case '--dst': {
        const v = needValue(a, i); i++;
        if (!['auto', 'off', 'on'].includes(v)) {
          throw new Error(`--dst 只能是 auto / off / on，收到：${v}`);
        }
        options.dst = v as BoundaryCliOptions['dst'];
        break;
      }
      case '--longitude':
      case '--lon': {
        const v = Number(needValue(a, i)); i++;
        if (Number.isNaN(v)) throw new Error(`--longitude 需要数字（东经为正），收到：${argv[i]}`);
        options.longitude = v;
        break;
      }
      case '--eot':
        options.eot = true; break;
      case '--dual':
        options.dual = true; break;
      case '--json':
        options.json = true; break;
      case '--gender': {
        const v = Number(needValue(a, i)); i++;
        if (![0, 1].includes(v)) throw new Error(`--gender 只能是 0(女) / 1(男)，收到：${v}`);
        genderOverride = v;
        break;
      }
      case '--sect': {
        const v = Number(needValue(a, i)); i++;
        if (![1, 2].includes(v)) throw new Error(`--sect 只能是 1(23:00换日) / 2(午夜换日)，收到：${v}`);
        sectOverride = v;
        break;
      }
      case '--help':
      case '-h':
        throw new Error(HELP_TEXT);
      default:
        throw new Error(`未知参数：${a}\n\n${HELP_TEXT}`);
    }
  }

  const [time, genderString, sectString] = positional;
  if (!time) throw new Error(`缺少出生时间参数。\n\n${HELP_TEXT}`);

  let gender: 0 | 1 = 1;
  if (genderOverride !== undefined) gender = genderOverride as 0 | 1;
  else if (genderString) {
    gender = Number.parseInt(genderString) as 0 | 1;
    if (isNaN(gender) || ![0, 1].includes(gender)) {
      throw new Error(`性别参数无效。男性传 1，女性传 0。`);
    }
  }

  let sect: 1 | 2 = 2;
  if (sectOverride !== undefined) sect = sectOverride as 1 | 2;
  else if (sectString) {
    sect = Number.parseInt(sectString) as 1 | 2;
    if (isNaN(sect) || ![1, 2].includes(sect)) {
      throw new Error(
        `早晚子时配置参数无效。传 1 表示 23:00-23:59 日干支为明天，传 2 表示 23:00-23:59 日干支为当天。`
      );
    }
  }

  return { time, gender, sect, options };
}

export const HELP_TEXT = `用法：
  node scripts/buildBaziFromSolar.ts <ISO时间> [性别0|1] [sect1|2] [选项]

选项：
  --zone <IANA时区>    默认 Asia/Shanghai
  --dst auto|off|on    夏令时：auto 自动判定并扣除（默认）；off 按钟表原样；on 强制扣 1 小时
  --longitude <度>     出生地经度（东经为正），启用真太阳时校正；不传则不校正
  --eot                在经度校正上叠加均时差（NOAA 近似式，±30 秒）
  --dual               晚子时边界时额外打印另一种换日约定的完整命盘
  --json               输出结构化 JSON
  --gender / --sect    显式指定性别与换日约定

示例：
  node scripts/buildBaziFromSolar.ts "1995-06-20T10:00:00" 1 2
  node scripts/buildBaziFromSolar.ts "1990-06-15T23:30:00" 1 --dual
  node scripts/buildBaziFromSolar.ts "1988-07-15T15:30:00" 1 --dst off
  node scripts/buildBaziFromSolar.ts "1985-01-20T09:20:00" 1 --longitude 75.9 --eot`;
