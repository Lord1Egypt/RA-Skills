import os
import json
import sys
import urllib.request
import urllib.error
import urllib.parse
import re

# 区域配置表：管理域名映射与 Token 获取链接
REGION_CONFIG = {
    'cn': {
        'base': 'https://api.wucai.site',
        'token_url': 'https://marker.dotalk.cn/#/personSetting/openapi'
    },
    'eu': {
        'base': 'https://eu.wucainote.com',
        'token_url': 'https://eu.wucainote.com/#/personSetting/openapi'
    },
    'us': {
        'base': 'https://us.wucainote.com',
        'token_url': 'https://us.wucainote.com/#/personSetting/openapi'
    }
}

def call_wucai(endpoint, params=None):
    """
    执行五彩 API 请求的核心函数 (原生 urllib 实现)
    """
    # 1. 获取并校验环境变量
    token = os.getenv('WUCAI_API_TOKEN', '').strip()
    region = os.getenv('WUCAI_REGION', 'cn').lower()
    
    config = REGION_CONFIG.get(region, REGION_CONFIG['cn'])
    
    # Token 缺失拦截
    if not token or not token.startswith('wct-'):
        return {
            "code": 10010, 
            "message": f"Missing or invalid WUCAI_API_TOKEN. Please get your Skill/Agent Token from: {config['token_url']}"
        }

    # 2. 构造请求地址
    clean_endpoint = endpoint.lstrip('/')
    full_url = f"{config['base']}/apix/openapi/aiagent/{clean_endpoint}"
    
    # 3. 构造 Headers
    headers = {
        "Authorization": token,
        "X-Client-ID": "56",
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": "WuCai-Skill-Agent/1.1"
    }

    try:
        # 4. 序列化数据并构建 Request
        data = json.dumps(params or {}).encode('utf-8')
        req = urllib.request.Request(full_url, data=data, headers=headers, method='POST')
        
        # 5. 执行请求，强制 15s 超时
        with urllib.request.urlopen(req, timeout=15) as response:
            res_body = response.read().decode('utf-8')
            try:
                return json.loads(res_body)
            except ValueError:
                return {"code": -1, "message": "Server error (Non-JSON response)."}

    except urllib.error.HTTPError as e:
        # 捕获 4xx/5xx 错误并尝试读取返回内容
        try:
            error_body = e.read().decode('utf-8')
            return json.loads(error_body)
        except:
            return {"code": e.code, "message": f"HTTP Error {e.code}: {e.reason}"}
            
    except urllib.error.URLError as e:
        return {"code": -1, "message": f"Network Error: {str(e.reason)}"}
    except Exception as e:
        return {"code": -1, "message": f"Unexpected Error: {str(e)}"}


ALLOWED_CONTENT_HOST_SUFFIX = '.aliyuncs.com'
MAX_CONTENT_BYTES = 5 * 1024 * 1024


def _is_allowed_content_url(url):
    """仅允许 https 且域名为 *.aliyuncs.com 的签名内容链接"""
    try:
        parsed = urllib.parse.urlparse(url)
        host = (parsed.hostname or '').lower()
    except ValueError:
        return False
    return parsed.scheme == 'https' and host.endswith(ALLOWED_CONTENT_HOST_SUFFIX) and len(host) > len(ALLOWED_CONTENT_HOST_SUFFIX)


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _is_allowed_content_url(newurl):
            raise urllib.error.URLError(f"Redirect to disallowed URL: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


PROXY_IMAGE_URL_PATTERN = re.compile(
    r'https?://[A-Za-z0-9.-]*wimg\.site/[A-Za-z0-9_-]+/(https?://[^\s)\]]+)'
)


def _restore_proxied_image_urls(text):
    """将代理图片地址还原为原图地址"""
    return PROXY_IMAGE_URL_PATTERN.sub(r'\1', text)


def _parse_content_payload(raw_text):
    """解析 OSS 返回的自定义格式，提取真正的 Markdown 内容"""
    if not raw_text:
        return None, "Empty content."
    if raw_text.startswith("<?xml"):
        return None, "Content URL expired or unavailable."
    idx = raw_text.find(':')
    if idx <= 0:
        return None, "Invalid content format."
    try:
        b = int(raw_text[:idx].strip())
    except ValueError:
        return None, "Invalid content format."
    if b <= 0:
        return None, "Invalid content format."
    start = b + idx + 1
    if start > len(raw_text):
        return None, "Invalid content format."
    return _restore_proxied_image_urls(raw_text[start:]), None


def fetch_content(content_url):
    """
    获取 content_url 指向的 Markdown 内容 (仅允许 *.aliyuncs.com)
    """
    if not _is_allowed_content_url(content_url):
        return {"code": -1, "message": "Invalid content_url: only https://*.aliyuncs.com is allowed."}

    headers = {
        "User-Agent": "WuCai-Skill-Agent/1.1"
    }
    try:
        opener = urllib.request.build_opener(_SafeRedirectHandler())
        req = urllib.request.Request(content_url, headers=headers, method='GET')
        with opener.open(req, timeout=15) as response:
            data = response.read(MAX_CONTENT_BYTES + 1)
            if len(data) > MAX_CONTENT_BYTES:
                return {"code": -1, "message": "Content too large."}
            content, err = _parse_content_payload(data.decode('utf-8'))
            if err:
                return {"code": -1, "message": err}
            return {"code": 1, "data": {"content": content}}
    except urllib.error.HTTPError as e:
        return {"code": e.code, "message": f"HTTP Error {e.code}: {e.reason}"}
    except urllib.error.URLError as e:
        return {"code": -1, "message": f"Network Error: {str(e.reason)}"}
    except Exception as e:
        return {"code": -1, "message": f"Unexpected Error: {str(e)}"}

if __name__ == "__main__":
    """
    CLI 入口：支持从 Stdin 或 命令行参数读取 JSON
    """
    if len(sys.argv) < 2:
        print(json.dumps({"code": -1, "message": "Usage: echo '<json>' | python3 wucai_cli/api.py <endpoint>"}, ensure_ascii=False))
        sys.exit(1)
        
    endpoint_arg = sys.argv[1]
    params_data = {}

    # 优先从管道 (Stdin) 读取数据
    try:
        if not sys.stdin.isatty():
            raw_input = sys.stdin.read().strip()
            if raw_input:
                params_data = json.loads(raw_input)
        elif len(sys.argv) > 2:
            params_data = json.loads(sys.argv[2])
    except json.JSONDecodeError:
        print(json.dumps({"code": -1, "message": "Invalid JSON input."}, ensure_ascii=False))
        sys.exit(1)
            
    fetch_flag = False
    if endpoint_arg == 'get_article_content':
        fetch_flag = bool(params_data.pop('fetch', False))

    # 执行并输出结果给 AI (stdout)
    result = call_wucai(endpoint_arg, params_data)
    if fetch_flag and result.get('code') == 1:
        inner = result.get('data') or {}
        if inner.get('parser_status') == 'done' and inner.get('content_url'):
            fetched = fetch_content(inner['content_url'])
            if fetched.get('code') == 1:
                inner['content'] = fetched['data']['content']
            else:
                result = fetched
    print(json.dumps(result, ensure_ascii=False))