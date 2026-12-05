// Short names of Chinese administrative units, shared by fetch-data (matching data keys) and the scenes (labels).

const SUFFIXES = ["维吾尔自治区", "壮族自治区", "回族自治区", "特别行政区", "自治区", "省", "市"];

/** 广西壮族自治区 → 广西, 郑州市 → 郑州, 香港特别行政区 → 香港. Autonomous prefectures and districts keep their name. */
export const shortName = (name) => {
  for (const sfx of SUFFIXES) if (name.endsWith(sfx) && name.length > sfx.length + 1) return name.slice(0, -sfx.length);
  return name;
};
