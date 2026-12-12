# mcporter-railway-query

An OpenClaw skill for querying Chinese railway tickets via 12306 using mcporter CLI.

## Overview

This skill provides tools to search for train tickets, check train schedules, query seat availability, and plan rail travel between Chinese cities. It supports filtering by date, time range, train type, and sorting results. Train prefixes follow the **2026 version of the Train Numbering Rules** (X/G/T/K/D/C/S/Z/N/V/Y). See `references/train-numbering.md` for details.

## Project Structure

mcporter-railway-query/
├── scripts/              # Shell helper scripts (incl. query-station-exact.sh for exact-station queries)
├── references/           # Station codes, query examples, 2026 train numbering rules
├── README.md
├── README_zh.md
├── SKILL.md
├── SECURITY.md
└── LICENSE

## Prerequisites

1. Install mcporter CLI: `npm install -g mcporter`
2. Configure 12306 MCP server in `~/.mcporter/mcporter.json`
    ```
      {
        "mcpServers": {
           "12306": {
              "type": "sse",
               "url": "http://127.0.0.1:8080/sse",
              "name": "12306 高铁动车查询",
              "description": "查询铁路余票，支持出发站、到达站、日期、车次类型过滤。默认返回全部字头车次（2026版车次编排规则）。",
              "enabled": true
            }
        }
     }
    ```
3. Ensure MCP server is running

## Installation

This is an OpenClaw skill. Install using:

```bash
openclaw skills install mcporter-railway-query.skill
```

## Usage

The skill provides several helper scripts:

### Query afternoon trains (12:00-18:00, all train types)
```bash
./scripts/query-afternoon.sh 2026-02-18 SHH KYH
```

### Query all-day trains (all train types)
```bash
./scripts/query-tickets.sh 2026-02-18 AOH HZH
```

### Get station codes
```bash
./scripts/get-station-code.sh "上海虹桥"
```

### Exact-station query (required for county-level / multi-station cities)
```bash
# 江阴→上海: returns only trains actually departing 江阴 station
./scripts/query-station-exact.sh 江阴 上海 2026-12-11
```

### Direct mcporter commands
```bash
mcporter call 12306.get-tickets \
  date="2026-02-18" \
  fromStation="AOH" \
  toStation="HZH" \
  trainFilterFlags="GD" \
  earliestStartTime=12 \
  latestStartTime=18 \
  sortFlag="startTime" \
  --config ~/.mcporter/mcporter.json
```

## Features

- Query train tickets with departure time filtering
- Support for all train types under the 2026 numbering rules (X/G/T/K/D/C/S/Z/N/V/Y)
- Seat availability checking (商务座, 一等座, 二等座, etc.)
- Station code lookup
- Comprehensive station code reference table
- 2026 train numbering reference with prefix meanings, number ranges, and old→new mappings

## Common Station Codes

| Station | Code | Notes |
|---------|------|-------|
| 上海 | SHH | Shanghai Station |
| 上海虹桥 | AOH | Shanghai Hongqiao Station |
| 杭州东 | HGH | Hangzhou East Station |
| 江阴 | KYH | Jiangyin Station |

See `references/station-codes.md` for the complete list.

## License

MIT

## Security & Compliance

This project is a read-only OpenClaw skill that invokes `mcporter` CLI as its sole external dependency:

- Does NOT collect user data
- Does NOT store credentials
- Does NOT perform ticket booking
- Does NOT bypass 12306 authentication
- Does NOT execute arbitrary system commands (only `mcporter` with user-controlled parameters)
- Does NOT write to local file system
- Does NOT open network listeners
- Does NOT include obfuscated or encrypted code

All queries are executed through official 12306 MCP interfaces configured by the user.

This repository contains only helper scripts and configuration examples.