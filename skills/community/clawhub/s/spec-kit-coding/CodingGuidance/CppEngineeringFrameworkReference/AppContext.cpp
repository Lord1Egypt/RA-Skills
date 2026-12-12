/** @file AppContext.cpp
 *  @brief Application startup, blocking run loop, signal handling and ordered shutdown.
 *  @note Supply ModuleA/B/C and ToolBox when adapting the startup and teardown steps.
 */
#include "AppContext.h"

#include "ToolBox/Log.h"
#include <cerrno>
#include <chrono>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>

#ifdef _WIN32
    #include <process.h> // _getpid()
#else
    #include <unistd.h>  // getpid(), write(), alarm(), _exit()
#endif

// ---- project specific part: the modules that init()/deinit() drive ----
#include "ModuleA.h"
#include "ModuleB.h"
#include "ModuleC.h"

// #include "ToolBox/Backtrace/BacktraceWrap.h" not used for now

// mInitRunState is CAS-modified inside the signal handler, so it must be
// lock-free (a lock-based atomic could deadlock in signal context)
static_assert(std::atomic<AppState>::is_always_lock_free);

/*
 * Signal layer, per platform.
 * POSIX: sigaction() + an alarm(2) watchdog; the handler stays async-signal-safe
 *   (write(2), no allocation).
 * Windows: CRT signals only (no SIGHUP/SIGQUIT/SIGPIPE/SIGBUS, no alarm()), so a
 *   wedged drain is unbounded; stop()'s kShutdownTimeoutS still reports the hang.
 */

// arm/cancel the "deinit() hangs" watchdog (POSIX only, see above)
static inline void armShutdownWatchdog()
{
#ifndef _WIN32
    alarm(AppContext::kShutdownTimeoutS); // SIGALRM is not caught -> default action kills us
#endif
}
static inline void cancelShutdownWatchdog()
{
#ifndef _WIN32
    alarm(0);
#endif
}

static inline int currentProcessId()
{
#ifdef _WIN32
    return _getpid();
#else
    return getpid();
#endif
}

AppContext::AppContext()
  : mInitRunState(AppState::Stopped),
    mArgc(0), mArgv(nullptr)
{
    DEBUG_LOGI_SYS("AppContext constructor");

    // user codes
    // Initialize process-lifetime libraries here.

    DEBUG_LOGI_SYS("AppContext constructor finished");
}

AppContext::~AppContext()
{
    DEBUG_LOGI_SYS("AppContext destructor called, call stop() and wait for deinit to finish...");

    stop();

    if (   mInitRunState.load() != AppState::Stopped
        && mRunThreadId.load() != std::this_thread::get_id()) {
        // stop() timed out and run() still owns the lifecycle elsewhere: deinit()
        // may be writing the pool members this destructor is about to destroy.
        DEBUG_LOGE_SYS("AppContext destructor: run() never finished, exiting hard");
        std::_Exit(EXIT_FAILURE);
    }

    // Release process-lifetime libraries here, after the final stop.

    DEBUG_LOGI_SYS("AppContext destructor finished");
}

AppContext& AppContext::inst()
{
    static AppContext instance;
    return instance;
}

// mConfigMutex guards mArgc/mArgv/mLoopCallback only, never the lifecycle: the
// signal handler must never need a mutex, hence the lock-free mInitRunState.
int32_t AppContext::setArgcArgv(int argc, char** argv)
{
    if((argc <= 0) || (argv == nullptr)) {
        DEBUG_LOGE_SYS("AppContext setArgcArgv() invalid argc/argv");
        return -EINVAL;
    }

    std::lock_guard<std::mutex> lk(mConfigMutex);
    if (mInitRunState.load() != AppState::Stopped) {
        DEBUG_LOGE_SYS("AppContext is not stopped, cannot set argc/argv");
        return -EBUSY;
    }

    mArgc = argc;
    mArgv = argv;
    return 0;
}

