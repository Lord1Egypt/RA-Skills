# 按使用面选择迁移

从[实际解析版到目标版](upgrade-dependencies.md)的变更中筛选应用用到的能力。先确定最旧受支持平台和仍在使用的客户端，再决定是否采用新 API。

- [Electron](electron.md) 关注 preload 和 IPC 权限、凭据后端、ASAR 与原生模块。用实际包调用消费方，验证旧数据可读。
- [Tauri](tauri.md) 关注插件双端配套、窗口权限、安装器语言及重启环境。
- 窗口、托盘、登录和更新行为按受影响的旧安装版复验。上游性能声明需在[同条件下复测](verification-performance.md)。
