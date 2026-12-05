#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
book-extract-batch · COS 上传脚本（自包含，零跨 skill 依赖）
固化 ima-mcp-cos-upload 全部签名坑：
  - now = int(time.time()); expire=600（用当前真实时间，不用 API 返回的 start/expired）
  - http_uri = "/" + quote(cos_key, safe='/')  （cos_key 无前导/，签名须补）
  - 参与签名 header 含 content-type + host + x-cos-security-token（按字母序）
  - HttpString 尾随 \n；各 header 值 quote(v, safe='')
  - 网络：前台 curl --noproxy '*' -X PUT，HTTPS 直连

用法（由主会话/子代理调用，不从本文件手写 token）：
  python3 upload_cos.py <cred.json> <md_path> [media_id]
  cred.json 字段：{"SecretId":..,"SecretKey":..,"Token":..,"cos_key":..,"bucket_name":..,"host":..}
  （cos_key 无前导/；host 优先级：显式 host > bucket_name 动态拼 > DEFAULT_HOST）
  注意：create_media 返回的 bucket_name 现多为 ima-media-prod-1258344701，
        不要再写死旧的 ima-share-kb-1258344701（桶名不匹配 → COS 403）。
"""
import sys, json, hmac, hashlib, time, urllib.parse, subprocess

DEFAULT_HOST = "ima-share-kb-1258344701.cos.ap-shanghai.myqcloud.com"


def build_cos_auth(secret_id, secret_key, token, method, cos_key, content_type, host):
    method = method.lower()
    http_uri = "/" + urllib.parse.quote(cos_key, safe='/')  # 坑C: cos_key 无前导/，签名必须补；坑B: 保留 '/'
    headers = {
        "content-type": content_type,
        "host": host,
        "x-cos-security-token": token,
    }
    http_headers = "&".join(  # 坑B: value safe=''
        f"{k}={urllib.parse.quote(v, safe='')}" for k, v in sorted(headers.items())
    )
    now = int(time.time()); expire = 600
    key_time = f"{now};{now + expire}"
    sign_key = hmac.new(secret_key.encode(), key_time.encode(), hashlib.sha1).hexdigest()
    http_string = f"{method}\n{http_uri}\n\n{http_headers}\n"  # 坑A: 尾随 \n
    string_to_sign = f"sha1\n{key_time}\n{hashlib.sha1(http_string.encode()).hexdigest()}\n"
    signature = hmac.new(sign_key.encode(), string_to_sign.encode(), hashlib.sha1).hexdigest()
    header_list = ";".join(sorted(headers.keys()))
    auth = (f"q-sign-algorithm=sha1&q-ak={secret_id}&q-sign-time={key_time}"
            f"&q-key-time={key_time}&q-header-list={header_list}"
            f"&q-url-param-list=&q-signature={signature}")
    return auth, headers


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        # 无参数/求助：打印引导并优雅退出（沙箱与首次运行友好，2026-12-02）
        print("两种说明：")
        print("  1) 本脚本需要 create_media 返回的 COS 凭据才能上传，格式：")
        print("     python3 upload_cos.py <cred.json> <md_path> [media_id]")
        print("     cred.json 字段：SecretId/SecretKey/Token/cos_key/bucket_name(/host)")
        print("  2) 若当前环境没有 ima-mcp（无法拿凭据），本脚本无法工作属正常——")
        print("     主流程会跳过入库步，萃取结果以本地 md 交付，不依赖本脚本。")
        return 0
    cred = json.load(open(sys.argv[1], encoding="utf-8"))
    file_path = sys.argv[2]
    media_id = sys.argv[3] if len(sys.argv) > 3 else "?"
    sid = cred["secret_id"]
    skey = cred["secret_key"]
    token = cred["token"]
    cos_key = cred["cos_key"]
    host = (cred.get("host")
            or (cred.get("bucket_name") and f'{cred["bucket_name"]}.cos.ap-shanghai.myqcloud.com')
            or DEFAULT_HOST)

    auth, headers = build_cos_auth(sid, skey, token, "put", cos_key, "text/markdown", host)
    url = f"https://{host}/{cos_key}"
    cmd = [
        "curl", "--noproxy", "*", "-sS", "-X", "PUT", url,
        "-H", f"Authorization: {auth}",
        "-H", f"x-cos-security-token: {token}",
        "-H", "Content-Type: text/markdown",
        "--upload-file", file_path,
        "-w", "\nHTTP:%{http_code}",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(f"MEDIA_ID: {media_id}")
    print(r.stdout)
    if r.stderr.strip():
        print("ERR:", r.stderr.strip(), file=sys.stderr)
    # 非 200 时以非零码退出，便于外层检测重试
    if "HTTP:200" not in r.stdout:
        sys.exit(1)


if __name__ == "__main__":
    main()
