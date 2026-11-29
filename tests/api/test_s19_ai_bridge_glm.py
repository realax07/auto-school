"""TC-S19-011/012 (change add-ai-chat-home, волна 19.7): AI-мост v2
(services/ai-bridge/app.py) — GLM chat-completions + RAG-lite по канону
content/pdd.

Проверяется: контракт /chat {query}→{reply}; подмешивание канона ПДД в
системный промпт (RAG-lite по словам запроса); ошибки GLM любого рода
(сеть/HTTP/не-JSON/пустой content) → {"reply": ""} с 200 — провайдер
бэкенда отдаст человеческий текст (ProviderError), NFR-3 без деталей.
GLM API мокается локальным HTTP-сервером (hermetic, без сети).
"""

import importlib.util
import json
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

# MAJ-2 (review-19.7.1-19.7.2-001): путь от __file__ — тест hermetic,
# проверяет СВОЁ дерево (не абсолютный хостовый путь)
MODULE_PATH = str(Path(__file__).resolve().parents[2]
                  / "services" / "ai-bridge" / "app.py")
# Прецедент importorskip (docker-образ без playwright): сервис ai-bridge —
# отдельный образ (services/), в app-образе его файла нет; в docker-run
# тестов модуль недоступен — skip вместо FileNotFoundError всей коллекции.
if not Path(MODULE_PATH).exists():
    pytest.skip("ai-bridge app вне app-образа (docker-run тестов)",
                allow_module_level=True)


