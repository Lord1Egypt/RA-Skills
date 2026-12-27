# Flutter / Dart 规则胶囊

适用：`.dart` 文件。优先级低于项目契约（例如项目规定的状态管理方案和目录分层）。

官方依据：[Effective Dart](https://dart.dev/effective-dart)、[Flutter 应用架构指南](https://docs.flutter.dev/app-architecture)、[Dart lint 规则](https://dart.dev/tools/linter-rules)、[Riverpod 文档](https://riverpod.dev)。

## 正确性与取证

先查 SDK、依赖版本和实际调用路径。分别判断对象是否仍可用、结果是否仍属于当前操作、错误由谁接收。三者需要不同证据。

对同步入口（如 `initState`、按钮回调、定时器）启动的异步任务，在相关发现中写出完整路径。逐项交代启动行、返回的 Future 是否被等待、局部捕获覆盖哪些语句，以及捕获范围外的错误由谁接收。即使已报告生命周期问题，也要交代等待和异常处理这两项。入口保持同步，让异步方法负责处理失败。

| 规则 | 识别 | 修正 | 依据 |
| --- | --- | --- | --- |
| 异步间隙后使用 BuildContext | 等待后访问可能已卸载的上下文 | 对 State 自身的 context 检查 mounted，对参数或其他子树检查对应 context.mounted。再次等待后重新判断。导航还要验证目标路由，提前获取 Navigator 无法保证目标没变 | [Dart 诊断](https://dart.dev/tools/diagnostics/use_build_context_synchronously) |
| await 后 setState | `await` 之后直接 `setState`，没有检查 `mounted` | 先检查 `mounted` | Flutter API 文档 |
| Notifier 在 await 后写 state | Notifier / AsyncNotifier 方法中 await 后直接 `state = …` | Riverpod 3 可检查 `ref.mounted`，旧版本遵循项目的生命周期协议。若要求最后一次请求生效，用请求序号或取消机制隔离迟到的成功和失败 | [Riverpod 3](https://riverpod.dev/docs/whats_new) |
| 资源未释放 | State 中创建的 `TextEditingController`、`StreamSubscription`、`Timer`、`AnimationController` 没有在 `dispose` 释放；provider 创建的资源没有 `ref.onDispose` | 资源所有者负责释放。区分缺少清理动作与已证实的持续泄漏 | Flutter API 文档 |
| 失败被显示为空 | 沿分支验证失败和真实空数据在界面上是否无法区分，检查外层错误提示与保留旧值的设计 | 用 `when` 或 switch 区分 loading / error / data；派生数据用 `whenData` | — |
| 未处理的 Future | 追踪调用者、事件回调和异步函数内部的异常出口 | 明确谁等待、捕获或报告失败。`unawaited()` 只表示不等待，无法捕获异常。若回调已处理失败，避免重复报告 | [Dart API](https://api.dart.dev/dart-async/unawaited.html) |
| build 中有副作用 | 在 build 里发请求、写存储、导航、弹窗 | 移到事件回调、`initState` 或 `ref.listen` | Flutter 文档 |
| 吞掉异常 | `catch (_) {}`，或捕获后既不记录也不传播 | 只捕获能处理的具体类型，其余向上传播 | Effective Dart（错误处理） |
| 滥用空断言 | 业务数据上大量使用 `!` | 用模式匹配或提前返回处理 null | Effective Dart |
| UI isolate 上做重计算 | 在 build 或回调里解析大 JSON、处理图片 | `Isolate.run` 或 `compute` | Flutter 性能文档 |

## Riverpod（项目采用时）

- build 中用 `ref.watch`，事件回调中用 `ref.read`，SnackBar、导航等副作用用 `ref.listen`。
- 生成的 provider 默认自动销毁；需要跨路由保留时显式 keepAlive，并写明清理时机。
- family 参数需要稳定的相等性与哈希。避免每次 build 都用按身份比较的新对象表示相同的查询。

## 结构与可读性（多为 P1 / P2）

- **Widget 拆分**：需要独立重建、`const` 优化或复用的子树，提取为 Widget 类；很小的静态片段可以保留私有方法。不要为了缩短 build 而拆出大量相互依赖的 `_buildX()`。
- **状态放置**：只属于单个页面、离开即丢弃的 UI 状态（筛选、展开）留在 Widget；查询、提交、跨页面状态交给状态管理层。
- **类型建模**：互斥状态用 `sealed class` 加穷尽 `switch` 表达式；ID、金额等用 `extension type` 或值对象，避免裸 String / int。
- **不可变数据**：状态对象字段为 final，不对外暴露可变集合引用。
- **接口按需提取**：只有一个实现、且没有测试替身需求的类，不必提取 `abstract interface class`。
- 生成文件按需用于追踪行为，问题定位到生成输入或生成器，避免手工改写产物。
