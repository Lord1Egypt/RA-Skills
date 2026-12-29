#!/usr/bin/env python3
"""LinkedIn 账号管理 CLI（会员发帖，LinkedIn REST + UGC API）。

用法示例:
  python3 linkedin.py whoami
  python3 linkedin.py post --text "Hello LinkedIn" --dry-run
  python3 linkedin.py post --text "..." --image cover.png --visibility PUBLIC
  python3 linkedin.py upload-image --file cover.png
  python3 linkedin.py delete --urn urn:li:share:1234567890

只依赖 Python 标准库。配置全部来自环境变量：
  LINKEDIN_ACCESS_TOKEN / LINKEDIN_AUTHOR_URN / LINKEDIN_PROXY / LINKEDIN_VERSION
"""

import argparse
import json
import mimetypes
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_VERSION = "202606"
API = "https://api.linkedin.com"
MAX_COMMENTARY = 3000
IMAGE_RECIPE = "urn:li:digitalmediaRecipe:feedshare-image"


class LinkedInError(Exception):
    def __init__(self, status, body, hint=None):
        self.status = status
        self.body = body
        self.hint = hint
        super().__init__(f"HTTP {status}: {body}")


def _camel(name):
    head, *rest = name.split("_")
    return head + "".join(part[:1].upper() + part[1:] for part in rest)


def setting(name, default=None):
    return os.environ.get("LINKEDIN_" + name.upper()) or default


def token_source():
    return "env:LINKEDIN_ACCESS_TOKEN"


def read_token():
    token = os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit("缺少环境变量 LINKEDIN_ACCESS_TOKEN。请按 SKILL.md 获取 token 后 export。")
    return token


def author_urn():
    urn = setting("author_urn")
    if not urn:
        raise SystemExit(
            "缺少环境变量 LINKEDIN_AUTHOR_URN。请设置成 urn:li:person:xxxxxxxx 后重试。"
        )
    return urn


def version():
    return setting("version", DEFAULT_VERSION)


def proxy_url():
    return setting("proxy") or os.environ.get("HTTPS_PROXY") or ""


def build_opener():
    proxy = proxy_url()
    if proxy:
        handler = urllib.request.ProxyHandler({"http": proxy, "https": proxy})
        return urllib.request.build_opener(handler)
    return urllib.request.build_opener()


