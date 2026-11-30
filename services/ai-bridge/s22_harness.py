#!/usr/bin/env python3
"""Harness С22 (add-giga-agent-tools): standalone-проверка моста v3 —
mock GLM + mock бэкенд + мост + POST /chat + печать результата JSON.

Запуск: python3 s22_harness.py <scenario> — сценарии:
  instructors — agent loop: list_instructors → widgets instructors_list
  booking_ok  — create_booking успешен → booking_created
  booking_409 — занятый слот → модель объясняет, виджетов нет
  backend_503 — ошибка бэкенда → tool-результат {error}, ответ 200

Exit 0 — ассерты пройдены; 1 — нет. Используется tests/api/test_s22_ai_tools.py
(subprocess-носители: мост и mock'и живут в harness-процессе — стабильнее,
чем ThreadingHTTPServer внутри pytest-процесса).
"""

import importlib.util
import json
import os
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MODULE_PATH = str(Path(__file__).resolve().parents[2]
                  / "services" / "ai-bridge" / "app.py")

GLM_QUEUE = [
    ({"choices": [{"message": {"role": "assistant", "content": None,
        "tool_calls": [{"id": "c1", "type": "function", "function": {
        "name": "list_instructors", "arguments": "{}"}}]}}]}, 200),
    ({"choices": [{"message": {"role": "assistant",
        "content": "Вот инструкторы автошколы."}}]}, 200),
    ({"choices": [{"message": {"role": "assistant", "content": None,
        "tool_calls": [{"id": "c9", "type": "function", "function": {
        "name": "create_booking",
        "arguments": "{\"availability_id\": 42}"}}]}}]}, 200),
    ({"choices": [{"message": {"role": "assistant",
        "content": "Слот занят — выберите другой."}}]}, 200),
    ({"choices": [{"message": {"role": "assistant", "content": None,
        "tool_calls": [{"id": "c1", "type": "function", "function": {
        "name": "get_my_bookings", "arguments": "{}"}}]}}]}, 200),
    ({"choices": [{"message": {"role": "assistant",
        "content": "Не удалось загрузить брони."}}]}, 200),
]
BACKEND_QUEUE = [
    ({"ok": True, "instructors": [{"id": 7, "full_name": "Петров Пётр",
        "experience_years": 9, "rating": 4.9, "cars": ["Skoda Rapid"],
        "availability": []}]}, 200),
    ({"ok": True, "booking_id": 77}, 200),
    ({"ok": False, "error": "Слот уже занят"}, 409),
    ({"ok": False, "error": "сервис броней недоступен"}, 503),
]

hits = {"glm": 0, "backend": 0}


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *args):  # NFR-3
        pass

    def _send(self, payload, code=200):
        data = payload if isinstance(payload, bytes) else json.dumps(
            payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read(self):
        n = int(self.headers.get("Content-Length", "0"))
        return self.rfile.read(n).decode("utf-8")

    def do_POST(self):  # noqa: N802
        body = self._read()
        if "chat/completions" in self.path:
            idx = min(hits["glm"], len(GLM_QUEUE) - 1)
            hits["glm"] += 1
            self._send(*GLM_QUEUE[idx])
        else:
            idx = min(hits["backend"], len(BACKEND_QUEUE) - 1)
            hits["backend"] += 1
            self._send(*BACKEND_QUEUE[idx])

    def do_GET(self):  # noqa: N802
        idx = min(hits["backend"], len(BACKEND_QUEUE) - 1)
        hits["backend"] += 1
        self._send(*BACKEND_QUEUE[idx])


class Bridge(BaseHTTPRequestHandler):
    def log_message(self, *args):  # NFR-3
        pass

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(n).decode("utf-8")
        try:
            reply, widgets = module._agent_generate(
                json.loads(body).get("query", ""),
                json.loads(body).get("session_token", ""))
        except Exception as exc:  # noqa: BLE001 — harness собирает всё
            reply, widgets = f"harness-error: {type(exc).__name__}: {exc}", []
        payload = json.dumps({"reply": reply, "widgets": widgets},
                             ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


module = None
bridge_srv = None


def start_bridge():
    global module, bridge_srv
    spec = importlib.util.spec_from_file_location("ai_bridge_h", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    bridge_srv = ThreadingHTTPServer(("127.0.0.1", 0), Bridge)
    threading.Thread(target=bridge_srv.serve_forever, daemon=True).start()
    return bridge_srv.server_address[1]


def run_scenario(name: str) -> int:
    port = start_bridge()
    import random, ssl
    email = f"s22-{random.randint(1000,9999)}@ui-test.example.ru"
    register_body = json.dumps({
        "surname": "Тестов", "name": "Юзер", "patronymic": "С22",
        "email": email, "phone": "+7 900 555-44-33",
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    }).encode("utf-8")
    reg_req = urllib.request.Request(
        "https://127.0.0.1/api/register", data=register_body,
        headers={"Content-Type": "application/json"}, method="POST")
    import ssl as _ssl
    ctx = _ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _ssl.CERT_NONE
    with urllib.request.urlopen(reg_req, timeout=15, context=ctx) as response:
        reg = json.loads(response.read())
    session_token = reg.get("token") or reg.get("session_token")
    print(f"HARNESS ученик создан: {email}, token={bool(session_token)}")
    t0 = time.time()
    if name == "instructors":
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps({"query": "Покажи инструкторов",
                             "session_token": session_token}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read())
        assert "инструктор" in payload["reply"].lower(), payload
        assert payload["widgets"][0]["type"] == "instructors_list"
        assert payload["widgets"][0]["instructors"][0][
            "full_name"] == "Петров Пётр"
    elif name == "booking_ok":
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps({"query": "Запиши меня",
                             "session_token": session_token}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read())
        assert payload["widgets"][0]["type"] == "booking_created"
    elif name == "booking_409":
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps({"query": "Запиши меня",
                             "session_token": session_token}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read())
        assert "занят" in payload["reply"].lower(), payload
        assert payload["widgets"] == []
    elif name == "backend_503":
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps({"query": "Мои брони",
                             "session_token": session_token}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read())
        assert "не удалось" in payload["reply"].lower(), payload
        assert payload["widgets"] == []
    else:
        raise SystemExit(f"неизвестный сценарий {name}")
    bridge_srv.shutdown()
    print(f"OK {name} {time.time()-t0:.1f}s reply={payload['reply'][:60]!r}")
    return 0


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "instructors"
    raise SystemExit(run_scenario(scenario))