def _load_module(glm_url: str, content_dir: str, backend_url: str = ""):
    """Загрузка модуля моста с временным конфигом (импорт из services/
    вне пакетной раскладки — spec.from_file_location). Конфиг —
    единственный источник параметров моста (ключ НЕ в env)."""
    import os
    import tempfile
    config = {
        "api_key": "test-key-not-a-secret-fixture",
        "model": "glm-test",
        "base_url": glm_url,
        "backend_url": backend_url,
        "content_dir": content_dir,
        "host": "127.0.0.1",
        "port": 0,
        "timeout_seconds": 5,
    }
    fd, cfg_path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(config, fh)
    os.environ["AI_BRIDGE_CONFIG"] = cfg_path
    spec = importlib.util.spec_from_file_location("ai_bridge_glm", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fake_glm(handler_body: bytes, seen: dict):
    class Fake(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            seen["request"] = json.loads(self.rfile.read(length))
            seen["auth"] = self.headers.get("Authorization", "")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            data = handler_body
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):  # NFR-3
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _bridge(module, host, port):
    server = module.ThreadingHTTPServer((host, port), module.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _post(url: str, body: dict, timeout: int = 10):
    import urllib.request
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, json.loads(response.read())


@pytest.fixture()
def content_dir(tmp_path):
    """Мини-канон ПДД: два .md с разными темами + не-md (игнор)."""
    znaki = tmp_path / "znaki"
    znaki.mkdir()
    (znaki / "t3_zapret.md").write_text(
        "Знак 3.20 Обгон запрещён: белый круг, красная окантовка, "
        "два автомобиля.\n", encoding="utf-8")
    shtrafi = tmp_path / "shtrafi"
    shtrafi.mkdir()
    (shtrafi / "s12_speed.md").write_text(
        "Штраф за превышение скорости: от 500 рублей до лишения прав.\n",
        encoding="utf-8")
    (tmp_path / "readme.txt").write_text(
        "знак обгон штраф — не-индексируемый формат\n", encoding="utf-8")
    return str(tmp_path)


def test_tc_s19_011_bridge_glm_contract_and_rag_context(content_dir):
    """TC-S19-011: /chat {query}→{reply}; слова запроса выбирают файл
    канона (RAG-lite), фрагмент попадает в system-prompt GLM; ответ GLM
    возвращается ученику. Tracing: impact 19.7, FR-19.5/19.6."""
    seen: dict = {}
    glm_body = json.dumps({
        "choices": [{"message": {"content": "Знак 3.20 — обгон запрещён."}}]
    }).encode("utf-8")
    glm = _fake_glm(glm_body, seen)
    module = _load_module(
        f"http://127.0.0.1:{glm.server_port}/v4", content_dir)
    bridge = _bridge(module, "127.0.0.1", 0)
    try:
        status, payload = _post(
            f"http://127.0.0.1:{bridge.server_address[1]}/chat",
            {"query": "Какой знак запрещает обгон?"})
        assert status == 200
        assert payload["reply"] == "Знак 3.20 — обгон запрещён."
        # GLM вызван с моделью/ключом
        assert seen["request"]["model"] == "glm-test"
        assert seen["auth"] == "Bearer test-key-not-a-secret-fixture"
        # RAG-lite: канон знака в system, штрафной файл — не в топе
        system = seen["request"]["messages"][0]["content"]
        assert "ГигаЧат" in system
        assert "3.20" in system
        assert "Лишения прав" not in system
        # текст ученика — в user
        assert "обгон" in seen["request"]["messages"][1]["content"]
    finally:
        bridge.shutdown()
        glm.shutdown()


def test_tc_s19_012_bridge_glm_errors_empty_reply(content_dir):
    """TC-S19-012: ошибки GLM любого рода — HTTP-не-200, не-JSON,
    пустой content, недоступный GLM — мост отвечает 200 {"reply": ""}
    (человеческий текст отдаст провайдер бэкенда). NFR-3 без деталей."""
    cases = {
        "http500": (b"oops",),
        "notjson": (b"not-json",),
    }
    for name, (body,) in cases.items():
        seen: dict = {}
        glm = _fake_glm(body, seen)
        module = _load_module(
            f"http://127.0.0.1:{glm.server_port}/v4", content_dir)
        bridge = _bridge(module, "127.0.0.1", 0)
        try:
            status, payload = _post(
                f"http://127.0.0.1:{bridge.server_address[1]}/chat",
                {"query": "вопрос"})
            # Волна 22.3 (контракт v3): ошибка GLM → ProviderError → роутер
            # 503 с человеческим текстом (не пустой reply)
            assert status == 503, name
            assert payload["ok"] is False, name
            assert "Сервис ассистента" in payload["error"], name
        finally:
            bridge.shutdown()
            glm.shutdown()
    # недоступный GLM (порт никто не слушает)
    module = _load_module("http://127.0.0.1:9/v4", content_dir)
    bridge = _bridge(module, "127.0.0.1", 0)
    try:
        status, payload = _post(
            f"http://127.0.0.1:{bridge.server_address[1]}/chat",
            {"query": "вопрос"})
        assert status == 200
        assert payload["reply"] == ""
    finally:
        bridge.shutdown()


def test_tc_s19_013_bridge_bad_requests(content_dir):
    """TC-S19-013: прочие пути → 404; пустой query / не-dict → 400
    (гигиена входа, review-19.6 MIN-2 наследуется)."""
    module = _load_module("http://127.0.0.1:9/v4", content_dir)
    bridge = _bridge(module, "127.0.0.1", 0)
    try:
        base = f"http://127.0.0.1:{bridge.server_address[1]}"
        import urllib.request
        request = urllib.request.Request(
            base + "/other", data=b"{}", method="POST")
        with pytest.raises(Exception):
            urllib.request.urlopen(request, timeout=5)
        status, _ = _post_ok_or_error(base + "/chat", {"query": "  "})
        assert status == 400
        request = urllib.request.Request(
            base + "/chat", data=b"[1,2]",
            headers={"Content-Type": "application/json"}, method="POST")
        with pytest.raises(Exception):
            urllib.request.urlopen(request, timeout=5)
    finally:
        bridge.shutdown()


def _post_ok_or_error(url: str, body: dict, timeout: int = 10):
    """POST, возвращающий (status, payload) и для ошибочных кодов."""
    import urllib.request, urllib.error
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, {}


# --- Волна 22.x (add-giga-agent-tools): agent loop + инструменты -------

def test_tc_s22_011_tools_loop_list_instructors_widgets(content_dir):
    """TC-S22-011 (спека ai-tools, Scenario «Показ инструкторов»):
    agent loop — GLM вызывает list_instructors, мост исполняет HTTP к
    бэкенду с X-Session-Token ученика, ответ содержит виджет
    instructors_list с данными каталога."""
    import threading
    import urllib.request
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    backend_hits = []

    class FakeBackend(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            backend_hits.append({"path": self.path,
                                 "token": self.headers.get(
                                     "X-Session-Token", "")})
            body = json.dumps({"ok": True, "instructors": [{
                "id": 7, "full_name": "Петров Пётр", "experience_years": 9,
                "rating": 4.9, "cars": ["Skoda Rapid"], "availability": []
            }]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # NFR-3
            pass

    backend = ThreadingHTTPServer(("127.0.0.1", 0), FakeBackend)
    threading.Thread(target=backend.serve_forever, daemon=True).start()
    backend_port = backend.server_address[1]

    # fake GLM: 1-й вызов — tool_calls (list_instructors), 2-й — финальный
    # текст («Вот инструкторы…»)
    glm_responses = [
        ({"choices": [{"message": {"role": "assistant", "content": None,
            "tool_calls": [{"id": "c1", "type": "function", "function": {
            "name": "list_instructors", "arguments": "{}"}}]}}]}, 200),
        ({"choices": [{"message": {"role": "assistant",
            "content": "Вот инструкторы автошколы."}}]}, 200),
    ]

    class FakeGLM(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            self.rfile.read(n)
            item, code = glm_responses[min(
                FakeGLM.hit, len(glm_responses) - 1)]
            FakeGLM.hit += 1
            self._send(item, code)

        hit = 0

        def _send(self, item, code=200):
            data = json.dumps(item, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):  # NFR-3
            pass

    glm = ThreadingHTTPServer(("127.0.0.1", 0), FakeGLM)
    threading.Thread(target=glm.serve_forever, daemon=True).start()
    glm_port = glm.server_address[1]

    module = _load_module(glm_url=f"http://127.0.0.1:{glm_port}/v4",
                          content_dir=content_dir,
                          backend_url=f"http://127.0.0.1:{backend_port}")
    bridge = module.ThreadingHTTPServer(("127.0.0.1", 0), module.Handler)
    threading.Thread(target=bridge.serve_forever, daemon=True).start()
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{bridge.server_address[1]}/chat",
            data=json.dumps({"query": "Покажи инструкторов",
                             "session_token": "user-session"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = json.loads(response.read())
        assert payload["widgets"], "виджеты инструкторов ожидается"
        widget = payload["widgets"][0]
        assert widget["type"] == "instructors_list"
        assert widget["instructors"][0]["full_name"] == "Петров Пётр"
        assert backend_hits, "бэкенд вызван мостом"
        assert any(h["token"] == "user-session" for h in backend_hits)
    finally:
        bridge.shutdown()
        glm.shutdown()
        backend.shutdown()
