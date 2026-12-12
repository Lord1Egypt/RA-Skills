/** @file Module.h
 *  @brief Business module lifecycle and worker pool interface.
 */
#pragma once

#include <atomic>
#include <cstdint>
#include <functional>
#include <memory>
#include <mutex>
#include <string>

class ThreadPoolEnh;

/**
 * @brief Lifecycle state observed by callbacks and public APIs.
 */
enum class ModuleState : int {
    Stopped,    ///< Not running (initial state)
    Starting,   ///< Starting (prevents concurrent re-entry)
    Started,    ///< Running and ready to work
    Stopping    ///< Stopping (prevents concurrent re-entry)
};

/**
 * @brief Nonblocking module with owner-supplied pools and paired startup and cleanup steps.
 *  run() initializes resources and starts background work before returning.
 *  run() and stop() hold the same mutex through their lifecycle transitions.
 *  The module's own init helpers come in pairs (initX()/deinitX(),
 *    runY()/unRunY()). A helper need not unwind itself when it fails: its
 *    partner tolerates a half-done or never-run start. run() undoes a failed
 *    start itself (the failed step's partner, then the earlier ones in reverse
 *    order), and stop() calls every partner in reverse order.
 */
class Module
  : public std::enable_shared_from_this<Module> {
public:

    Module();
    ~Module();

    // Deleted copy/move constructors and assignment operators
    Module(const Module&) = delete;
    Module& operator=(const Module&) = delete;
    Module(Module&&) = delete;
    Module& operator=(Module&&) = delete;

    /**
     * @brief Get the singleton instance
     * @return std::shared_ptr<Module> Shared pointer to the singleton instance
     */
    static std::shared_ptr<Module> getInstPtr();

    /**
     * @brief Set parameters for Module
     * Must set before run, and cannot set when running, if want to change, just stop it first then set, then run it again.
     * @param endpointName Nonempty input endpoint name.
     * @param servicePort Service port in the range 1 to 65535.
     * @return int32_t Return code (0 for success, neg for failed)
     */
    int32_t setParas(
        const std::string& endpointName,
        const int servicePort
    );

    /**
     * @brief Set the external ThreadPoolEnh{1} (one thread ThreadPoolEnh) instances to use.
     * @param workPool Worker for incoming work.
     * @param dispatchPool Worker for dispatch.
     * @param inputPool Worker for input.
     * @return int32_t 0 on success, negative on error
     * @note Only settable while stopped: the module then reads its copies
     *  without a lock, as they change only here and in clearThreadPoolInst().
     */
    int32_t setThreadPoolInst(
        std::shared_ptr<ThreadPoolEnh> workPool,
        std::shared_ptr<ThreadPoolEnh> dispatchPool,
        std::shared_ptr<ThreadPoolEnh> inputPool
    );

    /**
     * @brief Drop this module's copies of the thread pools (never destroys
     *  them: the owner holds its own references and shuts them down).
     * @return int32_t 0 on success, -ENOENT while running.
     * @note Call after stop() AND after the owner shut the pools down (every
     *  worker joined), and only while no other thread can be inside a public
     *  API: those read these members without a lock once past their
     *  getIsRunning() test. A later run() needs a new setThreadPoolInst().
     */
    int32_t clearThreadPoolInst();

    /**
     * @brief Initialize the module and start its background work.
     * @note Startup runs on the caller. Ongoing work runs on the supplied workers.
     * @return int32_t 0 on success, negative on error
     * @note Safe in any order against stop() from any thread (same lock);
     *  calling it while already running is a no-op returning 0.
     * @note A failed run() unwinds itself back to stopped, so just retry it.
     */
    int32_t run();

    /**
     * @brief Check if the Module is running
     * @return true if running, false otherwise
     */
    bool getIsRunning() const;

    /**
     * @brief Stop accepting work and clean up in reverse startup order.
     * @note The owner drains the worker pools after stop() returns.
     */
    void stop();

private:

    std::atomic<ModuleState> mRunState{ModuleState::Stopped};

    // Mutex for protecting vals of this class private members
    // for convenience, use a recursive mutex to avoid deadlock when a function calls another function that also locks the mutex
    std::recursive_mutex mMutex;

    /// Input may arrive during startup, before ordinary work is admitted.
    bool canAcceptInput() const;

    struct Event;
    void setEventCallback(std::function<void(const Event&)> callback);
    void dispatchEvent(const Event& event);
    int32_t publishEvent(const Event& event);

    int startInput();
    int startPeriodicWork();
    /// Install the subscription after input and periodic work are ready.
    void startSubscription();

    void stopSubscription();
    void stopPeriodicWork();
    void stopInput();
    /// Release any sessions that survived a partially completed input step.
    void clearInputSessions();

    // Handed in by the owner, one set per run(); see setThreadPoolInst() for
    // why lock-free reads are valid. A callback outside the joined workers keeps its own copy.
    std::shared_ptr<ThreadPoolEnh> mWorkPool = nullptr;
    std::shared_ptr<ThreadPoolEnh> mDispatchPool = nullptr;
    std::shared_ptr<ThreadPoolEnh> mInputPool = nullptr;
    std::string mEndpointName;
    int mServicePort{-1};
};
