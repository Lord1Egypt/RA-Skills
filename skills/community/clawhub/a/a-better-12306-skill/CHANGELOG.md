# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/).

## [1.0.1] - 2026-11-30

### Security

- Added `scripts/check_release.py` to fail on credential-like content or runtime artifacts before CI/release.
- Added `scripts/install-local.sh` so the live skill is a copy of HEAD, not a symlink into the dev checkout.
- Hardened `.gitignore` / `.clawhubignore` for QR images, cookies, credentials, temp and release-note files.
- Documented where cookies, caches, config and QR codes are stored (all outside the repository).

## [1.0.0] - 2026-11-30

### Added

- Unified `scripts/rail.py` CLI for 12306:
  - `search` with every seat column: 商务 / 特等 / 优选一等 / 一等 / 二等 / 高卧 / 动卧 / 软卧 / 硬卧 / 软座 / 硬座 / 无座.
  - Train-model flags from `dw_flag`: 复兴号, 智能动车组, 静音车厢, 温馨动卧, 动感号, 支持选铺, 老年优惠.
  - City-level queries that expand to all stations in a city and show the actual boarding/alighting station.
  - Filters for train type, seat availability, model, departure/arrival window, and maximum duration.
  - Text, Markdown, and JSON output; optional price lines.
  - `route` stop lists by train code only (no from/to needed).
  - `stations` lookup for city, station name, pinyin, short pinyin, or telecode.
  - `setup` / `setup --update` / `doctor` for optional backends.
- Delegated booking flows (login, QR login, passengers, book, transfer, waitlist, orders, payment) through an installed workbuddyskills backend.
- Reference docs: upstream comparison, 12306 field map, `dw_flag` and price-string decoding.
- GitHub Actions CI and tag-based dual release to GitHub Releases and ClawHub.

### Notes

- Native `search` / `stations` / `route` require only Python 3 and `requests`.
- Booking commands are optional and require the workbuddyskills backend.
- This project is not affiliated with China Railway.
