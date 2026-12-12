/** @file Module.cpp
 *  @brief Module startup, rollback on failure and shutdown.
 *  @note Supply the project-specific input, periodic work and event operations when adapting it.
 */
#include "Module.h"

#include <cerrno>
#include <exception>

#include "ToolBox/Log.h"
#include "ToolBox/ThreadPool/ThreadPoolEnh.h"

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

Module::Module()
  : mRunState(ModuleState::Stopped)
{
    DEBUG_LOGI_SYS("Module constructor");
    DEBUG_LOGI_SYS("Module constructor finished");
}

Module::~Module()
{
    DEBUG_LOGI_SYS("Module destructor");
    // A destructor is noexcept, so anything stop() lets out would be an
    // immediate std::terminate rather than a shutdown.
    try {
        stop();
    } catch (const std::exception& e) {
        DEBUG_LOGE_SYS("Module stop() threw during destruction: %s", e.what());
    } catch (...) {
        DEBUG_LOGE_SYS("Module stop() threw during destruction");
    }
    DEBUG_LOGI_SYS("Module destructor finished");
}

std::shared_ptr<Module> Module::getInstPtr() {
    // Never destroyed: the singletons call into each other while shutting
    // down, and static destruction order would let one touch a destroyed peer.
    // Shutdown is driven from outside; process exit reclaims this.
    static std::shared_ptr<Module>* instance = new std::shared_ptr<Module>(std::make_shared<Module>());
    return *instance;
}

int32_t Module::setParas(
    const std::string& endpointName,
    const int servicePort
)
{
    if(endpointName.empty()) {
        DEBUG_LOGE("Invalid endpoint name");
        return -ENOENT;
    }
    if(servicePort <= 0 || servicePort > 65535) {
        DEBUG_LOGE("Invalid service port: %d", servicePort);
        return -ENOENT;
    }

    // take the lifecycle lock before testing the state, otherwise a run()
    // starting right after the test would pick up half-swapped parameters
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if(mRunState.load() != ModuleState::Stopped) {
        DEBUG_LOGE("Module is not stopped, cannot set parameters");
        return -ENOENT;
    }

    mEndpointName = endpointName;
    mServicePort = servicePort;

    return 0;
}

int32_t Module::setThreadPoolInst(
    std::shared_ptr<ThreadPoolEnh> workPool,
    std::shared_ptr<ThreadPoolEnh> dispatchPool,
    std::shared_ptr<ThreadPoolEnh> inputPool
)
{
    if(!workPool || !dispatchPool || !inputPool) {
        DEBUG_LOGE("Invalid thread pool instance");
        return -ENOENT;
    }
    // A stopped pool refuses every submission, and run() would only find out
    // at its first blocking call: refuse it where the owner can act on it
    if(   workPool->isStopped()
       || dispatchPool->isStopped()
       || inputPool->isStopped()) {
        DEBUG_LOGE("a stopped thread pool cannot be handed over");
        return -EINVAL;
    }

    // the lock comes before the state test
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if(mRunState.load() != ModuleState::Stopped) {
        DEBUG_LOGE("Module is not stopped, cannot change the thread pools");
        return -ENOENT;
    }

    mWorkPool = workPool;
    mDispatchPool = dispatchPool;
    mInputPool = inputPool;
    return 0;
}

int32_t Module::clearThreadPoolInst()
{
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if(mRunState.load() != ModuleState::Stopped) {
        DEBUG_LOGE("Module is not stopped, cannot clear the thread pools");
        return -ENOENT;
    }

    mWorkPool    = nullptr;
    mDispatchPool = nullptr;
    mInputPool      = nullptr;
    return 0;
}

