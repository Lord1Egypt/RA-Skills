# Booking windows

Generated from the same rows that build https://chinaclever.com/attraction-booking on 2026-12-23.
Do not edit by hand: edit `site/build.py` and regenerate.

Read the `Opens` column as "the day and hour the site starts selling", not "the
last day you may book". Read `Closed` as closed days and entry cut-offs.

Prices are left out on purpose — they move without a notice, and a stale price
in an agent's answer is worse than no price.

`Checked` is the month the row was read from the page in `Source`. If a user
needs the current number, the source or the dated table at
https://chinaclever.com/attraction-booking is the only thing worth trusting; this file is a map
of where to look, not a replacement for it.

| Site | City | Book here | Opens | Closed | Passport | Checked | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Palace Museum (Forbidden City) | Beijing | 故宫博物院 mini program, or ticket.dpm.org.cn | 7 days, 20:00 | Mondays | Yes — choose passport | 2026-12 | https://ticket.dpm.org.cn/ |
| Tiananmen Square | Beijing | 天安门广场预约参观服务平台 (WeChat) | 1–7 days, 12:00 daily release | None | Yes | 2026-12 | https://tamgw.beijing.gov.cn/zhengwugongkai/tzgg/202609/t20260924_4880476.html |
| National Museum of China | Beijing | Official site or mini program | Within 7 days, 17:00 | Mondays | Yes — use the English booking page | 2026-12 | https://www.chnmuseum.cn/cg/cgyy/202511/t20251109_277547.shtml |
| Terracotta Army | Xi’an | bmy.com.cn or the two official WeChat accounts | Window not published; holiday batches at 10:00, 15:00, 20:00 | Open daily | Yes | 2026-12 | https://www.bmy.com.cn/ |
| Mogao Caves | Dunhuang | 莫高窟参观预约网 service account → “Ticket Booking” | Up to 30 days | Open daily | Yes — the Ticket Booking menu takes passports | 2026-12 | https://www.dunhuangcaves.org/info/1020/7498.htm |
| Shaanxi History Museum | Xi’an | Official WeChat account | 5 days, 17:00 | Mondays | Yes | 2026-12 | https://www.sxhm.com/guide |
| Xi’an City Wall | Xi’an | 西安城墙景区 WeChat mini program, or a gate ticket window | Up to 7 days; no fixed hour | Open daily; gates close 20:00–22:00 | Yes — an online booking must be swapped for a paper voucher at a window | 2026-12 | https://news.qq.com/rain/a/20260701A07X5N00 |
| Bell & Drum Towers | Xi’an | Gate ticket window, or the same mini program | Nothing to wait for — same-day sales | Open daily; winter entry stops 17:30 | Yes — passport at the window | 2026-12 | https://m.weibo.cn/detail/5364777116764176 |
| Shanghai Museum | Shanghai | Official site or WeChat | Up to 14 days, only on peak dates | Mondays | Yes | 2026-12 | https://www.shanghaimuseum.net/ |
| Potala Palace | Lhasa | 布达拉宫票务预订系统 mini program | About 10 days | Mondays since Sep 2026 | In practice booked by your Tibet agency | 2026-12 | https://wlt.xizang.gov.cn/xccx/lytg/202612/t20261211_572983.html |
| Chengdu Panda Base | Chengdu | Official WeChat or mini program; Trip.com and Meituan also authorised | 14 days | Open daily | Yes | 2026-12 | https://www.panda.org.cn/en/service/ticket/ |
| Jiuzhaigou | Sichuan | 九寨沟旅游官方平台 mini program, or 阿坝旅游网 | 7–14 days advised; no fixed window | Open daily, entry stops at 14:00 | Yes, since October 2026 | 2026-12 | https://www.jiuzhai.com/ |

If a user's question is "can I still get in today", the answer depends on the
entry cut-off, not on the closing time. If it is "can I decide later", the
answer depends on the day count. Neither answer is safe to give without the
page's checked date.
