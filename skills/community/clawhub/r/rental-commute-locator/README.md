![rental-commute-locator 示例图](docs/cover.png)

# rental-commute-locator

**把租房问题反过来做。** 从公司地址、单程通勤预算和分段交通方式出发，先算出“住在哪里还能按时到公司”的可行区，再从可行区里找居民组团、房租和生活设施。

一个面向 DeepSeek Harness 的 skill。当前版本 **1.4.0**。

[项目主页](https://CatOlin-Zhang.github.io/rental-commute-locator/) · [真实案例](https://CatOlin-Zhang.github.io/rental-commute-locator/#case-study) · [完整说明](SKILL.md) · [计算方法](references/method.md) · [数据来源](references/data-sources.md)

> 封面使用示意数据，不是某个真实公司的通勤分析。

## 它解决什么问题

普通租房工具通常让你先选区域，再慢慢比较通勤。这个 skill 反过来：

1. 你给公司、城市、单程预算和每段允许的交通方式；
2. 它反推地铁/公交线路、站点和家到站的可达范围；
3. 先输出一张只包含可行区、站点和公司的地图；
4. 经确认后，再识别居民聚集区、房租和步行 15 分钟内的生活设施。

它不会拿一个圆代替通勤分析，也不会用“离公司近”代替实际线路、站序、等车、换乘和进出站时间。

## 能力

- **分段交通方式硬约束**：家→站、地铁/公交、出站→公司分别设置允许方式，不自动增加用户没允许的交通方式。
- **最多换乘次数**：支持“0 次换乘”等硬限制，也支持比较不同换乘方案。
- **换乘大站逐站核验**：按线路交汇、站点 1.5km 住宅规模、高换乘/上车压力和用户点名综合判断，而不是只看线路数量。
- **“大站前上车”按行程站序**：从实际上车站沿去公司方向，路径经过的换乘大站必须在上车站之后；到达大站时人已经在车上。
- **优先区 / 仅大站备选**：对同一个住处判断有没有非大站方案；无法避开时保留并标明风险，不因为附近有上游站就整块删除。
- **按城市离线矢量底图**：城市索引随 skill 分发，首次使用时只下载当前城市的 PMTiles；MapLibre、PMTiles 和底图样式脚本已经打包，不需要 Node/npm。
- **三张分阶段地图**：可行区图 → 居民组团与房租图 → 生活设施图；可以叠加按 OSM 线路颜色绘制的地铁线路。
- **生活设施优先级**：默认 **菜市场 > 超市 > 购物中心**，按实际步行路线计算，不拿便利店充超市、不拿商场充菜市场。
- **数据口径和降级**：所有关键数字记录来源、日期、坐标系和置信度；缺数据时写明缺什么，不编造。

## 输出示例

一个完整的分析会生成：

1. **第 1 张图：可行通勤区域**  
   绿色为优先区域，浅橙为仅大站上车备选；叠加彩色地铁线路、上车站、下车站和换乘大站。
2. **第 2 张图：居民组团与房租**  
   在可行区内用住宅用地边界圈出居民组团，标注一房月租参考区间。
3. **第 3 张图：生活设施**  
   标注菜市场、超市、购物中心的位置和步行时间，用于比较和排序。

## 真实案例：深圳南山 · 30 分钟通勤

以 **深圳南山的“公司地点”** 为终点，单程 30 分钟门到门、0 换乘、两段步行、工作日 08:00 出发。完整分析产出了 22 个可行上车站、5 个居民组团，并逐站核验了 50 个换乘站；实测可行区约 6.64 km²，其中优先区 5.30 km²、仅大站上车备选 1.34 km²。

![深圳南山 30 分钟通勤案例最终图](docs/showcase/stage3-final.png)

| 居民组团 | 整租一房参考 | 优先区 / 大站备选 | 15 分钟内最近设施（分钟） |
|---|---|---:|---|
| 白石洲 | ¥2,500–3,000/月 | 100% / 0% | 菜市场 2.4 · 超市 2.5 · 商场 0.7 |
| 科技园–深大–大冲 | ¥2,600–6,000/月 | 90.0% / 10.0% | 菜市场缺 · 超市 4.5 · 商场 0.1 |
| 科苑–后海 | ¥3,200–4,800/月 | 77.9% / 22.1% | 菜市场缺 · 超市 5.8 · 商场 4.9 |
| 南头–大新 | ¥2,200–5,100/月 | 96.6% / 3.4% | 菜市场 11.3 · 超市 2.7 · 商场 0.4 |
| 世界之窗–侨城 | ¥2,000–4,800/月 | 25.5% / 74.5% | 菜市场 14.7 · 超市 10.3 · 商场 3.5 |

[第 1 步：可行区图](docs/showcase/stage1-feasible-area.png) · [第 2 步：居民组团与房租图](docs/showcase/stage2-residential-rent.png) · [项目主页上的完整案例](https://CatOlin-Zhang.github.io/rental-commute-locator/#case-study)

案例数据日期为 2026-12-29。路线时间使用高德缓存，租金为公开挂牌参考，不构成租房建议。公开仓库只保留“公司地点”和汇总数据，不公开精确街道地址和建筑名；完整口径可在主页案例区查看。

## 快速开始

### 1. 安装 skill

把仓库文件夹放到 DSH 的用户级 skills 目录：

```powershell
# 示例：Windows
git clone https://github.com/CatOlin-Zhang/rental-commute-locator.git
Copy-Item -Recurse .\rental-commute-locator "$env:USERPROFILE\.dsh\skills\rental-commute-locator"
```

macOS / Linux：

```bash
git clone https://github.com/CatOlin-Zhang/rental-commute-locator.git
cp -R ./rental-commute-locator ~/.dsh/skills/rental-commute-locator
```

### 2. 安装 Python 依赖

需要 Python 3.10+：

```powershell
cd "$env:USERPROFILE\.dsh\skills\rental-commute-locator"
python -m pip install -r requirements.txt
```

### 3. 检查环境

```powershell
python scripts/check_env.py
```

需要一个本机 Chrome 或 Edge。没有浏览器时，`check_env.py` 会说明缺什么。

### 4. 准备当前城市底图

只下载你要分析的城市，不要预下载全国：

```powershell
python scripts/offline_map.py ensure-city --city 深圳
```

城市包会校验字节数和 SHA-256，缓存到 `~/.dsh/cache/rental-commute-maps/`。

### 5. 在 DSH 中使用

在对话里明确给出：

- 公司地址 / POI / 坐标
- 城市
- 单程门到门预算（分钟）
- 家→上车站、地铁/公交、出站→公司分别允许什么方式
- 最多换乘次数（可选）

例如：

```text
用 rental-commute-locator 分析：
公司：示例科技园 A 座（深圳）
单程预算：30 分钟，门到门
分段：家→地铁站步行；地铁；地铁站→公司步行
最多换乘：0 次
```

如果只给了总时长、没有说分段方式，skill 会先问清楚，不会默认所有方式都可用。

## 工作流

```text
输入公司 + 城市 + 预算 + 分段方式
        ↓
第 0 步  锁定时间、交通方式和数据口径
        ↓
第 1 步  反推可行上车站 → 画可行区图
        ↓
第 2 步  可行区内居民组团、房租和通勤复验
        ↓
第 3 步  菜市场 / 超市 / 购物中心，步行可达和排序
```

每一步都有对应的输出规范。第 1 张图会在居民区之前单独展示，避免把居住信息混进初始可达范围。

## 数据与口径

| 数据 | 默认来源 | 说明 |
|---|---|---|
| 公司/POI/路线 | `gaode-map-pro`、已有地图 MCP 或官方 Web 服务 key | 高德公交路线 `duration` 按其 ETA 口径处理；候车时间不重复加 |
| 地铁线路/站序/颜色 | 当前线路数据或 OSM `route=subway` | 排除在建线路，按实际站序和方向处理 |
| 家到站步行 | Valhalla 步行等时圈 / 实际路网路线 | 没有路网时才退回速度×时间估算，并标注低置信度 |
| 居民区 | OSM `landuse=residential`、地图住宅 POI、公开资料 | 不是房源挂牌数，也不拿酒店/宿舍/商办公寓充普通住宅 |
| 生活设施 | 地图 POI 或 OSM `amenity=marketplace`、`shop=supermarket`、`shop=mall` | “未找到”不等于现实不存在 |
| 城市底图 | OSM 派生的 Protomaps PMTiles | 按城市下载；底图离线，路线/POI 查询可能仍联网 |
| 租金 | 公开挂牌/公开文章样本 | 挂牌参考，不是成交均价，不保证可租 |

使用数据时请遵守各平台条款。底图保留 `© OpenStreetMap contributors` 和 ODbL 署名；第三方 JS/CSS 和许可文件见 `assets/offline/licenses/` 与 `THIRD_PARTY_NOTICES.md`。

## 隐私

- 公司精确地址属于敏感信息，默认只写本地文件。
- 不要把包含真实公司地址的 `plan.json`、路线查询、地图或报告提交到公开仓库。
- 不要把 API key 写进文件、日志或提交记录。
- 示例地图和仓库中的测试数据都是合成示意数据。

## 已知限制

- 路线时间受查询时间、实时路况、运营时刻和地图服务影响；周末/深夜结果不能代表工作日早高峰。
- “换乘大站”是风险筛查，不等同于官方客流排名；没有户数/人口时，用住宅用地规模作代理指标。
- 租金样本可能混合城中村、公寓、合租、小户型和不同楼龄，区间会比较大。
- 高德代理可能限流，地图服务也可能缺数据；遇到这些情况应重试、换源或降低置信度，而不是编造。
- 重点是筛选范围，不保证某个小区有房、价格合适或实时可租。

## 文件结构

```text
.
├── SKILL.md                    # Skill 主说明
├── requirements.txt            # Pillow / Shapely / websocket-client
├── references/
│   ├── method.md               # 反推算法、大站判定、设施评分
│   ├── data-sources.md         # 数据来源、坐标系、降级
│   └── outputs.md              # 三张图和回复模板
├── assets/
│   ├── plan.example.yaml       # 输入模板
│   └── offline/                # 城市索引、map.html、vendor、许可证
├── scripts/
│   ├── offline_map.py          # 按城市下载/校验 PMTiles，本地 MapLibre 截图
│   ├── check_env.py            # 环境和浏览器自检
│   ├── browser.py              # 查找 Chrome/Edge
│   ├── geo.py                  # 坐标转换和几何工具
│   └── render_map.py           # 备用栅格地图脚本
├── docs/                       # GitHub Pages 主页与示例图
└── README.md
```

## 更新与验证

修改地图或输出逻辑后，至少运行：

```powershell
python scripts/check_env.py
python scripts/offline_map.py ensure-city --city 深圳
python scripts/offline_map.py render --city 深圳 --scene assets/offline/scene.example.json --out example.png
```

## License

本仓库暂未为自身代码声明开源许可证。仓库内的第三方地图脚本、样式和许可文件保留各自的许可证；详见 `assets/offline/THIRD_PARTY_NOTICES.md` 与 `assets/offline/licenses/`。在添加许可证前，请勿把未授权的使用视为已获许可。
