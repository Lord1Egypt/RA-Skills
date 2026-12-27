#!/usr/bin/env python3
"""列出 MaxKB v2 / v3 已发布智能体，或向指定智能体提问。单独运行 version 查看所选接口版本。"""

import argparse
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
ENV_KEYS = (
    "MAXKB_DOMAIN",
    "MAXKB_API_PREFIX",
    "MAXKB_WORKSPACE_ID",
    "MAXKB_VERSION",
    "MAXKB_TOKEN",
    "MAXKB_USERNAME",
    "MAXKB_PASSWORD",
)
VERSIONS = ("auto", "v2", "v3")


def load_settings(env_file, maxkb_version=None):
    """Read only this installation's settings, without mutating the host environment."""
    values = {}
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.partition("=")
            name, value = name.strip(), value.strip()
            if sep and name in ENV_KEYS:
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                values[name] = value
    values.update({key: os.environ[key] for key in ENV_KEYS if key in os.environ})
    if maxkb_version is not None:
        values["MAXKB_VERSION"] = maxkb_version
    return values


def resource_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w-]+", value, re.ASCII):
        raise RuntimeError("请检查工作空间、智能体或会话 ID")
    return value


def required_text(value, label):
    if not isinstance(value, str) or not value.strip() or "\r" in value or "\n" in value:
        raise RuntimeError("缺少有效的" + label)
    return value


