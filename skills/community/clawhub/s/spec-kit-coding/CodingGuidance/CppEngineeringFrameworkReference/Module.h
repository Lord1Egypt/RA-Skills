#pragma once

#include <atomic>
#include <cstdint>
#include <memory>
#include <mutex>
#include <string>

#include "ToolBox/Timer/Timer.h"
#include "ToolBox/ThreadPool/ThreadPoolEnh.h"

/**
 * @brief The ModuleState enum defines the lifecycle states of the Module.
 */
enum class ModuleState : int {
    Stopped,    ///< Not running (initial state)
    Starting,   ///< Starting (prevents concurrent re-entry)
    Started,    ///< Running and ready to work
    Stopping    ///< Stopping (prevents concurrent re-entry)
};

/**
 * @brief What the module reports about itself, see Module::getInfo().
 */
struct ModuleInfo {
    uint64_t updateCount{0}; ///< runs of the periodic handle since run()
    int32_t workValue{0};    ///< the value last accepted by setWorkValue()
};

/**
 * @brief TEMPLATE (Module): the shape every business module of an application
 * has. One class per module, each with its own state enum, settings and pools.
 * Singleton pattern, use "Module::getInstPtr()" to get the instance
 *
 * The module's data lives on its one worker thread: the periodic handle fills
 * it there, and the public API posts its reads and writes to the same thread
 * and waits for the result. A task that already runs on that worker reads the
 * members directly: through the public API it would wait for itself.
 * mMutex only guards the settings and the pool pointer.
 *
 * @note Module template: configure while stopped, then run() and stop().
 *       The owner drains callers and joins the pools before clearThreadPoolInst().
 *       Pair each startup step with cleanup that tolerates partial initialization.
 *       Undo completed and partially started steps in reverse order.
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

    /// the name when the owner has none to give
    static constexpr const char* kNameDefault = "module";

    // Period of the info update handle, in ms. Min is also the period at which
    // the pool drives the timer.
    static constexpr uint32_t kInfoUpdatePeriodMsMin     = 100;
    static constexpr uint32_t kInfoUpdatePeriodMsDefault = 1000;

    /// how long run() waits for its resource before it gives up
    static constexpr int64_t kResourceWaitMs = 10000;

    /**
     * @brief Set parameters for Module
     * Must set before run, and cannot set when running, if want to change, just stop it first then set, then run it again.
     * @param name Name of this module, for its logs. Must not be empty.
     * @param infoUpdatePeriodMs Period of the info update handle, at least kInfoUpdatePeriodMsMin
     * @return int32_t Return code (0 for success, neg for failed)
     */
    int32_t setParas(const std::string& name, uint32_t infoUpdatePeriodMs);

    /**
     * @brief Set the external ThreadPoolEnh{1} (one thread ThreadPoolEnh) instance to use.
     * @param threadPool A shared pointer to the external ThreadPoolEnh{1} instance. Must not be null.
     * @warning Do not resize the pool while Module is running.
     * @return int32_t 0 on success, negative on error
     * @note Only settable while stopped: the module then reads its copy
     *  without a lock, as it changes only here and in clearThreadPoolInst().
     * @note A module that needs more than one pool takes them all in this one
     *  call, one parameter each, and says what each is for (for example one
     *  for a control loop that must never wait behind a slow command).
     */
    int32_t setThreadPoolInst(std::shared_ptr<ThreadPoolEnh> threadPool);

    /**
     * @brief Drop this module's copy of the thread pool (never destroys it:
     *  the owner holds its own reference and shuts it down).
     * @return int32_t 0 on success, -EBUSY while running.
     * @note Call after stop() AND after the owner shut the pool down (its
     *  workers joined), and only while no other thread can be inside a public
     *  API: those read this member without a lock once past their
     *  getIsRunning() test. A later run() needs a new setThreadPoolInst().
     */
    int32_t clearThreadPoolInst();

    /**
     * @brief Run the Module
     * @note Returns once the Module is running in background. It blocks only
     *  while it waits for its resource, see cancelRun().
     * @return int32_t 0 on success, negative on error, -ECANCELED after cancelRun()
     * @note Safe in any order against stop() from any thread (same lock);
     *  calling it while already running is a no-op returning 0.
     * @note A failed run() unwinds itself back to stopped, so just retry it.
     */
    int32_t run();

    /**
     * @brief Ask a run() in progress to give up.
     * @note Non-blocking and callable from any thread while run() waits for its
     *  resource. That run() unwinds itself and returns -ECANCELED. A no-op
     *  unless a run() is in progress; a request that lands between two of its
     *  steps is seen at the next one, so an owner in a hurry repeats it until
     *  run() returns.
     * @note Only a module whose run() waits for something outside the process
     *  (a device, a peer) has this call. One that starts at once leaves it out.
     */
    void cancelRun();

    /**
     * @brief Check if the Module is running
     * @return true if running, false otherwise
     */
    bool getIsRunning() const;

    /**
     * @brief Stop the Module.
     * @note Owner calls serialize with run() and repeated stop() calls are safe.
     *       The owner waits for cleanup. A worker never waits on a concurrent
     *       teardown that may need the same worker to finish.
     */
    void stop();

    // ---- business API: every call but the lifecycle ones tests getIsRunning() first ----

    /**
     * @brief Get the module's information
     * @return ModuleInfo What the periodic handle last filled in; empty while not running
     * @note A getter only returns: it computes nothing and asks no device. The
     *  periodic handle keeps the information current.
     */
    ModuleInfo getInfo();

    /**
     * @brief Set the work value: an example of a feature, which has its own call
     * @param value Not negative
     * @return int32_t 0 on success, -EINVAL for a bad value, -ENOENT while not
     *  running, -EAGAIN when the pool refused the task
     * @note Not for a task of this module's own pool: it waits for a task that
     *  would be queued behind the caller.
     */
    int32_t setWorkValue(int32_t value);

private:

    std::mutex mLifecycleMutex; // serializes run/stop, including pool drains
    std::atomic<ModuleState> mRunState{ModuleState::Stopped};
    /// Set by cancelRun() for the run() in progress, which clears it on entry.
    std::atomic_bool mCancelRun{false};
    std::recursive_mutex mMutex;

    // External provided Thread pool inst
    // to prevent deadlock: a pool created inside the module would have to be
    // destructed by the module, possibly from that pool's own thread
    std::shared_ptr<ThreadPoolEnh> mExThreadPool = nullptr;

    // Timers
    const std::string mInfoUpdateHandleTimerName;
    std::shared_ptr<Timer> mInfoUpdateHandleTimer = nullptr;
    int mThreadPoolInfoUpdateHandleTimerHandleTaskId{-1}; // Periodic task ID of ThreadPoolEnh for mInfoUpdateHandleTimer timer handling

    // each startup step with its undo, which tolerates a step that never ran
    // or stopped halfway
    int32_t initResources();
    void deinitResources();
    int32_t runInfoUpdateHandle();
    void unRunInfoUpdateHandle();

    /// whether the resource run() waits for is there (replace with the real test)
    bool getIsResourceReady() const;

    // read and written on the pool's worker only
    ModuleInfo mInfo;
    int32_t mWorkValue{0};

    // settings, see setParas()
    std::string mName;
    uint32_t mInfoUpdatePeriodMs{0};
};
