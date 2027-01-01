#!/usr/bin/env node
// Compares a text before and after editing, and reports every fact that changed.
//   node facts.mjs before.md after.md [--json]
// Exit code: 0 nothing changed, 2 something needs a look, 1 wrong usage.
//
// "changed" means a number, name, date, link, quote, citation or piece of code is gone or new.
// "check" means the fact is still there but what is said about it may have moved:
// a hedge, bound, precision marker or obligation was dropped or altered ("fastest 8s" became "only 8s",
// "must" became "should", "12%" became "about 12%"), or a number now counts something else.
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";
import { assertFlags } from "./config.mjs";
import { redactText, redactValue } from "./redact.mjs";

const words = (s) => s.split("|");
const anyOf = (list) => new RegExp(`(?<![\\p{L}\\p{N}-])(?:${list})(?![\\p{L}\\p{N}-])`, "giu");

const MULTIPLIER = { hundred: 1e2, ratus: 1e2, thousand: 1e3, ribu: 1e3, rb: 1e3, k: 1e3, million: 1e6, juta: 1e6, jt: 1e6, m: 1e6, billion: 1e9, miliar: 1e9, milyar: 1e9, bn: 1e9, trillion: 1e12, triliun: 1e12 };
// Units that change the fact when swapped while the number stays the same: "15 minutes" is not "15 hours".
const MEASURE_GROUPS = {
  time: {
    millisecond: ["ms", "millisecond", "milliseconds", "毫秒", "ミリ秒", "밀리초", "milliseconde", "millisecondes"],
    second: ["s", "sec", "secs", "second", "seconds", "detik", "秒", "초", "seconde", "secondes"],
    minute: ["min", "mins", "minute", "minutes", "menit", "分钟", "分", "분"],
    hour: ["h", "hr", "hrs", "hour", "hours", "jam", "小时", "时", "時間", "시간", "heure", "heures"],
    day: ["day", "days", "hari", "天", "日", "일", "jour", "jours"],
    week: ["week", "weeks", "minggu", "周", "週", "週間", "주", "semaine", "semaines"],
    month: ["month", "months", "bulan", "个月", "月", "개월", "달", "か月", "ヶ月", "カ月", "ケ月", "ヵ月", "mois"],
    year: ["year", "years", "tahun", "年", "년", "an", "ans", "année", "années"],
  },
  length: {
    millimeter: ["mm", "millimeter", "millimeters", "毫米", "ミリ", "밀리", "millimètre", "millimètres"],
    centimeter: ["cm", "centimeter", "centimeters", "厘米", "センチ", "센티", "centimètre", "centimètres"],
    meter: ["meter", "meters", "米", "メートル", "미터", "mètre", "mètres"],
    kilometer: ["km", "kilometer", "kilometers", "公里", "千米", "キロ", "킬로", "kilomètre", "kilomètres"],
  },
  mass: {
    gram: ["g", "gram", "grams", "克", "グラム", "그램", "gramme", "grammes"],
    kilogram: ["kg", "kilogram", "kilograms", "千克", "公斤", "キログラム", "킬로그램", "kilogramme", "kilogrammes"],
    ton: ["ton", "tons", "吨", "トン", "톤", "tonne", "tonnes"],
  },
  volume: {
    milliliter: ["ml", "milliliter", "milliliters", "毫升", "ミリリットル", "밀리리터", "millilitre", "millilitres"],
    liter: ["liter", "liters", "litre", "litres", "升", "リットル", "리터"],
  },
  data: {
    kilobyte: ["kb", "kilobyte", "kilobytes", "ko", "キロバイト", "킬로바이트"],
    megabyte: ["mb", "megabyte", "megabytes", "mo", "メガバイト", "메가바이트"],
    gigabyte: ["gb", "gigabyte", "gigabytes", "go", "ギガバイト", "기가바이트"],
    terabyte: ["tb", "terabyte", "terabytes", "テラバイト", "테라바이트"],
  },
};
const MEASURE = new Map();
for (const [dim, units] of Object.entries(MEASURE_GROUPS)) for (const [unit, aliases] of Object.entries(units)) for (const alias of [unit, ...aliases]) MEASURE.set(alias.toLowerCase(), { dim, unit });
const ATTACHED = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u;
function measureAfter(after) {
  if (/^\s*[日号號]/u.test(after)) return null; // day of the month, not a duration
  const m = after.match(/^\s*([\p{L}]{1,12})(?![\p{L}])/u);
  const whole = m ? MEASURE.get(m[1].toLowerCase()) ?? null : null;
  if (whole) return whole;
  // Japanese, Korean and mixed CJK text attach units directly to the number ("15分で", "15분이", "5kg以上").
  const attached = after.match(/^\s*([\p{L}]{1,6})/u);
  if (!attached || !ATTACHED.test(attached[1])) return null;
  for (let n = attached[1].length; n >= 1; n--) {
    const hit = MEASURE.get(attached[1].slice(0, n).toLowerCase());
    if (hit) return hit;
  }
  return null;
}
const SPELLED = Object.fromEntries([
  ...words("zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve").map((w, i) => [w, i]),
  ...words("nol|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas").map((w, i) => [w, i]),
]);
const QUALIFIER = {
  about: "about|around|roughly|approximately|some|circa|~|≈|sekitar|kira-kira|kurang lebih|kisaran",
  average: "average|on average|rata-rata|rata rata",
  fastest: "fastest|quickest|best case|best-case|paling cepat|tercepat",
  slowest: "slowest|worst case|worst-case|paling lambat|terlambat|terlama",
  only: "only|just|merely|as little as|hanya|cuma|cuman",
  "more than": "over|more than|at least|above|exceeding|no fewer than|>|≥|>=|lebih dari|di atas|sedikitnya|setidaknya|paling sedikit|minimal|melebihi",
  "less than": "under|less than|fewer than|below|up to|at most|almost|nearly|maximum|max|highest|<|≤|<=|kurang dari|di bawah|hampir|paling banyak|maksimal|hingga",
};
const QUALIFIER_CJK = {
  about: "大约|约",
  average: "平均",
  fastest: "最快",
  slowest: "最慢",
  only: "只需",
  "more than": "至少|最少|不低于|不少于",
  "less than": "最多|至多|最高|不超过|不高于",
};
// Beta-language precision markers. Each pattern is anchored at the end so only a marker right before the number counts.
const QUALIFIER_BETA = [
  ["about", /(?:environ|à peu près|aux alentours de)\s*$/iu],
  ["about", /(?:およそ|おおよそ|大体|(?<![予制契婚預要])約)\s*$/u],
  ["about", /(?<![\p{L}])약\s*$|대략\s*$/u],
  ["average", /(?:en moyenne|평균)\s*$/iu],
  ["more than", /(?:au moins|au minimum|minimum|plus de)\s*$/iu],
  ["more than", /(?:(?<![\p{L}])최소한|최소|적어도|少なくとも|最低でも|最低)\s*$/u],
  ["less than", /(?:au plus|au maximum|maximum|moins de)\s*$/iu],
  ["less than", /(?:(?<![\p{L}])최대|많아야|최고|最大|最高|せいぜい|多くても)(?:で)?\s*$/u],
  ["exact", /(?:exactement|정확히|ちょうど)\s*$/iu],
];
// Markers can matter without a digit next to them ("about a dozen", "apply at least once", "must", "建议").
// Each group keeps synonyms together, so swapping "about" for "around" does not look like a change.
const MARKERS = {
  about: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:about|around|roughly|approximately|circa|sekitar|kira-kira|kurang lebih|kisaran|environ|à peu près|aux alentours de)(?![\p{L}\p{N}-])\s+(?=(?:a\s+)?(?:dozen|half|\d|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|million|dozens|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas|seratus|seribu|sejuta))|(?:大约|约|およそ|おおよそ|(?<![予制契婚預要])約)\s*(?=[\d一二三四五六七八九十百千万亿半两])|(?<![\p{L}])약\s*(?=\d)|(?<![\p{L}\p{N}-])environ(?![\p{L}\p{N}-])/giu },
  average: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:average|on average|rata-rata|rata rata|en moyenne)(?![\p{L}\p{N}-])|平均|평균/giu },
  fastest: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:fastest|quickest|best case|best-case|paling cepat|tercepat)(?![\p{L}\p{N}-])|最快/giu },
  slowest: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:slowest|worst case|worst-case|paling lambat|terlambat|terlama)(?![\p{L}\p{N}-])|最慢/giu },
  only: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:only|just|merely|as little as|hanya|cuma|cuman)(?![\p{L}\p{N}-])|只需/giu },
  exact: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:exactly|exact|precisely|persis|tepatnya|exactement)(?![\p{L}\p{N}-])|恰好|正好|정확히|ちょうど/giu },
  lower: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:at least|at minimum|no fewer than|minimal|minimum|lebih dari|di atas|sedikitnya|setidaknya|paling sedikit|melebihi|au moins|au minimum)(?![\p{L}\p{N}-])|(?:au moins|au minimum|plus de)\s*(?=\d)|(?:적어도|최소한|최소)\s*(?=\d)|(?:少なくとも|最低でも|最低)(?:で)?\s*(?=\d)|至少|最少|不低于|不少于|(?<=[\d%])(?:\s*[\p{L}]{0,3})?\s*(?:以上|이상)/giu },
  upper: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:at most|no more than|up to|maximum|maximal|highest|maksimal|hingga|paling banyak)(?![\p{L}\p{N}-])|(?:au plus|au maximum|moins de)\s*(?=\d)|(?:최대|많아야)\s*(?=\d)|(?:最大|最高|せいぜい|多くても)(?:で)?\s*(?=\d)|最多|至多|最高|不超过|不高于|(?<=[\d%])(?:\s*[\p{L}]{0,3})?\s*(?:以下|未満|이하|미만)/giu },
  obligation: { kind: "modality", re: /(?<![\p{L}\p{N}-])(?:must|shall|required|mandatory|have to|has to|had to|need to|needs to|wajib|harus|mesti|diwajibkan)(?![\p{L}\p{N}-])|必须|务必/giu },
  recommendation: { kind: "modality", re: /(?<![\p{L}\p{N}-])(?:should|recommended|recommend|advisable|advised|disarankan|sebaiknya|seharusnya|dianjurkan)(?![\p{L}\p{N}-])|建议|应该|应当/giu },
  windowStart: { kind: "window", re: /(?<![\p{L}\p{N}-])(?:since|ever since|starting (?:from|in|on)?|sejak|mulai|depuis|à partir (?:de|du|d['’]))(?![\p{L}\p{N}-])|以来|起(?=[，。,.\s]|$)|から|부터|以降/giu },
  windowEnd: { kind: "window", re: /(?<![\p{L}\p{N}-])(?:until|till|through|sampai|hingga|jusqu['’](?:à|au|aux))(?![\p{L}\p{N}-])|まで(?!に)|까지/giu },
  windowDeadline: { kind: "window", re: /(?<![\p{L}\p{N}-])(?:within|before|no later than|ahead of|by the end of|by (?:then|tomorrow|tonight|next|this|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december)|by \d)|paling lambat|sebelum|dalam waktu|以内|之内|之前|以前|avant|までに|이내|전에/giu },
  windowAfter: { kind: "window", re: /(?<![\p{L}\p{N}-])(?:afterwards?|later than)(?![\p{L}\p{N}-])|(?<![\p{L}\p{N}-])(?:after|setelah|sesudah|apres|après)\s+(?=\d|(?:a|an|the|this|next|last|each|every|one|two|three|four|five|six|seven|eight|nine|ten|few|several)\b|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|tomorrow|yesterday|launch|release|deadline|meeting|session|trial|review|edit|cutoff|cut-off|end\b)|(?<![然最以而随皇])后(?![来面续果悔台背])|之后|以后|過後|过后|(?<![最])後(?!来)|(?:\d+\s*[일주개월년시간분초])\s*(?:뒤|후)/giu },
};
const QUALIFIER_GROUPS = ["about", "average", "fastest", "slowest", "only", "exact", "lower", "upper"];
const WINDOW_GROUPS = ["windowStart", "windowEnd", "windowDeadline", "windowAfter"];
const FR_MONTHS = new Map([["janvier", 1], ["février", 2], ["fevrier", 2], ["mars", 3], ["avril", 4], ["mai", 5], ["juin", 6], ["juillet", 7], ["août", 8], ["aout", 8], ["septembre", 9], ["octobre", 10], ["novembre", 11], ["décembre", 12], ["decembre", 12]]);
const FR_MONTH_WORDS = "[Jj]anvier|[Ff]évrier|[Ff]evrier|mars|[Aa]vril|[Mm]ai|[Jj]uin|[Jj]uillet|[Aa]oût|[Aa]out|[Ss]eptembre|[Oo]ctobre|[Nn]ovembre|[Dd]écembre|[Dd]ecembre";
const FR_WEEKDAYS = "[Ll]undi|[Mm]ardi|[Mm]ercredi|[Jj]eudi|[Vv]endredi|[Ss]amedi|[Dd]imanche";
// Dates are written in one shape before comparing: "12 月" and "bulan 12" are both "month 12", and month-less
// days ("the 12th", "tanggal 12", "12 日") are "day 12" so a day cannot silently turn into a month.
// Korean dates use 년/월/일, and French dates use weekday names or day + month + optional year.
const DATE_WORDS = new RegExp(
  `(?<![\\p{L}\\p{N}])\\d{4}[-/]\\d{1,2}[-/]\\d{1,2}(?![\\p{L}\\p{N}])` +
  `|(?<![\\p{L}\\p{N}])(?:January|February|March|April|May(?![ \\t]+(?:I|we|you|he|she|it|they|there|this|that|be|have|need|want|seem|sound|look|feel|become)\\b)|June|July|August|September|October|November|December|Januari|Februari|Maret|Mei|Juni|Juli|Agustus|Oktober|Desember|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Senin|Selasa|Rabu|Kamis|Jumat|Sabtu|Minggu)(?![\\p{L}\\p{N}])` +
  `|(?:上|下|这|本)?(?:星期|周|礼拜)[一二三四五六日天]` +
  `|(?:(?:\\d{4})\\s*年\\s*)?\\d{1,2}\\s*月(?:\\s*\\d{1,2}\\s*[日号號])?` +
  `|(?:(?:\\d{4})\\s*년\\s*)?\\d{1,2}\\s*월(?:\\s*\\d{1,2}\\s*일)?` +
  `|(?<![\\p{L}\\p{N}])(?:${FR_WEEKDAYS})(?![\\p{L}\\p{N}])` +
  `|(?<![\\p{L}\\p{N}])\\d{1,2}(?:er)?\\s+(?:${FR_MONTH_WORDS})(?:\\s+\\d{4})?(?![\\p{L}\\p{N}])` +
  `|(?<![\\p{L}\\p{N}])(?:${FR_MONTH_WORDS})\\s+\\d{4}(?![\\p{L}\\p{N}])` +
  `|(?<![\\p{L}\\p{N}])(?:${FR_MONTH_WORDS})(?![\\p{L}\\p{N}])` +
  `|(?<![\\p{L}\\p{N}])[Bb]ulan\\s*(?:ke-?\\s*)?\\d{1,2}(?!\\d)`,
  "gu"
);
// Month-less days stay in the text so their number is also read as a number; they are only added to the date list.
const DAY_WORDS = /(?<![\p{L}\p{N}])\d{1,2}(?:st|nd|rd|th)(?![\p{L}\p{N}])|(?<![\p{L}\p{N}])(?:[Tt]anggal|[Tt]gl\.?)\s*\d{1,2}(?!\d)|\d{1,2}\s*[日号號]/gu;
function canonDate(raw, after = "") {
  const s = raw.replace(/\s+/g, " ").trim();
  const iso = s.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/);
  if (iso) {
    const month = Number(iso[2]), day = Number(iso[3]);
    if (month >= 1 && month <= 12 && day >= 1 && day <= 31) return `${iso[1]} year month ${month} day ${day}`;
  }
  const ko = s.replace(/년/g, "年").replace(/월/g, "月").replace(/일/g, "日");
  if (/[月日号號]/.test(ko)) {
    const compact = ko.replace(/\s+/g, "").replace(/[号號]/g, "日");
    const m = compact.match(/^(?:(\d{4})年)?(?:(\d{1,2})月)?(?:(\d{1,2})日)?$/);
    if (m) return [m[1] && `${m[1]} year`, m[2] && `month ${Number(m[2])}`, m[3] && `day ${Number(m[3])}`].filter(Boolean).join(" ") || s;
  }
  const dayMonth = s.match(/^(\d{1,2})(?:er)?\s+([\p{L}]+)(?:\s+(\d{4}))?$/u);
  if (dayMonth) {
    const month = FR_MONTHS.get(dayMonth[2].toLowerCase());
    if (month) return [dayMonth[3] && `${dayMonth[3]} year`, `month ${month}`, `day ${Number(dayMonth[1])}`].filter(Boolean).join(" ");
  }
  const monthYear = s.match(/^([\p{L}]+)\s+(\d{4})$/u);
  if (monthYear) {
    const month = FR_MONTHS.get(monthYear[1].toLowerCase());
    if (month) return `${monthYear[2]} year month ${month}`;
  }
  const monthOnly = FR_MONTHS.get(s.toLowerCase());
  if (monthOnly) return `month ${monthOnly}`;
  let m = s.match(/^(?:tanggal|tgl\.?)\s*(\d{1,2})$/i);
  if (m) return `day ${Number(m[1])}`;
  m = s.match(/^bulan\s*(?:ke-?\s*)?(\d{1,2})$/i);
  if (m) return `month ${Number(m[1])}`;
  m = s.match(/^(\d{1,2})(?:st|nd|rd|th)$/);
  if (m) return /^\s*(?:century|centuries|anniversary|floor|place|grade|edition|term|year|week|month)/i.test(after) ? null : `day ${Number(m[1])}`;
  return s.toLowerCase();
}
// Han personal names: a common surname followed by one or two given-name characters, with a person cue before or after.
// This is a heuristic: it only looks at names that the text itself frames as people, and skips common surname-led words.
const HAN_SURNAMES = new Set("王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾萧田董袁潘于蒋蔡余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫孔汤");
const HAN_COMPOUND = new Set(["欧阳", "上官", "司马", "诸葛", "东方", "皇甫", "尉迟", "公孙", "慕容", "宇文", "司徒", "司空", "夏侯", "令狐", "轩辕", "长孙", "南宫", "西门", "东郭", "百里", "呼延", "端木", "独孤", "闻人", "赫连", "澹台", "公羊", "宗政", "濮阳", "太叔", "申屠", "钟离", "鲜于", "闾丘", "子车", "司寇", "巫马", "公西", "颛孙", "公良", "漆雕", "乐正", "谷梁", "拓跋", "夹谷", "段干", "东里", "南门", "羊舌", "微生", "公冶", "第五"]);
const HAN_STOP_CHARS = new Set("的了是在和与及或说等为有将已曾也不没对向给把被让使请叫据同跟替帮找们");
const HAN_STOP_WORDS = new Set(["高兴", "高级", "高校", "高效", "高原", "高手", "高度", "高温", "高压", "高速", "高价", "高尚", "王国", "国王", "周末", "周年", "周期", "周围", "周全", "周折", "周一", "周二", "周三", "周四", "周五", "周六", "周日", "马上", "马路", "马匹", "马车", "许多", "许可", "曾经", "历史", "史学", "史上", "程序", "方面", "方便", "方法", "方向", "方案", "方式", "范围", "容易", "容器", "容纳", "经常", "常常", "常年", "常见", "常规", "常态", "非常", "白色", "白天", "白菜", "白宫", "黄金", "黄色", "黄昏", "石头", "石油", "叶子", "叶片", "夏天", "夏季", "金融", "金额", "阶段", "段落", "钱包", "钱财", "谢谢", "感谢", "主张", "主要", "主持", "主动", "主题", "主体", "参加", "参与", "参考", "陈述", "陈列", "陈旧", "胡说", "胡须", "林木", "林区", "林业", "何处", "何时", "何况", "何等", "余下", "其余", "余地", "余额", "潜伏", "沉默", "沉重", "纱布", "钟表", "钟情", "田地", "田野", "任何", "任务", "任期", "任人", "唐突", "宋朝", "宋体", "郑重", "谢意", "谢绝", "韩国", "韩语", "文字", "文学", "文明", "文物", "文件", "文化", "文章", "温和", "武力", "武器", "武术", "龙门", "龙头", "龙年", "万一", "万分", "万众", "汤圆", "乔装", "贺卡", "赖皮", "江面", "江南", "江北", "江东", "江苏", "江西", "江山", "史前", "顾客", "顾忌", "顾全", "孟浪", "施工", "施展", "洪水", "汪洋", "康复", "健康", "毛巾", "毛病", "毛衣", "秦岭", "秦朝", "黎明", "易碎", "交易", "依赖", "熊猫", "陆续", "陆地", "陆军", "孔子", "孔雀", "丁香", "丁点", "杜鹃", "杜绝", "萧条", "于是", "董事", "严重", "严格", "严禁", "严肃", "莫名", "莫非", "罗列", "罗马", "桥梁", "杨柳", "朱红", "朱门", "徐徐", "孙子", "胡椒", "周到", "周报", "周边", "周游", "周旋", "周详", "周知", "高铁", "高峰", "高薪", "高档", "高额", "高估", "高见", "高调", "高中", "程度", "程控", "方圆", "方针", "范畴", "范式", "范本", "容积", "常用", "白酒", "白领", "白银", "白纸", "黄牌", "石雕", "夏装", "金色", "金属", "段位", "钱币", "主席", "主任", "部长", "总统", "经理", "先生", "女士", "老师", "教授", "博士", "医生", "记者", "作者", "专家", "同学", "队伍", "队长", "错误", "难题", "问题", "风景", "额度", "钟头", "田间", "任职", "任意", "石桥", "江边", "江河", "江湖", "史书", "顾问", "顾家", "龙舟", "汤水", "江水", "毛线", "秦腔", "易学", "常人", "武艺", "贺礼", "赖账", "文笔", "文献", "文采", "庞杂"]);
const HAN_BEFORE = new Set("由向给跟与和请叫让找替帮对是有据说及或同派使令邀约");
const HAN_BEFORE_WORDS = ["记者", "作者", "专家", "先生", "女士", "老师", "教授", "博士", "医生", "经理", "主任", "部长", "主席", "总统"];
const HAN_AFTER = ["先生", "女士", "老师", "教授", "博士", "医生", "经理", "主任", "部长", "主席", "总统", "同学", "记者", "作者", "专家", "团队", "等人", "表示", "认为", "指出", "强调", "介绍", "解释", "回答", "透露", "回忆", "补充", "总结", "提醒", "建议", "宣布", "证实", "否认", "提出", "写道", "报道", "发言", "负责", "参加", "提交", "发现", "完成", "带领", "主持", "担任", "获得", "赢得", "说", "和", "与", "及", "或", "在", "将", "已", "曾", "也", "都", "不", "没", "是", "把", "被", "让", "向", "给", "对", "的", "等", "同", "跟"];
function hanNames(text) {
  const out = [];
  for (const m of text.matchAll(/\p{Script=Han}+/gu)) {
    const run = m[0];
    for (let i = 0; i < run.length; i++) {
      let compound = false;
      for (const n of [4, 3, 2]) {
        compound = n >= 3 && HAN_COMPOUND.has(run.slice(i, i + 2));
        const single = HAN_SURNAMES.has(run[i]);
        if (!(compound || single) || i + n > run.length) continue;
        if (compound && n === 2) continue;
        if (!compound && n === 4) continue;
        const name = run.slice(i, i + n);
        if ([...name].some((c) => HAN_STOP_CHARS.has(c)) || HAN_STOP_WORDS.has(name) || HAN_STOP_WORDS.has(name.slice(0, 2))) continue;
        const before = run.slice(0, i), after = run.slice(i + n);
        const beforeCue = !!before && (HAN_BEFORE.has(before.at(-1)) || HAN_BEFORE_WORDS.some((w) => before.endsWith(w)));
        const afterCue = HAN_AFTER.some((cue) => after.startsWith(cue));
        if (before && !beforeCue) continue;
        if (after && !afterCue) continue;
        if (run !== name && !beforeCue && !afterCue) continue;
        out.push(name);
        break;
      }
    }
  }
  return out;
}
// "World Health Organization (WHO)" or "世界卫生组织（WHO）": dropping the long form or the acronym keeps the same entity.
function entityAliases(text) {
  const out = [];
  const re = /([\p{Script=Han}]{2,10}|(?:\p{Lu}[\p{L}\p{N}.&'’-]*(?:\s+(?:(?:of|the|and|for|de|di|dan|&)\s+)?[\p{Lu}][\p{L}\p{N}.&'’-]*)*))\s*[（(]\s*([A-Z][A-Z0-9-]{1,9})\s*[）)]/gu;
  for (const m of text.matchAll(re)) {
    const full = m[1].trim();
    if (!/\p{Script=Han}/u.test(full) && !/\s/.test(full) && !/^[A-Z0-9-]{2,}$/.test(full)) continue;
    out.push({ full, acronym: m[2] });
  }
  return out;
}
const CERTAINTY = {
  hedge: "may|might|could|can(?! be seen)|possibly|perhaps|probably|likely|unlikely|appears?|seems?|suggests?|suggested|indicates?|estimated|reportedly|allegedly|suspected|tends?|preliminary|mungkin|barangkali|bisa jadi|kemungkinan|diduga|diperkirakan|cenderung|tampaknya|sepertinya|kelihatannya|berpotensi|(?<!(?:diharapkan|berharap|harapan|semoga|agar|supaya)[^.!?\\n]{0,80})dapat(?! di(?:ketahui|lihat|simpulkan|katakan))|konon|disebut-sebut|mengindikasikan",
  absolute: "always|never|proves?|proven|guarantees?|guaranteed|certainly|definitely|undoubtedly|clearly shows|every|all|none|selalu|pasti|terbukti|membuktikan|menjamin|dijamin|jelas menunjukkan|semua|seluruh|setiap",
  cause: "causes?|caused|leads? to|led to|results? in|resulted in|because of|due to|drives?|menyebabkan|disebabkan|mengakibatkan|akibat|berkat|membuat",
  link: "associated with|association|correlat\\w+|linked to|related to|coincid\\w+|berkorelasi|korelasi|berkaitan|terkait|berhubungan|bersamaan dengan",
  role: "led(?! (?:to|by|nowhere))|leading the|managed(?! to)|headed|directed|oversaw|supervised|spearheaded|memimpin|mengelola|mengepalai|membawahi|mengomandoi|bertanggung jawab atas",
  negation: "not|no|never|without|cannot|\\w+n['’]t|neither|nor|tidak|bukan|belum|tanpa|nggak|enggak|gak|tak|jangan",
};
// Chinese has no spaces between words, so word-boundary regexes miss markers inside a sentence.
const CJK_CERTAINTY = {
  hedge: /可能|也许|或许|似乎|看起来|初步|估计|推测|倾向于/g,
  absolute: /一定|肯定|必然|绝对|显然|证明|保证|所有|全部|每个|从不|永远|绝不/g,
  cause: /导致|造成|引起|因为|由于|使得/g,
  link: /相关|关联|有关|伴随/g,
  role: /负责|领导|管理|带领|主持/g,
  negation: /没有|不是|不会|不能|不要|不用|不得|未曾|并未|无法|并非|禁止|避免|缺乏|缺少|没(?!有|错)|不(?!过|错|少|断|仅|只|但|论|管|光|久|同|如|妨|愧)|未(?!来|必)|无(?!论|数|比|尽)|非(?!常|凡)/g,
};
const bounded = (list) => new RegExp(`(?<![\\p{L}\\p{N}])(?:${list})(?![\\p{L}\\p{N}])`, "giu");
const POLARITY = [
  { pos: bounded("approv(?:e|es|ed|ing|al|als)|accept(?:s|ed|ing|ance)?|endors(?:e|es|ed|ing|ement)"), neg: bounded("reject(?:s|ed|ing|ion|ions)?|refus(?:e|es|ed|ing|al)|oppos(?:e|es|ed|ing|ition)") },
  { pos: bounded("allow(?:s|ed|ing)?|permit(?:s|ted|ting)?|permitted"), neg: bounded("forbid(?:s|den|ding)?|forbade|prohibit(?:s|ed|ing|ion)?|ban(?:s|ned|ning)?") },
  { pos: bounded("includ(?:e|es|ed|ing|ion)|include"), neg: bounded("exclud(?:e|es|ed|ing|ion)|exclude") },
  { pos: bounded("increas(?:e|es|ed|ing)|ris(?:e|es|ing|en)|rose|rais(?:e|es|ed|ing)|grow(?:s|ing)?|grew|grown"), neg: bounded("decreas(?:e|es|ed|ing)|fall(?:s|ing)?|fell|fallen|drop(?:s|ped|ping)?|lower(?:s|ed|ing)?|reduc(?:e|es|ed|ing|tion)") },
  { pos: bounded("win(?:s|ning)?|won"), neg: bounded("los(?:e|es|ing|t)") },
  { pos: bounded("open(?:s|ed|ing)?"), neg: bounded("clos(?:e|es|ed|ing)") },
  { pos: bounded("agree(?:s|d|ing|ment)?"), neg: bounded("disagree(?:s|d|ing|ment)?|oppos(?:e|es|ed|ing|ition)") },
  { pos: bounded("confirm(?:s|ed|ing|ation)?"), neg: bounded("den(?:y|ies|ied|ying|ial)") },
  { pos: bounded("enabl(?:e|es|ed|ing)|active"), neg: bounded("disabl(?:e|es|ed|ing)|inactive") },
  { pos: bounded("pass(?:es|ed|ing)?"), neg: bounded("fail(?:s|ed|ing|ure)?") },
  { pos: bounded("setuju|menyetujui|disetujui|terima|menerima|diterima|izin|mengizinkan|diizinkan"), neg: bounded("tolak|menolak|ditolak|larang|melarang|dilarang|naik|meningkat|menaikkan|turun|menurun|menurunkan") },
  { pos: bounded("buka|membuka|dibuka|lulus|lolos|aktif|benar"), neg: bounded("tutup|menutup|ditutup|gagal|nonaktif|salah") },
  { pos: bounded("approuv(?:e|es|é|ée|és|ées|er)|accept(?:e|es|é|ée|és|ées|er)|autoris(?:e|es|é|ée|és|ées|er)|augment(?:e|es|é|ée|és|ées|er)|ouvr(?:e|es|ert|erte|er)|gagn(?:e|es|é|ée|er)|réuss(?:i|it|ie|ir)|actif|vrai"), neg: bounded("rejet(?:e|es|é|ée|és|ées|er)|refus(?:e|es|é|ée|és|ées|er)|interdi(?:t|te|s|tes|re)|diminu(?:e|es|é|ée|er)|baiss(?:e|es|é|ée|er)|ferm(?:e|es|é|ée|er)|perd(?:u|ue|us|ues|re)|échou(?:e|es|é|ée|er)|inactif|faux") },
];
const POLARITY_CJK = [
  { pos: /批准|接受|允许|增加|上升|提高|开始|成功|同意|确认|启用|打开/g, neg: /拒绝|禁止|减少|下降|降低|停止|失败|反对|否认|禁用|关闭/g },
  { pos: /承認|受け入れ|許可|増加|上昇|開始|成功|賛成|確認|有効|開く/g, neg: /拒否|禁止|減少|下降|停止|失敗|反対|否認|無効|閉じる/g },
  { pos: /승인|수락|허용|증가|상승|시작|성공|찬성|확인|활성|열다/g, neg: /거부|거절|금지|감소|하락|중지|실패|반대|부인|비활성|닫다/g },
];
const FUTURE = [
  /(?<![\p{L}\p{N}-])(?:will|shall|gonna|going to|\p{L}+['’]ll)(?![\p{L}\p{N}-])/giu,
  /(?<![\p{L}\p{N}-])(?:akan|bakal)(?![\p{L}\p{N}-])/giu,
  /(?:将要|将会|即将)/gu,
  /(?:予定|つもり)/gu,
  /(?<![\p{L}\p{N}-])예정(?![\p{L}\p{N}-])/gu,
];
const COMPLETED = [
  /(?<![\p{L}\p{N}-])(?:has|have|had)\s+(?:\p{L}{3,}ed|been|done|gone|known|seen|taken|given|written|made|built|paid|sent|held|sold|told|found|kept|left|met|run|begun|become|come|brought|bought|caught|chosen|driven|eaten|fallen|felt|fought|forgotten|gotten|grown|heard|hidden|hit|hurt|laid|led|lent|let|lain|lost|meant|put|read|ridden|rung|risen|said|shaken|shown|shut|sung|sunk|sat|slept|spoken|spent|stood|stolen|stuck|struck|sworn|swept|swum|taught|torn|thought|thrown|understood|woken|worn|won)(?![\p{L}\p{N}-])/giu,
  /(?<![\p{L}\p{N}-])(?:sudah|telah)(?![\p{L}\p{N}-])/giu,
  /(?:已经|已(?=[\p{Script=Han}]))/gu,
];
const matchesOf = (re, text) => [...text.matchAll(new RegExp(re.source, re.flags.includes("g") ? re.flags : `${re.flags}g`))].map((m) => m[0].toLowerCase());
const NAME_STOP = new Set("the this that these those we they he she it i you our their his her its my your a an and or but in on at for with from by as if when while after before however meanwhile yet so then there here what who which why how also some many most all no not new kami kita mereka dia ini itu para semua namun tetapi tapi karena jika saat setelah sebelum dalam pada di ke dari yang untuk dengan sebagai oleh adalah akan sudah telah le la les un une des ce cette ces nous vous ils elles il elle mais dans pour avec sur par en au aux du de et ou si quand après avant cependant toutefois néanmoins comme on cela ceux".split(/\s+/));
const ACTOR_DETERMINERS = new Set("the a an this that these those our my their his her its your some many several most all each every no one two three le la les un une des ce cette ces mon ma mes notre nos votre vos leur leurs plusieurs certains chaque aucun para semua seorang seekor sebuah itu ini".split(/\s+/));
const ACTOR_PRONOUNS = new Set("it he she they we you i this that these those there here one someone everyone nobody somebody who what which kami kita mereka dia saya anda nous vous ils elles il elle on ce cela ceux".split(/\s+/));
const ACTOR_SKIP = new Set("in on at after before during while when if although though because however meanwhile today yesterday tomorrow en dans sur après avant quand si mais cependant toutefois puis alors di pada ke dari setelah sebelum ketika jika tetapi namun karena untuk dengan sebagai oleh dalam hari ini itu kemarin besok sekarang kemudian lalu juga dan atau tapi yang".split(/\s+/));
const ACTOR_VERBS = new Set("is are was were be been being have has had do does did can could will would should must may might make makes made get gets got go goes went come comes came take takes took give gives gave see sees saw know knows knew think thinks thought say says said use uses used help helps helped led lead leads build builds built create creates created add adds added remove removes removed change changes changed update updates updated launch launches launched open opens opened close closes closed start starts started stop stops stopped show shows showed report reports reported write writes wrote read reads tell tells told find finds found keep keeps kept send sends sent pay pays paid sell sells sold buy buys bought bring brings brought hold holds held meet meets met run runs ran begin begins began become becomes became leave leaves left feel feels felt put puts set sets sit sits sat stand stands stood lose loses lost win wins won speak speaks spoke mean means meant move moves moved live lives lived believe believes believed include includes included continue continues continued set sets happen happens happened write writes wrote provide provides provided sit sits sat stand stands stood lose loses lost pay pays paid meet meets met include includes included continue continues continued set sets happened membantu mengelola membuat meningkatkan menurunkan mengubah membuka menutup memulai menghentikan menyelesaikan menggunakan mengatakan menyatakan menulis melaporkan".split(/\s+/));
function actorParts(sentence) {
  const tokens = sentence.replace(/^[\s"'“”‘’(\[]+/, "").match(/[\p{L}\p{N}][\p{L}\p{N}'’.-]*/gu);
  if (!tokens || tokens.length < 2) return null;
  let i = 0;
  while (i < tokens.length && ACTOR_DETERMINERS.has(tokens[i].toLowerCase())) i++;
  if (i >= tokens.length - 1) return null;
  if (i === 0 && (ACTOR_SKIP.has(tokens[0].toLowerCase()) || ACTOR_VERBS.has(tokens[0].toLowerCase()) || /(?:ed|ing)$/i.test(tokens[0]))) return null;
  const actor = tokens[i].toLowerCase();
  if (!/^[\p{Script=Latin}][\p{Script=Latin}\p{N}'’.-]*$/u.test(actor)) return null; // the actor heuristic is for spaced Latin-script sentences
  if (ACTOR_PRONOUNS.has(actor) || ACTOR_SKIP.has(actor) || ACTOR_VERBS.has(actor) || actor.length < 2 || actor.length > 30) return null;
  const rest = tokens.slice(i + 1).map((t) => t.toLowerCase()).join(" ");
  return rest ? { actor, rest } : null;
}

/**
 * Read a number written with either thousands and decimal notation: "1.250,5", "1,250.5" and "1250.5" all become 1250.5.
 * @param {string} raw
 * @returns {number}
 */
export function toNumber(raw) {
  const s = raw.replace(/[\s\u00a0\u202f]/g, "");
  const last = Math.max(s.lastIndexOf("."), s.lastIndexOf(","));
  if (last < 0) return Number(s);
  const seps = s.match(/[.,]/g), mixed = new Set(seps).size > 1;
  const grouped = /^\d{1,3}([.,]\d{3})+$/.test(s) && !s.startsWith("0");
  if (!mixed && grouped) return Number(s.replace(/[.,]/g, ""));
  return Number(`${s.slice(0, last).replace(/[.,]/g, "")}.${s.slice(last + 1)}`);
}

// Shares of the words of one sentence that come back in another
const content = (s) => new Set(s.toLowerCase().match(/\p{L}{4,}|\d+(?:[.,]\d+)*/gu) ?? []);
const shared = (a, b) => { const x = content(a), y = content(b); return x.size ? [...x].filter((w) => y.has(w)).length / x.size : 0; };
const claims = (t) => t.replace(/\s+/g, " ").split(/(?<!\b(?:et al|dkk|vs|hlm|hal|pp?|No|Dr))(?<=[.!?]["”)]?) (?=["“(]?\p{Lu})/u);

// Pulls one kind of token out of the text and blanks it, so that it is not read again as another kind
function take(state, regex, make = (m) => m[0]) {
  const found = [];
  state.text = state.text.replace(regex, (...m) => {
    const v = make(m, m[m.length - 2], m[m.length - 1]);
    if (v == null) return m[0];
    found.push(v);
    return " ".repeat(m[0].length);
  });
  return found;
}

function qualifierBefore(before) {
  for (const [name, list] of Object.entries(QUALIFIER)) if (new RegExp(`(?:^|[^\\p{L}])${list}(?:\\s(?:the|a|an|sampai))?\\s*$`, "iu").test(before)) return name;
  for (const [name, list] of Object.entries(QUALIFIER_CJK)) if (new RegExp(`(?:${list})\\s*$`, "u").test(before)) return name;
  for (const [name, re] of QUALIFIER_BETA) if (re.test(before)) return name;
  return "";
}
function qualifierAfter(after) {
  const m = after.match(/^\s*(?:[\p{L}]{0,3}\s*)?(左右|上下|以内|以下|以上|未満|程度|前後|이내|이하|이상|미만|정도|environ(?![\p{L}])|maximum(?![\p{L}])|minimum(?![\p{L}]))/iu);
  if (!m) return "";
  return /左右|上下|程度|前後|정도|environ/i.test(m[1]) ? "about" : /以内|以下|未満|이내|이하|미만|maximum/i.test(m[1]) ? "less than" : "more than";
}

/**
 * Pull the comparable fact tokens out of one text: code, links, citations, quotes, dates, numbers, ranges, names,
 * entity aliases, qualifiers, modality markers and certainty words.
 * @param {string} source
 * @returns {Record<string, any>}
 */
export function extract(source) {
  const state = { text: source.replace(/^\uFEFF/, "").replace(/\r/g, "") };
  const out = {};
  out.code = [...take(state, /```[^\n]*\n[\s\S]*?```/g, (m) => m[0].trim()), ...take(state, /`[^`\n]+`/g)];
  out.link = take(state, /\b(?:https?:\/\/|www\.|doi:\s?10\.)[^\s<>"”)\]]+|\b[\w.+-]+@[\w-]+\.[\w.]+/gi, (m) => m[0].replace(/[.,;:!?]+$/, ""));
  out.citation = [
    ...take(state, /\\(?:cite|ref|eqref)\w*(?:\[[^\]]*\])*\{[^}]+\}/g),
    ...take(state, /\[(?:\d+(?:\s?[-–,;]\s?\d+)*|@[^\]]+)\]/g, (m) => m[0].replace(/\s/g, "").replace(/–/g, "-")),
    ...take(state, /\((?:[^()]*?\p{Lu}[^()]*?,?\s)?(?:\d{4}[a-z]?|n\.d\.|t\.t\.)(?:,\s*(?:p|pp|hlm|hal)\.?\s*[\d–-]+)?(?:;[^()]*)?\)/gu, (m) => (/\p{Lu}[\p{L}'’-]+[^()]*\d{4}/u.test(m[0]) ? m[0].replace(/\s+/g, " ") : null)),
  ];
  out.quote = [...state.text.matchAll(/“([^”]{12,}?)”|"([^"\n]{12,}?)"/g)].map((m) => (m[1] ?? m[2]).replace(/\s+/g, " ").replace(/[.,]$/, "").trim()).filter((q) => q.split(" ").length >= 3);
  out.aliases = entityAliases(state.text);
  out.marker = Object.fromEntries(Object.entries(MARKERS).map(([k, { re }]) => [k, [...state.text.matchAll(re)].map((m) => m[0].replace(/\s+/g, " ").trim().toLowerCase())]));
  out.future = FUTURE.flatMap((re) => matchesOf(re, state.text));
  out.completed = COMPLETED.flatMap((re) => matchesOf(re, state.text));
  out.polarity = [...POLARITY, ...POLARITY_CJK].map(({ pos, neg }) => ({ pos: matchesOf(pos, state.text), neg: matchesOf(neg, state.text) }));
  out.date = take(state, DATE_WORDS, (m) => canonDate(m[0]));
  for (const m of state.text.matchAll(DAY_WORDS)) {
    const d = canonDate(m[0], state.text.slice(m.index + m[0].length, m.index + m[0].length + 16));
    if (d) out.date.push(d);
  }

  const version = take(state, /(?<![\p{L}\p{N}])v?\d+(?:\.\d+){2,}(?:-[\w.]+)?(?![\p{N}])/gu, (m) => (/^\d{1,3}(\.\d{3})+$/.test(m[0]) ? null : m[0]));
  version.push(...take(state, /(?<![\p{L}\p{N}])\p{Lu}[\p{L}\p{N}]*-\p{N}+(?:\.\p{N}+)*(?![\p{L}\p{N}])/gu)); // COVID-19, SHA-1
  out.number = [];
  // CJK and Hangul text has no spaces between words, so a number can follow a kanji, kana or Hangul syllable directly.
  const numberRe = /(?<![\p{Script=Latin}\p{N}_])(rp\.?|usd|idr|us\$|s\$|\$|€|£)?\s?([-−]?(?:\d+(?:[.,\u00a0\u202f]\d+)*|\.\d+)(?:e[-+]?\d+)?)(\s?%|\s(?:percent|persen)\b|\s?(?:hundred|thousand|million|billion|trillion|ratus|ribu|juta|miliar|milyar|triliun|rb|jt|bn|[km])(?![\p{L}\p{N}]))?/giu;
  for (const m of state.text.matchAll(numberRe)) {
    const tail = (m[3] ?? "").trim().toLowerCase(), percent = /^(%|percent|persen)$/.test(tail);
    const digits = m[2].replace("−", "-"), value = (/e/i.test(digits) ? Number(digits) : toNumber(digits.replace(/^-/, "")) * (digits.startsWith("-") && /[\s(]$/.test(state.text.slice(0, m.index) || " ") ? -1 : 1)) * (percent ? 1 : MULTIPLIER[tail] ?? 1);
    const before = state.text.slice(Math.max(0, m.index - 24), m.index + (m[1]?.length ?? 0)).replace(/(rp\.?|usd|idr|us\$|s\$|\$|€|£)\s?$/i, "");
    const after = state.text.slice(m.index + m[0].length, m.index + m[0].length + 60);
    out.number.push({
      raw: m[0].trim(), digits, value: Number(value.toPrecision(12)), unit: percent ? "%" : (m[1] ?? "").replace(/\.$/, "").toLowerCase(),
      qualifier: qualifierBefore(before) || qualifierAfter(after),
      noun: (after.match(/^[\s-]*(?:(?:of|the|a|an|in|dari|para)\s+)*([\p{L}]{3,})/u)?.[1] ?? "").toLowerCase(),
      measure: percent ? null : measureAfter(after),
    });
  }
  out.range = [];
  for (const m of state.text.matchAll(/(?<![\p{L}\p{N}])(\d+(?:[.,]\d+)?)\s*(?:[-–—]|to|sampai|hingga)\s*(\d+(?:[.,]\d+)?)(?![\p{L}\p{N}])/giu)) {
    const from = toNumber(m[1]), to = toNumber(m[2]);
    if (Number.isFinite(from) && Number.isFinite(to)) out.range.push({ from, to });
  }
  state.text = state.text.replace(numberRe, (m) => " ".repeat(m.length));
  // Names: Han personal names with a person cue, capitalised Latin words, and tokens ordinary words are not (SATUSEHAT, GitHub, COVID-19)
  const names = new Set([...version, ...hanNames(state.text)]), body = state.text.replace(/^#+ .*$/gm, (h) => `. ${h.replace(/^#+ /, "").replace(/(?<=\s)\p{Lu}(?=\p{Ll})/gu, (c) => c.toLowerCase())}`);
  const Word = "\\p{Lu}(?:[\\p{L}\\p{N}'’&-]|\\.(?=[\\p{L}\\p{N}]))*";
  for (const m of body.matchAll(new RegExp(`(?<=^|[\\p{L}\\p{N},;:)’'"”] ["“(]?|\\()${Word}(?: (?:of|de|bin|van|von)(?= \\p{Lu})| ${Word})*`, "gu"))) {
    const n = m[0].replace(/[.'’-]+$/, "").replace(/['’]s$/, "");
    if (m.index === 0 && !n.includes(" ") && !/^[A-Z0-9-]{2,}$/.test(n)) continue;
    if (n.length > 1 && !/^(I['’]\w+|Anda)$/.test(n) && !NAME_STOP.has(n.toLowerCase())) names.add(n);
  }
  for (const m of body.matchAll(/(?<![\p{L}\p{N}])(?:\p{Lu}{2,}[\p{L}\p{N}]*(?:-\p{N}+)?|\p{L}+\p{Ll}\p{Lu}[\p{L}\p{N}]*)(?![\p{L}])/gu)) names.add(m[0]);
  out.name = [...names];
  out.certainty = Object.fromEntries(Object.entries(CERTAINTY).map(([k, list]) => [k, [
    ...(state.text.match(anyOf(list)) ?? []).map((w) => w.toLowerCase()),
    ...(CJK_CERTAINTY[k] ? [...state.text.matchAll(CJK_CERTAINTY[k])].map((m) => m[0].toLowerCase()) : []),
  ]]));
  return out;
}

const flat = (s) => s.toLowerCase().replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ");

/**
 * Compare two texts for changed numbers, units, dates, names, quotes, links, citations, qualifiers, duties and hedges.
 * Levels: changed means a value was altered or invented; check means a wording signal needs a person to confirm it.
 * @param {string} before
 * @param {string} after
 * @returns {{ changed: number, check: number, items: Array<{ level: string, kind: string, message: string, from?: string, to?: string }> }}
 */
export function compare(before, after) {
  const a = extract(before), b = extract(after), textA = flat(before), textB = flat(after), items = [];
  const add = (level, kind, message, from, to) => items.push({ level, kind, message, ...(from !== undefined && { from }), ...(to !== undefined && { to }) });

  // A month-less day ("the 12th", "tanggal 12", "12 日") is the same fact as a bare 12 and keeps its number.
  const dayOnly = (s) => /^day (\d+)$/.exec(flat(s))?.[1] ?? null;
  const hasNumber = (side, n) => side.number.some((x) => String(x.value) === n);
  for (const kind of ["code", "link", "citation", "quote", "date"]) {
    const sameFact = (token, otherText, otherSide) => (kind === "date" && dayOnly(token) !== null && hasNumber(otherSide, dayOnly(token))) || otherText.includes(flat(token));
    for (const x of new Set(a[kind])) if (!b[kind].some((y) => flat(y) === flat(x)) && !(kind !== "code" && sameFact(x, textB, b))) add("changed", kind, `${kind} is gone or altered`, x);
    for (const y of new Set(b[kind])) if (!a[kind].some((x) => flat(x) === flat(y)) && !sameFact(y, textA, a)) add("changed", kind, `${kind} was not in the original`, undefined, y);
  }

  const spelled = (t) => new Set([...flat(t).matchAll(/\p{L}+/gu)].map((m) => SPELLED[m[0]]).filter((v) => v !== undefined));
  const [spelledA, spelledB] = [spelled(before), spelled(after)], seen = new Set();
  for (const x of a.number) {
    const same = b.number.filter((y) => y.value === x.value);
    const key = `${x.value}|${x.unit}|${x.qualifier}|${x.noun}`;
    if (seen.has(key)) continue;
    seen.add(key);
    if (!same.length) { if (!spelledB.has(x.value)) add("changed", "number", "number is gone or altered", x.raw); continue; }
    if (x.unit && !same.some((y) => y.unit === x.unit) && !textB.includes(flat(x.raw))) add("check", "number", "unit or currency changed", x.raw, same[0].raw);
    if (x.measure) {
      const measures = same.map((y) => y.measure).filter(Boolean);
      if (!measures.length) add("check", "number", "the unit is gone", `${x.raw} ${x.measure.unit}`, same[0].raw);
      else if (!measures.some((y) => y.dim === x.measure.dim && y.unit === x.measure.unit)) add("changed", "number", "the unit changed", `${x.raw} ${x.measure.unit}`, `${same[0].raw} ${measures[0].unit}`);
    } else if (same.some((y) => y.measure)) add("check", "number", "a unit was added", x.raw, `${same[0].raw} ${same.find((y) => y.measure).measure.unit}`);
    const marks = (n) => n.digits.replace(/[^.,]/g, "");
    if (marks(x) && same.every((y) => marks(y) && marks(y) !== marks(x))) add("check", "number", "the decimal or thousands mark changed", x.raw, same[0].raw);
    if (!same.some((y) => y.qualifier === x.qualifier)) add("check", "number", `"${x.qualifier || "exact"}" became "${same[0].qualifier || "exact"}"`, x.raw, same[0].raw);
    if (x.noun && !textB.includes(x.noun) && same.every((y) => y.noun && !textA.includes(y.noun))) continue; // a synonym, not a swap
    if (x.noun && same.every((y) => y.noun && y.noun !== x.noun && textA.includes(y.noun)) && a.number.some((z) => z.value !== x.value && same.some((y) => y.noun === z.noun))) add("check", "number", "number now stands with another thing", `${x.raw} ${x.noun}`, `${same[0].raw} ${same[0].noun}`);
  }
  for (const y of b.number) if (!a.number.some((x) => x.value === y.value) && !spelledA.has(y.value)) add("changed", "number", "number was not in the original", undefined, y.raw);
  for (const r of a.range) {
    if (b.range.some((s) => s.from === r.from && s.to === r.to)) continue;
    if (b.range.some((s) => s.from === r.to && s.to === r.from)) add("check", "number", "a range was reversed", `${r.from}-${r.to}`, `${r.to}-${r.from}`);
  }

  const escape = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const hasToken = (text, token) => /^[A-Z0-9-]+$/.test(token)
    ? new RegExp(`(?<![A-Za-z0-9])${escape(token)}(?![A-Za-z0-9])`).test(text)
    : flat(text).includes(flat(token));
  const aliasKnown = (name, own, otherText) => own.aliases.some(({ full, acronym }) =>
    (flat(full) === flat(name) && hasToken(otherText, acronym)) || (flat(acronym) === flat(name) && hasToken(otherText, full)));
  const han = (n) => /\p{Script=Han}/u.test(n);
  const phraseKnown = (raw, n) => han(n) ? flat(raw).includes(flat(n)) : new RegExp(`(?<![\\p{L}\\p{N}])${escape(flat(n))}(?![\\p{L}\\p{N}])`, "u").test(flat(raw));
  const known = (n, own, raw) => (/^[A-Z0-9-]{2,}$/.test(n) ? hasToken(raw, n) : phraseKnown(raw, n) || aliasKnown(n, own, raw));
  for (const n of a.name) if (!known(n, a, after)) add("changed", "name", "name is gone or altered", n);
  for (const n of b.name) if (!known(n, b, before)) add("changed", "name", "name was not in the original", undefined, n);

  // A citation that stands in a sentence made of other claims now supports something its source may not say
  const [saidA, saidB] = [claims(before), claims(after)];
  for (const c of new Set(a.citation)) {
    const from = saidA.find((s) => flat(s).includes(flat(c))), to = saidB.find((s) => flat(s).includes(flat(c))); if (!from || !to) continue;
    const bare = (s) => flat(s).replace(flat(c), " "), own = shared(bare(from), bare(to));
    if (own < 0.25 && saidA.some((s) => s !== from && shared(bare(s), bare(to)) >= 0.5)) add("check", "citation", "the citation now stands with another claim", c, to);
  }

  const count = (side, k) => side.certainty[k].length, listed = (side, k) => [...new Set(side.certainty[k])].join(", ") || "none";
  const lost = (k) => { const left = [...b.certainty[k]]; return a.certainty[k].filter((w) => { const i = left.indexOf(w); if (i < 0) return true; left.splice(i, 1); return false; }).join(", "); };
  if (count(b, "hedge") < count(a, "hedge")) add("check", "certainty", "a hedge is gone, so the claim may now sound surer", lost("hedge"));
  if (count(b, "absolute") > count(a, "absolute")) add("check", "certainty", "more absolute words than the original", listed(a, "absolute"), listed(b, "absolute"));
  if (count(b, "link") < count(a, "link") && count(b, "cause") > count(a, "cause")) add("check", "certainty", "a link may have become a cause", listed(a, "link"), listed(b, "cause"));
  if (count(b, "role") > count(a, "role")) add("check", "role", "a bigger role than the original gives", listed(a, "role"), listed(b, "role"));
  if (count(b, "negation") !== count(a, "negation")) add("check", "negation", "the number of negations changed", `${count(a, "negation")}`, `${count(b, "negation")}`);

  const seenTokens = (side, groups) => [...new Set(groups.flatMap((k) => side.marker[k]))].join(", ");
  const lostQ = QUALIFIER_GROUPS.filter((k) => b.marker[k].length < a.marker[k].length);
  const addedQ = QUALIFIER_GROUPS.filter((k) => b.marker[k].length > a.marker[k].length);
  if (lostQ.length && addedQ.length) add("check", "qualifier", "a precision or expectation marker changed", seenTokens(a, lostQ), seenTokens(b, addedQ));
  else if (lostQ.length) add("check", "qualifier", "a qualifier or precision marker is gone", seenTokens(a, lostQ));
  else if (addedQ.length) add("check", "qualifier", "a qualifier or precision marker was added", undefined, seenTokens(b, addedQ));
  const gapsA = new Set([...before.matchAll(/\[(?:fill in|isi):[^\]\n]+\]/gi)].map((m) => m[0]));
  const gapsB = [...new Set([...after.matchAll(/\[(?:fill in|isi):[^\]\n]+\]/gi)].map((m) => m[0]))];
  for (const gap of gapsB) add("check", "gap", gapsA.has(gap) ? "a placeholder is still in the edit" : "a placeholder was added", gapsA.has(gap) ? gap : undefined, gap);
  const lostW = WINDOW_GROUPS.filter((k) => b.marker[k].length < a.marker[k].length);
  const addedW = WINDOW_GROUPS.filter((k) => b.marker[k].length > a.marker[k].length);
  if (lostW.length && addedW.length) add("check", "window", "a time window or direction changed", seenTokens(a, lostW), seenTokens(b, addedW));
  else if (lostW.length) add("check", "window", "a time window marker is gone", seenTokens(a, lostW));
  else if (addedW.length) add("check", "window", "a time window marker was added", undefined, seenTokens(b, addedW));
  const obA = a.marker.obligation.length, obB = b.marker.obligation.length, recA = a.marker.recommendation.length, recB = b.marker.recommendation.length;
  if (obA > obB && recB > recA) add("check", "modality", "an obligation became a recommendation", seenTokens(a, ["obligation"]), seenTokens(b, ["recommendation"]));
  else if (obB > obA && recA > recB) add("check", "modality", "a recommendation became an obligation", seenTokens(a, ["recommendation"]), seenTokens(b, ["obligation"]));
  else {
    if (obB < obA) add("check", "modality", "a requirement marker is gone", seenTokens(a, ["obligation"]));
    if (obB > obA) add("check", "modality", "a requirement marker was added", undefined, seenTokens(b, ["obligation"]));
    if (recB < recA) add("check", "modality", "a recommendation marker is gone", seenTokens(a, ["recommendation"]));
    if (recB > recA) add("check", "modality", "a recommendation marker was added", undefined, seenTokens(b, ["recommendation"]));
  }

  // A range that turns into separate options (or separate values that become a range) changes the claim even when the endpoints remain.
  for (const r of a.range) {
    if (b.range.some((s) => s.from === r.from && s.to === r.to)) continue;
    if (b.range.some((s) => s.from === r.to && s.to === r.from)) continue;
    if (hasNumber(b, String(r.from)) && hasNumber(b, String(r.to))) add("check", "number", "a range became separate values", `${r.from}-${r.to}`);
  }
  for (const r of b.range) {
    if (a.range.some((s) => s.from === r.from && s.to === r.to)) continue;
    if (a.range.some((s) => s.from === r.to && s.to === r.from)) continue;
    if (hasNumber(a, String(r.from)) && hasNumber(a, String(r.to))) add("check", "number", "separate values became a range", undefined, `${r.from}-${r.to}`);
  }

  for (let i = 0; i < a.polarity.length; i++) {
    const x = a.polarity[i], y = b.polarity[i];
    if (x.pos.length && !x.neg.length && y.neg.length && !y.pos.length) add("changed", "polarity", "a positive term became negative", [...new Set(x.pos)].join(", "), [...new Set(y.neg)].join(", "));
    else if (x.neg.length && !x.pos.length && y.pos.length && !y.neg.length) add("changed", "polarity", "a negative term became positive", [...new Set(x.neg)].join(", "), [...new Set(y.pos)].join(", "));
  }

  const futureA = a.future, futureB = b.future, completedB = b.completed.length, completedA = a.completed.length;
  if (futureA.length > futureB.length && completedB > completedA) add("changed", "tense", "a future plan became a completed action", [...new Set(futureA)].join(", "), [...new Set(b.completed)].join(", "));
  else if (futureA.length > futureB.length) add("check", "tense", "a future marker is gone", [...new Set(futureA)].join(", "));
  else if (futureB.length > futureA.length) add("check", "tense", "a future marker was added", undefined, [...new Set(futureB)].join(", "));

  const sentencesOf = (t) => t.replace(/\r/g, "").split(/(?<=[.!?。！？])[\s\n]+|[\n]+/).map((s) => s.trim()).filter(Boolean);
  const afterSentences = sentencesOf(after);
  for (const s of sentencesOf(before)) {
    const x = actorParts(s);
    if (!x) continue;
    for (const t of afterSentences) {
      const y = actorParts(t);
      if (y && x.actor !== y.actor && x.rest === y.rest) { add("changed", "actor", "the actor or subject changed", x.actor, y.actor); break; }
    }
  }
  return { changed: items.filter((x) => x.level === "changed").length, check: items.filter((x) => x.level === "check").length, items };
}

function sentenceList(text) {
  return text.replace(/\r/g, "").split(/(?<=[.!?。！？])[\s\n]+|[\n]+/).map((s) => s.trim()).filter(Boolean);
}
function phraseInText(text, phrase) {
  const t = flat(text), p = flat(phrase).replace(/\s+/g, " ").trim();
  if (!p) return false;
  if (/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u.test(p)) return t.includes(p);
  const esc = p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/ /g, "\\s+");
  return new RegExp(`${/^[\p{L}\p{N}]/u.test(p) ? "(?<![\\p{L}\\p{N}])" : ""}${esc}${/[\p{L}\p{N}]$/u.test(p) ? "(?![\\p{L}\\p{N}])" : ""}`, "u").test(t);
}
function sentenceHasFact(sentence, kind, value) {
  if (value === undefined) return false;
  const f = extract(sentence);
  if (["code", "link", "citation", "quote", "date", "name"].includes(kind)) return (f[kind] ?? []).some((v) => flat(v) === flat(value));
  if (kind === "number" || kind === "range") {
    if (f.number.some((x) => flat(x.raw) === flat(value) || String(x.value) === String(value))) return true;
    if (kind === "range" && f.range.some((r) => `${r.from}-${r.to}` === String(value))) return true;
  }
  return phraseInText(sentence, String(value));
}
function bestSentence(sentence, candidates) {
  const words = (s) => new Set((flat(s).match(/[\p{L}\p{N}]{2,}/gu) ?? []).filter((w) => !/^\d+$/.test(w)));
  const a = words(sentence); let best = null, score = 0;
  for (const c of candidates) {
    const b = words(c), shared = [...a].filter((w) => b.has(w)).length, union = new Set([...a, ...b]).size || 1, j = shared / union;
    if (shared && j > score) { score = j; best = c; }
  }
  return score >= 0.25 ? best : null;
}
function factContextTexts(item, before, after) {
  const bs = sentenceList(before), as = sentenceList(after), out = new Set();
  const addPair = (sentence, other) => { out.add(sentence); const best = bestSentence(sentence, other); if (best) out.add(best); };
  if (item.from !== undefined) for (const s of bs) if (sentenceHasFact(s, item.kind, item.from)) addPair(s, as);
  if (item.to !== undefined) for (const s of as) if (sentenceHasFact(s, item.kind, item.to)) addPair(s, bs);
  return [...out];
}

/**
 * Decide whether an allow-facts entry approves one fact item. A bare value or ISO date matches an exact from/to value;
 * a phrase (two or more words, or a CJK phrase) matches in the before/after sentence pair around the changed fact.
 * Bare kind names such as "date" no longer approve every change in a class.
 * @param {{ kind: string, from?: string, to?: string }} item
 * @param {string[]} allow
 * @param {string} before
 * @param {string} after
 * @returns {boolean}
 */
export function allowFact(item, allow, before, after) {
  const norm = (s) => flat(String(s)).replace(/\s+/g, " ").trim();
  for (const raw of allow ?? []) {
    const needle = norm(raw);
    if (!needle) continue;
    if ((item.from !== undefined && norm(item.from) === needle) || (item.to !== undefined && norm(item.to) === needle)) return true;
    if (item.kind === "date") {
      const canon = canonDate(String(raw).trim());
      if (canon && ((item.from !== undefined && norm(item.from) === norm(canon)) || (item.to !== undefined && norm(item.to) === norm(canon)))) return true;
    }
    if (/^[\p{N}\p{Sc}.,%+\-]+$/u.test(needle)) continue;
    if (!/\s/.test(needle) && !/[^\p{ASCII}]/u.test(needle)) continue;
    if (factContextTexts(item, before, after).some((s) => phraseInText(s, needle))) return true;
  }
  return false;
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), redactOn = args.includes("--redact");
  try { assertFlags(args, { flags: ["--json", "--redact"] }); } catch (e) { console.error(`not-just-x: ${e.message}`); console.error("Usage: node facts.mjs before.md after.md [--json] [--redact]"); process.exit(1); }
  const files = args.filter((x) => !x.startsWith("--"));
  if (files.length !== 2) { console.error("Usage: node facts.mjs before.md after.md [--json] [--redact]"); process.exit(1); }
  const read = (f) => { try { return readFileSync(f, "utf8"); } catch (e) { console.error(`not-just-x: cannot read ${f}: ${e.code ?? e.message}`); process.exit(1); } };
  const r = compare(...files.map(read));
  const view = (s) => redactOn ? redactText(s) : s;
  if (json) console.log(JSON.stringify(redactOn ? redactValue(r) : r, null, 2));
  else {
    console.log(view(r.items.length ? `${r.changed} changed, ${r.check} to check` : "No fact changed."));
    for (const x of r.items) console.log(view(`  [${x.level}] ${x.message}: ${[x.from, x.to].filter((v) => v !== undefined).map((v) => JSON.stringify(v.length > 90 ? `${v.slice(0, 87)}...` : v)).join(" -> ")}`));
  }
  process.exitCode = r.items.length ? 2 : 0;
}
