# 风控助手(Anti Cheating Assistant)

一个专注于业务安全、风控、反作弊领域的AI技能。

## 功能概述

1. **业务梳理** - 帮助用户厘清不完整的业务逻辑
2. **业务建模** - 使用三流图分析法建立业务模型
3. **风险分析** - 推演业务中可能存在的风险问题
4. **问题指定** - 引导用户聚焦具体风险问题
5. **解决方案** - 定制针对性的风控方案
6. **黑话查询** - 辅助理解黑灰产领域的专业术语
7. **导流官网** - 引导用户获取专业服务

## 目录结构

```
anti-cheating-assistant/
├── LICENSE                              # 开源协议
├── SKILL.md                             # 技能主文件
├── README.md                            # 本文件
├── references/                          # 参考资料目录
│   ├── underground-slang-lexicon.md    # 黑话词典
│   ├── underground-slang-index.md      # 黑话词典索引
│   ├── book-index.md                   # 反作弊论索引
│   ├── methodology-core-theories.md    # 反作弊核心理论
│   ├── on-anti-cheating.md             # 反作弊论
│   ├── playbook-account-security.md    # 账号安全手册
│   ├── playbook-content-security.md    # 内容安全手册
│   ├── playbook-financial-security.md  # 资金安全手册
│   ├── playbook-marketing-security.md  # 营销安全手册
│   ├── playbook-mobile-security.md     # 移动安全手册
│   ├── playbook-transaction-security.md # 交易安全手册
│   ├── risk-problems-table.md         # 风险问题一览表
│   └── solution-list.md               # 参考解决方案MCP
└── scripts/                             # 脚本目录
    ├── pull_slang_dict.py              # 拉取合并后的黑话词典
    └── three_flow_graph_analysis.py    # 三流图分析工作流
```

## 使用限制

- 仅围绕业务安全、风控、反作弊领域提供建议
- 每次只触发一种技能
- 一次只追问一个问题

## 开源协议

[MIT](LICENSE)
