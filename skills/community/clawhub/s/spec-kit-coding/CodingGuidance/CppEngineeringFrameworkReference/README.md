# Template dependencies

[简体中文](README_zh-cn.md)

`ThreadPoolEnh` and `ToolBox/Log.h` are private components. You can use your project's thread pool and logging library in their place.

One option is [progschj/ThreadPool](https://github.com/progschj/ThreadPool). Use `ThreadPool(1)` to create a pool with one worker and `enqueue()` to submit tasks. You can omit `setName()`. To keep the template's lifecycle interface, give a small wrapper sole ownership of the pool. Have `isStopped()` return true once the wrapper stops accepting work. On `shutdown()`, stop accepting tasks, then destroy the pool on the owning thread after releasing the lock. The pool's destructor drains queued work and joins the workers.

For a standard-library logger, save the following as `ToolBox/Log.h`. It implements all four logging macros used by the templates.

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
