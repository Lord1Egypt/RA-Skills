# Android / Kotlin 规则胶囊

适用：`.kt`、`.kts`。Java 文件暂时只用通用规则加官方风格指南。

官方依据：[Kotlin 协程文档](https://kotlinlang.org/docs/coroutines-overview.html)、[Android 协程最佳实践](https://developer.android.com/kotlin/coroutines/coroutines-best-practices)、[Android 应用架构指南](https://developer.android.com/topic/architecture)、[Kotlin 编码约定](https://kotlinlang.org/docs/coding-conventions.html)。

## 正确性与取证

先跟踪协程的拥有者、实际调度器、取消后的控制流和 UI 生命周期。仅凭语法命中无法认定崩溃、泄漏或取消失效。

| 规则 | 识别 | 修正 |
| --- | --- | --- |
| 吞掉取消 | 捕获取消后转成业务失败、空值或继续写状态。跟到 Result 消费处，直接 [getOrThrow](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/get-or-throw.html) 会重新抛出，继续检查外层处理 | 只捕获可处理的异常，或单独重抛 `CancellationException` |
| 非结构化并发 | `GlobalScope.launch`；自建 `CoroutineScope` 却从不取消 | 使用 `viewModelScope`、`lifecycleScope`，或注入有明确生命周期的 scope |
| 主线程阻塞 | 在 Main 上做文件、数据库、网络或耗时 Binder 调用 | `withContext(注入的 IO dispatcher)`；挂起函数应可在主线程安全调用 |
| 硬编码 Dispatcher | 需要替换执行环境时写死 `Dispatchers.IO` 使测试难以控制 | 通过注入提供，便于测试替换 |
| 收集 Flow 不感知生命周期 | 应只在 UI 可见时更新，却在停止后仍收集并操作视图 | `repeatOnLifecycle(STARTED)`；Compose 中用 `collectAsStateWithLifecycle` |
| Context 泄漏 | ViewModel、单例或静态字段持有 Activity、View、Fragment | 使用 `applicationContext`，或不持有 |
| 滥用 `!!` | 可达输入允许为 null，且调用前无不变量保护 | 安全调用、带消息的 `requireNotNull`、提前返回 |
| Receiver 中做耗时工作 | `BroadcastReceiver.onReceive` 里执行耗时任务 | 交给 WorkManager，或在时限内使用 `goAsync` |
| 暴露可变状态 | 对外暴露 `MutableStateFlow`、`MutableList` | 对外只暴露只读类型 |

## 结构

- **UI 状态**：用不可变 data class 或 sealed interface 表达；单向数据流（状态向下，事件向上）。
- **Compose**：状态提升，无状态 Composable 接收状态和回调；参数尽量保持稳定。
- **平台与厂商 API**：调用收拢在适配层，业务层不直接调用。
- **穷尽检查**：`when` 处理 sealed 类型时不写 `else` 分支。
- **接口按需提取**：由依赖方向、外部契约和替换需要决定。
