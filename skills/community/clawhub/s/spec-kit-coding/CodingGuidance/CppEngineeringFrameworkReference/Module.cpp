#include "Module.h"

#include <cassert>
#include <cerrno>
#include <chrono>
#include <thread>

#include "ToolBox/Log.h"

Module::Module()
  : mRunState(ModuleState::Stopped),
    mInfoUpdateHandleTimerName("Module-Info-Update-Handle")
{
    DEBUG_LOGI_SYS("Module constructor");
    DEBUG_LOGI_SYS("Module constructor finished");
}

Module::~Module()
{
    DEBUG_LOGI_SYS("Module destructor");
    stop();
    DEBUG_LOGI_SYS("Module destructor finished");
}

std::shared_ptr<Module> Module::getInstPtr() {
    // Never destroyed: the singletons call into each other while shutting
    // down, and static destruction order would let one touch a destroyed peer.
    // Shutdown is driven from outside; process exit reclaims this.
    static std::shared_ptr<Module>* instance = new std::shared_ptr<Module>(std::make_shared<Module>());
    return *instance;
}

int32_t Module::setParas(const std::string& name, uint32_t infoUpdatePeriodMs)
{
    if(name.empty() || infoUpdatePeriodMs < kInfoUpdatePeriodMsMin) {
        DEBUG_LOGE("Invalid paras");
        return -EINVAL;
    }

    // take the lock before testing the state, otherwise a run() starting right
    // after the test would pick up half-written settings
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if(mRunState.load() != ModuleState::Stopped) {
        DEBUG_LOGE("Module is not stopped, cannot set paras");
        return -EBUSY;
    }

    mName = name;
    mInfoUpdatePeriodMs = infoUpdatePeriodMs;

    return 0;
}

int32_t Module::setThreadPoolInst(std::shared_ptr<ThreadPoolEnh> threadPool)
{
    if(!threadPool) {
        DEBUG_LOGE("Invalid thread pool instance");
        return -EINVAL;
    }
    // A stopped pool has zero workers. Refuse it here, where the owner can act on it.
    if (threadPool->getThreadCount() != 1) {
        DEBUG_LOGE("Module needs one active worker");
        return -EINVAL;
    }

    // see setParas() for why the lock comes before the state test
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if(mRunState.load() != ModuleState::Stopped) {
        DEBUG_LOGE("Module is not stopped, cannot change the thread pool");
        return -EBUSY;
    }

    mExThreadPool = threadPool;
    return 0;
}

int32_t Module::clearThreadPoolInst()
{
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if(mRunState.load() != ModuleState::Stopped) {
        DEBUG_LOGE("Module is not stopped, cannot clear the thread pool");
        return -EBUSY;
    }

    mExThreadPool = nullptr;
    return 0;
}

int32_t Module::run()
{
    std::lock_guard<std::mutex> lifecycleLock(mLifecycleMutex);
    std::lock_guard<std::recursive_mutex> lock(mMutex);

    if (mRunState.load() == ModuleState::Started) {
        DEBUG_LOGW("already running, skipping run");
        return 0; // idempotent
    }

    // Null until setThreadPoolInst(), and again after clearThreadPoolInst().
    // Checked (not assert()ed) because asserts compile away under NDEBUG.
    if (weak_from_this().expired()) return -EINVAL; // the handles need a shared_ptr owner
    if (!mExThreadPool) {
        DEBUG_LOGE_SYS("thread pool not set, call setThreadPoolInst() before run()");
        return -ENOENT;
    }
    if (mExThreadPool->getThreadCount() != 1) return -EINVAL;
    if (mName.empty()) {
        DEBUG_LOGE_SYS("paras not set, call setParas() before run()");
        return -ENOENT;
    }

    // in this order: a cancelRun() from here on is for this run
    mCancelRun.store(false);
    mRunState.store(ModuleState::Starting);

    // One line per startup step, one label per undo, in reverse order: a step
    // that fails jumps to its own undo, which also covers a step left halfway.
    int32_t ret = -EIO;
    try {
        if ((ret = initResources()) != 0) goto Exit_Resources;
        if ((ret = runInfoUpdateHandle()) != 0) goto Exit_InfoUpdate;
    } catch (...) {
        DEBUG_LOGE_SYS("Module initialization threw");
        ret = -EIO;
        goto Exit_InfoUpdate;
    }

    mRunState.store(ModuleState::Started);
    return 0;

Exit_InfoUpdate:
    unRunInfoUpdateHandle();
Exit_Resources:
    deinitResources();
    mRunState.store(ModuleState::Stopped);
    return ret;
}

