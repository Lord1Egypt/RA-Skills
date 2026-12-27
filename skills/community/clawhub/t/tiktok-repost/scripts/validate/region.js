/**
 * TikTok 搜索 region：与 guaikei NormalizeSearchRegion 对齐。
 * 空/省略 = 不传（采集端默认按美国区检索）；非空须为 ISO 3166-1 正式分配的 alpha-2；
 * 别名规范成正式码（如 UK→GB）。非法值直接失败，不改成默认值。
 */

const REGION_ALIASES = Object.freeze({
  BU: "MM",
  CT: "KI",
  DD: "DE",
  DY: "BJ",
  FX: "FR",
  HV: "BF",
  JT: "UM",
  MI: "UM",
  NH: "VU",
  NQ: "AQ",
  PU: "UM",
  PZ: "PA",
  RH: "ZW",
  TP: "TL",
  UK: "GB",
  VD: "VN",
  WK: "UM",
  YD: "YE",
  ZR: "CD",
});

// 与 golang.org/x/text language.ParseRegion + IsCountry + Canonicalize 合法输出一致
const REGION_COUNTRIES = new Set([
  "AC", "AD", "AE", "AF", "AG", "AI", "AL", "AM", "AN", "AO", "AQ", "AR", "AS",
  "AT", "AU", "AW", "AX", "AZ", "BA", "BB", "BD", "BE", "BF", "BG", "BH", "BI",
  "BJ", "BL", "BM", "BN", "BO", "BQ", "BR", "BS", "BT", "MM", "BV", "BW", "BY",
  "BZ", "CA", "CC", "CD", "CF", "CG", "CH", "CI", "CK", "CL", "CM", "CN", "CO",
  "CP", "CQ", "CR", "CS", "KI", "CU", "CV", "CW", "CX", "CY", "CZ", "DE", "DG",
  "DJ", "DK", "DM", "DO", "DZ", "EA", "EC", "EE", "EG", "EH", "ER", "ES", "ET",
  "EZ", "FI", "FJ", "FK", "FM", "FO", "FQ", "FR", "GA", "GB", "GD", "GE", "GF",
  "GG", "GH", "GI", "GL", "GM", "GN", "GP", "GQ", "GR", "GS", "GT", "GU", "GW",
  "GY", "HK", "HM", "HN", "HR", "HT", "HU", "IC", "ID", "IE", "IL", "IM", "IN",
  "IO", "IQ", "IR", "IS", "IT", "JE", "JM", "JO", "JP", "UM", "KE", "KG", "KH",
  "KM", "KN", "KP", "KR", "KW", "KY", "KZ", "LA", "LB", "LC", "LI", "LK", "LR",
  "LS", "LT", "LU", "LV", "LY", "MA", "MC", "MD", "ME", "MF", "MG", "MH", "MK",
  "ML", "MN", "MO", "MP", "MQ", "MR", "MS", "MT", "MU", "MV", "MW", "MX", "MY",
  "MZ", "NA", "NC", "NE", "NF", "NG", "VU", "NI", "NL", "NO", "NP", "NR", "NT",
  "NU", "NZ", "OM", "PA", "PC", "PE", "PF", "PG", "PH", "PK", "PL", "PM", "PN",
  "PR", "PS", "PT", "PW", "PY", "QA", "RE", "ZW", "RO", "RS", "RU", "RW", "SA",
  "SB", "SC", "SD", "SE", "SG", "SH", "SI", "SJ", "SK", "SL", "SM", "SN", "SO",
  "SR", "SS", "ST", "SU", "SV", "SX", "SY", "SZ", "TA", "TC", "TD", "TF", "TG",
  "TH", "TJ", "TK", "TL", "TM", "TN", "TO", "TR", "TT", "TV", "TW", "TZ", "UA",
  "UG", "UN", "US", "UY", "UZ", "VA", "VC", "VN", "VE", "VG", "VI", "WF", "WS",
  "XK", "YE", "YT", "YU", "ZA", "ZM",
]);

const REGION_INVALID =
  "region 须为 ISO 3166-1 正式分配的两位国家/地区码";

/**
 * @param {unknown} raw
 * @returns {string} 空字符串表示未限定；否则为大写正式码
 * @throws {Error} 非法 region
 */
function normalizeSearchRegion(raw) {
  if (raw == null) return "";
  const s = String(raw).trim().toUpperCase();
  if (s === "") return "";
  if (!/^[A-Z]{2}$/.test(s)) {
    throw new Error(REGION_INVALID);
  }
  const canonical = REGION_ALIASES[s] || s;
  if (!REGION_COUNTRIES.has(canonical)) {
    throw new Error(REGION_INVALID);
  }
  return canonical;
}

module.exports = {
  normalizeSearchRegion,
  REGION_INVALID,
  REGION_ALIASES,
  REGION_COUNTRIES,
};
