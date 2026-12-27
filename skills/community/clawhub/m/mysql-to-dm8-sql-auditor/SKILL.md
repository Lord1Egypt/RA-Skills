---
name: mysql-to-dm8-sql-auditor
display_name: "MySQL迁达梦DM8语法审计"
display_name_en: "MySQL to Dameng DM8 SQL Migration Auditor"
version: 1.0.0
author: 山巅打盹的云朵
description: "当用户需要将MySQL的建表DDL、ALTER语句或业务Mapper SQL迁移至达梦DM8信创数据库，希望静态排查AUTO_INCREMENT、UNSIGNED、LIMIT逗号分页、反引号、保留字冲突与UTF8MB4字节膨胀并生成改写清单时使用。纯静态分析，不连接数据库。"
description_zh: "面向信创改造与数据库迁移工程师，离线静态扫描MySQL DDL与业务SQL，精准定位达梦DM8不兼容语法、保留字冲突、函数差异与字段字节膨胀风险，输出逐行改写建议。"
description_en: "Offline static DDL/SQL compatibility auditor for MySQL-to-Dameng DM8 migrations, detecting AUTO_INCREMENT, UNSIGNED, LIMIT syntax, reserved word conflicts, function diffs, and UTF8MB4 byte expansion."
examples_zh:
- "帮我扫描这段MySQL建表和分页查询SQL，列出迁移到达梦DM8必须修改的严重红线和具体改写语句。"
- "检查我这批Mapper SQL里有没有命中达梦DM8保留字（如COMMENT/LEVEL/DOMAIN）或GROUP_CONCAT/IFNULL函数不兼容问题。"
examples_en:
- "Audit these MySQL CREATE TABLE and LIMIT queries for Dameng DM8 compatibility issues and provide exact rewrite suggestions."
- "Check our SQL scripts for Dameng DM8 reserved keyword collisions and MySQL-only functions."
---

# 信创数据库迁移 MySQL 向达梦 DM8 DDL/SQL 方言兼容性扫描与改写清单器

适用于建表脚本、索引与触发器迁移评审、Mapper 分页及聚合改造、上线前静态风险复扫。Python 3.10+，仅标准库，离线运行。输入应预先脱敏，尤其是脚本代号、分页值与绑定名。

## 命令