void Module::cancelRun()
{
    // no lock: run() holds the lifecycle lock for as long as it waits
    if (mRunState.load() == ModuleState::Starting) {
        mCancelRun.store(true);
    }
}

bool Module::getIsRunning() const
{
    return (mRunState.load() == ModuleState::Started);
}

void Module::stop()
{
    // An owner in stop() can be waiting for this worker to return.
    std::unique_lock<std::mutex> lifecycleLock(mLifecycleMutex, std::try_to_lock);
    if (!lifecycleLock) {
        if (ThreadPoolEnh::onWorkerThread()) return;
        lifecycleLock.lock();
    }

    // 1. no new work: the state closes the public API, then the producers stop
    {
        std::lock_guard<std::recursive_mutex> lock(mMutex);
        if (mRunState.load() != ModuleState::Started) return;
        mRunState.store(ModuleState::Stopping);
        unRunInfoUpdateHandle();
    }
    // 2. wait for the work already accepted, outside mMutex: the last queued
    //    task may itself call a public API
    if (!mExThreadPool->isCurrentWorker()) {
        for (;;) {
            auto drained = THREAD_POOL_FUNC_FUTURE((*mExThreadPool), [] {});
            if (drained.valid()) {
                drained.wait();
                break;
            }
            if (mExThreadPool->isStopped()) {
                mExThreadPool->shutdown();
                break;
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(2));
        }
    }
    // 3. release what the tasks used, now that none is left
    {
        std::lock_guard<std::recursive_mutex> lock(mMutex);
        deinitResources();
    }
    mRunState.store(ModuleState::Stopped);
}

ModuleInfo Module::getInfo()
{
    if(!getIsRunning()) {
        DEBUG_LOGE("Module not running");
        return {};
    }

    std::unique_lock<std::recursive_mutex> lock(mMutex);
    if (!getIsRunning() || !mExThreadPool) return {};
    const auto pool = mExThreadPool;
    std::weak_ptr<Module> selfWeakPtr = shared_from_this();
    lock.unlock();
    auto result = THREAD_POOL_FUNC_FUTURE((*pool),
        [selfWeakPtr]() {
            auto self = selfWeakPtr.lock();
            if(!self || !self->getIsRunning()) {
                return ModuleInfo{};
            }

            return self->mInfo;
        }
    );
    if (!result.valid()) return {};
    return result.get();
}

int32_t Module::setWorkValue(int32_t value)
{
    if(!getIsRunning()) {
        DEBUG_LOGE("Module not running");
        return -ENOENT;
    }
    if(value < 0) {
        DEBUG_LOGE("Invalid work value: %d", value);
        return -EINVAL;
    }

    std::unique_lock<std::recursive_mutex> lock(mMutex);
    if (!getIsRunning() || !mExThreadPool) return -ENOENT;
    const auto pool = mExThreadPool;
    std::weak_ptr<Module> selfWeakPtr = shared_from_this();
    lock.unlock();
    auto result = THREAD_POOL_FUNC_FUTURE((*pool),
        [selfWeakPtr, value]() -> int32_t {
            auto self = selfWeakPtr.lock();
            if(!self || !self->getIsRunning()) {
                return -ENOENT;
            }

            self->mWorkValue = value;
            return 0;
        }
    );
    // the queue refused the task: tell the caller, who decides whether to retry
    if (!result.valid()) return -EAGAIN;
    return result.get();
}