def http(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Bearer " + read_token())
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    try:
        with build_opener().open(req, timeout=60) as resp:
            raw = resp.read()
            parsed = None
            if raw:
                try:
                    parsed = json.loads(raw.decode("utf-8"))
                except Exception:
                    parsed = None
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, parsed, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = None
        message = ""
        if isinstance(parsed, dict):
            message = parsed.get("message") or parsed.get("error_description") or ""
        hint = None
        if exc.code == 401:
            hint = "Token 无效或已过期（linkedin token 有效期通常 60 天），请重新获取 access token。"
        elif exc.code == 403 and "permission" in message.lower():
            hint = (
                "该 token 缺少所需 scope。当前 token 支持「以本人身份发帖」(w_member_social)，"
                "但不支持读取资料/帖子/评论（需要 openid、profile、r_member_social 等）。"
            )
        elif exc.code == 426:
            hint = "LinkedIn-Version 已失效，设置 LINKEDIN_VERSION 为一个当前有效的版本号。"
        elif exc.code == 429:
            hint = "触发限流（会员发帖约 150 条/天），稍后再试。"
        raise LinkedInError(exc.code, message or raw.decode("utf-8", "replace")[:500], hint)
    except urllib.error.URLError as exc:
        proxy = proxy_url() or "(未设置代理)"
        raise SystemExit(
            f"网络请求失败: {exc.reason}\n当前代理: {proxy}\n"
            "LinkedIn API 可能受地区限制（451），可设置 LINKEDIN_PROXY=http://127.0.0.1:<port>"
        )


def rest_headers():
    return {"LinkedIn-Version": version(), "Content-Type": "application/json"}


def ugc_headers():
    return {"Content-Type": "application/json", "X-Restli-Protocol-Version": "2.0.0"}


def print_json(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def post_url(urn):
    return "https://www.linkedin.com/feed/update/" + urllib.parse.quote(urn, safe=":")


def get_text(args):
    text = args.text
    if args.text_file:
        text = pathlib.Path(args.text_file).expanduser().read_text(encoding="utf-8")
    if not text or not text.strip():
        raise SystemExit("帖子内容为空：用 --text 或 --text-file 提供文本")
    if len(text) > MAX_COMMENTARY:
        raise SystemExit(f"帖子超长：{len(text)} 字符，上限 {MAX_COMMENTARY}")
    if args.image and args.article:
        raise SystemExit("--image 和 --article 只能二选一")
    return text


def cmd_whoami(_args):
    urn = setting("author_urn")
    info = {
        "authorUrn": urn,
        "tokenSource": token_source(),
        "proxy": proxy_url() or None,
        "apiVersion": version(),
        "expectedCapabilities": {
            "createTextPost": "requires w_member_social",
            "createImagePost": "requires w_member_social",
            "deleteOwnPost": "requires w_member_social",
            "readProfile": "requires openid + profile (see live probes)",
            "readPosts": "not granted by w_member_social",
            "organizationPosting": "not supported by this skill",
        },
        "capabilitiesNote": (
            "expectedCapabilities 只是文档说明，不是对当前 token 的验证。"
            "只有 probes 是本次实时请求结果。"
        ),
    }
    probes = {}
    for label, path in (("userinfo", "/v2/userinfo"), ("me", "/v2/me")):
        try:
            status, _headers, body, _raw = http("GET", API + path)
            probe = {"status": status, "ok": True}
            if isinstance(body, dict):
                probe["id"] = body.get("sub") or body.get("id")
            probes[label] = probe
        except LinkedInError as exc:
            probes[label] = {"status": exc.status, "ok": False, "message": exc.body}
    info["probes"] = probes
    info["note"] = (
        "probes 是本次实时请求结果；其余能力取决于你在 LinkedIn 应用中申请并被授予的 scope，不能仅凭此输出断定。"
    )
    print_json(info)
    return 0


def initialize_image(file_path):
    path = pathlib.Path(file_path).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"图片不存在: {path}")
    mime = mimetypes.guess_type(path.name)[0] or ""
    if mime not in ("image/jpeg", "image/png", "image/gif"):
        raise SystemExit(f"不支持的图片类型: {mime or '未知'}（仅支持 jpeg/png/gif）")
    payload = json.dumps(
        {
            "registerUploadRequest": {
                "recipes": [IMAGE_RECIPE],
                "owner": author_urn(),
                "serviceRelationships": [
                    {"relationshipType": "OWNER", "identifier": "urn:li:userGeneratedContent"}
                ],
            }
        }
    ).encode()
    _status, _headers, body, _raw = http(
        "POST", API + "/v2/assets?action=registerUpload", ugc_headers(), payload
    )
    value = (body or {}).get("value") or {}
    asset = value.get("asset")
    upload_url = (
        (value.get("uploadMechanism") or {})
        .get("com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {})
        .get("uploadUrl")
    )
    if not asset or not upload_url:
        raise SystemExit(f"registerUpload 响应异常: {body}")
    data = path.read_bytes()
    req = urllib.request.Request(upload_url, data=data, method="PUT")
    req.add_header("Content-Type", mime)
    try:
        with build_opener().open(req, timeout=120) as resp:
            if resp.status not in (200, 201, 204):
                raise SystemExit(f"图片上传失败: HTTP {resp.status}")
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"图片上传失败: HTTP {exc.code} {exc.read()[:300]!r}")
    return asset, path, mime


def cmd_upload_image(args):
    asset, path, mime = initialize_image(args.file)
    print_json({"ok": True, "assetUrn": asset, "file": str(path), "mime": mime})
    return 0


def build_rest_payload(args, text):
    payload = {
        "author": author_urn(),
        "commentary": text,
        "visibility": args.visibility,
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": bool(args.disable_reshare),
    }
    if args.article:
        payload["content"] = {
            "article": {
                "source": args.article,
                "title": args.article_title or args.article,
                "description": args.article_description or "",
            }
        }
    return payload


def build_ugc_payload(args, text, asset):
    media = {"status": "READY", "media": asset}
    if args.image_alt:
        media["description"] = {"text": args.image_alt}
    return {
        "author": author_urn(),
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": text},
                "shareMediaCategory": "IMAGE",
                "media": [media],
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": args.visibility},
        "isReshareDisabledByAuthor": bool(args.disable_reshare),
    }


def build_ugc_text_payload(args, text):
    return {
        "author": author_urn(),
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": text},
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": args.visibility},
        "isReshareDisabledByAuthor": bool(args.disable_reshare),
    }


def cmd_post(args):
    text = get_text(args)
    if args.dry_run or not args.yes:
        if args.image:
            payload = build_ugc_payload(args, text, "urn:li:digitalmediaAsset:<uploaded>")
            target = API + "/v2/ugcPosts"
        else:
            payload = build_rest_payload(args, text)
            target = API + "/rest/posts"
        print_json(
            {
                "dryRun": True,
                "sent": False,
                "url": target,
                "payload": payload,
                "note": "仅预览，未发送。确认内容后用 --yes（不要加 --dry-run）正式发布。",
            }
        )
        return 0 if args.dry_run else 2

    if args.image:
        asset, _path, _mime = initialize_image(args.image)
        payload = build_ugc_payload(args, text, asset)
        status, headers, body, _raw = http(
            "POST", API + "/v2/ugcPosts", ugc_headers(), json.dumps(payload).encode("utf-8")
        )
    else:
        payload = build_rest_payload(args, text)
        try:
            status, headers, body, _raw = http(
                "POST", API + "/rest/posts", rest_headers(), json.dumps(payload).encode("utf-8")
            )
        except LinkedInError as exc:
            # 本 token 的 w_member_social 只对 legacy UGC API 生效；/rest/posts 可能返回 401/403
            if exc.status in (401, 403) and not args.article:
                payload = build_ugc_text_payload(args, text)
                status, headers, body, _raw = http(
                    "POST", API + "/v2/ugcPosts", ugc_headers(),
                    json.dumps(payload).encode("utf-8"),
                )
            else:
                raise

    urn = headers.get("x-restli-id") or headers.get("x-linkedin-id") or headers.get("location")
    ok = status in (200, 201)
    print_json(
        {
            "ok": ok,
            "status": status,
            "postUrn": urn,
            "postUrl": post_url(urn) if urn else None,
            "response": body if body else None,
        }
    )
    return 0 if ok else 1


def cmd_delete(args):
    if not args.yes:
        print_json(
            {
                "ok": False,
                "dryRun": True,
                "action": "delete",
                "urn": args.urn,
                "note": "删除是对外、不可撤销的操作。确认这就是要删除的帖子 URN 后，重新运行并加 --yes。",
            }
        )
        return 2
    quoted = urllib.parse.quote(args.urn, safe="")
    attempts = [
        ("DELETE", f"{API}/rest/posts/{quoted}", rest_headers()),
        ("DELETE", f"{API}/v2/ugcPosts/{quoted}", ugc_headers()),
    ]
    last_error = None
    for method, url, headers in attempts:
        try:
            status, _headers, _body, _raw = http(method, url, headers, None)
            if status in (200, 202, 204):
                print_json({"ok": True, "status": status, "deleted": args.urn})
                return 0
        except LinkedInError as exc:
            last_error = exc
    if last_error:
        print_json(
            {
                "ok": False,
                "status": last_error.status,
                "error": last_error.body,
                "hint": last_error.hint
                or "只能删除自己有权限的帖子；确认 URN 完整（含 urn:li:share: 前缀）。",
            }
        )
        return 1
    print_json({"ok": False, "error": "删除失败"})
    return 1


def cmd_resolve_author(_args):
    """通过官方 OpenID Connect userinfo 接口解析本人 person URN。"""
    _status, _headers, body, _raw = http("GET", API + "/v2/userinfo", None, None)
    member_id = (body or {}).get("sub") if isinstance(body, dict) else None
    if not member_id:
        raise SystemExit(
            "无法从 /v2/userinfo 读取 member id：请在 LinkedIn 应用的 Products 中"
            "申请 'Sign In with LinkedIn using OpenID Connect'，重新授权后用新 token 再试，"
            "或手动设置 LINKEDIN_AUTHOR_URN=urn:li:person:...。"
        )
    person = "urn:li:person:" + str(member_id)
    print_json(
        {
            "memberId": str(member_id),
            "authorUrn": person,
            "next": f'export LINKEDIN_AUTHOR_URN="{person}"',
        }
    )
    return 0


def cmd_scopes(_args):
    print_json(
        {
            "note": (
                "LinkedIn 不为 member token 提供 scope 查询接口；下面只是文档要求，"
                "不是对当前 token 的验证结果。whoami 的 probes 只实时检查 /v2/userinfo 和 /v2/me。"
            ),
            "documentedScopeNeeds": {
                "postAsMember": "w_member_social",
                "imageUpload": "w_member_social",
                "readProfile": "openid + profile",
                "readPosts": "r_member_social (not supported by this skill)",
                "organizationPosting": "w_organization_social (not supported)",
            },
            "tokenLength": len(read_token()),
        }
    )
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="LinkedIn 账号管理（会员发帖）")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("whoami", help="显示账号/权限/代理配置")
    p.set_defaults(func=cmd_whoami)

    p = sub.add_parser("post", help="发布文本/图片/文章帖子")
    p.add_argument("--text", default="", help="帖子正文（≤3000 字符）")
    p.add_argument("--text-file", help="从文件读取正文")
    p.add_argument("--image", help="随帖上传的本地图片（jpeg/png/gif）")
    p.add_argument("--image-alt", help="图片 alt 文本")
    p.add_argument("--article", help="分享链接 URL")
    p.add_argument("--article-title")
    p.add_argument("--article-description")
    p.add_argument("--visibility", choices=["PUBLIC", "CONNECTIONS"], default="PUBLIC")
    p.add_argument("--disable-reshare", action="store_true", help="禁止他人转发")
    p.add_argument("--dry-run", action="store_true", help="只打印请求体，不发送")
    p.add_argument("--yes", action="store_true", help="确认发布（没有该参数时只预览，不发送）")
    p.set_defaults(func=cmd_post)

    p = sub.add_parser("upload-image", help="仅上传图片，返回 asset URN")
    p.add_argument("--file", required=True)
    p.set_defaults(func=cmd_upload_image)

    p = sub.add_parser("delete", help="按 URN 删除自己的帖子（必须加 --yes）")
    p.add_argument("--urn", required=True)
    p.add_argument("--yes", action="store_true", help="确认删除（没有该参数时只显示目标，不执行）")
    p.set_defaults(func=cmd_delete)

    p = sub.add_parser("resolve-author", help="通过官方 userinfo 接口解析本人 person URN（需要 openid profile）")
    p.set_defaults(func=cmd_resolve_author)

    p = sub.add_parser("scopes", help="显示已探测的权限")
    p.set_defaults(func=cmd_scopes)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except LinkedInError as exc:
        print_json({"ok": False, "status": exc.status, "error": exc.body, "hint": exc.hint})
        return 1


if __name__ == "__main__":
    sys.exit(main())
