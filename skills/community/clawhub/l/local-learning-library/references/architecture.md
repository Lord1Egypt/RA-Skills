# 组件与配置

| 组件 | 用途 |
|---|---|
| scripts/library.py | 参数化CLI、盘点、目录归属保护、构建、原件归档、引用迁移、无损WebP、基本验证 |
| scripts/requirements.txt | 构建依赖；阅读时不需要这些包 |
| assets/engine/build_library.py | 文档转换和静态页面生成核心，无原案例路径/main流程 |
| reading_quality.py、cache_io.py、ocr.swift | PDF原生/OCR与页面图片、布局观测缓存，TXT代码分段 |
| reader_layout.py、article_outline.py | 按原目录分组、数字顺序、分页邻居、章节过滤与侧栏抽屉 |
| reading_aids.py、web_reading.py、reader_client.js、search_core.js | 原页定位、代码片段、全文索引与检索 |
| corrections.py、correction_*.js | 局部/整篇纠错、隔离存储、导入/导出与状态维护 |
| learning_product.py、learning_*.js | 书签、阅读恢复、质量标签、可选任务导航 |
| branding.py、appearance.* | 本地标签图标、吸顶与深色模式 |
| video_links.py | MPEG-TS判定、目录和播放链接，不生成启动脚本 |

资产中不含原教程正文、图片、视频、机器绝对路径、人工修订规则、案例任务推荐、OCR二进制或环境。provenance.json仅记录抽取前组件哈希以溯源，不是运行依赖。

## 可选任务导航

首次建库后在输出根目录建立`library.tasks.json`，内容为数组；默认无推荐，不编造项目用途。路径必须对应本项目成功文档，evidence必须为实际正文/代码里的稳定片段；重建时会定位并验证，匹配不到就报错。

```json
[
  {
    "id": "topic-db",
    "title": "学习数据库",
    "need": "需要理解数据库基础时阅读。",
    "items": [
      {
        "source": "02 专题/数据库.pdf",
        "why": "该段解释了主键和查询的基本关系。",
        "evidence": "源正文中确实存在的一段文字"
      }
    ]
  }
]
```

## 后续维护

现有输出含`.library/library.py`命令入口、`.library/engine`、依赖清单和配置，仅限已确认完整可信的自建库，可运行`<python> .library/library.py build --source /原资料 --output /当前阅读库`直接维护，不需要重新安装Skill或访问原案例。若仍通过Skill重建，会更新受管理的引擎副本；先备份手工引擎改动。浏览器记录ID默认随输出初次绝对路径生成并保存在配置中，项目搬迁时应保留配置并先导出用户记录，不要假设不同file地址仍共享存储。

依赖库更新要先在独立环境测试混合样本；不要把原案例中“校对过某页”的规则应用到任何新资料。
