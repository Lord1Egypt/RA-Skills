# 写法类检查清单

| 检查项 | 检查内容 | 严重性 |
|:---|:---|:---|
| Pint 风格 | pint --test 是否通过？ | medium |
| 类型安全 | 是否启用 declare(strict_types=1)？ | medium |
| 缺失导入 | 使用的类是否在 use 中正确导入？ | medium |
| 注释噪声 | 是否有无意义的行内注释？ | low |
| 命名与结构 | 是否遵循项目惯例？ | low |
| AI SDK 使用 | API Key 是否通过 config() 读取？ | high |
| 向量搜索 | 是否有索引？limit 是否合理？ | medium |
