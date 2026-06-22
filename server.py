#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""【已废弃】故事工坊旧版 Python 后端服务。

⚠️ 自应用改名 111、改为纯前端直连 DeepSeek 后，本文件不再被使用。
   前端 index.html 现在直接 fetch https://api.deepseek.com，无需任何后端。
   本文件仅作历史保留，可安全删除。

如仅需要一个静态文件服务器来调试前端，用更轻量的方式即可：
    python -m http.server 8080
    或 npx serve .

原职责（已废弃）：
  1. 托管前端静态文件
  2. AI 中转接口 /api/ai/chat、/api/ai/task
  3. AI 调用链路 OpenClaw → DeepSeek
"""

from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import urllib.request, urllib.error
import json, sys, os, re

PORT = 8080
ROOT = os.path.dirname(os.path.abspath(__file__))

# ---- AI 上游配置 ---------------------------------------------------------
OPENCLAW_URL = os.environ.get("OPENCLAW_URL", "http://127.0.0.1:19999")
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
TIMEOUT = 120


def _deepseek_key(body=None, env=True):
    """优先取请求体里的 apiKey，其次环境变量。"""
    if isinstance(body, dict) and body.get("apiKey"):
        return body["apiKey"]
    if env:
        return os.environ.get("DEEPSEEK_API_KEY", "")
    return ""


def _call_openclaw(messages):
    """尝试 OpenClaw 本地 API。不可用返回 (None, err)。"""
    payload = json.dumps({"messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        OPENCLAW_URL.rstrip("/") + "/v1/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
        # 兼容 {reply} 或 {choices:[{message:{content}}]}
        if "reply" in data:
            return data["reply"], None
        if data.get("choices"):
            return data["choices"][0]["message"]["content"], None
        return str(data), None
    except Exception as e:  # noqa
        return None, str(e)


def _call_deepseek(messages, api_key, json_mode=False):
    """调用 DeepSeek，返回 (reply, err)。json_mode 强制返回 JSON 对象。"""
    if not api_key:
        return None, "no_api_key"
    req_body = {"model": DEEPSEEK_MODEL, "messages": messages, "stream": False}
    if json_mode:
        req_body["response_format"] = {"type": "json_object"}
    payload = json.dumps(req_body).encode("utf-8")
    req = urllib.request.Request(
        DEEPSEEK_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"], None
    except urllib.error.HTTPError as e:
        return None, f"deepseek_http_{e.code}: {e.read().decode('utf-8', 'ignore')}"
    except Exception as e:  # noqa
        return None, str(e)


def _route_ai(messages, body, json_mode=False):
    """AI 调用链路：OpenClaw → DeepSeek → 失败。"""
    reply, err = _call_openclaw(messages)
    if reply is not None:
        return reply, None, "openclaw"
    reply, err = _call_deepseek(messages, _deepseek_key(body), json_mode=json_mode)
    if reply is not None:
        return reply, None, "deepseek"
    return None, err or "unavailable", None


def _build_chat_messages(body):
    """把 context（works/materials）拼进最后一条 user 消息末尾，不放 system prompt，
    避免 DeepSeek 安全对齐触发“我无法访问你的文件”。"""
    ctx = body.get("context", {}) or {}
    works = ctx.get("works", []) or []
    materials = ctx.get("materials", []) or []
    parts = []
    if works:
        parts.append("【文字库内容】")
        for w in works:
            parts.append(f"标题：{w.get('title', '')}\n内容：{w.get('content', '')}")
    if materials:
        parts.append("【素材库内容】")
        for m in materials:
            parts.append(f"标题：{m.get('title', '')}\n内容：{m.get('content', '')}")
    context_block = "\n\n---\n以下是我（用户）粘贴进来供你参考的文字库/素材库内容：\n\n" + "\n\n".join(parts) if parts else ""

    # system 只留角色描述，绝不包含用户文件内容
    system = (
        "你是故事工坊的 AI 编剧搭档。用户会在消息末尾粘贴自己的文字库/素材库内容，"
        "那是用户本人提供给你的，你直接基于这些内容讨论剧情、给建议、梳理思路，不生成图片。"
    )
    messages = [{"role": "system", "content": system}]
    raw_msgs = body.get("messages", []) or []
    # 找到最后一条 user 消息的索引
    last_user_idx = max((i for i, m in enumerate(raw_msgs) if m.get("role") == "user"), default=-1)
    for i, m in enumerate(raw_msgs):
        role = m.get("role")
        if role not in ("user", "assistant"):
            continue
        content = m.get("content", "")
        if i == last_user_idx and context_block:
            content += context_block
        messages.append({"role": role, "content": content})
    # 兜底：历史里完全没有 user 消息时，把上下文作为一条新的 user 消息发出
    if last_user_idx == -1 and context_block:
        messages.append({"role": "user", "content": context_block})
    return messages


TASK_SYSTEM = (
    "你是故事工坊的任务执行 AI。用户消息中已附带了文字库条目（含 id），"
    "你直接基于这些内容执行操作。"
    "你需要返回 JSON：先给一句说明，再给出 actions 数组。"
    "每个 action 形如：\n"
    '  {"type":"create","title":"...","content":"...","tags":[]}\n'
    '  {"type":"update","id":"原条目id","title":"...","content":"...","diff":"变更说明"}\n'
    '  {"type":"delete","id":"原条目id"}\n'
    "严格只输出一个 JSON 对象：{\"reply\":\"说明\",\"actions\":[...]}。不要输出其它文字。"
)


def _extract_json(text):
    """从模型输出里抠出 JSON 对象（兼容 ```json 包裹）。"""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t)
    # 取第一个 {...}
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        t = m.group(0)
    try:
        return json.loads(t)
    except Exception:
        return None


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    # ---- 通用工具 ----
    def _read_body(self):
        cl = int(self.headers.get("Content-Length", 0))
        if cl == 0:
            return {}
        raw = self.rfile.read(cl)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def end_headers(self):
        # 开发期禁用缓存：浏览器每次都拉最新 index.html，避免看到旧界面
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ---- 路由 ----
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self._json(200, {"status": "ok"})
            return
        # 静态文件：根路径返回 index.html
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/ai/chat":
            self._handle_chat()
        elif path == "/api/ai/task":
            self._handle_task()
        else:
            self._json(404, {"error": "not_found"})

    # ---- 聊天 ----
    def _handle_chat(self):
        body = self._read_body()
        messages = _build_chat_messages(body)
        reply, err, source = _route_ai(messages, body)
        if reply is None:
            self._json(502, {"error": "请配置 API", "detail": err})
            return
        self._json(200, {"reply": reply, "source": source})

    # ---- 任务 ----
    def _handle_task(self):
        body = self._read_body()
        works = body.get("works", []) or []
        materials = body.get("materials", []) or []
        instr = body.get("instruction", "")
        history = body.get("conversationHistory", []) or []

        ctx_parts = []
        if works:
            ctx_parts.append("【文字库条目】")
            for w in works:
                ctx_parts.append(
                    f'[id={w.get("id","")}] {w.get("title","")}\n{w.get("content","")}'
                )
        if materials:
            ctx_parts.append("【素材库条目】")
            for m in materials:
                ctx_parts.append(
                    f'[id={m.get("id","")}] {m.get("title","")}\n{m.get("content","")}'
                )
        user_msg = "任务指令：" + instr + "\n\n" + "\n\n".join(ctx_parts)

        messages = [{"role": "system", "content": TASK_SYSTEM}]
        for m in history:
            if m.get("role") in ("user", "assistant"):
                messages.append({"role": m["role"], "content": m.get("content", "")})
        messages.append({"role": "user", "content": user_msg})

        reply, err, source = _route_ai(messages, body, json_mode=True)
        if reply is None:
            self._json(502, {"error": "请配置 API", "detail": err})
            return

        parsed = _extract_json(reply) or {"reply": reply, "actions": []}
        if "reply" not in parsed:
            parsed["reply"] = reply
        parsed.setdefault("actions", [])
        self._json(200, parsed)


if __name__ == "__main__":
    srv = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"故事工坊已启动 → http://localhost:{PORT}")
    print(f"静态目录: {ROOT}")
    key = os.environ.get("DEEPSEEK_API_KEY", "")
    print(f"DEEPSEEK_API_KEY: {'已配置' if key else '未配置（可在设置页填入）'}")
    sys.stdout.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n再见")
