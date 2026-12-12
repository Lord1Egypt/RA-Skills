# 模板依赖

[English](README.md)

`ThreadPoolEnh` 和 `ToolBox/Log.h` 是未开源的内部组件。接入模板时可以换成项目已有的线程池和日志库。

线程池可选用 [progschj/ThreadPool](https://github.com/progschj/ThreadPool)。用 `ThreadPool(1)` 创建单工作线程池，用 `enqueue()` 提交任务。`setName()` 可省略。若保留模板的启停接口，可用一层薄封装独占底层池。`isStopped()` 查询停用状态，`shutdown()` 停止接收任务，再由管理线程在锁外销毁底层池。底层池的析构函数会等待已提交的任务执行完并回收线程。

日志可以直接用标准库。将下面的内容保存为 `ToolBox/Log.h`，即可覆盖模板用到的四个宏。

```cpp
#pragma once

#include <cstdarg>
#include <cstdio>

inline void logLine(std::FILE* out, const char* format, ...)
{
    std::va_list args;
    va_start(args, format);
    std::vfprintf(out, format, args);
    va_end(args);
    std::fputc('\n', out);
}

#define DEBUG_LOGI_SYS(...) logLine(stdout, __VA_ARGS__)
#define DEBUG_LOGW(...)     logLine(stderr, __VA_ARGS__)
#define DEBUG_LOGE(...)     logLine(stderr, __VA_ARGS__)
#define DEBUG_LOGE_SYS(...) logLine(stderr, __VA_ARGS__)
```
