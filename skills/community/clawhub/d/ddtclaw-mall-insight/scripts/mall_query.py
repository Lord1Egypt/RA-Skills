#!/usr/bin/env python3
"""按名称找商场，并把一家商场的完整数据包存成文件。只用 Python 标准库。"""
import argparse
import json
import os
import sys

import ddt_client as ddt


def search(args):
    body = ddt.Client(ddt.api_key()).get("malls/search", q=args.name, city=args.city)
    return json.dumps(body, ensure_ascii=False)


def bundle(args):
    ddt.new_file(args.output)
    if not os.path.isdir(os.path.dirname(os.path.abspath(args.output))):
        raise ddt.InputError(f"文件夹不存在：{args.output}。请先建好再试。")
    body = ddt.Client(ddt.api_key()).get("malls/bundle", mall_id=args.mall_id, radius_m=args.radius)
    with os.fdopen(os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8") as handle:
        json.dump(body, handle, ensure_ascii=False)
    return json.dumps({
        "ok": True, "file": os.path.realpath(args.output), "request_id": body.get("request_id"),
        "charged_points": body.get("charged_points"), "modules": list(body["data"]),
        "coverage": body["data"].get("coverage"),
    }, ensure_ascii=False)


def build_parser():
    parser = argparse.ArgumentParser(description="商场数据查询")
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("search", help="按名称找商场，不扣 Credit")
    find.add_argument("--name", required=True)
    find.add_argument("--city", default="")
    find.set_defaults(action=search)
    get = commands.add_parser("bundle", help="取一家商场的完整数据包，成功一次扣 10 Credit")
    get.add_argument("--mall-id", required=True)
    get.add_argument("--radius", type=int, choices=(500, 1000, 2000, 3000), default=1000)
    get.add_argument("--output", required=True, help="新文件名；已有文件不会覆盖")
    get.set_defaults(action=bundle)
    return parser


def main(argv=None):
    return ddt.run(build_parser(), argv, lambda args: args.action(args))


if __name__ == "__main__":
    sys.exit(main())
