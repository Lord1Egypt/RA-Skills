#include "AppContext.h"

#include "ToolBox/Log.h"
#include <cerrno>
#include <chrono>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <future>
#include <string>
#include <thread>
#include <exception>

#ifdef _WIN32
    #include <process.h> // _getpid()
#else
    #include <unistd.h>  // getpid(), write(), alarm(), _exit()
    #include <cstddef>      // offsetof()
    #include <sys/socket.h> // the instance guard in init()
    #include <sys/un.h>
#endif

// ---- project specific part: the modules that init()/deinit() drive ----
#include "Module.h"

// mInitRunState is CAS-modified inside the signal handler, so it must be
// lock-free (a lock-based atomic could deadlock in signal context)
static_assert(std::atomic<AppState>::is_always_lock_free);
static_assert(std::atomic<unsigned>::is_always_lock_free);
static std::atomic<unsigned> activeSignals{0};
static std::terminate_handler previousTerminate;
#ifdef _WIN32
static constexpr int signals[] = {SIGINT, SIGTERM, SIGBREAK, SIGILL, SIGABRT, SIGSEGV, SIGFPE};
static void (*previousHandlers[std::size(signals)])(int);
#else
static constexpr int signals[] = {SIGHUP, SIGINT, SIGQUIT, SIGTERM, SIGILL, SIGABRT, SIGBUS, SIGSEGV, SIGFPE, SIGPIPE};
static struct sigaction previousHandlers[std::size(signals)];
#endif
static size_t installedHandlers = 0;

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
    mArgc(0)
{
    DEBUG_LOGI_SYS("AppContext constructor");

    // user codes
    {
        // process-lifetime setup of the libraries the application uses: once
        // per process, not per run()/stop() cycle (for example
        // GOOGLE_PROTOBUF_VERIFY_VERSION)
    }

    DEBUG_LOGI_SYS("AppContext constructor finished");
}

AppContext::~AppContext()
{
    DEBUG_LOGI_SYS("AppContext destructor called, call stop() and wait for deinit to finish...");

    stop();

    if (mInitRunState.load() != AppState::Stopped) {
        DEBUG_LOGE_SYS("AppContext destructor: run() never finished, exiting hard");
        std::_Exit(EXIT_FAILURE);
    }

    // user codes
    {
        // process-lifetime teardown, the counterpart of the constructor's block
        // (for example google::protobuf::ShutdownProtobufLibrary(): the library
        // must not be used again after it)
    }

    DEBUG_LOGI_SYS("AppContext destructor finished");
}

AppContext& AppContext::inst()
{
    static AppContext instance;
    return instance;
}

// Configuration is frozen by the transition to Starting under mConfigMutex.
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

    std::vector<std::string> args;
    args.reserve(argc);
    for (int i = 0; i < argc; ++i) {
        if (!argv[i]) return -EINVAL;
        args.emplace_back(argv[i]);
    }
    mArgc = argc;
    mArgv.swap(args);
    return 0;
}

int32_t AppContext::setLoopCallback(std::function<void()> cb)
{
    std::lock_guard<std::mutex> lk(mConfigMutex);
    if (mInitRunState.load() != AppState::Stopped) {
        DEBUG_LOGE_SYS("AppContext is not stopped, cannot set loop callback");
        return -EBUSY;
    }

    mLoopCallback.swap(cb);
    return 0;
}

