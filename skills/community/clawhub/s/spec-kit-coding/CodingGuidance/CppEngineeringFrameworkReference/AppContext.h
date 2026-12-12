/** @file AppContext.h
 *  @brief Application lifecycle and configuration interface.
 */
#pragma once

#include <atomic>
#include <cstdint>
#include <cassert>
#include <functional>
#include <memory>
#include <mutex>
#include <thread>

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
 * @code
 * int main(int argc, char** argv) {
 *     if (AppContext::inst().setArgcArgv(argc, argv) < 0) return -1;
 *     return AppContext::inst().run() < 0 ? -1 : 0;
 * }
 * @endcode
 *
 * TEMPLATE (AppContext): project- and platform-independent. Reuse it by changing
 * only init(), deinit() and the members those two need (pools, worker threads).
 *  - Every public API may be called from any thread, in any order, at any time.
 *    run() and stop() can be raced and repeated, and each start or stop is
 *    complete and clean.
 *  - init() brings everything up and cleans up after itself when it fails: the
 *    caller never calls deinit() for a failed init().
 *  - deinit() takes everything down from any half-started state.
 *
 * @note The lifecycle is lock-free on purpose: the signal handler drives it and
 * must stay async-signal-safe, unlike the mutex-serialized modules it starts.
 */
class AppContext {
public:

    AppContext();
    ~AppContext();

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
     * @brief Set the arguments used by init() to read project options.
     * @param argc Argument count
     * @param argv Argument vector borrowed from the caller. Keep it valid while in use.
     * @return int32_t 0 on success, negative on error
     * @note Only settable while stopped; init() reads them under mConfigMutex.
     */
    int32_t setArgcArgv(int argc, char** argv);

    /**
     * @brief Set a callback invoked repeatedly in the run() blocking loop.
     * If not set, the loop defaults to a 100ms sleep per iteration.
     * @param cb Callback to invoke on the run thread, or an empty function for the idle loop.
     * @return int32_t 0 on success, negative on error
     * @note Only settable while stopped: run() snapshots it once at loop entry.
     * @pre The callback returns normally. An exception escapes run() before its cleanup labels.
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
     * @note Safe to call any number of times, from any thread, in any order
     *  against run(). Called from the run() thread itself (the loop callback) it
     *  only requests the stop and returns, because waiting there would deadlock.
     */
    void stop();

    /// Budget for every shutdown wait: stop()'s wait for Stopped and the SIGALRM
    /// watchdog. deinit() re-arms it after the configuration-check join, so join and
    /// drains each get this much; a signal's worst case is twice it.
    static constexpr int kShutdownTimeoutS = 60;

private:

    // app vals

    // Worker pools handed to the modules: one set per run()/stop() cycle,
    // created by init(), destroyed by deinit() after every worker is joined.
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleA = nullptr;
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleAFast = nullptr;
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleABlocking = nullptr;
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleB = nullptr;
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleCWork = nullptr;
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleCDispatch = nullptr;
    std::shared_ptr<ThreadPoolEnh> threadPoolForModuleCInput = nullptr;

    std::thread mCheckThread; ///< Joined before stopping the modules it uses.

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
    char** mArgv{nullptr};

    // invoked repeatedly in the run() blocking loop; nullptr = default 100ms sleep
    std::function<void()> mLoopCallback{nullptr};

    int32_t init();   // on failure it has already called deinit(), which may block
    void deinit();    // from any half-started state; may block: worker join, shutdown-mode wait, stops, pool drains

    void setupSignalHandler();
    friend void signalHandler(int signo);

    void setupTerminateHandle();
};
