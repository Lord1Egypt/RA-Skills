---
name: code-readability-cn
description: 解释、审查或改善代码可理解性。对齐读者心智、领域概念与代码表达，重构时保持行为不变。
metadata:
  language: zh-CN
  translation_of: code-readability
  version: 0.2.1
---

## 双向对齐理解

以业务事实为依据，对齐读者心智与代码表达。

- **帮助读者理解**：沿用准确、熟悉的术语。按需用场景或示例说明概念关系、业务规则与设计理由。
- **改善代码表达**：让结构揭示用途，让接口表达行为，减少读者必须掌握的知识。

按任务决定理解深度。使用看契约，解释看理由，修改看影响与约束。理解已足够时，保持原样。

## 定位阅读障碍

从实际使用处区分必要的领域知识与代码额外制造的负担。只指出有证据的障碍。

- **容易误解**：读者会根据名字猜错职责或行为吗？
- **难以理解**：读者读完后仍说不清意图、规则或约束吗？
- **理解费力**：读者需要额外记忆、推演或反复跳转吗？

| 阅读成本 | 典型证据 | 优先尝试 |
|---|---|---|
| 猜测 | 同名异义、名实不符、裸布尔参数、单位不清 | 明确职责、操作与单位 |
| 记忆 | 同义异名、反复赋值、多个状态需要同步 | 消除无意义的别名，缩小可变范围，避免存储可推导状态 |
| 推理 | 多重否定、分支嵌套、判断分散 | 给中间结论命名，用卫语句处理特例 |
| 跳转 | 逐层透传、相关代码分散、隐式回调链 | 消除无意义的间接层 |
| 背景知识 | 隐含协议、时区约定、兼容性约束、特殊例外 | 查证来源，在接口、测试或注释中保留契约、原因与边界 |

## 用设计原则选择改法

选择能消除障碍的最小改动。多个使用者反复补充、转换或解释同一信息时，优先检查源头。局部简化若增加整体理解负担，放弃该改法。

| 设计原则 | 代表观点 | 如何改善 |
|---|---|---|
| **结构揭示用途** | Martin 的尖叫架构 | 让读者从业务问题直接找到对应行为。 |
| **概念准确一致** | Evans 的统一语言、Jackson 的概念设计 | 用业务场景检验概念的目的与边界。同一语境下，同义同名，名称差异体现语义差异。 |
| **知识归属清晰** | Parnas 的信息隐藏、Beck 的阅读顺序 | 集中表达相关规则与状态，让读者按需获得信息。 |
| **隐藏无关复杂性** | Ousterhout 的深模块 | 用简单契约承载复杂实现，减少必须理解的概念与依赖。 |
| **行为可以预测** | Meyer 的命令与查询分离、Jackson 与 Meng 的同步 | 明确使用条件、结果、失败方式与重要副作用。 |

选择概念，先求贴切，再求熟悉，最后求少。补足缺失的语义，省略上下文已有的信息。新增概念应降低整体理解成本。

## 重构时先删减，再改写，最后添加

审查时只给建议。重构时保留全部可观察行为，发现缺陷另行处理。调整声明顺序时保留初始化语义。涉及公开接口、原子性或调用协议的调整单列为设计建议。

1. **对齐理解，固定行为。** 围绕任务主动探索文档、用例、代码与测试，核实领域概念、术语和规则。关键歧义无法消除时再询问。用测试或样例固定可观察行为与关键边界，逐步验证。
2. **删减冗余。** 清理死代码和孤立引用。确认所有入口都满足同一约束后，再删内部重复校验。
3. **改写现有表达。** 仍有障碍时才补注释或引入抽象。说明新抽象消除了哪些分支、非法状态或重复决策。
4. **复读并总结。** 从使用处验证理解是否改善，撤销无效改动。简述概念与结构的变化、读者减少的理解负担及行为验证结果。

## 参考资料

- [结构表达用途（Screaming Architecture）](https://blog.cleancoder.com/uncle-bob/2011/09/30/Screaming-Architecture.html)
- [命名建议](https://www.oreilly.com/library/view/the-art-of/9781449318482/index.html) · [统一语言](https://martinfowler.com/bliki/UbiquitousLanguage.html)
- [限界上下文](https://martinfowler.com/bliki/BoundedContext.html) · [垂直切片架构](https://www.jimmybogard.com/vertical-slice-architecture/)
- [阅读顺序](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch05.html) · [语句分块](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch11.html)
- [单一抽象层次](https://www.informit.com/content/images/9780132350884/samplepages/9780132350884.pdf) · [意图和实现](https://martinfowler.com/bliki/FunctionLength.html)
- [命令与查询分离](https://martinfowler.com/bliki/CommandQuerySeparation.html) · [标志参数](https://martinfowler.com/bliki/FlagArgument.html)
- [信息隐藏](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html) · [深模块](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=modularDesign)
- [注释原则](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=comments)
- [行为示例](https://martinfowler.com/bliki/GivenWhenThen.html)
- [结构对应行为（概念与同步）](https://essenceofsoftware.com/posts/wysiwid/)