int32_t Module::run()
{
    // run() and stop() hold mMutex end to end, so any mix of them from any
    // thread queues instead of racing; mRunState only publishes the phase.
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if (mRunState.load() == ModuleState::Started) {
        DEBUG_LOGW("already running, skipping run");
        return 0; // idempotent
    }
    // Starting/Stopping can never be seen here: they only exist while some
    // thread is inside run()/stop() holding mMutex, and we hold it now.

    // Checked (not assert()ed) because asserts compile away under NDEBUG.
    if (!mWorkPool || !mDispatchPool || !mInputPool) {
        DEBUG_LOGE_SYS("thread pools not set, call setThreadPoolInst() before run()");
        return -ENOENT;
    }
    if (mEndpointName.empty() || mServicePort <= 0) {
        DEBUG_LOGE_SYS("paras not set, call setParas() before run()");
        return -ENOENT;
    }

    mRunState.store(ModuleState::Starting);

    DEBUG_LOGI_SYS("begin init and run...");

    // Failure ladder: each label undoes the steps above it, so run() can just
    // be retried. The catch turns a refused pool call (THREAD_POOL_EXEC_GET
    // throws) into the same unwind instead of terminating the node.
    int ret = -1;
    try {
        if ((ret = startInput()) != 0) {
            goto Exit_Input;
        }
        if ((ret = startPeriodicWork()) != 0) {
            goto Exit_Periodic;
        }
        startSubscription();
    } catch (const std::exception& e) {
        DEBUG_LOGE_SYS("run failed: %s", e.what());
        ret = -EIO;
        goto Exit_Subscription;
    } catch (...) {
        DEBUG_LOGE_SYS("run failed");
        ret = -EIO;
        goto Exit_Subscription;
    }

    mRunState.store(ModuleState::Started);

    // all init done
    DEBUG_LOGI_SYS("init and run done");

    return 0;

Exit_Subscription:
    quietly("stopSubscription()", [this]{ stopSubscription(); });
Exit_Periodic:
    quietly("stopPeriodicWork()", [this]{ stopPeriodicWork(); });
Exit_Input:
    quietly("stopInput()", [this]{ stopInput(); });
    // unconditional: a throw above skips the tail clear in
    // stopInput(), and a Starting-time client must not outlive run()
    clearInputSessions();
    mRunState.store(ModuleState::Stopped);
    return ret;
}

bool Module::getIsRunning() const
{
    return (mRunState.load() == ModuleState::Started);
}

/// The input source can deliver its first event while run() still holds the lifecycle lock.
bool Module::canAcceptInput() const
{
    const auto state = mRunState.load();
    return (state == ModuleState::Started) || (state == ModuleState::Starting);
}

void Module::stop()
{
    // Same lock as run(), so a racing start-up finishes first and is then torn
    // down. stop() only returns once the module really is stopped.
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if (mRunState.load() != ModuleState::Started) {
        // already stopped, or a failed run() already unwound itself
        return;
    }

    // publish it before tearing anything down: every input / timer callback
    // bails out on getIsRunning() == false, so this stops new work from starting
    mRunState.store(ModuleState::Stopping);

    DEBUG_LOGI_SYS("begin stop and deinit...");

    // best effort, step by step: continue releasing resources after a failed step
    quietly("stopSubscription()", [this]{ stopSubscription(); });
    quietly("stopPeriodicWork()", [this]{ stopPeriodicWork(); });
    quietly("stopInput()", [this]{ stopInput(); });

    // unconditional: a throw above skips the tail clear in
    // stopInput(), and no input session may survive stop()
    clearInputSessions();

    // NOT reset here: in-flight callbacks dereference the pool ptrs without
    // mMutex (see the member comments in the header)

    mRunState.store(ModuleState::Stopped);

    DEBUG_LOGI_SYS("stop and deinit finished");
}

int32_t Module::publishEvent(const Event& event)
{
    if(!getIsRunning()) {
        DEBUG_LOGE("Module not running");
        return -ENOENT;
    }
    dispatchEvent(event);
    return 0;
}

void Module::startSubscription()
{
    std::weak_ptr<Module> selfWeakPtr = shared_from_this();
    setEventCallback(
        [selfWeakPtr](const Event& event) {
            auto self = selfWeakPtr.lock();
            if(!self) {
                return;
            }
            (void)self->publishEvent(event);
        }
    );
}

void Module::stopSubscription()
{
    // An event copied out just before this may still arrive; publishEvent()
    // then refuses it on the Stopping state.
    setEventCallback(nullptr);
}
