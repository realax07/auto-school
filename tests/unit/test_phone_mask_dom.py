"""TC-S25-PM-002 (BUG-090, change add-phone-mask): DOM-синхронизация маски.

Браузерный носитель (UI_TESTS + собранный dist): буквы и лишние символы,
введённые в поле PhoneField, не живут в DOM (принудительный sync
el.value = display, когда display совпал с прошлым значением — Vue не
перерисовывает), длина ограничена (maxlength=16), inputmode=numeric.
Билд ссылается на /vue/assets — сервер отдаёт dist с алиасом /vue/
(канон nginx); ES-модули не грузятся под file:// — http обязателен.
"""
import http.server
import os
import socketserver
import threading
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "vue" / "dist"


class _VueAliasHandler(http.server.SimpleHTTPRequestHandler):
    """Алиас /vue/* → dist/* (канон nginx: base билда — /vue/)."""

    def translate_path(self, path):
        if path.startswith("/vue/"):
            path = path[len("/vue/"):]
        elif path == "/vue":
            path = "/"
        return super().translate_path(path)


@pytest.mark.skipif(not os.environ.get("UI_TESTS"), reason="live dist (UI_TESTS)")
@pytest.mark.skipif(not DIST.exists(), reason="нет dist — собери frontend")
def test_bug090_mask_digits_only_and_length():
    """Буквы в поле телефона не сохраняются; длина не растёт бесконечно."""
    from playwright.sync_api import sync_playwright

    old_cwd = os.getcwd()
    os.chdir(DIST)  # корень отдачи = dist/ (с алиасом /vue/)
    srv = socketserver.TCPServer(("127.0.0.1", 0), _VueAliasHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 1280, "height": 900})
            pg = ctx.new_page()
            pg.goto(f"http://127.0.0.1:{port}/index.html")
            pg.wait_for_timeout(1500)  # mount Vue: wiring data-open вешается в onMounted
            pg.locator('[data-open="register"]').first.click()
            pg.wait_for_timeout(300)
            pg.locator("#reg-role-student").click()
            pg.locator("#reg-phone").fill("(912) 345-67-89")
            pg.locator("#reg-phone").type("абвгдеёжзий")  # буквы поверх полного номера
            val = pg.locator("#reg-phone").input_value()
            assert val == "(912) 345-67-89", f"буквы/мусор в поле: {val!r}"
            pg.locator("#reg-phone").fill("")
            pg.locator("#reg-phone").type("9123456789" + "х" * 30)
            val = pg.locator("#reg-phone").input_value()
            assert len(val) <= 16, f"длина не ограничена: {len(val)}"
            ctx.close()
            b.close()
    finally:
        srv.shutdown()
        os.chdir(old_cwd)
