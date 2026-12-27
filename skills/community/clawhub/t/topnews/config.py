import os

# dotenv 为可选依赖：缺失时降级为不加载 .env，不影响核心简报生成
try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(_path=None):
        return False

# 从技能目录加载 .env，避免受调用方工作目录影响
SKILL_ROOT = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(SKILL_ROOT, ".env"))

REPORT_TIME = os.getenv("REPORT_TIME", "06:30")

# 自选股监控池（westock 代码格式：sh/sz/bj/hk + 数字，逗号分隔）
# 示例：WATCHLIST=sh600519,sz300750,hk00700
WATCHLIST = [c.strip() for c in os.getenv("WATCHLIST", "").split(",") if c.strip()]

# 免费微结构源（westock CLI，腾讯自选股数据）：涨跌分布/板块榜/龙虎榜/自选股监控
WESTOCK_ENABLED = os.getenv("WESTOCK_ENABLED", "1").strip().lower() in ("1", "true", "yes", "on")

REQUEST_TIMEOUT = 15
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://finance.sina.com.cn",
}

SINA_HQ_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://finance.sina.com.cn",
    "Accept": "*/*",
}
