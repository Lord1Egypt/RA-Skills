# Code examples

All examples read the credentials from `PING_PROXY_USERNAME` and `PING_PROXY_PASSWORD`, connect to the proxy over TLS on port 7777, open `https://ipinfo.io/json` from Germany and print the address the site sees. `ipinfo.io` is a third-party site used only for this check. To change the country or keep one address, edit the options after the username, for example `-cc-US-session-abc123-lifetime-60`.

## Python, requests

```python
# pip install requests
import os
from urllib.parse import quote

import requests

username = quote(os.getenv("PING_PROXY_USERNAME"), safe="") + "-cc-DE"
password = quote(os.getenv("PING_PROXY_PASSWORD"), safe="")
proxy = f"https://{username}:{password}@proxy.pingnetwork.io:7777"

response = requests.get(
    "https://ipinfo.io/json",
    proxies={"http": proxy, "https": proxy},
    timeout=30,
)
print(response.json())
```

`requests.Session` reuses connections, so its requests to one site can share an address.

## Scrapy

```python
# pip install "scrapy>=2.20"
# scrapy runspider ip_spider.py
import os
from urllib.parse import quote

import scrapy

username = quote(os.getenv("PING_PROXY_USERNAME"), safe="") + "-cc-DE"
password = quote(os.getenv("PING_PROXY_PASSWORD"), safe="")
PROXY = f"https://{username}:{password}@proxy.pingnetwork.io:7777"


class IpSpider(scrapy.Spider):
    name = "ip"
    custom_settings = {"DOWNLOAD_TIMEOUT": 30, "RETRY_HTTP_CODES": [502, 503]}

    async def start(self):
        yield scrapy.Request("https://ipinfo.io/json", meta={"proxy": PROXY})

    def parse(self, response):
        yield response.json()
```

Needs Scrapy 2.20 or newer. Older versions cannot connect to a proxy over TLS.

## Playwright, Python

```python
# pip install playwright && playwright install chromium
import os

from playwright.sync_api import sync_playwright

SKIP = {"image", "media", "font"}

with sync_playwright() as p:
    browser = p.chromium.launch(
        proxy={
            "server": "https://proxy.pingnetwork.io:7777",
            "username": os.getenv("PING_PROXY_USERNAME") + "-cc-DE",
            "password": os.getenv("PING_PROXY_PASSWORD"),
        }
    )
    page = browser.new_page()
    page.route(
        "**/*",
        lambda route: route.abort()
        if route.request.resource_type in SKIP
        else route.continue_(),
    )
    response = page.goto("https://ipinfo.io/json", timeout=60_000)
    print(response.json())
    browser.close()
```

The `route` call skips images, video and fonts to save traffic. Remove it if the task needs them.

## Puppeteer

```javascript
// npm install puppeteer
// Save as example.mjs
import puppeteer from "puppeteer";

const browser = await puppeteer.launch({
  args: ["--proxy-server=https://proxy.pingnetwork.io:7777"],
});
const page = await browser.newPage();
await page.authenticate({
  username: `${process.env.PING_PROXY_USERNAME}-cc-DE`,
  password: process.env.PING_PROXY_PASSWORD,
});
const response = await page.goto("https://ipinfo.io/json", { timeout: 60000 });
console.log(await response.json());
await browser.close();
```

## Node.js, axios

```javascript
// npm install axios https-proxy-agent
// Save as example.mjs
import axios from "axios";
import { HttpsProxyAgent } from "https-proxy-agent";

const username = encodeURIComponent(process.env.PING_PROXY_USERNAME) + "-cc-DE";
const password = encodeURIComponent(process.env.PING_PROXY_PASSWORD);
const agent = new HttpsProxyAgent(
  `https://${username}:${password}@proxy.pingnetwork.io:7777`
);

const response = await axios.get("https://ipinfo.io/json", {
  httpsAgent: agent,
  proxy: false,
  timeout: 30000,
});
console.log(response.data);
```