int32_t AppContext::setLoopCallback(std::function<void()> cb)
{
    std::lock_guard<std::mutex> lk(mConfigMutex);
    if (mInitRunState.load() != AppState::Stopped) {
        DEBUG_LOGE_SYS("AppContext is not stopped, cannot set loop callback");
        return -EBUSY;
    }

    mLoopCallback = std::move(cb);
    return 0;
}

int32_t AppContext::run()
{
    DEBUG_LOGI_SYS("AppContext run() called");

    // snapshot the config once: the setters refuse to run while we are not
    // Stopped, so this copy stays valid for the whole run()
    std::function<void()> loopCb;
    {
        std::lock_guard<std::mutex> lk(mConfigMutex);
        if((mArgc <= 0) || (mArgv == nullptr)) {
            DEBUG_LOGE_SYS("AppContext run() need setArgcArgv() first");
            return -EIO;
        }
        loopCb = mLoopCallback;
    }

    AppState expected = AppState::Stopped;
    if (!mInitRunState.compare_exchange_strong(expected, AppState::Starting)) {
        if (expected == AppState::Started) {
            DEBUG_LOGW("AppContext already running, no re-call run()");
            return 0;
        }
        DEBUG_LOGW("AppContext run in progress or stopping, skipping run()");
        return -1;
    }

    // published for stop(): from here until the Stopped store below, this is
    // the thread that owns the lifecycle
    mRunThreadId.store(std::this_thread::get_id());

    // init backtrace
    {
        // not used for now

        // if (BacktraceWrap::getInst().init(mArgv[0])) {
        //     DEBUG_LOGI_SYS("Successfully initialized BacktraceWrap");
        // } else {
        //     DEBUG_LOGE_SYS("Failed to initialize BacktraceWrap");
        // }

        // BacktraceWrap::getInst().backtracePrint(); for test
        // BacktraceWrap::getInst().backtraceFull(true);
    }

    // setup signal handlers and terminate handler
    {
        // Setup signal handlers for graceful shutdown
        setupSignalHandler();

        // Setup terminate handler for catching unhandled exceptions
        setupTerminateHandle();
    }

    // init app (business only; all state transitions are owned here by run())
    int32_t result = init();
    if(result < 0) {
        DEBUG_LOGE_SYS("Failed to init AppContext");
        goto Exit; // init() cleaned up after itself
    }

    // go Started; if a stop was requested during init (state already Stopping),
    // init() has completed anyway, so tear down right away
    expected = AppState::Starting;
    if (!mInitRunState.compare_exchange_strong(expected, AppState::Started)) {
        DEBUG_LOGW("AppContext stop requested during init, deinit right after init...");
        goto Exit_Deinit;
    }

    DEBUG_LOGI_SYS(" ------>>>>>>>>>>>> All init done. Enter main blocking loop...");

    do {
        if (loopCb) {
            // WARNING: the callback MUST NOT block or take long - every
            // iteration it spends delays the shutdown response of this loop
            loopCb();
        } else {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
        }
    } while(mInitRunState.load() == AppState::Started);

    // the loop exits only after the state was flipped to Stopping;
    // deinit() always runs here on the run() thread, never in a signal handler
    DEBUG_LOGI_SYS("exiting blocking loop and start deinit...");

    // the unwind paths converge here
Exit_Deinit:
    deinit();
Exit:
    // publish Stopped before cancelling the watchdog: a graceful signal landing in
    // between then dies by the default action instead of arming an alarm nobody cancels
    mRunThreadId.store(std::thread::id{});
    mInitRunState.store(AppState::Stopped);
    cancelShutdownWatchdog();
    DEBUG_LOGI_SYS(" <<<<<<<<<<<<------ AppContext run() exit");
    return result;
}

bool AppContext::getIsRunning() const
{
    return (mInitRunState.load() == AppState::Started);
}