int32_t AppContext::run()
{
    DEBUG_LOGI_SYS("AppContext run() called");

    // Freeze the settings and claim this run in the same critical section.
    std::unique_lock<std::mutex> lk(mConfigMutex);
    if (mArgc <= 0) {
        DEBUG_LOGE_SYS("AppContext run() need setArgcArgv() first");
        return -EIO;
    }
    const auto& loopCb = mLoopCallback;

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
    mFailure.store(0);
    lk.unlock();

    // user codes: a backtrace library, if the project has one, is initialised
    // here with mArgv[0]. The crash branch of signalHandler() and the terminate
    // handler are where it prints.

    // setup signal handlers and terminate handler
    {
        // Setup signal handlers for graceful shutdown
        setupSignalHandler();

        // Setup terminate handler for catching unhandled exceptions
        setupTerminateHandle();
    }

    // init app (business only; all state transitions are owned here by run())
    int32_t result = -EIO;
    try {
        if (mInitRunState.load() != AppState::Starting) {
            result = 0;
            goto Exit_Deinit;
        }
        result = init();
    } catch (...) {
        DEBUG_LOGE_SYS("AppContext init() threw");
        goto Exit_Deinit;
    }
    if(result < 0) {
        if (result == -ECANCELED && mInitRunState.load() == AppState::Stopping) result = 0;
        goto Exit_Deinit;
    }

    // go Started; if a stop was requested during init (state already Stopping),
    // init() has completed anyway, so tear down right away
    expected = AppState::Starting;
    if (!mInitRunState.compare_exchange_strong(expected, AppState::Started)) {
        DEBUG_LOGW("AppContext stop requested during init, deinit right after init...");
        goto Exit_Deinit;
    }

    DEBUG_LOGI_SYS(" ------>>>>>>>>>>>> All init done. Enter main blocking loop...");

    while (getIsRunning()) {
        if (loopCb) {
            try {
                loopCb();
            } catch (...) {
                DEBUG_LOGE_SYS("AppContext loop callback threw");
                result = -EIO;
                break;
            }
        } else {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
        }
    }

    // deinit() always runs here on the run() thread, never in a signal handler
    DEBUG_LOGI_SYS("exiting blocking loop and start deinit...");

    // the unwind paths converge here
Exit_Deinit:
    requestStop(result);
    deinit();
    restoreSignalHandler();
    lk.lock();
    cancelShutdownWatchdog();
    result = mFailure.load();
    mRunThreadId.store(std::thread::id{});
    mInitRunState.store(AppState::Stopped);
    ++mCompletedRuns;
    lk.unlock();
    DEBUG_LOGI_SYS(" <<<<<<<<<<<<------ AppContext run() exit");
    return result;
}

bool AppContext::getIsRunning() const
{
    return (mInitRunState.load() == AppState::Started);
}

void AppContext::requestStop(int32_t error)
{
    if (error < 0) {
        int32_t success = 0;
        mFailure.compare_exchange_strong(success, error);
    }
    // Only the caller that starts shutdown may arm the watchdog.
    AppState expected = mInitRunState.load();
    while (expected == AppState::Started || expected == AppState::Starting) {
        if (mInitRunState.compare_exchange_weak(expected, AppState::Stopping)) {
            armShutdownWatchdog();
            break;
        }
    }
}