从仓库根目录执行。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input bundle.json --format json --strict-exit
python -X utf8 scripts/engine.py --input schema.sql
```

必须在 `--demo` 与 `--input` 中二选一。默认输出中文 Markdown，JSON 写入 UTF-8 标准输出。正常生成报告返回 0。启用 `--strict-exit` 时，任何 CRITICAL 或自增冲突返回 2，仍输出完整报告。输入错误写入标准错误并返回 1。

## 输入契约

文件使用 UTF-8，可带 BOM。扩展名 .sql 读取为单个脚本，代号 sql。其余文件按 JSON 对象读取。单脚本可用 `{"sql":"SELECT 1"}`，多脚本示例如下。

```json
{
  "default_charset": "utf8mb4",
  "varchar_byte_budget": 1024,
  "scripts": [
    {"id":"ddl","sql":"CREATE TABLE t(id INT AUTO_INCREMENT PRIMARY KEY, note VARCHAR(256));"},
    {"id":"idx","sql":"CREATE INDEX idx_note ON t(note);"},
    {"id":"trg","sql":"CREATE TRIGGER tr BEFORE UPDATE ON t FOR EACH ROW SET NEW.note=IFNULL(NEW.note,'');"},
    {"id":"mapper","sql":"SELECT id FROM t ORDER BY id LIMIT #{start}, #{size};"}
  ]
}
```

- 根字段 sql 与 scripts 有且仅有一个。scripts 为非空数组，每项仅含 id 和 sql。id 必须唯一且完整匹配 Python 正则 `[\w.-]+`，允许 Unicode 字母和数字（含汉字）、下划线、英文句点和连字符。sql 为至少含一个非注释语句的字符串，禁用 NUL。拒绝重复键、未知字段及未闭合的引号或块注释。
- default_charset 可选，字符串，仅限 ASCII 字母、数字、下划线，默认 unknown。CREATE TABLE 和 ALTER TABLE 按列级、同语句表级、default_charset 的顺序取字符集，支持 CHARSET 和 CHARACTER SET。ALTER TABLE 的 ADD、MODIFY、CHANGE 按顶层逗号分隔，列级设置只作用于本列。表选项可用空格连续书写，如 `ROW_FORMAT=DYNAMIC DEFAULT CHARSET=utf8mb4`。仅在字符集为 utf8mb4 时估算 VARCHAR。
- varchar_byte_budget 可选，正整数，默认 1024 字节。该预算、规则、严重性与映射均为 **拟议 PENDING_POLICY_PARAM**，须按目标环境复核。

## JSON 输出契约

|路径|类型与含义|
|---|---|
|skill_id / version / policy|字符串，技能标识、版本和拟议政策标记|
|varchar_byte_budget / default_charset|整数与字符串，本次采用的预算和默认字符集|
|summary.overall_severity|最高级别，CRITICAL 优先于 WARN、INFO，无命中为 OK|
|summary.scripts / statements / affected_statements|整数，脚本数、非空语句数、至少命中一次的语句数|
|summary.affected_pct|百分数数值字符串，命中语句数除以总数乘 100，Decimal 按 ROUND_HALF_UP 保留两位|
|summary.review_items / conflicts|整数，复核项总数与其中自增冲突项数，按命中次数估算工作量，不折算工时或扣分|
|summary.counts|对象，CRITICAL、WARN、INFO 各级整数计数，含零值|
|findings|按输入及词法顺序排列的数组，未命中为空数组|
|findings[].script_id / statement / line / column|脚本代号字符串、脚本内语句序号、脚本内行号和行内字符列号，后三项为从 1 开始的整数|
|findings[].rule / severity / rewrite|规则代码、级别、拟议改写建议，均为字符串|

## 拟议规则与边界

|触发条件或规则|级别|建议与边界|
|---|---|---|
|AUTO_INCREMENT 列 / 表级起始值|CRITICAL / WARN|列评估 IDENTITY(1,1)，表级值用于核对起点|
|IDENTITY_CONFLICT|CRITICAL|同一 CREATE TABLE 中，列属性 AUTO_INCREMENT 和 IDENTITY 合计从第 2 个起各报一次。识别带括号的 IDENTITY 或常见数值列的 IDENTITY，排除同名列、约束引用、嵌套表达式和表级起始值|
|UNSIGNED / ZEROFILL|CRITICAL / WARN|扩宽并约束范围，展示层补零|
|ENGINE / CHARSET / COLLATE|INFO / WARN / WARN|检查建表、改表及数据库 DDL 选项，包括省略库名的 ALTER DATABASE 和 ALTER SCHEMA。字符集和排序规则也检查列属性。排除索引列名和查询投影。复核存储、编码、排序与唯一性|
|ON_UPDATE_TIMESTAMP|CRITICAL|ON UPDATE CURRENT_TIMESTAMP 转更新触发器|
|LIMIT_OFFSET|WARN|LIMIT offset,count 转 LIMIT count OFFSET offset，位置绑定同步交换，已有 OFFSET 形式不触发|
|BACKTICK / RESERVED_WORD|WARN / CRITICAL|反引号转双引号，COMMENT、LEVEL、DOMAIN、USER、TYPE 标识符候选逐项复核。覆盖 IF NOT EXISTS 后的表名、带模式前缀的表名、省略 INTO 的 INSERT 或 REPLACE 目标表、前缀索引列及赋值和条件中的 comment 列。两项可同时触发|
|GROUP_CONCAT / IFNULL|CRITICAL / WARN|评估 WM_CONCAT 或 LISTAGG，空值替换评估 NVL|
|ENUM / SET 类型|CRITICAL|字典、CHECK 或关联表|
|TINYINT_BOOLEAN|WARN|仅 TINYINT(1) 提示布尔映射，验证实际取值|
|UTF8MB4_LENGTH|INFO / WARN / CRITICAL|VARCHAR(n) 按 4n 字节上界与拟议预算比较，依次对应小于、等于、大于。长度仅接受最多 12 位十进制数字|
|ROUTINE|WARN|仅当 TRIGGER、PROCEDURE、FUNCTION 位于 CREATE 或 CREATE OR REPLACE 的对象类型位置时触发，需人工核验过程语义|

## 范围与局限

在表达式中，未加引号的零参数 `USER()` 按内置函数处理。`user(16)` 等前缀索引列仍触发 RESERVED_WORD。表、列、索引、分区和子分区的 COMMENT 注释选项，以及函数和存储过程头部的 `COMMENT '说明'` 均排除在保留字命中之外。索引列清单和注释之间可有 `USING BTREE` 等选项。

按分号切分，复合过程体请使用独立行的 DELIMITER 指令（如 DELIMITER $$，结束后 DELIMITER ;）。单引号和双引号字符串各保留为一个词元，供 `COMMENT 'note'` 和 `CHARSET='utf8mb4'` 等选项使用。字符串内部的关键字与分号不参与扫描或切分。单独的字符串字面量也计作一条非空语句。

保留反引号标识符和常规 Mapper 占位符（如 `#{start}`、`${size}`）。未在同一行闭合的 `#{` 按井号行注释处理。忽略井号行注释、后接空白的双横线注释及块注释，包括版本条件注释。仅含注释的脚本返回 1。制表符计一列，换行统一为 LF。

这是词法规则扫描。复杂嵌套、特殊 SQL 模式、带 DEFINER 的过程、动态 SQL、XML 模板、跨语句字符集变化、复杂分页表达式及非标准 DDL 可能漏报或误报。请提交展开后的 SQL。字节估算不代表实际行长或数据库上限。关键字清单须结合目标版本与兼容模式确认。

报告不执行或自动改写 SQL。验收仍须逐项比对对象、主外键和索引，验证过程与结果集等价、ORM Dialect、分页插件、JDBC 驱动和事务行为，并在同等负载下检查连接泄漏、获取超时与慢查询数量。
