# 分册 C：升级包格式（64 字节镜像头 + 输出）

写 MCU 侧解析代码、或者要自己实现打包工具时读这一册。

头是**定版格式**：字段顺序与字节序不能改，改了老包就解不开。

## 镜像头格式（64 字节，小端）

| 偏移 | 类型 | 字段 | 说明 |
|---|---|---|---|
| 0 | u32 | magic | `0x50555746`（小端存储即 ASCII "FWUP"） |
| 4 | u16 | header_ver | 头格式版本，当前 1 |
| 6 | u16 | hw_id | 硬件标识，防串板 |
| 8 | u32 | fw_ver | `major<<16 \| minor<<8 \| patch` |
| 12 | u32 | load_addr | 镜像加载地址 |
| 16 | u32 | image_size | 镜像字节数 |
| 20 | u32 | image_crc | 镜像 CRC32 |
| 24 | u32 | header_crc | 头自身 CRC32（计算时该字段置 0） |
| 28 | u32 | timestamp | 打包 UTC 时间戳 |
| 32 | u32 | flags | bit0=强制升级 bit1=允许降级 |
| 36 | u8[28] | reserved | 保留，全 0 |

注意：MCU 侧解析**不要用 `sizeof(ota_image_header_t)`** 做长度校验（结构体对齐会变），用 `OTA_HEADER_SIZE`（64）。

## 输出

审计 JSON：`summary{high,medium,low,total}` + `issues[]{rule_id,severity,line,title,description,suggestion}` + `notes[]{line,note}`（不计分的提示）+ `score`（100 起，高危-8/中危-4/低危-1）+ `signals`（文件级信号，便于二次开发）。`--dir` 模式额外含 `top5_files` 与整体 `score`；`--html` 时 JSON 中 `html_report` 指向报告文件（报告里"提示"单独一块，不混进问题表）。

打包 JSON：`package/package_size/image/image_size/load_addr/fw_version/hw_id/image_crc32`。