int32_t AppContext::stop()
{
    DEBUG_LOGI_SYS("AppContext stop() called");

    uint64_t completed;
    {
        std::lock_guard<std::mutex> lk(mConfigMutex);
        if (mInitRunState.load() == AppState::Stopped) return 0;
        completed = mCompletedRuns.load();
        requestStop();
        if (mRunThreadId.load() == std::this_thread::get_id() || ThreadPoolEnh::onWorkerThread()) {
            return -EINPROGRESS;
        }
    }

    // A subsequent run can start before this caller observes Stopped.
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(kShutdownTimeoutS);
    while (mCompletedRuns.load() == completed) {
        if (std::chrono::steady_clock::now() >= deadline) {
            DEBUG_LOGE_SYS("AppContext stop() timeout (%ds)", kShutdownTimeoutS);
            return -ETIMEDOUT;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    return 0;
}

// internal functions

int32_t AppContext::init()
{
    DEBUG_LOGI_SYS("AppContext init begin");

    // user codes

    DEBUG_LOGI_SYS("Process started with pid [%d]", currentProcessId());

    // The command line, read before anything exists: a typo fails here with
    // nothing to undo, instead of after the pools and the modules are up.
    std::string moduleName = Module::kNameDefault;
    {
        std::lock_guard<std::mutex> lk(mConfigMutex);
        for (int i = 1; i < mArgc; ++i) {
            const std::string& arg = mArgv[i];
            // a value never starts with '-': "--name --other" lacks one
            const bool hasValue = (i + 1 < mArgc) && !mArgv[i + 1].empty() && (mArgv[i + 1][0] != '-');
            if (arg == "--name" && hasValue) {
                moduleName = mArgv[++i];
                continue;
            }
            DEBUG_LOGE_SYS("unknown or incomplete argument: \"%s\"", arg.c_str());
            DEBUG_LOGE_SYS("usage: %s [--name <module name>] (default %s)",
                           mArgv[0].c_str(), Module::kNameDefault);
            return -1;
        }
    }

    // One instance per machine, for an application that owns something two
    // instances cannot share (a fixed port, a serial device): the second one
    // stops here, before it opens anything. The guard is a name in the
    // abstract socket namespace: no file to go stale, and the kernel frees it
    // when the process ends, however it ends. Delete this block and the one in
    // deinit() when several instances may run.
#ifdef __linux__
    if (mInstanceGuardFd < 0) {
        // follows the leading NUL; use the application's name
        static constexpr char kGuardName[] = "app_context_reference";
        sockaddr_un name{};
        name.sun_family = AF_UNIX;
        std::memcpy(name.sun_path + 1, kGuardName, sizeof(kGuardName) - 1);
        const int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
        if (fd < 0 || bind(fd, reinterpret_cast<sockaddr*>(&name),
                           offsetof(sockaddr_un, sun_path) + sizeof(kGuardName)) != 0) {
            const int error = errno;
            if (fd >= 0) close(fd);
            if (error == EADDRINUSE) {
                DEBUG_LOGE_SYS("another instance is running on this machine: not starting a second one");
            } else {
                DEBUG_LOGE_SYS("cannot take the instance guard: %s", strerror(error));
            }
            return -EBUSY;
        }
        mInstanceGuardFd = fd;
    }
#endif

    // One set of pools per init(), destroyed by deinit()
    threadPoolForModule = std::make_shared<ThreadPoolEnh>(1);

    // names show up in "top -H" / gdb thread lists (max 7 chars)
    threadPoolForModule->setName("module");

    const auto cancelled = [this] { return mInitRunState.load() == AppState::Stopping; };
    const auto fail = [](const char* what) -> int32_t {
        DEBUG_LOGE_SYS("AppContext init() failed: %s", what);
        return -EIO;
    };

    int32_t result = -1;

    // === run module ===

    // The same steps for every module, in dependency order: a module starts
    // after the ones it calls. In the project this comes from that is the
    // device controller, then the system controller that commands it, then
    // the gateway, which takes commands from outside and calls both.

    result = Module::getInstPtr()->setParas(moduleName, Module::kInfoUpdatePeriodMsDefault);
    if(result != 0) {
        return fail("Failed to setParas for Module");
    }
    result = Module::getInstPtr()->setThreadPoolInst(threadPoolForModule);
    if(result != 0) {
        return fail("Failed to setThreadPoolInst for Module");
    }

    mOwnsModule = true;
    if (cancelled()) return -ECANCELED;
    {
        // run() blocks while it waits for its resource. It runs aside, so that a
        // stop requested meanwhile can be passed on from here. A module whose
        // run() returns at once is called directly, without the thread.
        auto running = std::async(std::launch::async, [] { return Module::getInstPtr()->run(); });
        while (running.wait_for(std::chrono::milliseconds(50)) != std::future_status::ready) {
            if (cancelled()) Module::getInstPtr()->cancelRun();
        }
        result = running.get();
    }
    if (cancelled()) return -ECANCELED;
    if(result != 0) {
        return fail("Failed to run Module");
    }

    // === run the next modules, the same way ===

    // What a module may need on top of the steps above, all of it set while
    // the module is stopped:
    // - A callback into the application, for example "may this command be
    //   dispatched now?", answered with getIsRunning(), or "I am wedged",
    //   answered with requestStop(error). Such a callback only asks or
    //   requests: stop() would wait for the very thread that calls it.
    // - A long check that must not hold up the start runs on a thread of the
    //   application's own. It reports a failure with requestStop(error);
    //   deinit() cancels it first and joins it before the module it uses stops.

    DEBUG_LOGI_SYS("AppContext init() finished");

    return 0;
}

// A step must not take the others down with it: the stop() that leaves the
// hardware in a safe state has to run even when an earlier step throws.
void AppContext::deinit()
{
    DEBUG_LOGI_SYS("AppContext deinit() begin");

    const auto quietly = [this](const char* what, auto action) {
        try {
            action();
        } catch (...) {
            DEBUG_LOGE_SYS("%s failed", what);
            requestStop(-EIO);
        }
    };
    const auto shutdownPool = [this](const char* what, const std::shared_ptr<ThreadPoolEnh>& pool) {
        if (pool && !pool->shutdown()) {
            DEBUG_LOGE_SYS("shutdown of the %s pool refused", what);
            requestStop(-EIO);
        }
    };

    // The order with several modules, the reverse of init():
    // 1. Close admission first: stop the module that takes commands from
    //    outside and shut its pools down, so that nothing new arrives while the
    //    rest goes down. Then send the final safe-state command through the
    //    modules that still run.
    // 2. Stop each producer before the modules it calls. Shut a module's pools
    //    down right after its stop(): stop() has drained them, shutdown()
    //    joins the workers.
    // 3. Only take back the pools handed over by this run.

    if (mOwnsModule) quietly("Module stop()", []{ Module::getInstPtr()->stop(); });
    shutdownPool("module", threadPoolForModule);

    if (mOwnsModule && Module::getInstPtr()->clearThreadPoolInst() != 0) {
        DEBUG_LOGE_SYS("Module clearThreadPoolInst() refused");
        requestStop(-EIO);
    }
    mOwnsModule = false;

    // the last references: the pools die here, workers already joined
    threadPoolForModule.reset();

    // last: the next start may claim what this run held only once it has let go of it
#ifdef __linux__
    if (mInstanceGuardFd >= 0) {
        close(mInstanceGuardFd);
        mInstanceGuardFd = -1;
    }
#endif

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

void signalHandler(int signo)
{
    ++activeSignals;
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
        AppContext::inst().requestStop();
        --activeSignals;
        return;
    }

    // ---- crash signals (SIGSEGV/SIGILL/SIGBUS/SIGFPE/SIGABRT) ----
    // backtrace only, then die by the signal below; deinit() must not run here
    default: {
        // user codes: print the backtrace here, with calls that are safe in a
        // signal handler only (no heap, no std::string, no locks)
        break;
    }
    }

    // restore the default handler and re-raise to die by the original signal
    // (crash signals: with core dump)
#ifdef _WIN32
    signal(signo, SIG_DFL);
    raise(signo);
    _exit(128 + signo); // unreachable in practice, just in case
#else
    struct sigaction saDefault;
    memset(&saDefault, 0, sizeof(saDefault));
    saDefault.sa_handler = SIG_DFL;
    sigaction(signo, &saDefault, nullptr);
    sigset_t unblocked;
    sigemptyset(&unblocked);
    sigaddset(&unblocked, signo);
    sigprocmask(SIG_UNBLOCK, &unblocked, nullptr);
    raise(signo);

    _exit(128 + signo); // unreachable in practice, just in case
#endif
}

void AppContext::setupSignalHandler()
{
    DEBUG_LOGI_SYS("setup signal handler");

#ifdef _WIN32
    // the CRT knows only this set; there is no SIGHUP/SIGQUIT/SIGPIPE/SIGBUS
    for (int signo : signals) {
        auto previous = signal(signo, signalHandler);
        if (previous == SIG_ERR) {
            requestStop(-EIO);
            break;
        }
        previousHandlers[installedHandlers++] = previous;
    }
#else
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));

    // Leave SIGTRAP to the debugger and SIGALRM to the shutdown watchdog.
    // Ignore SIGPIPE to avoid process exit when writing to a closed socket.
    sigfillset(&sa.sa_mask); // block other signals while the handler runs
    sa.sa_flags = 0;

    for (int signo : signals) {
        sa.sa_handler = (signo == SIGPIPE) ? SIG_IGN : signalHandler;
        if (sigaction(signo, &sa, &previousHandlers[installedHandlers]) != 0) {
            requestStop(-errno);
            break;
        }
        ++installedHandlers;
    }
#endif
}

void AppContext::restoreSignalHandler()
{
    std::set_terminate(previousTerminate);
    while (installedHandlers > 0) {
        const size_t i = --installedHandlers;
#ifdef _WIN32
        signal(signals[i], previousHandlers[i]);
#else
        sigaction(signals[i], &previousHandlers[i], nullptr);
#endif
    }
    // A handler that won the stop CAS must finish arming before cancellation.
    while (activeSignals.load() != 0) std::this_thread::yield();
}

void AppContext::setupTerminateHandle()
{
    DEBUG_LOGI_SYS("setup terminate handler");

    // Set terminate handler to catch unhandled exceptions
    previousTerminate = std::set_terminate([]() {
        try {
            if (std::current_exception()) {
                // Rethrow the current exception to capture its message
                std::rethrow_exception(std::current_exception());
            }
        } catch (const std::exception &e) {
            DEBUG_LOGE_SYS(" <<<<<<<<<<<<------ exception: %s", e.what());
        } catch (...) {
            DEBUG_LOGE_SYS(" <<<<<<<<<<<<------ exception: unknown");
        }

        // [terminate.handler] forbids returning to the caller; abort() also gives
        // the core dump (our SIGABRT handler prints the backtrace first)
        std::abort();
    });
}
