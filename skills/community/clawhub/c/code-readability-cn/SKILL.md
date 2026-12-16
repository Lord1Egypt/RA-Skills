---
name: code-readability-cn
description: 审查或改善代码可读性，定位阅读障碍，选择保持行为不变的改法。
metadata:
  language: zh-CN
  translation_of: code-readability
  version: 0.1.1
---

## 定位阅读障碍

从读者要回答的问题出发，指出具体代码位置和理解难点。只列有证据的障碍。

| 成本 | 读者卡在哪里 | 寻找的证据 | 优先尝试 |
|---|---|---|---|
| 猜测 | 这个词到底指什么？ | 同名异义、裸布尔参数、单位或边界不清 | 对齐领域用词，补单位，显式命名不同操作 |
| 记忆 | 要记住哪些状态？它们从哪里来，谁能改？ | 反复赋值、多个标志需要同步更新 | 缩小可变状态的作用域，优先返回结果，能推导的状态就不另存 |
| 推理 | 怎样从这些条件还原规则？ | 多重否定、分支嵌套、判断分散 | 给中间结论命名，用卫语句处理特例，集中表达同一条规则 |
| 跳转 | 为回答同一问题，必须打开哪些定义？ | 逐层透传、相关代码分散、隐式回调链 | 将相关代码放在一起，内联只有一个调用方的纯转发方法 |
| 背景知识 | 哪条外部事实决定这里为何这样写？ | 隐含协议、时区约定、兼容性约束、特殊例外 | 查证来源，在接口、测试或注释中保留契约、原因与边界 |

## 用专家观点选择改法

权衡读者省下的工作和新增的负担，选择能消除障碍的最小改动。

| 代表观点 | 用它追问 | 如何取舍 |
|---|---|---|
| Robert C. Martin 的结构表达用途 | 只看顶层目录和模块名，能说出软件做什么、用户能做什么吗？ | 按业务能力组织顶层模块，用具体动作命名用例，如“借书”“还书”“续借”。 |
| Boswell 与 Foucher 的命名建议与 Evans 的统一语言 | 读者会误解成什么？业务人员用哪个词？ | 优先查证现有术语。补上能排除误读的信息，避免把实现细节塞进名字。 |
| Kent Beck 的阅读顺序和语句分块 | 能否让读者按需遇到信息？ | 逻辑本来就连续时，先尝试局部分段。调整声明顺序时保留初始化语义。 |
| Robert C. Martin 的单一抽象层次与 Fowler 的意图和实现 | 读完私有方法名，能放心跳过实现吗？ | 保留能说清意图的方法。若仍须逐个打开才能理解同一条规则，考虑把相关状态和规则提炼为一个领域概念。 |
| Meyer 的命令与查询分离与 Fowler 的标志参数 | 从调用处能预测操作及副作用吗？ | 明示操作意图。涉及公开接口、原子性或调用协议的调整单列为设计建议。 |
| Parnas 的信息隐藏与 Ousterhout 的深模块 | 哪个设计决定本可由模块独自掌握？ | 把调用者不必了解的细节收回模块，保留调用者必须知道的契约。 |
| Ousterhout 的注释原则 | 哪些事实即使读完实现也难以知道？ | 局部意图优先靠命名，外部约束写明依据。找不到依据时明确未知。 |
| Dan North、Chris Matts 的行为示例 | 能否通过具体场景说明规则？ | 用前提、动作和预期结果写出一个示例。边界容易误读时，补一个结果不同的相邻案例。 |
| Daniel Jackson、Eagon Meng 的结构对应行为 | 能否直接找到用户行为对应的代码？ | 标明动作入口，用同步规则写清它会触发哪些后续动作。 |

## 重构时先做减法

审查时只给建议。重构时保留全部可观察行为，发现缺陷另行处理。

1. **先固定行为。** 用测试或样例记录返回值、异常和副作用，覆盖关键边界。每改一步都对照验证。
2. **保留全部功能，代码能否减半？** 借此找冗余，不设删行指标。先清理死代码和孤立引用。确认各入口都满足同一约束后，再删内部重复校验。
3. **判断是否需要抽象。** 说明新结构能消除哪些分支、非法状态或重复决策。局部逻辑已经清楚就保持原样。
4. **从原入口复读。** 报告行为验证结果和读者省下的工作。撤销本次未改善可读性的改动。

## 参考资料

- [结构表达用途（Screaming Architecture）](https://blog.cleancoder.com/uncle-bob/2011/09/30/Screaming-Architecture.html)
- [命名建议](https://www.oreilly.com/library/view/the-art-of/9781449318482/index.html) · [统一语言](https://martinfowler.com/bliki/UbiquitousLanguage.html)
- [阅读顺序](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch05.html) · [语句分块](https://www.oreilly.com/library/view/tidy-first/9781098151232/ch11.html)
- [单一抽象层次](https://www.informit.com/content/images/9780132350884/samplepages/9780132350884.pdf) · [意图和实现](https://martinfowler.com/bliki/FunctionLength.html)
- [命令与查询分离](https://martinfowler.com/bliki/CommandQuerySeparation.html) · [标志参数](https://martinfowler.com/bliki/FlagArgument.html)
- [信息隐藏](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html) · [深模块](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=modularDesign)
- [注释原则](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=comments)
- [行为示例](https://martinfowler.com/bliki/GivenWhenThen.html)
- [结构对应行为（概念与同步）](https://essenceofsoftware.com/posts/wysiwid/)
