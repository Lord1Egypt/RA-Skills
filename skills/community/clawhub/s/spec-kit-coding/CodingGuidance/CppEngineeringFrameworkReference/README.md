# C++17 application and module lifecycle reference

[简体中文](README_zh-cn.md)

This is the general pattern taken from a project in service: `AppContext` runs the process, and `Module` is the skeleton every business module shares (the source project has three of them: a device controller, a system controller and a gateway). The directory is a reference and does not build on its own. Copy the files, rename the classes and fill in the places marked `user codes`.

## Dependencies

The code includes three headers of a private library. They are examples, and a project can use its own.

| Header | Used for | Keep when replacing it |
| --- | --- | --- |
| `ToolBox/ThreadPool/ThreadPoolEnh.h` | A single-thread pool: posting a task and getting a future, adding and removing periodic tasks, `shutdown()`, `isStopped()`, `getThreadCount()`, `setName()`, `onWorkerThread()`, `isCurrentWorker()` | A refused task is reported (here as an invalid future). A thread can tell whether it is a worker of the pool. `shutdown()` returns after the worker has exited. Ref https://github.com/progschj/ThreadPool. |
| `ToolBox/Timer/Timer.h` | A named periodic timer, driven by repeated calls of `timerHandle()` | The timer has no thread: its callback runs on the thread that drives it |
| `ToolBox/Log.h` | `DEBUG_LOGI_SYS`, `DEBUG_LOGE_SYS`, `DEBUG_LOGW`, `DEBUG_LOGE` | Any logger |

## Integration

1. In `main`, call `AppContext::inst().setArgcArgv(argc, argv)`, check the result, call `run()` and use its return value as the exit code. Settings can change only while stopped. A callback passed to `setLoopCallback()` must return quickly and never block.
2. Write one class per business module after `Module`. `setParas()` and `setThreadPoolInst()` work only while stopped. `run()` checks its prerequisites and initializes step by step. A failed step undoes the earlier ones in reverse order and leaves the module stopped, so the caller can simply retry. `stop()` stops the periodic tasks, drains the pool and then releases the resources.
3. A module's data is read and written on its one worker thread. The periodic handle fills it there, and the public API posts its reads and writes to the same thread and waits, so the data needs no lock. A getter returns what the periodic handle keeps current and computes nothing. Each feature has its own call. Every public call except the lifecycle ones tests `getIsRunning()` first.
4. In `AppContext::init()`, read the command line first, then create and name the pools, then start the modules in dependency order: a module starts after the ones it calls. For each module call `setParas()`, `setThreadPoolInst()`, record the ownership, check for a stop request and call `run()`.
5. `AppContext::deinit()` goes the other way. Stop the module that takes commands from outside and shut its pools down, send the final safe-state command through the modules that still run, then stop the others. Call `shutdown()` on a module's pools right after its `stop()`, and finish with `clearThreadPoolInst()` and the destruction of the pools. Only what this run handed over is taken back, which is also the path of a start that failed halfway.

## Boundaries

- `AppContext::stop()` waits for the run in progress at the time of the call. On the run thread or on a pool worker it only makes the request and returns `-EINPROGRESS`. Other threads wait up to `kShutdownTimeoutS` seconds and get `-ETIMEDOUT` after that.
- While it runs, the application owns the stop signals and the crash signals, and it restores the previous handlers at the end. A signal handler only changes the state, and the cleanup always runs on the run thread. A crash signal is raised again with its default action, so the process ends by the original signal. On POSIX the first stop request starts an `alarm()` of `kShutdownTimeoutS` seconds, and `SIGALRM` ends a process whose cleanup hangs. Windows has no such watchdog.
- A stop requested during startup is seen by `init()` between its steps, which then returns `-ECANCELED`. A module whose `run()` waits for a device offers `cancelRun()`: `init()` runs that `run()` on another thread and passes the stop request on while it waits. A module that starts at once needs no `cancelRun()` and its `run()` is called directly.
- A module's `stop()` called on a worker thread returns at once when a management thread is already stopping that module, because the management thread may be waiting for this worker.
- When a module calls back into the application (to ask whether a command may be dispatched now, or to report that it is wedged), the callback is set while the module is stopped, and it only calls `getIsRunning()` or requests the stop. It never calls `stop()`.
- A long check that follows the start runs on a thread of the application's own and requests the stop when it fails. `deinit()` cancels it first and joins it before the module it uses stops.
- A module that needs several pools takes them all in one `setThreadPoolInst()` call and documents what each is for. `stop()` drains them in the direction the tasks flow.
- Where only one instance may run on a machine, keep the instance guard in `init()` (a socket name in the Linux abstract namespace, which the kernel frees when the process ends). Delete it otherwise.
- Tests are up to the integration: the unwinding of every failed startup step, a stop requested during startup, repeated runs, a stop requested from a worker and from the loop callback, each signal, and the failure and loss of the actual devices.
