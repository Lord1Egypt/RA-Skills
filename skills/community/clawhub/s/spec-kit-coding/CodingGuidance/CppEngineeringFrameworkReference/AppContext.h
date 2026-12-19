#pragma once

#include <atomic>
#include <cstdint>
#include <cassert>
#include <functional>
#include <memory>
#include <mutex>
#include <thread>
#include <string>
#include <vector>

#include "ToolBox/ThreadPool/ThreadPoolEnh.h"

/**
 * @brief The AppState enum defines the lifecycle states of the application context.
 *
 */
enum class AppState : int {
    Stopped,       ///< Not initialized, not running (initial state)
    Starting,      ///< Initializing (prevents concurrent re-entry)
    Started,       ///< Initialized and running
    Stopping       ///< Stopping and deinitializing (prevents concurrent re-entry)
};

/**
 * @brief Application skeleton: singleton, signal/terminate handling and a
 * run()/stop() lifecycle. Use "AppContext::inst()" to get the instance.
 *
 * TEMPLATE (AppContext): project- and platform-independent. Reuse it by changing
 * only init(), deinit() and the members those two need (pools, worker threads).
 * The run thread owns initialization and cleanup. A stop request never joins
 * the caller from a signal handler or a worker.
 */
class AppContext {
public:

    // Deleted copy/move constructors and assignment operators
    AppContext(const AppContext&) = delete;
    AppContext& operator=(const AppContext&) = delete;
    AppContext(AppContext&&) = delete;
    AppContext& operator=(AppContext&&) = delete;

    /**
     * @brief Get the singleton instance of AppContext
     * @return AppContext& Reference to the singleton instance
     */
    static AppContext& inst();

    /**
     * @brief Set the argc and argv: init() reads the options from them, and
     *  a backtrace library needs argv[0]
     * @param argc Argument count
     * @param argv Argument char* array; init() documents the options it
     *  knows, and an argument it does not know fails run().
     * @return int32_t 0 on success, negative on error
     * @note Only settable while stopped; init() reads them under mConfigMutex.
     */
    int32_t setArgcArgv(int argc, char** argv);

    /**
     * @brief Set a callback invoked repeatedly in the run() blocking loop.
     * If not set, the loop defaults to a 100ms sleep per iteration.
     * @return int32_t 0 on success, negative on error
     * @note Only settable while stopped: run() keeps this callback for the whole run.
     * @warning The callback MUST NOT block: it runs on the run() thread, so every
     *          iteration it spends delays the response to stop() and to signals.
     */
    int32_t setLoopCallback(std::function<void()> cb);

    /**
     * @brief Run the application context. Blocks until stopped.
     * @return int32_t Return code, negative on error
     * @note A failed run() needs no stop(): it cleans up and returns to Stopped,
     *  so run() can be tried again.
     */
    int32_t run();

    /**
     * @brief Check if the application context is running
     * @return true if in Started state, false otherwise
     */
    bool getIsRunning() const;

    /**
     * @brief Request shutdown and wait until run() has finished tearing down.
     * @return 0 when complete, -EINPROGRESS on the run thread or a pool worker,
     *         -ETIMEDOUT if this run has not stopped in time.
     */
    int32_t stop();

    /// One shutdown budget for the whole deinit(), all pool drains included.
    static constexpr int kShutdownTimeoutS = 60;

private:

    AppContext();
    ~AppContext();

    // app vals: what init() creates and deinit() releases
    // (project specific part: one flag and one set of pools per module)

    // true once this run handed its pools to the module, so that deinit()
    // stops and takes back only what this run started
    bool mOwnsModule{false};
    // the socket whose name says "this application runs on this machine", see init()
    int mInstanceGuardFd{-1};

    // Worker pools handed to the modules: one set per run()/stop() cycle,
    // created by init(), destroyed by deinit() after every worker is joined.
    std::shared_ptr<ThreadPoolEnh> threadPoolForModule = nullptr;

private:

    // No mutex: the signal handler CAS-modifies the state, so it must stay
    // lock-free (see the static_assert in the .cpp).
    std::atomic<AppState> mInitRunState{AppState::Stopped};

    // Identifies the thread inside run(), so stop() can tell a self-call (from the
    // loop callback) from a call by another thread. Written by run(), read by stop().
    std::atomic<std::thread::id> mRunThreadId{};

    // Guards the pre-run configuration below. Not the lifecycle lock: the
    // signal handler must stay mutex-free.
    std::mutex mConfigMutex;
    int mArgc{0};
    std::vector<std::string> mArgv;
    std::atomic<uint64_t> mCompletedRuns{0};
    std::atomic<int32_t> mFailure{0};

    // invoked repeatedly in the run() blocking loop; nullptr = default 100ms sleep
    std::function<void()> mLoopCallback{nullptr};

    int32_t init();
    void deinit();    // also handles partial initialization

    void requestStop(int32_t error = 0);
    void setupSignalHandler();
    void restoreSignalHandler();
    friend void signalHandler(int signo);

    void setupTerminateHandle();
};
