# 输入约定

同一套场景代码服务任何地区：换配置，不改逻辑。模板的输入就是 `scenes.config.json`（字段说明见模板 README）；新场景沿用以下约定。

## 坐标与单位

| 项 | 约定 |
| --- | --- |
| 坐标 | WGS84，`[经度, 纬度]`（GeoJSON / MapLibre / Turf / d3-geo 一致；不要写成 `[纬度, 经度]`） |
| 范围 | `bbox = [西, 南, 东, 北]` |
| 高程 | 米；垂直基准和夸张倍数写进 manifest 与画面来源 |
| 距离 | 分析用米/公里；动画进度归一化为 0–1 |
| 时间 | Remotion 整数帧；HyperFrames seek 秒数 |

## 场景配置的通用字段

```ts
type Place = { name: string; coord: [lng: number, lat: number]; note?: string };

type SceneBase = {
  title: string;
  subtitle?: string;
  attribution: string;      // 画面署名，与 manifest 一致
};

type Format = { id: string; width: number; height: number };   // 横屏、竖屏各一项
```

- 地名、标题写在配置里，用成片的语言写；`locale` 决定数字格式和镜头自带文字的语言（`src/lib/i18n.ts`）。新镜头自带的文字加进 `i18n.ts` 的每一套语言，不在场景里直接写。
- 颜色一律取 `src/theme.ts` 的 `theme`（预设加覆盖后的整套配色，含 `bgGlow`、`halo`、`glint`、`accentTint` 等派生色），不写死色值；画在影像、航拍或渲染画面上的镜头，用 `<OnImagery>` 包住整个画面，文字改用 `theme.imagery`。有物理或标准含义的颜色（高程色标、强度等级色）可以固定。中文国名、地区名一律经 `scripts/lib/zh-names.mjs` 的 `zhName()`，不要直接读 Natural Earth 的 `NAME_ZH`（不合规，见 `cartography.md`）。
- 资源路径一律指向作品内的本地文件（`public/geo/...`，浏览器端用 `staticFile()`）。配置里不放在线服务地址作为渲染时数据源；在线地址只出现在取数脚本里。
- 镜头规划（底板尺寸、缩放、关键帧）由脚本根据配置计算并存为 `geo/plans/*.json`，场景只读取，不在场景里重复计算。

## manifest

每个资产单独记录，不用一个全局 `license` 覆盖混合数据：

```json
{
  "assets": [
    {
      "id": "dem-main",
      "file": "geo/dem/tiles/",
      "source": "数据集 / 服务地址",
      "versionOrDate": "YYYY-MM-DD 或版本号",
      "retrieved": "YYYY-MM-DD",
      "license": "许可名称与链接",
      "attribution": "画面署名",
      "crs": "EPSG:4326",
      "bbox": [0, 0, 1, 1],
      "resolution": "来源标称分辨率 / 缩放级别",
      "verticalDatum": "如适用",
      "processing": "裁切、简化、平滑参数"
    }
  ]
}
```

全球 DEM、OSM、瓦片仓库不放进技能包。
