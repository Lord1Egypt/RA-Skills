"""循古 OpenClaw 查询客户端。以标准输入接收 JSON，默认输出完整排盘。"""
import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


ROUTES = {
    'bazi': '/api/agent/bazi',
    'liuyao': '/api/agent/liuyao',
    'daliuren': '/api/agent/daliuren',
    'ziwei': '/api/agent/ziwei',
    'qimen': '/api/agent/qimen',
    'locations': '/api/locations/search',
}


def query(action, params):
    if not isinstance(params, dict):
        raise ValueError('参数须为 JSON 对象')
    url = 'https://www.xungufa.com' + ROUTES[action]
    headers = {'Accept': 'application/json'}
    if action != 'locations':
        token = os.environ.get('XUNGU_API_TOKEN')
        if token:
            headers['Authorization'] = 'Bearer ' + token
        elif action != 'bazi':
            raise ValueError('请在 OpenClaw 中配置 XUNGU_API_TOKEN，密钥可在 https://www.xungufa.com/apikey/ 创建。')
    body = None
    if action == 'locations':
        if params:
            url += '?' + urlencode(params)
    else:
        headers['Content-Type'] = 'application/json'
        body = json.dumps(params).encode()
    req = Request(url, data=body, headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=30) as resp:
        return json.load(resp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=ROUTES)
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--chart', action='store_true', help='完整 Markdown 盘面（默认）')
    output.add_argument('--plain', action='store_true', help='等宽文本盘面')
    output.add_argument('--json', action='store_true', help='原始 JSON')
    parser.add_argument('--course', choices=('shi','ri','yue'), help='大六壬时课、日课或月课')
    args = parser.parse_args()
    if args.course and args.action != 'daliuren':
        parser.error('--course 仅适用于大六壬')
    try:
        params = json.load(sys.stdin)
        data = query(args.action, params)
        if args.json or args.action == 'locations':
            print(json.dumps(data, ensure_ascii=False))
            return
        from formatters import bazi, daliuren, liuyao, qimen, ziwei
        if args.action == 'daliuren':
            chart = daliuren.render(data, args.plain, args.course or 'shi')
        elif args.action in ('qimen', 'ziwei'):
            formatter = qimen if args.action == 'qimen' else ziwei
            chart = formatter.render(data, args.plain, params)
        else:
            formatter = bazi if args.action == 'bazi' else liuyao
            chart = formatter.render(data, args.plain)
        print(chart)
    except (KeyError, IndexError, TypeError, AttributeError):
        sys.exit('接口返回的盘面数据不完整，请核对接口版本。')
    except HTTPError as exc:
        try:
            error = json.load(exc)
        except ValueError:
            error = {}
        sys.exit(f"HTTP {exc.code} {error.get('message') or error.get('error') or exc.reason}")
    except (ValueError, URLError, TimeoutError) as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    main()