void AppContext::stop()
{
    DEBUG_LOGI_SYS("AppContext stop() called");

    // flip Started/Starting to Stopping so the run() thread unwinds and runs
    // deinit(); a failed CAS refreshes expected, covering a Starting -> Started race
    AppState expected = mInitRunState.load();
    while ( (expected == AppState::Started || expected == AppState::Starting) &&
            (!mInitRunState.compare_exchange_weak(expected, AppState::Stopping)) ) {
    }

    if (expected == AppState::Stopped) {
        // DEBUG_LOGW("AppContext already stopped, skipping stop()");
        return;
    }
    // else: we flipped it, or it is already Stopping (someone else is
    // stopping) - either way wait for deinit() below

    // ... unless we ARE the run() thread (stop() from the loop callback): waiting
    // here would block the very thread that has to run deinit()
    if (mRunThreadId.load() == std::this_thread::get_id()) {
        DEBUG_LOGI_SYS("AppContext stop() called on the run() thread, shutdown requested, returning");
        return;
    }

    // wait for the run() thread to finish deinit() (it stores Stopped at the
    // end), with a timeout so a hung deinit cannot block us forever
    DEBUG_LOGI_SYS("AppContext stop() waiting for blocking loop to exit and deinit to finish...");
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(kShutdownTimeoutS);
    while (mInitRunState.load() != AppState::Stopped) {
        if (std::chrono::steady_clock::now() > deadline) {
            DEBUG_LOGE_SYS("AppContext stop() timeout (%ds) waiting for Stopped state", kShutdownTimeoutS);
            return;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
}

// internal functions

int32_t AppContext::init()
{
    DEBUG_LOGI_SYS("AppContext init begin");

    // user codes

    DEBUG_LOGI_SYS("Process started with pid [%d]", currentProcessId());

    // Validate project options before allocating resources.
    std::string resourceName = ModuleA::kDefaultResource;
    {
        std::lock_guard<std::mutex> lk(mConfigMutex);
        for (int i = 1; i < mArgc; ++i) {
            const std::string arg = (mArgv[i] != nullptr) ? mArgv[i] : "";
            const bool hasValue = (i + 1 < mArgc) && (mArgv[i + 1] != nullptr)
                               && (mArgv[i + 1][0] != '\0') && (mArgv[i + 1][0] != '-');
            if (arg == "--resource" && hasValue) {
                resourceName = mArgv[++i];
                continue;
            }
            DEBUG_LOGE_SYS("unknown or incomplete argument: \"%s\"", arg.c_str());
            return -1;
        }
    }

    // One set of pools per init(), destroyed by deinit()
    threadPoolForModuleA = std::make_shared<ThreadPoolEnh>(1);
    threadPoolForModuleAFast = std::make_shared<ThreadPoolEnh>(1);
    threadPoolForModuleABlocking = std::make_shared<ThreadPoolEnh>(1);
    threadPoolForModuleB = std::make_shared<ThreadPoolEnh>(1);
    threadPoolForModuleCWork = std::make_shared<ThreadPoolEnh>(1);
    threadPoolForModuleCDispatch = std::make_shared<ThreadPoolEnh>(1);
    threadPoolForModuleCInput = std::make_shared<ThreadPoolEnh>(1);

    // names show up in "top -H" / gdb thread lists (max 7 chars)
    threadPoolForModuleA->setName("moduleA");
    threadPoolForModuleAFast->setName("aFast");
    threadPoolForModuleABlocking->setName("aBlock");
    threadPoolForModuleB->setName("moduleB");
    threadPoolForModuleCWork->setName("cWork");
    threadPoolForModuleCDispatch->setName("cDisp");
    threadPoolForModuleCInput->setName("cInput");

    // init() cleans up after itself: deinit() tolerates whatever half-started
    // state a failed step leaves, and the caller never calls it for a failed init()
    const auto fail = [this](const char* what) -> int32_t {
        DEBUG_LOGE_SYS("AppContext init() failed: %s", what);
        deinit();
        return -1;
    };

    int32_t result = -1;

    // Start module A.

    result = ModuleA::getInstPtr()->setParas(resourceName);
    if(result != 0) {
        return fail("Failed to setParas for ModuleA");
    }
    result = ModuleA::getInstPtr()->setThreadPoolInst(
        threadPoolForModuleA,
        threadPoolForModuleAFast,
        threadPoolForModuleABlocking
    );
    if(result != 0) {
        return fail("Failed to setThreadPoolInst for ModuleA");
    }

    // the "ModuleA::getInstPtr()->run()" itself is non-blocking
    result = ModuleA::getInstPtr()->run();
    if(result != 0) {
        return fail("Failed to run ModuleA");
    }

    // The check uses module A. A failure requests shutdown on the run thread.
    mCheckThread = std::thread(
        []() -> void {
        // Check the configuration without blocking the run thread.
        int32_t ret_check = ModuleA::getInstPtr()->checkConfiguration();
        if(ret_check < 0) {
            DEBUG_LOGE_SYS("configuration check failed: %d", ret_check);
            DEBUG_LOGE_SYS("Call \"raise(SIGTERM)\" to exiting due to configuration check failed...");
            raise(SIGTERM); // graceful shutdown via our signal handler
        }
    });

    // Start module B.

    result = ModuleB::getInstPtr()->setParas(
        "settings.conf", "input", "output"
    );
    if(result != 0) {
        return fail("Failed to setParas for ModuleB");
    }
    result = ModuleB::getInstPtr()->setThreadPoolInst(threadPoolForModuleB);
    if(result != 0) {
        return fail("Failed to setThreadPoolInst for ModuleB");
    }

    result = ModuleB::getInstPtr()->run(); // nonblocking
    if(result != 0) {
        return fail("Failed to run ModuleB");
    }

    // Start module C.

    const std::string endpointName = "input";
    const int servicePort = 9090;
    result = ModuleC::getInstPtr()->setParas(
        endpointName,
        servicePort
    );
    if(result != 0) {
        return fail("Failed to setParas for ModuleC");
    }
    result = ModuleC::getInstPtr()->setThreadPoolInst(
        threadPoolForModuleCWork,
        threadPoolForModuleCDispatch,
        threadPoolForModuleCInput
    );
    if(result != 0) {
        return fail("Failed to setThreadPoolInst for ModuleC");
    }

    result = ModuleC::getInstPtr()->run(); // nonblocking
    if(result != 0) {
        return fail("Failed to run ModuleC");
    }

    DEBUG_LOGI_SYS("AppContext init() finished");

    return 0;
}

// Continue with the remaining shutdown steps if one module throws.
static void quietly(const char* what, const std::function<void()>& fn)
{
    try {
        fn();
    } catch (const std::exception& e) {
        DEBUG_LOGE_SYS("%s failed: %s", what, e.what());
    } catch (...) {
        DEBUG_LOGE_SYS("%s failed", what);
    }
}

// Undo init(), from any half-started state: the one unwind path for a finished
// run and a failed init() alike. run() thread only.
void AppContext::deinit()
{
    DEBUG_LOGI_SYS("AppContext deinit() begin");

    // the API stop() path armed no watchdog; after a signal this restarts its budget
    armShutdownWatchdog();

    // user codes

    // Join the check before stopping its dependencies. Give pool drains their own budget.
    if (mCheckThread.joinable()) {
        mCheckThread.join();
        armShutdownWatchdog();
    }

    // Request the project-specific shutdown mode before removing its dependencies.
    int32_t shutdownModeRet = -1;
    quietly("enterShutdownMode()", [&shutdownModeRet]{
        shutdownModeRet = ModuleB::getInstPtr()->enterShutdownMode();
    });
    if (shutdownModeRet < 0) {
        DEBUG_LOGE("Failed to enter shutdown mode: %d", shutdownModeRet);
    } else {
        // Project-specific settling time for the requested mode.
        std::this_thread::sleep_for(std::chrono::seconds(2));
    }

    const auto shutdownPool = [](const char* what, const std::shared_ptr<ThreadPoolEnh>& pool) {
        if (pool && !pool->shutdown()) {
            DEBUG_LOGE_SYS("shutdown of the %s pool refused", what);
        }
    };

    // 1. stop() every module top-down: each ends its own periodic tasks and
    //    closes its inputs, so nothing new is queued after this.
    quietly("ModuleC stop()",   []{ ModuleC::getInstPtr()->stop(); });
    // Drain input handlers before taking down the lower modules they call.
    shutdownPool("cWork", threadPoolForModuleCWork);
    quietly("ModuleB stop()",   []{ ModuleB::getInstPtr()->stop(); });
    quietly("ModuleA stop()", []{ ModuleA::getInstPtr()->stop(); });

    // Drain the remaining pools in caller-to-callee order.
    shutdownPool("cDisp", threadPoolForModuleCDispatch);
    shutdownPool("cInput",  threadPoolForModuleCInput);
    shutdownPool("moduleB",   threadPoolForModuleB);
    shutdownPool("moduleA", threadPoolForModuleA);
    shutdownPool("aBlock", threadPoolForModuleABlocking);
    shutdownPool("aFast", threadPoolForModuleAFast);

    // 3. clearThreadPoolInst() per module: workers are joined and only this thread
    //    calls them now. A refusal means a stop() threw, so the module keeps its copies.
    if (ModuleA::getInstPtr()->clearThreadPoolInst() != 0) {
        DEBUG_LOGE_SYS("ModuleA clearThreadPoolInst() refused");
    }
    if (ModuleB::getInstPtr()->clearThreadPoolInst() != 0) {
        DEBUG_LOGE_SYS("ModuleB clearThreadPoolInst() refused");
    }
    if (ModuleC::getInstPtr()->clearThreadPoolInst() != 0) {
        DEBUG_LOGE_SYS("ModuleC clearThreadPoolInst() refused");
    }

    // the last references: the pools die here, workers already joined
    threadPoolForModuleA.reset();
    threadPoolForModuleAFast.reset();
    threadPoolForModuleABlocking.reset();
    threadPoolForModuleB.reset();
    threadPoolForModuleCWork.reset();
    threadPoolForModuleCDispatch.reset();
    threadPoolForModuleCInput.reset();

    DEBUG_LOGI_SYS("AppContext deinit() finished");
}

// print "entered signal handler + signal name" without stdio/heap
static void signalHandlerLogEntry(int signo)
{
#ifdef _WIN32
    // Windows console handlers do not run in a true async-signal context
    fprintf(stderr, "<<<<<<<<<<<<------ signalHandler: signo %d\n", signo);
#else
    // all async-signal-safe: sigabbrev_np() is a glibc table lookup (no alloc/lock),
    // str* are pure memory ops, and write(2) is the only syscall
    char buf[64];
    strcpy(buf, "<<<<<<<<<<<<------ signalHandler: SIG");
    const char* name = sigabbrev_np(signo);
    strcat(buf, name ? name : "?");
    strcat(buf, "\n");
    ssize_t ret = write(STDERR_FILENO, buf, strlen(buf));
    (void)ret;
#endif
}

/** @brief Request a graceful stop or handle a fatal signal.
 *  @note On Linux the handler masks the signal being handled. The re-raise
 *        remains pending when _exit(128 + signo) runs, so the parent sees an exit code.
 */
void signalHandler(int signo)
{
    signalHandlerLogEntry(signo);

    switch (signo) {
    // ---- graceful shutdown signals ----
    // only flip the state to Stopping here (async-signal-safe); the run() thread
    // executes deinit() in normal context afterwards
#ifdef _WIN32
    case SIGBREAK:
#else
    case SIGHUP:
    case SIGQUIT:
#endif
    case SIGINT:
    case SIGTERM: {
        auto& state = AppContext::inst().mInitRunState;

        // same flip as stop(): the run() thread unwinds and runs deinit()
        AppState expected = state.load();
        while ((expected == AppState::Started || expected == AppState::Starting) &&
               !state.compare_exchange_weak(expected, AppState::Stopping)) {
        }

        if (expected != AppState::Stopped) {
            // watchdog against a hung deinit(); run() cancels it on the way out
            armShutdownWatchdog();
            return;
        }
        // else: not running, behave as if uncaught - die by the signal below
        break;
    }

    // ---- crash signals (SIGSEGV/SIGILL/SIGBUS/SIGFPE/SIGABRT) ----
    // backtrace only, then die by the signal below; deinit() must not run here
    default: {
        // not used for now
        // if (BacktraceWrap::getInst().isInited()) {
        //     // "false": avoid heap allocation and std::string in this signal handler context
        //     // only when compile with -g that Backtrace print correvt fun .etc name, or just address
        //     BacktraceWrap::getInst().backtraceFull(false);
        // }
        break;
    }
    }

    // restore the default handler and re-raise to die by the original signal
    // See the POSIX exit-status note above.
#ifdef _WIN32
    signal(signo, SIG_DFL);
    raise(signo);
    _exit(128 + signo); // unreachable in practice, just in case
#else
    struct sigaction saDefault;
    memset(&saDefault, 0, sizeof(saDefault));
    saDefault.sa_handler = SIG_DFL;
    sigaction(signo, &saDefault, nullptr);

    raise(signo);

    _exit(128 + signo);
#endif
}

void AppContext::setupSignalHandler()
{
    DEBUG_LOGI_SYS("setup signal handler");

#ifdef _WIN32

    // the CRT knows only this set; there is no SIGHUP/SIGQUIT/SIGPIPE/SIGBUS

    // graceful shutdown signals
    signal(SIGINT, signalHandler);
    signal(SIGTERM, signalHandler);
    signal(SIGBREAK, signalHandler); // console close / Ctrl+Break

    // crash signals
    signal(SIGILL, signalHandler);
    signal(SIGABRT, signalHandler);
    signal(SIGSEGV, signalHandler);
    signal(SIGFPE, signalHandler);

    // no SIGPIPE on Windows: a write to a closed socket returns an error
    // instead of raising a signal, so there is nothing to ignore here

#else

    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));

    sa.sa_handler = signalHandler;
    sigfillset(&sa.sa_mask); // block other signals while the handler runs
    sa.sa_flags = 0;

    // graceful shutdown signals
    sigaction(SIGHUP, &sa, nullptr);
    sigaction(SIGINT, &sa, nullptr);
    sigaction(SIGQUIT, &sa, nullptr);
    sigaction(SIGTERM, &sa, nullptr);

    // crash signals
    sigaction(SIGILL, &sa, nullptr);
    sigaction(SIGABRT, &sa, nullptr);
    sigaction(SIGBUS, &sa, nullptr);
    sigaction(SIGSEGV, &sa, nullptr);
    sigaction(SIGFPE, &sa, nullptr);

    // deliberately NOT caught: SIGTRAP (gdb), SIGALRM (the deinit() hang watchdog),
    // SIGUSR1/2, SIGPROF/SIGVTALRM, SIGPOLL and SIGSYS (must not trigger a
    // shutdown), SIGKILL (uncatchable)

    // Ignore SIGPIPE to avoid process exit when writing to a closed socket
    struct sigaction saIgnore;
    memset(&saIgnore, 0, sizeof(saIgnore));
    saIgnore.sa_handler = SIG_IGN;
    sigaction(SIGPIPE, &saIgnore, nullptr);

#endif
}

void AppContext::setupTerminateHandle()
{
    DEBUG_LOGI_SYS("setup terminate handler");

    // Set terminate handler to catch unhandled exceptions
    std::set_terminate([]() {
        try {
            if (std::current_exception()) {
                // Rethrow the current exception to capture its message
                std::rethrow_exception(std::current_exception());
            }
        } catch (const std::exception &e) {
            // if(BacktraceWrap::getInst().isInited()) {
            //     // use "false" safe for terminate handler, avoid heap allocation and std::string in this terminate handler context
            //     // only when compile with -g that Backtrace print correvt fun .etc name, or just address
            //     BacktraceWrap::getInst().backtraceFull(false);
            // }

            DEBUG_LOGE_SYS(" <<<<<<<<<<<<------ exception: %s", e.what());
        } catch (...) {
            // if(BacktraceWrap::getInst().isInited()) {
            //     BacktraceWrap::getInst().backtraceFull(false);
            // }

            DEBUG_LOGE_SYS(" <<<<<<<<<<<<------ exception: unknown");
        }

        // [terminate.handler] forbids returning to the caller; abort() also gives
        // the core dump (our SIGABRT handler prints the backtrace first)
        std::abort();
    });
}