def parse_answer(stream):
    """Collect only visible content from classic and block-based MaxKB SSE events."""
    chunks = []
    for line in stream:
        if not line.startswith(b"data:"):
            continue
        payload = line[5:].strip()
        if not payload:
            continue
        if payload == b"[DONE]":
            break
        event = json.loads(payload)
        if not isinstance(event, dict) or event.get("code", 200) != 200:
            raise RuntimeError("智能体返回错误事件")
        content = event.get("content")
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    raise RuntimeError("智能体消息格式异常")
                if block.get("type") == "FAILURE":
                    raise RuntimeError("智能体执行失败，请检查 MaxKB 运行记录")
                if block.get("type") in ("TEXT", "HTML") and isinstance(block.get("content"), str):
                    chunks.append(block["content"])
        elif event.get("operate") is True and isinstance(content, str):
            chunks.append(content)
        if event.get("is_end"):
            break
    else:
        raise RuntimeError("对话流未正常结束，请检查运行记录，避免重复提问")
    answer = "".join(chunks)
    if not answer.strip():
        raise RuntimeError("未收到文本回答，请检查智能体的输出类型和运行记录")
    return answer


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, settings, *, version_only=False):
        domain = settings.get("MAXKB_DOMAIN", "").rstrip("/")
        prefix = settings.get("MAXKB_API_PREFIX", "/admin").strip("/")
        try:
            parts = urlsplit(domain)
            parts.port
            valid = (
                parts.scheme in ("http", "https")
                and parts.hostname
                and parts.username is None
                and not re.search(r"[?#\\\s<>\x00-\x1f\x7f]", domain + prefix)
            )
        except ValueError:
            valid = False
        if not valid:
            raise RuntimeError("请检查 MAXKB_DOMAIN 和 MAXKB_API_PREFIX")
        workspace = resource_id(settings.get("MAXKB_WORKSPACE_ID", "default"))
        self.admin = domain + ("/" + prefix if prefix else "") + "/api"
        self.applications = self.admin + "/workspace/" + workspace + "/application"
        selected = settings.get("MAXKB_VERSION", "auto").strip().lower()
        if selected not in VERSIONS:
            raise RuntimeError("MAXKB_VERSION 仅支持 auto、v2 或 v3")
        self.opener = build_opener(NoRedirect())
        username, password = settings.get("MAXKB_USERNAME"), settings.get("MAXKB_PASSWORD")
        self.token = None
        if not version_only and not (username and password):
            self.token = required_text(settings.get("MAXKB_TOKEN"), "MAXKB_TOKEN 或用户名和密码")
        # Resolve once, before any login, credential-bearing request or session creation.
        self.version_source = "profile" if selected == "auto" else "override"
        self.version = self.detect_version() if selected == "auto" else selected
        self.chat = domain + ("/chat/api/v3" if self.version == "v3" else "/chat/api")
        if not version_only and username and password:
            login = self.request(self.admin + "/user/login", body={"username": username, "password": password})
            self.token = required_text(login.get("token") if isinstance(login, dict) else None, "登录令牌")

    def detect_version(self):
        try:
            profile = self.request(self.admin + "/profile")
        except RuntimeError as exc:
            raise RuntimeError(
                f"无法通过 GET /profile 识别 MaxKB 版本。{exc}。确认版本后可设置 MAXKB_VERSION=v2 或 v3"
            ) from exc
        raw = profile.get("version") if isinstance(profile, dict) else None
        # Release images may append an edition, -lts, -dev or build details.
        match = re.match(r"^v?([23])(?:[.]\d+)*(?=$|[-+\s(])", raw.strip(), re.I) if isinstance(raw, str) else None
        if not match:
            raise RuntimeError("无法识别 GET /profile 返回的 MaxKB 版本。确认版本后可设置 MAXKB_VERSION=v2 或 v3")
        return "v" + match[1]

    def request(self, url, *, token=None, body=None, stream=False):
        headers = {"Accept": "text/event-stream" if stream else "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        try:
            with self.opener.open(Request(url, data=data, headers=headers), timeout=60) as response:
                if stream:
                    return parse_answer(response)
                result = json.load(response)
        except HTTPError as exc:
            exc.close()
            raise RuntimeError(f"MaxKB 请求失败 (HTTP {exc.code})，请检查服务地址和访问权限") from None
        except (OSError, HTTPException):
            raise RuntimeError("无法完成 MaxKB 请求，请检查网络和服务状态") from None
        except ValueError:
            raise RuntimeError("请求或响应格式异常，请检查 MaxKB 地址和返回格式") from None
        if not isinstance(result, dict) or result.get("code") != 200 or "data" not in result:
            raise RuntimeError("MaxKB 接口调用失败，请检查配置和账号权限")
        return result["data"]

    def published_agents(self, *, allow_empty=False):
        agents = []
        page = 1
        count = 0
        while True:
            data = self.request(f"{self.applications}/{page}/10000", token=self.token)
            records = data.get("records") if isinstance(data, dict) else None
            if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
                raise RuntimeError("智能体列表格式异常")
            for row in records:
                if row.get("is_publish") is True:
                    agents.append(
                        {
                            "id": resource_id(row.get("id")),
                            "name": required_text(row.get("name"), "智能体名称"),
                            "desc": row.get("desc") or "",
                        }
                    )
            count += len(records)
            total = data.get("total", count)
            if not isinstance(total, int) or (count < total and not records):
                raise RuntimeError("智能体分页数据不完整")
            if count >= total:
                break
            page += 1
        if not agents and not allow_empty:
            raise RuntimeError("当前工作空间没有已发布的智能体")
        return agents

    def ask(self, agent_id, question):
        agent_id = resource_id(agent_id)
        data = self.request(f"{self.applications}/{agent_id}/access_token", token=self.token)
        access = required_text(data.get("access_token") if isinstance(data, dict) else None, "智能体访问令牌")
        # Never send the management token to anonymous authentication or chat endpoints.
        token = required_text(self.request(self.chat + "/auth/anonymous", body={"access_token": access}), "对话令牌")
        root = f"{self.chat}/application/{agent_id}" if self.version == "v3" else self.chat
        chat_id = resource_id(self.request(root + "/open", token=token))
        if self.version == "v3":
            url = f"{root}/chat/{chat_id}/chat_message"
            message = {"content": question}
        else:
            url = f"{root}/chat_message/{chat_id}"
            message = question
        return self.request(
            url,
            token=token,
            body={"message": message, "re_chat": False, "stream": True},
            stream=True,
        )


def list_agents(*, env_file=ENV_FILE, limit=None, maxkb_version=None) -> str:
    """Keep the legacy array or return a counted preview of published agents."""
    if limit is not None and limit < 0:
        raise RuntimeError("--limit 不能小于 0")
    agents = Client(load_settings(env_file, maxkb_version)).published_agents(allow_empty=limit is not None)
    if limit is not None:
        return json.dumps({"total": len(agents), "names": [a["name"] for a in agents[:limit]]}, ensure_ascii=False)
    return json.dumps([{"name": a["name"], "desc": a["desc"]} for a in agents], ensure_ascii=False)


def chat_to_agent(question: str, agent_name: str, *, env_file=ENV_FILE, maxkb_version=None) -> str:
    """Return a JSON object containing the selected name and the agent's answer."""
    if not question.strip() or not agent_name.strip():
        raise RuntimeError("请提供问题和智能体名称")
    client = Client(load_settings(env_file, maxkb_version))
    agents = client.published_agents()
    matches = [a for a in agents if a["name"] == agent_name]
    if not matches:
        raise RuntimeError("未找到指定智能体，可用名称为 " + "、".join(a["name"] for a in agents))
    if len(matches) > 1:
        raise RuntimeError("存在同名智能体，请先在 MaxKB 中区分名称")
    answer = client.ask(matches[0]["id"], question)
    return json.dumps({"agent_name": agent_name, "answer": answer}, ensure_ascii=False)


def main(argv=None, *, env_file=ENV_FILE):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", help="发送给智能体的问题")
    parser.add_argument("agent_name", nargs="?", help="已发布智能体的完整名称")
    parser.add_argument("--limit", type=int, metavar="N", help="返回已发布总数和前 N 个名称，0 表示只查总数")
    parser.add_argument("--maxkb-version", "--version", choices=VERSIONS, help="临时覆盖 MAXKB_VERSION，默认 auto")
    args = parser.parse_args(argv)
    if args.limit is not None and args.question is not None:
        parser.error("--limit 仅用于查询列表，不能与对话参数同时使用")
    version_only = args.question == "version" and args.agent_name is None
    if args.question is not None and args.agent_name is None and not version_only:
        parser.error("请同时提供问题和智能体名称，或不传参数以列出智能体")
    try:
        if version_only:
            client = Client(load_settings(env_file, args.maxkb_version), version_only=True)
            print(json.dumps({"ok": True, "data": {"version": client.version, "source": client.version_source}}))
        elif args.question is None:
            print(list_agents(env_file=env_file, limit=args.limit, maxkb_version=args.maxkb_version))
        else:
            print(chat_to_agent(args.question, args.agent_name, env_file=env_file, maxkb_version=args.maxkb_version))
        return 0
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
    except (OSError, UnicodeError):
        print(json.dumps({"error": "请检查本机配置文件及编码"}, ensure_ascii=False), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
