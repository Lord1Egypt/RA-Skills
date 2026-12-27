# 依赖升级

2026-12-26 稳定版快照，供比较。每次升级重查 [npm](https://www.npmjs.com/package/electron)、[crates.io](https://crates.io/crates/tauri) 和发布说明，保留版本目标文件的主版本语义。

- [Electron](electron.md) 45.8.2，electron-builder 26.18.0，electron-updater 6.8.11。分别确认构建工具和旧客户端的兼容性。
- [Tauri](tauri.md) Rust 核心、tauri-cli 和 @tauri-apps/cli 为 2.13.1，@tauri-apps/api 为 2.13.0，tauri-build 为 2.8.1。按包核对，勿批量写成相同补丁号。

只读或锁版要求优先。可写时将已采用的[目标组件](version-targets.json)升级至目标线最新兼容稳定版，含必要的大版本迁移。全面维护核对全部直接依赖，局部任务另查受影响路径。按[采用清单](adopt-checklist.md)核实 ABI、插件配套和权限。

从实际锁和配置源追溯到上游 tag，查整个区间的迁移与公告。私服、fork、git/path 依赖分别确认来源。间接风险优先升级引入方，临时覆盖注明撤销条件。说明限流、缺锁和未达目标原因。

沿用工作区包管理器。Web/main 同步时记录所选 SHA 和桌面差异，在无现成依赖的检出环境冻结安装，再跑 lint、桌面构建和[受影响路径](verification-performance.md)。缺传递依赖先查锁文件合并。重跑审计并记录前后版本。
