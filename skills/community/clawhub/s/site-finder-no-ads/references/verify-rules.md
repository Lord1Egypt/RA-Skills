# 官网识别与去广告判定规则

## 一、硬性排除（命中任一即剔除）

### 1. 广告与推广标记

- 搜索结果自带 `广告`、`推广`、`赞助`、`竞价`、`Commercial`、`Sponsored` 标记；或标题首尾以独立分隔符出现「广告 / 推广 / 赞助 / 竞价」角标（如 `XX软件 - 广告`），且查询主体本身不含该词、标题无官方标识。
- 主体业务本身含「广告 / 推广 / 赞助 / 竞价」的正规官网（如「分众传媒 | 生活圈媒体广告平台」「腾讯广告 - 广告投放平台」「UNICEF - Sponsored programmes」）不按广告剔除，仅轻微降权并提示一手核验。
- 标题或主域出现「推广链接」「付费推广」「点击进入」「立即下载安装到电脑」「榜单推荐」「一键安装」等营销话术，且无主体官方属性证据；搜索摘要中的第三方描述不算官网自身营销话术。
- URL 指向搜索引擎/内容平台/网址导航的跳转中转页（如含 `baidu.com/link?url=`、`so.com/link?url=`、`sogou.com/web?query=`、`gotoweb.php`、`/goto/`、`/go?url=`），或标题含「名站在线 / 网址导航 / 网站目录 / 网址大全 / 上网导航」且非查询主体本身（如找 `hao123` 官网时放行 `hao123.com`）。
- 带明显投放参数的落地页：`utm_source=ad*`、`bd_source`、`spm=a2*`：仅剥离参数后再评估，不直接判定为广告站点本身。

### 2. 平台与非官方网站域名

命中以下域名或子域时剔除；若目标主体本身就是该平台，按完整主机名精确放行其官方站（例如找「百度官网」放行 `baidu.com`、找「微信官网」放行 `weixin.qq.com`、找「CSDN 官网」放行 `csdn.net`）。放行匹配前对查询去空格与标点归一化，以兼容「360 搜索」「IT 之家」「hao 123」等写法：

```
baidu.com / zhidao.baidu.com / baike.baidu.com / wenku.baidu.com
zhihu.com / xiaohongshu.com / weibo.com / douyin.com / bilibili.com
csdn.net / cnblogs.com / jianshu.com / segmentfault.com / juejin.cn
sohu.com / 163.com / qq.com / sina.com.cn / ifeng.com / toutiao.com
hao123.com / 2345.com / 114la.com / 265.com / hao.360.cn
qcc.com / tianyancha.com / aiqicha.baidu.com / qixin.com / qichacha.com / qibook.com / riskbird.com / xiniudata.com / gsxt.gov.cn（仅作备案佐证，不作官网）
taobao.com / tmall.com / jd.com / pdd.com / dou.com / xianyu.com
xiazaiba.com / onlinedown.net / skycn.com / soft32.com / softonic.com / cnet.com / download.cnet.com
pc6.com / 33lc.com / 7down.com / 12580.com / 3lian.com / zol.com.cn / pconline.com.cn / ithome.com
baike.com / wikipedia.org / baike.sogou.com（仅作交叉佐证，不作官网）
```

### 3. 伪「官网」特征

- 域名把品牌名与 `guanwang`、`official`、`官网拼音`、`xiazai`、`soft`、`down`、`app` 拼接（如 `xxx-guanwang.com`、`xxxofficial.cn`、`xxxdown.com`），而主体自有域名另有其主。
- 标题关键词堆砌且伴随下载站强信号：`XX官网_XX官网_绿色软件下载`；仅用下划线分隔多个产品线并多次出现「官网」属正规 SEO 标题，不单独降权。
- 标题出现「绿色软件」「下载站」「破解版」「捆绑下载」判为下载站信号；官网安全声明（「拒绝捆绑下载」「谨防仿冒下载站」「不提供绿色软件」）与搜索摘要中的第三方描述不触发降权。「广告投放」「官方下载」「免费下载安装」属合法业务或官网表述，不单独判为广告/下载站。
- 仿冒域名需品牌词与仿冒后缀拼接（`xx-download.com`、`xxofficial.cn`、`xxx-guanwang.com`）；以该词为本体的合法域名（`download.com`、`official.cn`）不命中拼接规则。
- 域名与主域名仅差一个连字符、数字或字母（typosquatting），且备案主体与个人/无关公司相符。

## 二、权威优先级

1. **政府与公共机构**：`.gov.cn`、`.org.cn`、`.edu.cn` 下与主体名称一致的站点，且主办单位声明吻合。
2. **企业/品牌自有主域**：与主体全称、简称、商标或英文品牌一致的短主域，页脚 ICP 备案主体一致。
3. **官方认证账号给出的外链**：经平台认证的企业/机构官方账号（蓝 V、官方号）简介中的网址。
4. **权威媒体或主管部门名录中的外链**：仅作交叉佐证，不单独作为官网结论。

排序口径：标题与查询主体完全一致（或含完整主体核心词）优先；`.gov.cn` 等公共后缀仅当标题命中主体核心词时才按权威站点加权，政府网站中与主体无关的领导分工、通知公告页不得压过主体自有官网。

当同一主体存在国内外、集团与分公司等多个官方站点时，以用户限定的地域/业务为准；无指定时优先主体总部主域，并说明还有其他官方站点。

## 三、核验清单（一手证据）

读取候选首页时逐项核对：

- `<title>` 与 `<meta name="description">` 是否明确指向该主体。
- 页脚 `ICP备XXXX号`、`公安备`、`主办单位`、`© 年份 公司全称` 是否与目标主体一致。
- 是否发生 301/302 跳转；以最终落地主域为准。
- 页面是否可正常访问、是否有实质内容（非停放页、非 404、非「域名出售」）。
- 独立交叉来源（备案信息、官方认证账号、主管部门名录、权威媒体原文）是否指向同一主域。

判定口径：

| 证据组合 | 结论 |
| --- | --- |
| 备案主体一致 + 页面自称官方 + 独立来源一致 | 确认为官网，输出直达 |
| 页面自称官方 + 品牌主域高度吻合，但备案信息未取到 | 标注「高可信，备案待复核」 |
| 仅第三方聚合/百科/媒体给出链接 | 标注「待核实」，不作为官网交付 |
| 命中硬性排除任一项 | 直接剔除，不进入输出 |

## 四、主域归一规则

- 去协议、去 `www.` / `m.` / `wap.` 等常见子域，保留 eTLD+1。
- 中国常见二级公共后缀按两段处理：`com.cn`、`net.cn`、`org.cn`、`gov.cn`、`edu.cn`、`ac.cn`。
- 剥离投放跟踪参数（`utm_*`、`spm`、`bd_vid`、`from`、`fromSource`、`mfrom`、`channel`、`eqid`、`linkid`、`cid` 含投放提示等），保留 `id` 等正常业务参数。
- 同一主域的多个结果合并：分差 ≤20 时优先根路径产品站，深路径下载页不得压过产品根站；同为根路径时依次比「标题覆盖查询主体 → 规范主机名（裸域 / `www` > 普通产品子域 > `images` / `cdn` / `static` 等资产子域）→ 分数」。分差 >20 且深路径具备 ICP 备案等一手证据时以分数为准。

## 五、输出纪律

- 只给核验后的官网链接与一句话依据，不罗列被剔除的广告和第三方站点。
- 不编造网址；不确定时宁可标注「未找到可核实官网」。
- 用户明确要求查看被排除项时才展示，并注明排除原因。