// internal functions

bool Module::getIsResourceReady() const
{
    // user codes: for example "the device answers", "the peer is connected"
    return true;
}

int32_t Module::initResources()
{
    DEBUG_LOGI_SYS("init resources of %s", mName.c_str());

    // user codes: open what the module works with

    // A wait for something outside the process goes in slices, so that
    // cancelRun() ends it within one slice instead of after the whole wait.
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(kResourceWaitMs);
    while (!getIsResourceReady()) {
        if (mCancelRun.load()) {
            DEBUG_LOGW("run of %s cancelled while waiting for its resource", mName.c_str());
            return -ECANCELED;
        }
        if (std::chrono::steady_clock::now() >= deadline) {
            DEBUG_LOGE_SYS("resource of %s not ready in %lld ms", mName.c_str(), static_cast<long long>(kResourceWaitMs));
            return -ETIMEDOUT;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    }

    mInfo = ModuleInfo{};
    mWorkValue = 0;
    return 0;
}

void Module::deinitResources()
{
    DEBUG_LOGI_SYS("deinit resources of %s", mName.c_str());

    // user codes: close what initResources() opened, whether or not it got that far
}

int32_t Module::runInfoUpdateHandle()
{
    DEBUG_LOGI_SYS("init info update handle");

    // Create a timer to update the info periodically

    mInfoUpdateHandleTimer = std::make_shared<Timer>();
    assert(mInfoUpdateHandleTimer);

    std::weak_ptr<Module> selfWeakPtr = shared_from_this();

    int32_t ret = mInfoUpdateHandleTimer->createTimerCb(mInfoUpdateHandleTimerName,
        [selfWeakPtr]() {
            auto self = selfWeakPtr.lock();
            if(!self || !self->getIsRunning()) {
                return;
            }

            // user codes: the one place where "mInfo" is filled. Read the
            // sources here, so that getInfo() has nothing to do but return it.
            ++self->mInfo.updateCount;
            self->mInfo.workValue = self->mWorkValue;
        }, mInfoUpdatePeriodMs, -1, false); // repeat indefinitely

    if (ret < 0) {
        DEBUG_LOGE_SYS("Failed to create info update handle timer: %d", ret);
        return -1;
    }

    mThreadPoolInfoUpdateHandleTimerHandleTaskId = THREAD_POOL_PERIODIC_FUNC_DETACH((*mExThreadPool),
        kInfoUpdatePeriodMsMin, // the shortest period the timer can have
        // strong reference, not a member read: removePeriodicTask() does not
        // wait for an execution in flight, so the reset() would race this line
        [selfWeakPtr, timer = mInfoUpdateHandleTimer]() {
            auto self = selfWeakPtr.lock();
            if(!self) { // no check isRunning
                return;
            }

            timer->timerHandle();
        }
    );
    if(mThreadPoolInfoUpdateHandleTimerHandleTaskId <= 0) {
        DEBUG_LOGE_SYS("Failed to start info update handle timer task");
        return -1;
    }

    return 0;
}

void Module::unRunInfoUpdateHandle()
{
    DEBUG_LOGI_SYS("shutdown info update handle");

    // clear the id unconditionally: task ids restart at 1 in every pool, so a
    // stale id left here would remove an unrelated task from the next pool
    if (mThreadPoolInfoUpdateHandleTimerHandleTaskId > 0 && mExThreadPool) {
        bool ret = THREAD_POOL_PERIODIC_REMOVE((*mExThreadPool),
            mThreadPoolInfoUpdateHandleTimerHandleTaskId);
        if(!ret) {
            DEBUG_LOGE_SYS("Failed to remove info update handle task");
        }
    }
    mThreadPoolInfoUpdateHandleTimerHandleTaskId = -1;

    // safe even against an execution still in flight: that task holds its own
    // strong reference to the timer, so this only drops ours
    mInfoUpdateHandleTimer.reset();
}
