# 本地表格提取

执行 `python3 scripts/extract_spreadsheet.py /绝对路径/data.xlsx`，CSV 同理。脚本输出平台所需的 `document` JSON；仅支持 10 MB 内的 XLSX 与 UTF-8 CSV、最多 2000 个非空行和 120000 字符。

提取脚本输出的是 `document` 的值。把它放入单文档请求的 `document`，或按文件顺序加入对比请求的 `documents` 数组。每份至少 20 字符，每段最多 20000 字符，位置最长 200 字符，对比总量最多 180000 字符。超限时说明范围并先协商拆分，不截断内容或自动多次收费。临时文件应仅对当前用户可读，用完清理。
