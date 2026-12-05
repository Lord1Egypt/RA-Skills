// Short Chinese display names keyed by ISO 3166-1 alpha-3, applied over Natural Earth NAME_ZH.
// NE ships formal or non-compliant names (TWN "中华民国", HKG "香港", PRK "朝鲜民主主义人民共和国").
// For mainland-China publication: Taiwan, Hong Kong and Macao must read 中国台湾 / 中国香港 / 中国澳门.
// Per-project overrides go in scenes.config.json → "names": { "ISO3": "名称" }.
export const ZH_NAMES = {
  CHN: "中国",
  TWN: "中国台湾",
  HKG: "中国香港",
  MAC: "中国澳门",
  KOR: "韩国",
  PRK: "朝鲜",
  ARE: "阿联酋",
  COD: "刚果（金）",
  COG: "刚果（布）",
  CAF: "中非",
  BIH: "波黑",
  DOM: "多米尼加",
  GNQ: "赤道几内亚",
  PNG: "巴布亚新几内亚",
  TTO: "特立尼达和多巴哥",
  LAO: "老挝",
  SYR: "叙利亚",
  VEN: "委内瑞拉",
  BOL: "玻利维亚",
  TZA: "坦桑尼亚",
  IRN: "伊朗",
  RUS: "俄罗斯",
  VNM: "越南",
  CZE: "捷克",
  MKD: "北马其顿",
  CIV: "科特迪瓦",
  SSD: "南苏丹",
  ESH: "西撒哈拉",
  PSE: "巴勒斯坦",
  GBR: "英国",
  USA: "美国",
  NZL: "新西兰",
  SAU: "沙特",
};

export const zhName = (iso, fallback, overrides = {}) => overrides[iso] ?? ZH_NAMES[iso] ?? fallback;
