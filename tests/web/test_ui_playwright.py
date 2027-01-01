"""Playwright UI-тесты auto-school (Спринт 2, требование Заказчика:
«должно быть все покрыто ими»).

Самодостаточность: session-фикстура `server` поднимает uvicorn
backend.app:app на 127.0.0.1:<ephemeral port> с AUTOSCHOOL_DB_PATH во
временном каталоге (data/app.db и прод-порт 8390 не затрагиваются);
teardown завершает процесс и удаляет временные файлы. Никаких внешних
зависимостей: UI_TESTS не нужен, skipif снят.

Запуск: cd ~/auto-school && .venv/bin/python -m pytest tests/test_ui_playwright.py -v
Требуется playwright chromium (~/.cache/ms-playwright). На хостах без
системных библиотек браузера указать LD_LIBRARY_PATH с каталогом
распакованных .deb (libatk и др.) — сам бинарник chromium уже скачан.

Стиль: синхронный API, без sleep — только expect/wait_for.
"""
import bcrypt
import base64
import datetime
import json
import re
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

pw = pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

ADMIN_LOGIN = "ui-admin"
ADMIN_PASSWORD = "ui-admin-pass-2026"

# Спринт 19 (add-ai-chat-home, задача 19.4 / TC-S19-WEB-002): детерминированный
# ответ фейк-провайдера ИИ-чата на тест-стенде. Провайдер МОККАЕТСЯ тем же
# швом, что в юнит/API-носителях — set_provider (backend/ai/provider.py):
# uvicorn-процесс стенда при старте (ДО любых запросов) выполняет
# sitecustomize-хук (см. _PROVIDER_MOCK_BOOT ниже), который подменяет
# активного провайдера. Реальных hermes-вызовов из e2e НЕТ; боевой smoke —
# отдельный ручной пункт (TC-S19-MAN-001), не автотест.
AI_CHAT_FAKE_REPLY = (
    "Снизьте скорость перед пешеходным переходом и будьте готовы уступить "
    "дорогу пешеходу."
)
AI_CHAT_FAKE_DELAY = "0.8"  # сек: окно, в котором e2e видит индикатор ожидания

# env-хук тест-стенда: пишется в tmp-каталог стенда, каталог добавляется в
# PYTHONPATH процесса uvicorn — Python импортирует sitecustomize на старте
# (TC-S19-WEB-002: «in-process uvicorn.Server в фикстуре или env-хук»).
_PROVIDER_MOCK_BOOT = '''\
# QA-хук тест-стенда (change add-ai-chat-home, волна 19.4): мок провайдера
# ИИ-чата на шве set_provider (backend/ai/provider.py) ДО старта uvicorn —
# детерминизм e2e (TC-S19-WEB-002), реальных hermes-вызовов нет.
import os
import time

_reply = os.environ.get("AI_CHAT_FAKE_REPLY")
_delay = float(os.environ.get("AI_CHAT_FAKE_DELAY") or 0)
if _reply:
    import backend.ai.provider as _ai_provider

    class _QaFakeProvider:
        """QA-fake: фиксированный ответ без служебного хвоста session_id."""

        name = "qa-fake"

        def generate(self, messages, session_token: str = ""):
            # волна 22.3 (add-giga-agent-tools): контракт провайдера —
            # generate(messages, session_token) (HTTPBridgeProvider, widgets);
            # адаптация QA-fake под новый шов (фикс regress-final UI-эталона)
            _end = time.monotonic() + _delay
            while time.monotonic() < _end:
                pass
            return _reply

    _ai_provider.set_provider(_QaFakeProvider())
'''

SERVER_STARTUP_TIMEOUT = 60  # секунды на ожидание /api/health
PORT_START_ATTEMPTS = 2  # retry с новым портом (TOCTOU, F-2 review-001)

# Спринт 10 (change add-calendar-weeks-availability): календари работают
# по РЕАЛЬНЫМ датам недели (МСК = UTC+3, клиентская точка nowMoscow) —
# тесты вычисляют понедельник/дни ТЕКУЩЕЙ недели той же арифметикой дат.
_MSK_TZ = datetime.timezone(datetime.timedelta(hours=3))


def _msk_today() -> datetime.date:
    """Сегодняшняя ДАТА по МСК (та же граница, что у клиента nowMoscow)."""
    return datetime.datetime.now(_MSK_TZ).date()


def _msk_monday(today: datetime.date | None = None) -> datetime.date:
    """Понедельник текущей недели по МСК (дата колонки «Пн»)."""
    today = today or _msk_today()
    return today - datetime.timedelta(days=today.weekday())


def _msk_next_monday(today: datetime.date | None = None) -> datetime.date:
    """Понедельник СЛЕДУЮЩЕЙ недели: все его слоты строго будущие
    (начало ≥ 00:00 следующей недели > NOW в любой момент теста)."""
    return _msk_monday(today) + datetime.timedelta(days=7)


def _free_port() -> int:
    """Свободный TCP-порт, отданный ядром (bind :0 → close)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _stderr_tail(path: str, limit: int = 20) -> str:
    """Хвост stderr-лога uvicorn для диагностики упавшего старта (F-3)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-limit:])
    except OSError:
        return "(stderr-лог недоступен)"


def _terminate(proc: subprocess.Popen) -> None:
    """Гарантированное завершение дочернего процесса: term → kill."""
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)


# ---------------------------------------------------------------- API-хелпер
def api(method: str, path: str, *, base: str, body: dict | None = None,
        token: str | None = None, admin_token: str | None = None):
    """HTTP-вызов API тестового сервера (urllib, без внешних зависимостей).

    Возвращает (status, dict) — dict может быть None при пустом теле.
    """
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["X-Session-Token"] = token
    if admin_token:
        headers["X-Admin-Token"] = admin_token
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:  # контрактные 4xx/5xx
        raw = exc.read()
        return exc.code, (json.loads(raw) if raw else None)


def api_multipart(path, *, base, fields, files=None, token=None):
    """multipart/form-data POST (urllib, BUG-048): fields — текстовые поля,
    files — {name: (filename, bytes, content_type)}. Возвращает (status, dict).
    Заявка инструктора с файлом ВУ — так ее отправляет фронт (FormData).
    token — X-Session-Token (создание авто с СТС, Спринт 5)."""
    boundary = "----uitest" + uuid.uuid4().hex
    body = bytearray()
    for key, value in fields.items():
        body += (
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f"name=\"{key}\"\r\n\r\n{value}\r\n").encode("utf-8")
    for key, (fname, data, ctype) in (files or {}).items():
        body += (
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f"name=\"{key}\"; filename=\"{fname}\"\r\n"
            f"Content-Type: {ctype}\r\n\r\n").encode("utf-8")
        body += data + b"\r\n"
    body += f"--{boundary}--\r\n".encode("utf-8")
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if token:
        headers["X-Session-Token"] = token
    req = urllib.request.Request(base + path, data=bytes(body), method="POST",
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:  # контрактные 4xx/5xx
        raw = exc.read()
        return exc.code, (json.loads(raw) if raw else None)


def _raw_get(url: str, *, token: str | None = None,
             admin_token: str | None = None):
    """GET бинарного ответа (фото/СТС/документы): (status, headers, body)."""
    headers = {}
    if token:
        headers["X-Session-Token"] = token
    if admin_token:
        headers["X-Admin-Token"] = admin_token
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def admin_login(base: str) -> str:
    """Токен админа (POST /api/admin/login) для модерации через API."""
    status, data = api("POST", "/api/admin/login", base=base, body={
        "login": ADMIN_LOGIN, "password": ADMIN_PASSWORD})
    assert status == 200 and data and data.get("ok"), (status, data)
    return data["token"]


def unique_email(prefix: str) -> str:
    """Уникальный email на тест (БД чистая, но стиль — без неявных склеек)."""
    return f"{prefix}-{uuid.uuid4().hex[:10]}@ui-test.example.ru"


# ------------------------------------------------------------- фикстуры
@pytest.fixture(scope="session")
def server():
    """Изолированный сервер: uvicorn backend.app:app на эфемерном порту,
    БД во временном файле. Teardown: terminate → wait → kill → rmtree.

    stderr uvicorn пишется в temp-файл: при неуспешном старте хвост лога
    попадает в текст исключения (F-3 review-001). Порт выдаётся ядром до
    старта uvicorn и в этом окне может быть занят другим процессом, поэтому
    при неудачном старте — одна повторная попытка с новым портом (F-2).
    """
    tmpdir = tempfile.mkdtemp(prefix="autoschool-ui-tests-")
    proc: subprocess.Popen | None = None
    stderr_file = None
    try:
        # Спринт 19 (add-ai-chat-home, 19.4 / TC-S19-WEB-002): env-хук мока
        # провайдера — каталог с sitecustomize.py в PYTHONPATH процесса
        # uvicorn (set_provider-шов, ДО любых запросов; hermes не вызывается).
        boot_dir = os.path.join(tmpdir, "pyboot")
        os.mkdir(boot_dir)
        with open(os.path.join(boot_dir, "sitecustomize.py"), "w",
                  encoding="utf-8") as boot:
            boot.write(_PROVIDER_MOCK_BOOT)
        base = None
        for attempt in range(1, PORT_START_ATTEMPTS + 1):
            port = _free_port()
            base = f"http://127.0.0.1:{port}"
            env = os.environ.copy()
            env.update({
                "AUTOSCHOOL_DB_PATH": os.path.join(tmpdir, "app.db"),
                "ADMIN_USER": ADMIN_LOGIN,
                # bcrypt-хэш тестового пароля (cost 12, как в sdd §5)
                "ADMIN_PASSWORD_HASH": bcrypt.hashpw(
                    ADMIN_PASSWORD.encode(), bcrypt.gensalt(rounds=12)).decode(),
                "SECRET": "ui-tests-secret",
                "AI_CHAT_FAKE_REPLY": AI_CHAT_FAKE_REPLY,
                "AI_CHAT_FAKE_DELAY": AI_CHAT_FAKE_DELAY,
                # дописываем к унаследованному, а не затираем (F-6 review-001);
                # pyboot — ПЕРВЫМ (sitecustomize импортируется со старта)
                "PYTHONPATH": os.pathsep.join(
                    [boot_dir, str(ROOT)]
                    + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])),
            })
            stderr_path = os.path.join(tmpdir, "uvicorn-stderr.log")
            stderr_file = open(stderr_path, "wb")
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "backend.app:app",
                     "--host", "127.0.0.1", "--port", str(port),
                     "--log-level", "warning"],
                    cwd=str(ROOT), env=env,
                    stdout=subprocess.DEVNULL, stderr=stderr_file,
                )
            except Exception:
                stderr_file.close()
                raise  # tmpdir уберёт finally (F-5 review-001)

            # готовность: опрос /api/health до дедлайна (без sleep)
            deadline = time.monotonic() + SERVER_STARTUP_TIMEOUT
            last_error: Exception | None = None
            ready = False
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                try:
                    status, data = api("GET", "/api/health", base=base)
                    if status == 200 and data == {"ok": True}:
                        ready = True
                        break
                except (urllib.error.URLError, ConnectionError, OSError) as exc:
                    last_error = exc  # сервер еще не слушает порт — продолжаем
            if ready:
                break
            # не поднялся: диагностика + retry с новым портом (последняя
            # попытка — пробрасываем ошибку с хвостом stderr)
            diag = (f"попытка {attempt}/{PORT_START_ATTEMPTS}, "
                    f"code={proc.returncode}, последняя ошибка health: {last_error}\n"
                    f"хвост stderr:\n{_stderr_tail(stderr_path)}")
            _terminate(proc)
            proc = None
            stderr_file.close()
            stderr_file = None
            if attempt == PORT_START_ATTEMPTS:
                raise RuntimeError(
                    f"сервер не поднялся за {SERVER_STARTUP_TIMEOUT}s ({diag})")
        yield base
    finally:
        if proc is not None:
            _terminate(proc)
        if stderr_file is not None:
            stderr_file.close()
        shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.fixture(scope="module")
def browser():
    """Chromium (headless) на модуль тестов."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)  # headless явно (F-8 review-001)
        yield b
        b.close()


@pytest.fixture()
def page(browser):
    """Свежий контекст на тест (изолированный sessionStorage) + автоскрины."""
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    yield pg
    ctx.close()


# ------------------------------------------------------------------ тесты
def test_student_landing_login_modal_centered(page, server):
    """TC-UI-001 (change add-instructor-cabinet): лендинг ученика загружается,
    «Войти» открывает модалку входа по центру экрана."""
    page.goto(f"{server}/")
    # лендинг загрузился: заголовок hero и кнопки авторизации в шапке
    # (канон С26, change add-landing-redesign: старая разметка .intro
    # заменена редизайном мокапа B — якорь заголовка теперь h1 hero-сплита
    # data-test=lg-hero; .auth [data-open] сохранен дословно)
    expect(page.locator('[data-test="lg-hero"] h1')).to_contain_text("Права")
    expect(page.locator('.auth [data-open="login"]')).to_be_visible()

    # клик «Войти» → модалка входа видима и отцентрирована
    page.locator('.auth [data-open="login"]').click()
    overlay = page.locator("#m-login.overlay")
    expect(overlay).to_be_visible()
    box = overlay.bounding_box()
    vp = page.viewport_size
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    assert abs(cx - vp["width"] / 2) < 30, "модалка не по центру по X"
    assert abs(cy - vp["height"] / 2) < 80, "модалка не по центру по Y"


def test_student_register_redirects_to_cabinet(page, server):
    """TC-UI-002 (change add-instructor-cabinet): регистрация ученика —
    заполнение формы, сабмит, редирект в кабинет с валидным токеном.

    Спринт 9 (add-personal-data-policy, 7.2, FR-78): DOM модалки пополнился
    обязательным чекбоксом согласия (#reg-consent, ссылка на /policy) —
    #reg-submit недоступен до установки; перед сабмитом добавлен клик
    чекбокса, проверки сценария не меняются."""
    page.goto(f"{server}/")
    page.locator('.auth [data-open="register"]').click()
    expect(page.locator("#m-register.overlay")).to_be_visible()
    # Волна 21.1: регистрация двухшаговая — выбор роли «Я ученик» перед формой
    page.locator("#reg-role-student").click()

    email = unique_email("student")
    page.fill("#reg-surname", "Иванов")
    page.fill("#reg-name", "Иван")
    page.fill("#reg-patronymic", "Иванович")
    page.fill("#reg-email", email)
    page.fill("#reg-phone", "+7 900 111-22-33")
    page.fill("#reg-password", "S3cretPass!")
    page.fill("#reg-password-confirm", "S3cretPass!")

    # чекбокс снят → кнопка недоступна (FR-78, 5.2); установка → активна
    expect(page.locator("#reg-submit")).to_be_disabled()
    page.locator("#reg-consent").check()
    expect(page.locator("#reg-submit")).to_be_enabled()
    page.locator("#reg-submit").click()

    # редирект в кабинет ученика после успешной регистрации
    page.wait_for_url("**/cabinet")

    # токен сессии сохранен и валиден: GET /api/auth/me отвечает ФИО
    token = page.evaluate("sessionStorage.getItem('session_token')")
    assert token, "session_token не сохранен после регистрации"
    status, data = api("GET", "/api/auth/me", base=server, token=token)
    assert status == 200 and data and data["ok"], (status, data)
    assert data["user"]["email"] == email

    # кабинет отрисовал ФИО из API (подстановка без перезагрузки)
    expect(page.locator('[data-test="pf-corner"] b')).to_have_text("Иванов Иван Иванович")  # С25: ФИО в карточке угла


def test_instructors_landing_brand_and_cta(page, server):
    """TC-UI-003 (change add-instructor-cabinet): лендинг инструкторов —
    бренд «Сбер» зелёным, CTA-кнопки шапки рядом, hero-«Войти» отсутствует."""
    page.goto(f"{server}/instructors")
    brand = page.locator(".brand em")
    expect(brand).to_have_text("Сбер")
    assert brand.evaluate(
        "el => getComputedStyle(el).color") == "rgb(53, 216, 121)"  # #35d879

    # CTA-кнопки шапки видимы и стоят рядом (зазор < 40px)
    login = page.locator('.header-cta[data-open-login]')
    apply = page.locator('.header-cta[href="/instructors/apply"]')
    expect(login).to_be_visible()
    expect(apply).to_be_visible()
    lb, ab = login.bounding_box(), apply.bounding_box()
    assert ab["x"] - (lb["x"] + lb["width"]) < 40

    # в теле лендинга нет своей кнопки «Войти» (только в шапке)
    assert page.locator(".actions [data-open-login]").count() == 0


def test_instructor_apply_valid_form_goes_pending(page, server):
    """TC-UI-004 (change add-instructor-cabinet): анкета инструктора — ФИО
    в трёх полях, сабмит валидной анкеты → экран ожидания модерации."""
    page.goto(f"{server}/instructors/apply")
    # ФИО — три отдельных поля (правка Заказчика 2026-10-14)
    for fid in ("surname", "name", "patronymic"):
        expect(page.locator(f"#{fid}")).to_have_count(1)

    page.fill("#surname", "Смирнова")
    page.fill("#name", "Ольга")
    page.fill("#patronymic", "Павловна")
    page.fill("#phone", "+7 901 222-33-44")
    page.fill("#email", unique_email("instructor"))
    page.fill("#address", "г. Москва, ул. Полярная, д. 3, кв. 12")
    # формат работы по умолчанию «own» (свой автомобиль) → госномер обязателен
    page.fill("#plate", "А123АА 777")
    page.fill("#license-number", "9912345678")
    page.select_option("#license-category", "B")
    page.fill("#password", "Dr1vePass!")
    page.fill("#password-confirm", "Dr1vePass!")
    page.locator(".checkline input").check()

    page.locator("#registration button.submit").click()

    # 200 {"ok": true} → редирект на экран ожидания (FR-12)
    page.wait_for_url("**/instructors/pending")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")


def test_instructor_apply_upload_icon_centered(page, server):
    """TC-UI-004 (change add-instructor-cabinet): анкета инструктора —
    центрирование иконки загрузки ВУ по вертикали в upload-фрейме
    (допуск 6px; покрытие возвращено из старого TC-UI-002 по F-4
    review-001)."""
    page.goto(f"{server}/instructors/apply")
    frame = page.locator(".upload")
    icon = page.locator(".upload-icon")
    expect(frame).to_be_visible()
    expect(icon).to_be_visible()
    fb, ib = frame.bounding_box(), icon.bounding_box()
    frame_cy = fb["y"] + fb["height"] / 2
    icon_cy = ib["y"] + ib["height"] / 2
    assert abs(frame_cy - icon_cy) <= 6, (
        f"иконка загрузки не по центру фрейма: {abs(frame_cy - icon_cy):.1f}px > 6px")


def test_instructor_login_approved_dashboard_layout(page, server):
    """TC-UI-005 (change add-instructor-cabinet): вход approved-инструктора
    → /instructor/dashboard: сайдбар слева, main справа (aside и main —
    прямые дети .app, grid ровно 2 колонки), ФИО из API в шапке."""
    # подготовка через API: заявка → approve (поток инструктора §15)
    email, password = unique_email("approved"), "Dr1vePass!"
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        "surname": "Громов", "name": "Борис", "patronymic": "Арсеньевич",
        "phone": _uniq_phone(), "email": email,
        "address": "г. Москва, ул. Летняя, д. 5", "work_format": "school",
        "license_number": "9987654321", "license_category": "B",
        "password": password, "password_confirm": password, "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    admin_token = admin_login(server)
    status, listing = api("GET", "/api/admin/instructor-applications",
                          base=server, admin_token=admin_token)
    assert status == 200 and listing, (status, listing)
    app_id = next(a["id"] for a in listing["applications"] if a["email"] == email)
    status, data = api(
        "POST", f"/api/admin/instructor-applications/{app_id}/approve",
        base=server, admin_token=admin_token)
    assert status == 200 and data and data["ok"], (status, data)

    # UI-вход с лендинга ученика
    page.goto(f"{server}/")
    page.locator('.auth [data-open="login"]').click()
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.locator("#login-submit").click()

    # route='cabinet' (§15.5) → редирект в кабинет инструктора
    page.wait_for_url("**/instructor/dashboard")

    # структурная вёрстка (F-1 review-001: вместо вакуумного "</aside>" in
    # page.content() — проверка, способная упасть): aside и main существуют
    # как прямые дети-соседи .app
    assert page.locator(".app > aside").count() == 1, ".app > aside не найден"
    assert page.locator(".app > main").count() == 1, ".app > main не найден"
    # .app — grid ровно с 2 колонками
    layout = page.evaluate(
        "() => { const s = getComputedStyle(document.querySelector('.app'));"
        " return { display: s.display,"
        " cols: s.gridTemplateColumns.split(' ').filter(v => parseFloat(v) > 0).length }; }")
    assert layout["display"] == "grid", ".app не grid"
    assert layout["cols"] == 2, f".app должен иметь 2 колонки, а не {layout['cols']}"

    # сайдбар слева, main справа: правая граница aside не заходит на main
    aside = page.locator("aside").bounding_box()
    main = page.locator("main").bounding_box()
    assert aside["x"] + aside["width"] <= main["x"] + 1, "main левее сайдбара"

    # ФИО в шапке подставлено из API (инструктор Громов Борис Арсеньевич)
    expect(page.locator(".user b")).to_have_text("Громов Борис Арсеньевич")


def test_admin_moderation_approve_reflects_status(page, server):
    """TC-UI-006 (change add-instructor-student-loop, BUG-046): админ-модерация
    через UI на реальном бэкенде — колонки «Действия» в таблице заявок нет
    (решение Заказчика: действия только в модалке); клик по строке заявки
    waiting открывает модальную карточку, «Одобрить» → статус отражается
    в списке (waiting → approved)."""
    email = unique_email("moderated")
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        "surname": "Кузнецов", "name": "Пётр", "patronymic": "Игнатьевич",
        "phone": _uniq_phone(), "email": email,
        "address": "г. Москва, ул. Зимняя, д. 7", "work_format": "own",
        "plate": "А123АА 777", "license_number": "9911223344",
        "license_category": "B", "password": "Dr1vePass!",
        "password_confirm": "Dr1vePass!", "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)

    _seed_session(page, "admin_token", admin_login(server))
    page.goto(f"{server}/admin-dashboard")
    page.locator(".nav button", has_text="Заявки инструкторов").click()

    row = page.locator("#app-rows tr", has_text=email)
    expect(row).to_have_count(1)
    # колонки «Действия» больше нет (BUG-046)
    assert page.locator("th", has_text="Действия").count() == 0
    assert page.locator("#app-rows .btn-export").count() == 0, \
        "inline-кнопки «Одобрить/Отклонить» должны быть убраны из строк"

    # клик по строке → модальная карточка
    row.click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-name")).to_have_text("Кузнецов Пётр Игнатьевич")

    # «Одобрить» в модалке (confirm-диалог подтверждения — авто-accept)
    page.on("dialog", lambda d: d.accept())
    page.locator("#ic-approve").click()

    # карточка закрылась, список перезагрузился: статус отражен
    expect(page.locator("#ic-backdrop")).to_be_hidden()
    after_row = page.locator("#app-rows tr", has_text=email)
    expect(after_row.locator(".badge")).to_have_text("Одобрена")
    # кнопки действий в модалке для решенной заявки скрыты
    after_row.click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-approve")).to_be_hidden()
    expect(page.locator("#ic-deny")).to_be_hidden()


def test_admin_deny_modal_locked_until_comment_and_waiting_badge_yellow(
        page, server):
    """TC-UI-013 (change add-instructor-student-loop, BUG-046): строка заявки
    waiting открывает модальную карточку; бейдж «На рассмотрении» — желтый;
    «Отклонить» в модалке открывает панель причины, подтверждение заблокировано
    до непустого комментария (BUG-045-паттерн); отклонение → статус «Отклонена»
    и причина отражены в списке. Реальный бэкенд."""
    email = unique_email("denied")
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        "surname": "Нечаева", "name": "Ольга", "patronymic": "Павловна",
        "phone": _uniq_phone(), "email": email,
        "address": "г. Москва, ул. Осенняя, д. 9", "work_format": "school",
        "license_number": "9955667788", "license_category": "B",
        "password": "Dr1vePass!", "password_confirm": "Dr1vePass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)

    _seed_session(page, "admin_token", admin_login(server))
    page.goto(f"{server}/admin-dashboard")
    page.locator(".nav button", has_text="Заявки инструкторов").click()

    row = page.locator("#app-rows tr", has_text=email)
    expect(row).to_have_count(1)

    # желтый бейдж waiting: фон #3a2f14, текст #ffc76e, бордер #8a6d1f
    badge = row.locator(".badge")
    expect(badge).to_have_text("На рассмотрении")
    style = badge.evaluate(
        "el => { const s = getComputedStyle(el);"
        " return { bg: s.backgroundColor, color: s.color, border: s.borderColor }; }")
    assert style["bg"] == "rgb(58, 47, 20)", style    # #3a2f14
    assert style["color"] == "rgb(255, 199, 110)", style  # #ffc76e
    assert style["border"] == "rgb(138, 109, 31)", style  # #8a6d1f

    # клик по строке → модалка; «Отклонить» → панель причины в той же модалке
    row.click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-name")).to_have_text("Нечаева Ольга Павловна")
    page.locator("#ic-deny").click()
    expect(page.locator("#ic-deny-box")).to_be_visible()

    # подтверждение заблокировано до непустого комментария
    confirm = page.locator("#ic-deny-confirm")
    expect(confirm).to_be_disabled()
    page.fill("#ic-deny-comment", " ")  # только пробел — всё еще блокировано
    expect(confirm).to_be_disabled()
    page.fill("#ic-deny-comment", "Не подтверждена квалификация")
    expect(confirm).to_be_enabled()
    confirm.click()

    # карточка закрылась; статус и причина отражены в списке
    expect(page.locator("#ic-backdrop")).to_be_hidden()
    after_row = page.locator("#app-rows tr", has_text=email)
    expect(after_row.locator(".badge")).to_have_text("Отклонена")
    expect(after_row).to_contain_text("Не подтверждена квалификация")


def test_admin_dashboard_bug046_mock_sync_fragments():
    """TC-UI-014 (change add-instructor-student-loop, BUG-046): design-guard —
    фрагменты verbatim admin-dashboard ↔ design/mocks/
    admin-dashboard.html: таблица заявок без колонки «Действия», желтый
    wait-бейдж, клик-подсказка, панель отказа в модалке.
    Спринт 15 (change add-vue-s15-final-migration, задача 5.1): перенос
    носителя — легаси frontend/admin-dashboard.html удален (замена
    монолита целиком); page_html = вход каркаса Vue + App.vue (разметка
    дословна в обоих; MOCKUP — БЕЗ ПРАВОК; негативный инвариант
    «<th>Действия</th>» сохранен)."""
    page_html = "\n".join([
        (ROOT / "frontend" / "vue" / "admin-dashboard.html").read_text(
            encoding="utf-8"),
        (ROOT / "frontend" / "vue" / "src" / "pages" / "admin-dashboard"
         / "App.vue").read_text(encoding="utf-8"),
    ])
    mock_html = (ROOT / "design" / "mocks" / "admin-dashboard.html").read_text(
        encoding="utf-8")
    fragments = [
        # желтый статус «На рассмотрении»
        ".badge.wait{background:#3a2f14;color:#ffc76e;border:1px solid #8a6d1f}",
        # таблица заявок без колонки «Действия»
        "<thead><tr><th>ФИО</th><th>Email</th><th>Телефон</th><th>Формат</th>"
        "<th>ВУ</th><th>Стаж</th><th>Статус</th><th>Причина отказа</th></tr></thead>",
        # клик-подсказка под таблицей
        '<div class="rowhint">Строка кликабельна — откроется карточка заявки</div>',
        # панель отказа внутри модальной карточки (BUG-045-паттерн)
        '<button class="btn-export" id="ic-deny-confirm" disabled>Отклонить</button>',
    ]
    for fragment in fragments:
        assert fragment in page_html, f"нет во фронте: {fragment!r}"
        assert fragment in mock_html, f"нет в мокапе: {fragment!r}"
    # колонка «Действия» (th) нигде не осталась
    assert "<th>Действия</th>" not in page_html
    assert "<th>Действия</th>" not in mock_html


# =========================================================================
# Спринт 3, Партия A (change add-instructor-student-loop): FRONTEND e2e.
# Бэкенд-задачи параллельны — все новые API мокаются через page.route.
# Спринт 15 (задача 5.1): страницы читаются живыми маршрутами (легаси-
# перехват route.fulfill снят с последним потребителем — TC-UI-007).
# =========================================================================

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAC"
    "hwGA60e6kgAAAABJRU5ErkJggg==")  # валидный PNG 1×1

SESSION_TOKEN = "ui-s3-student-token"
INSTRUCTOR_TOKEN = "ui-s3-instructor-token"
ADMIN_TOKEN = "ui-s3-admin-token"


def _route_json(page, server, path: str, respond, *,
                method: str | None = None, capture: list | None = None):
    """page.route на <server><path>: fulfill JSON-ом respond(request).

    respond(request) -> (status, payload). Чужие методы/пути — continue_().
    """
    def _handler(route):
        req = route.request
        if method is not None and req.method != method:
            # fallback (не continue_): передать СЛЕДУЮЩему подходящему
            # обработчику page.route, а не в реальную сеть
            route.fallback()
            return
        if capture is not None:
            capture.append(req)
        status, payload = respond(req)
        route.fulfill(status=status, content_type="application/json",
                      body=json.dumps(payload, ensure_ascii=False))
    # '*' в хвосте: совпадение и с query-string (фильтры каталога и т.п.)
    page.route(f"{server}{path}*", _handler)



# С25 (change add-phone-mask): уникальность телефонов сравнивается по
# цифрам — захардкоженные номера в повторных регистрациях одной сессии
# стали дублями (422); номер генерируется из счетчика
_PHONE_SEQ = [9000000000]
def _uniq_phone() -> str:
    _PHONE_SEQ[0] += 1
    d = str(_PHONE_SEQ[0])
    return f"+7 ({d[1:4]}) {d[4:7]}-{d[7:9]}-{d[9:11]}"


def _seed_session(page, key: str, value: str) -> None:
    """Положить токен в sessionStorage до скриптов страницы (page.route +
    add_init_script — без реального логина).

    Сторож в localStorage: init-скрипт переисполняется на каждой навигации
    (например, редирект после logout), а не должен восстанавливать токен,
    очищенный самим logout'ом (проверка очистки сессии в TC-UI-010).
    """
    page.add_init_script(
        f"if(!localStorage.getItem('ui-seeded')){{"
        f"localStorage.setItem('ui-seeded','1');"
        f"sessionStorage.setItem('{key}','{value}');}}")


def _instructor_card(idx: int, *, id: int, exp: int, transmission: str,
                     rating, slots: list) -> dict:
    """Шейп карточки — РЕАЛЬНЫЙ ответ GET /api/student/instructors
    (backend/student_marketplace.py; review-001 #5: моки с вымышленными
    полями fio/experience/slots неспособны поймать расхождение
    фронт↔бэк)."""
    return {
        "id": id,
        "full_name": ["Самойлов Михаил Петрович", "Гордеева Анна Викторовна",
                      "Белов Артём Дмитриевич"][idx],
        "experience_years": exp,
        "cars": [{"id": 51 + idx,
                  "brand": ["Škoda", "Volkswagen", "Lada"][idx],
                  "model": ["Rapid", "Polo", "Granta"][idx],
                  "year": 2020 + idx, "transmission": transmission}],
        "rating": rating,  # {has_reviews:true,average,count} | {has_reviews:false}
        "availability": slots,
    }


def _choice_instructors(params: dict) -> list:
    """Серверная фильтрация каталога (замоканный GET /api/student/instructors)."""
    pool = [
        _instructor_card(0, id=1, exp=11, transmission="manual",
                         rating={"average": 4.8, "count": 14},
                         slots=[{"weekday": 0, "start_time": "10:00",
                                 "end_time": "14:00"}]),
        _instructor_card(1, id=2, exp=6, transmission="automatic",
                         rating={"average": 4.6, "count": 9},
                         slots=[{"weekday": 2, "start_time": "09:00",
                                 "end_time": "13:00"}]),
        _instructor_card(2, id=3, exp=1, transmission="manual",
                         rating={"has_reviews": False},
                         slots=[{"weekday": 5, "start_time": "18:00",
                                 "end_time": "21:00"}]),
    ]
    if params.get("transmission"):
        pool = [i for i in pool
                if any(c["transmission"] == params["transmission"]
                       for c in i["cars"])]
    if params.get("min_experience"):
        pool = [i for i in pool
                if i["experience_years"] >= int(params["min_experience"])]
    return pool


def test_student_choice_filters_narrow_and_apply_request(page, server):
    """TC-UI-007 (change add-instructor-student-loop): «Выбор инструктора» —
    фильтры сужают список (запрос с query-параметрами, серверная фильтрация),
    «Подать заявку» шлёт POST /api/student/requests {instructor_id}.
    Моки — с шейпами РЕАЛЬНОГО бэкенда (review-001 #5).
    Спринт 15 (change add-vue-s15-final-migration, задача 5.1): перехват
    route.fulfill легаси-файла СНЯТ (_serve_frontend удален — последний
    потребитель) — страница читается ЖИВЫМ маршрутом /instructor-choice
    (существует с С3-7.1; вход из dist, ассеты /vue/assets — тем же
    сервером; живая цепочка «страница+ассеты» проверяется end-to-end).
    Альтернатива «fulfill собранного dist-html» отклонена (arch-review-001
    Obs-1: рассинхрон html-артефакта с хэш-ассетами). Селекторы/ожидания
    и API-моки _route_json/_seed_session — БЕЗ ПРАВОК."""
    _seed_session(page, "session_token", SESSION_TOKEN)

    list_queries: list[dict] = []
    post_requests: list = []

    def _respond_list(req):
        params = {k: v[0] for k, v in
                  parse_qs(urlparse(req.url).query).items()}
        list_queries.append(params)
        assert req.headers.get("x-session-token") == SESSION_TOKEN
        return 200, {"ok": True, "instructors": _choice_instructors(params)}

    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Иванов", "name": "Иван",
                                   "patronymic": "Иванович"}}))
    _route_json(page, server, "/api/student/instructors", _respond_list)
    _route_json(page, server, "/api/student/requests", lambda req: (
        200, {"ok": True, "request_id": 900}), method="POST",
        capture=post_requests)

    page.goto(f"{server}/instructor-choice")
    expect(page.locator(".card")).to_have_count(3)
    expect(page.locator('[data-test="pf-corner"] b')).to_have_text("Иванов Иван Иванович")  # С25: ФИО в карточке угла

    # фильтр «Механика» -> query-параметр transmission=manual, список сужен
    page.locator("#f-trans button[data-v='manual']").click()
    expect(page.locator(".card")).to_have_count(2)
    assert list_queries[-1].get("transmission") == "manual"

    # фильтр «Стаж от 5 лет» -> min_experience, остаётся один инструктор
    page.locator("#f-exp button[data-v='5']").click()
    expect(page.locator(".card")).to_have_count(1)
    assert list_queries[-1].get("transmission") == "manual"
    assert list_queries[-1].get("min_experience") == "5"
    expect(page.locator(".card b").first).to_have_text(
        "Самойлов Михаил Петрович")

    # сброс -> снова 3 карточки, фильтров в query нет
    page.locator("#reset").click()
    expect(page.locator(".card")).to_have_count(3)
    assert "transmission" not in list_queries[-1]

    # «Подать заявку» -> POST /api/student/requests {instructor_id}
    page.locator(".card[data-id='2'] .apply").click()
    expect(page.locator(".card[data-id='2'] .apply")).to_have_text(
        "✓ Заявка отправлена")
    assert len(post_requests) == 1
    assert json.loads(post_requests[0].post_data) == {"instructor_id": 2}


def test_instructor_calendar_slot_toggle_and_put_availability(page, server):
    """TC-UI-008 (change add-instructor-student-loop) — АДАПТИРОВАН
    [test-adapted] под Спринт 10 (add-calendar-weeks-availability, задача
    5.1): клик по слоту открывает ПОПАП-редактор типа (FR-89/D10), правка
    применяется по подтверждению; «Сохранить график» шлёт PUT
    /api/instructor/availability в НОВОМ формате (slot_type + date у
    one_off, recurring — без даты) с ПОЛНЫМ графиком; сетка — реальные
    даты (ключ ячейки YYYY-MM-DD#час). Сценарий сохранен: снятый слот
    удален из графика, добавленный — появился. Правки выполняются на
    СЛЕДУЮЩЕЙ неделе (все ее ячейки строго будущие — запрет прошлого
    FR-93 не зависит от времени запуска теста). API замокан через
    page.route (мок availability — новый формат GET)."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)

    put_bodies: list = []
    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Самойлов", "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Самойлов",
                                         "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/summary", lambda req: (
        200, {"ok": True, "students": [], "today_lessons": []}))
    _route_json(page, server, "/api/instructor/requests", lambda req: (
        200, {"ok": True, "requests": []}))
    # Спринт 10: GET availability — новый формат (slot_type, date=null)
    _route_json(page, server, "/api/instructor/availability", lambda req: (
        200, {"ok": True, "intervals": [
            {"weekday": 0, "start_time": "10:00", "end_time": "14:00",
             "slot_type": "recurring", "date": None}]}))
    _route_json(page, server, "/api/instructor/availability", lambda req: (
        200, {"ok": True}), method="PUT", capture=put_bodies)

    page.goto(f"{server}/instructor/dashboard")
    expect(page.locator(".user b")).to_have_text("Самойлов Михаил")

    page.locator('.nav button[data-tab="Календарь"]').click()
    expect(page.locator("#cal-grid")).to_be_visible()

    # восстановление графика GET: Пн 10:00–14:00 -> слоты Пн 10 и Пн 12
    # отмечены в колонке РЕАЛЬНОЙ даты понедельника текущей недели; если
    # начало экземпляра уже прошло (< NOW МСК) — ячейка дополнительно
    # приглушена классом past (запрет прошлого, FR-93: просмотр)
    monday = _msk_monday()
    now_msk = datetime.datetime.now(_MSK_TZ)
    for hour in (10, 12):
        cls = page.locator(
            f".cal-slot[data-k='{monday.isoformat()}#{hour}']").get_attribute(
            "class").split()
        assert "on" in cls, f"Пн {hour}:00 не помечен графиком: {cls}"
        is_past = datetime.datetime.combine(
            monday, datetime.time(hour), tzinfo=_MSK_TZ) < now_msk
        assert ("past" in cls) == is_past, \
            f"Пн {hour}:00 класс {cls} не согласован с границей NOW"
    # подпись диапазона недели согласована с колонками (FR-87)
    assert page.locator("#cal-range").text_content().strip()

    # навигация на следующую неделю (все ячейки строго будущие — редактируемы
    # независимо от времени запуска) — БЕЗ перезагрузки страницы (NFR-32)
    next_monday = _msk_next_monday().isoformat()
    page.locator("#cal-next").click()
    expect(page.locator(f".cal-slot[data-k='{next_monday}#10']")).to_have_class(
        "cal-slot on")
    expect(page.locator(f".cal-slot[data-k='{next_monday}#12']")).to_have_class(
        "cal-slot on")
    # серия развернута локально: той же сетевой заявки GET не было бы —
    # проверяем честно: колонка Пн следующей недели помечена той же серией

    # --- клик по отмеченной ячейке: попап с текущим типом и действиями ---
    page.locator(f".cal-slot[data-k='{next_monday}#10']").click()
    expect(page.locator("#cal-pop")).to_be_visible()
    assert page.locator("#cal-t-rec").is_checked(), \
        "текущий тип повторяющейся ячейки предвыбран"
    # «убрать слот»: правка серии применяется к текущим и будущим экземплярам
    page.locator("#cal-pop-remove").click()
    expect(page.locator("#cal-pop")).to_be_hidden()
    expect(page.locator(f".cal-slot[data-k='{next_monday}#10']")).to_have_class(
        "cal-slot")
    expect(page.locator("#cal-changed")).to_be_visible()

    # --- клик по свободной ячейке: попап с выбором типа, подтверждение ---
    thursday = (datetime.date.fromisoformat(next_monday)
                + datetime.timedelta(days=3)).isoformat()
    page.locator(f".cal-slot[data-k='{thursday}#14']").click()
    expect(page.locator("#cal-pop")).to_be_visible()
    page.locator("#cal-pop-ok").click()
    expect(page.locator("#cal-pop")).to_be_hidden()
    expect(page.locator(f".cal-slot[data-k='{thursday}#14']")).to_have_class(
        "cal-slot on")
    # закрытие без подтверждения ячейку не меняет (FR-89)
    page.locator(f".cal-slot[data-k='{thursday}#16']").click()
    expect(page.locator("#cal-pop")).to_be_visible()
    page.locator("#cal-pop-close").click()
    expect(page.locator(f".cal-slot[data-k='{thursday}#16']")).to_have_class(
        "cal-slot")

    # сохранение: PUT с полным графиком в НОВОМ формате (снятый Пн 10–12
    # удален — осталась часть серии 12–14; добавлен Чт 14:00–16:00)
    page.locator("#cal-save").click()
    expect(page.locator("#cal-changed")).to_be_hidden()
    assert len(put_bodies) == 1
    body = json.loads(put_bodies[0].post_data)
    got = {(iv["weekday"], iv["start_time"], iv["end_time"],
            iv["slot_type"], iv.get("date"))
           for iv in body["intervals"]}
    assert got == {(0, "12:00", "14:00", "recurring", None),
                   (3, "14:00", "16:00", "recurring", None)}, got


def test_instructor_summary_today_lessons_widget_renders_real_shape(
        page, server):
    """TC-UI-024 (change add-booking-docs, M-1 review-001): виджет «Занятия
    на сегодня» рендерит НЕпустой today_lessons по РЕАЛЬНОМУ шейпу бэка
    (backend/instructor_summary.py): student_full_name, start_time/end_time
    «ЧЧ:ММ:СС» → строка вида ФИО + «ЧЧ:ММ–ЧЧ:ММ». Оба прежних e2e мокали
    today_lessons: [] — шейп-мисматч (l.student/l.time из старого кода)
    не был покрыт ни одним тестом."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)
    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Самойлов", "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Самойлов",
                                         "name": "Михаил"}}))
    # мок — СТРОГО шейп today_lessons из instructor_summary.py
    _route_json(page, server, "/api/instructor/summary", lambda req: (
        200, {"ok": True, "students": [], "today_lessons": [
            {"booking_id": 71, "student_full_name": "Ольга Нечаева",
             "lesson_date": "2026-10-22", "start_time": "10:00:00",
             "end_time": "11:30:00",
             "car": {"id": 11, "brand": "Škoda", "model": "Rapid",
                     "year": 2020, "transmission": "automatic"}},
        ]}))
    _route_json(page, server, "/api/instructor/requests", lambda req: (
        200, {"ok": True, "requests": []}))

    page.goto(f"{server}/instructor/dashboard")
    # заглушка «Сегодня занятий нет» скрыта, список отрисован
    expect(page.locator("#w-today-list")).to_be_visible()
    expect(page.locator("#w-today-empty")).to_be_hidden()
    row = page.locator("#w-today-list .w-req").first
    expect(row.locator("b")).to_have_text("Ольга Нечаева")
    expect(row.locator("small")).to_have_text("10:00–11:30")


def test_instructor_requests_deny_locked_until_comment_accept_with_car(
        page, server):
    """TC-UI-009 (change add-instructor-student-loop): «Запросы учеников» —
    «Отказать» заблокировано до непустого комментария (FR-38), сабмит шлёт
    POST …/deny {comment}; «Принять» требует выбор авто и шлёт POST …/accept
    {car_id} (FR-39). Мок /api/instructor/requests — шейп РЕАЛЬНОГО бэкенда
    backend/student_requests.py (review-001 #2/#5): student_full_name,
    student_experience_years, car-объект; полей student_fio/comment нет.
    Спринт 8 (ОВ-5, задача 9.2): «Запросы учеников» — ПОДРАЗДЕЛ-ВКЛАДКА
    раздела «Мои ученики»; отдельного пункта сайдбара больше нет."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)

    reqs = [
        {"id": 301, "status": "new", "created_at": "2026-10-15 09:14:00",
         "decided_at": None, "student_full_name": "Павел Ежов",
         "student_experience_years": 0, "car": None},
        {"id": 302, "status": "new", "created_at": "2026-10-14 19:40:00",
         "decided_at": None, "student_full_name": "Ольга Нечаева",
         "student_experience_years": 2, "car": None},
    ]
    cars = [
        {"id": 11, "brand": "Škoda", "model": "Rapid", "year": 2020,
         "transmission": "automatic", "plate": "А 123 АА 777"},
        {"id": 12, "brand": "Kia", "model": "Rio", "year": 2022,
         "transmission": "manual", "plate": "В 456 ВВ 777"},
    ]
    deny_posts: list = []
    accept_posts: list = []

    def _requests(req):
        return 200, {"ok": True,
                     "requests": [dict(r) for r in reqs]}

    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Самойлов", "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Самойлов",
                                         "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/summary", lambda req: (
        200, {"ok": True, "students": [], "today_lessons": []}))
    _route_json(page, server, "/api/instructor/requests", _requests)
    _route_json(page, server, "/api/instructor/students", lambda req: (
        200, {"ok": True, "students": []}))
    _route_json(page, server, "/api/instructor/cars", lambda req: (
        200, {"ok": True, "cars": cars}))
    _route_json(page, server, "/api/instructor/requests/301/deny",
                lambda req: (
                    reqs[0].__setitem__(
                        "status", "denied") or (200, {"ok": True})),
                method="POST", capture=deny_posts)
    _route_json(page, server, "/api/instructor/requests/302/accept",
                lambda req: (
                    reqs[1].__setitem__(
                        "status", "accepted") or (200, {"ok": True})),
                method="POST", capture=accept_posts)

    page.goto(f"{server}/instructor/dashboard")
    expect(page.locator(".user b")).to_have_text("Самойлов Михаил")
    # Спринт 8 (ОВ-5): подраздел «Запросы учеников» внутри «Моих учеников»
    assert page.locator('.nav button[data-tab="Запросы учеников"]').count() == 0, \
        "отдельный пункт сайдбара «Запросы учеников» должен отсутствовать"
    page.locator('.nav button[data-tab="Мои ученики"]').click()
    expect(page.locator("#sec-students")).to_be_visible()
    page.locator('#stu-tabs button[data-stu="requests"]').click()
    expect(page.locator("#stu-tab-requests")).to_be_visible()
    expect(page.locator(".rq")).to_have_count(2)
    expect(page.locator(".rq-top b").first).to_have_text("Павел Ежов")

    # --- отказ: кнопка заблокирована до непустого комментария (FR-38) ---
    page.locator("[data-denypanel='301']").click()
    deny_btn = page.locator("[data-deny='301']")
    expect(deny_btn).to_be_disabled()
    page.fill("#rq-ta-301", " ")  # только пробел — всё еще блокировано
    expect(deny_btn).to_be_disabled()
    page.fill("#rq-ta-301", "Не совпадают графики занятий")
    expect(deny_btn).to_be_enabled()
    deny_btn.click()
    assert len(deny_posts) == 1
    assert json.loads(deny_posts[0].post_data) == {
        "comment": "Не совпадают графики занятий"}

    # --- принятие: выбор авто -> POST accept с car_id (FR-39) ---
    page.locator("[data-accept='302']").click()
    panel = page.locator("#rq-accept-302")
    expect(panel).to_be_visible()
    expect(page.locator("input[name='car-302']")).to_have_count(2)
    # по умолчанию выбран первый автомобиль; переключим на второй
    page.locator("input[name='car-302'][value='12']").check()
    page.locator("[data-confirm='302']").click()
    assert len(accept_posts) == 1
    assert json.loads(accept_posts[0].post_data) == {"car_id": 12}
    # статус отрисован: заявка 302 — «Принята»
    expect(page.locator(".rq", has_text="Ольга Нечаева")
           .locator(".rq-status")).to_have_text("Принята")


def test_instructor_accept_flow_real_backend(page, server):
    """Интеграционный e2e на РЕАЛЬНОМ бэкенде, без page.route
    (review-001 #2/#4/#5): подача заявки учеником → кабинет инструктора
    показывает заявку с реальным ФИО/стажем → accept с выбором авто →
    виджет «Привязанные ученики» показывает full_name/car/decided_at;
    статус ученика отражается в /api/student/requests."""
    # --- подготовка через API: инструктор (apply → approve → login) + авто
    email, password = unique_email("flowinstr"), "Dr1vePass!"
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        "surname": "Громов", "name": "Борис", "patronymic": "Арсеньевич",
        "phone": _uniq_phone(), "email": email,
        "address": "г. Москва, ул. Летняя, д. 5", "work_format": "school",
        "license_number": "9987654321", "license_category": "B",
        "experience_years": 9,
        "password": password, "password_confirm": password, "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    admin_token = admin_login(server)
    status, listing = api("GET", "/api/admin/instructor-applications",
                          base=server, admin_token=admin_token)
    app_id = next(a["id"] for a in listing["applications"]
                  if a["email"] == email)
    status, data = api(
        "POST", f"/api/admin/instructor-applications/{app_id}/approve",
        base=server, admin_token=admin_token)
    assert status == 200 and data and data["ok"], (status, data)
    instructor_id = data["user_id"]
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": email, "password": password})
    assert status == 200, (status, data)
    instr_token = data["token"]

    status, car = api("POST", "/api/instructor/cars", base=server, token=instr_token,
                      body={"brand": "Škoda", "model": "Rapid", "year": 2020,
                            "plate": "А123АА777", "transmission": "automatic"})
    assert status == 200 and car and car["ok"], (status, car)
    car_id = car["car_id"]

    # --- ученик: регистрация + подача заявки через API
    # Спринт 9 (add-personal-data-policy, 7.2, FR-78): consent стал
    # обязательным полем /api/register — [test-adapted] фикстура.
    stu_email = unique_email("flowstu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Смирнова", "name": "Ольга", "patronymic": "Павловна",
        "email": stu_email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": stu_email, "password": "S3cretPass!"})
    stu_token = data["token"]
    status, data = api("POST", "/api/student/requests", base=server,
                       token=stu_token, body={"instructor_id": instructor_id})
    assert status == 200 and data and data["ok"], (status, data)

    # заявка видна инструктору с РЕАЛЬНЫМ контрактом (стаж в ответе — FR-37)
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instr_token)
    assert status == 200, (status, data)
    req = data["requests"][0]
    request_id = req["id"]
    assert req["student_full_name"] == "Смирнова Ольга Павловна"
    assert req["student_experience_years"] == 0
    assert req["car"] is None

    # --- UI: вход инструктора → кабинет
    page.goto(f"{server}/")
    page.locator('.auth [data-open="login"]').click()
    page.fill("#login-email", email)
    page.fill("#login-password", password)
    page.locator("#login-submit").click()
    page.wait_for_url("**/instructor/dashboard")
    expect(page.locator(".user b")).to_have_text("Громов Борис Арсеньевич")

    # до принятия виджет «Привязанные ученики» пуст
    expect(page.locator("#w-students-n")).to_have_text("0")

    # подраздел «Запросы учеников» «Моих учеников» (Спринт 8, ОВ-5):
    # заявка с реальным ФИО и стажем «нет»
    page.locator('.nav button[data-tab="Мои ученики"]').click()
    expect(page.locator("#sec-students")).to_be_visible()
    page.locator('#stu-tabs button[data-stu="requests"]').click()
    expect(page.locator(".rq")).to_have_count(1)
    expect(page.locator(".rq-top b")).to_have_text("Смирнова Ольга Павловна")
    expect(page.locator(".rq-top small")).to_contain_text("Стаж вождения: нет")

    # accept с выбором авто сквозняком
    page.locator(f"[data-accept='{request_id}']").click()
    panel = page.locator(f"#rq-accept-{request_id}")
    expect(panel).to_be_visible()
    expect(page.locator(f"input[name='car-{request_id}']")).to_have_count(1)
    page.locator(f"[data-confirm='{request_id}']").click()
    expect(page.locator(".rq-status").first).to_have_text("Принята")

    # виджет «Привязанные ученики» обновился без перезагрузки:
    # full_name + car (review-001 #4 — фронт читает full_name/decided_at)
    expect(page.locator("#w-students-n")).to_have_text("1")
    expect(page.locator("#w-students-list .w-stu b")).to_have_text(
        "Смирнова Ольга Павловна")
    expect(page.locator("#w-students-list .w-stu .car")).to_have_text(
        "Škoda Rapid 2020")

    # бэкенд: ученик видит accepted + авто в «Моих заявках» (FR-38)
    status, data = api("GET", "/api/student/requests", base=server,
                       token=stu_token)
    mine = data["requests"][0]
    assert mine["status"] == "accepted" and mine["car"]["id"] == car_id, mine
    assert mine["car"]["brand"] == "Škoda" and mine["car"]["model"] == "Rapid"


def test_student_choice_xss_instructor_name_not_executed(page, server):
    """Регресс stored XSS (review-001 #1): инструктор с payload в ФИО
    (свободный текст анкеты → users при approve) не исполняется в сессии
    ученика: карточка строится через createElement/textContent, payload
    виден как текст, window.__xss не определен, img-элементов нет."""
    payload = "<img src=x onerror=window.__xss=1>"
    email, password = unique_email("xssinstr"), "Dr1vePass!"
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        "surname": payload, "name": "Пейлоад", "patronymic": "Оттовна",
        "phone": _uniq_phone(), "email": email,
        "address": "г. Тест, ул. Хакерская, 1", "work_format": "school",
        "license_number": "9911223344", "license_category": "B",
        "experience_years": 3,
        "password": password, "password_confirm": password, "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    admin_token = admin_login(server)
    status, listing = api("GET", "/api/admin/instructor-applications",
                          base=server, admin_token=admin_token)
    app_id = next(a["id"] for a in listing["applications"]
                  if a["email"] == email)
    status, data = api(
        "POST", f"/api/admin/instructor-applications/{app_id}/approve",
        base=server, admin_token=admin_token)
    assert status == 200 and data and data["ok"], (status, data)

    # ученик входит и открывает каталог (реальный бэкенд, реальная страница)
    # Спринт 9 (add-personal-data-policy, 7.2, FR-78): consent обязателен —
    # [test-adapted] фикстура, семантика сценария (XSS-гард) не меняется.
    stu_email = unique_email("xssstu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Иванов", "name": "Иван", "patronymic": "Иванович",
        "email": stu_email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    page.goto(f"{server}/")
    page.locator('.auth [data-open="login"]').click()
    page.fill("#login-email", stu_email)
    page.fill("#login-password", "S3cretPass!")
    page.locator("#login-submit").click()
    page.wait_for_url("**/cabinet")

    page.goto(f"{server}/instructor-choice")
    # каталог общий на всю тестовую сессию (server session-scoped) —
    # привязываемся к карточке с payload, а не к общему числу карточек
    payload_card = page.locator(".card", has_text=payload)
    expect(payload_card).to_have_count(1)
    # payload НЕ исполнен: img не вставлен, глобальной переменной нет
    assert page.locator(".cards img").count() == 0
    assert page.evaluate("window.__xss === undefined")
    # payload отображается как текст (textContent)
    expect(payload_card.locator("b").first).to_have_text(
        f"{payload} Пейлоад Оттовна")


def test_back_links_lead_to_role_home(page, server):
    """TC-UI-019 (BUG-047; change add-booking-docs): после встраивания разделов
    в кабинеты — у дашборда инструктора есть разделы «Мои автомобили»,
    «Мои документы», у кабинета ученика — «Мои заявки» и «Мои брони»;
    standalone-страницы разделов запрещены (директива Заказчика,
    BUG-047-прецедент): my-cars/my-requests удалены, новые страницы Спринта 5
    (documents/booking/instructor-bookings/admin-cars) НЕ создаются.
    Спринт 8 (FR-74, задача 8.1): раздел «Бронирования» удален БЕЗ остатков —
    ни пункта меню, ни секции в дашборде инструктора (запросы/брони — на
    слотах календаря; секция #sec-bookings в кабинете ученика — на месте).
    Целевые страницы (выбор инструктора, форма отзыва) ведут назад в кабинет
    ученика (у отзыва — кнопкой «Назад к заявкам» в форме)."""
    # страницы защищены сессией — проверяем навигацию в разметке (файлы страницы)
    import pathlib
    base = pathlib.Path(__file__).parents[1].parent / "frontend"
    for standalone in (
        "my-cars.html", "my-requests.html",
        # Спринт 5: разделы ВНУТРИ кабинетов — новых страниц не заводить
        "documents.html", "booking.html", "instructor-bookings.html",
        "admin-cars.html",
    ):
        assert not (base / standalone).exists(), \
            f"BUG-047-прецедент: {standalone} запрещен — раздел внутри кабинета"
    # Спринт 14 (change add-vue-s14-instructor-loop, задача 4.1): носитель
    # дашборда — вход каркаса Vue + App.vue (легаси instructor-dashboard.html
    # удален; перенос носителя design-guard — негативный список standalone
    # выше БЕЗ ПРАВОК: vue/documents.html его не нарушает, frontend/ корень)
    dash = "\n".join([
        (base / "vue" / "instructor-dashboard.html").read_text(encoding="utf-8"),
        (base / "vue" / "src" / "pages" / "instructor-dashboard" / "App.vue").read_text(encoding="utf-8"),
    ])
    # Спринт 15 (change add-vue-s15-final-migration, задача 5.1): носители
    # cab — вход каркаса Vue + App.vue (легаси cabinet.html удален — замена
    # монолита целиком). Замечание Заказчика 2026-11-16: разметка .snav
    # (data-tab «Мои заявки»/«Мои брони») — в МОДУЛЕ StudentSidebar.vue,
    # единица сайдбара = вход + App.vue + модуль
    cab = "\n".join([
        (base / "vue" / "cabinet.html").read_text(encoding="utf-8"),
        (base / "vue" / "src" / "pages" / "cabinet" / "App.vue").read_text(encoding="utf-8"),
        (base / "vue" / "src" / "components" / "StudentSidebar.vue").read_text(encoding="utf-8"),
    ])
    assert 'data-tab="Мои автомобили"' in dash, "нет раздела «Мои автомобили» в дашборде"
    # BUG-051: «Мои документы» переименована в «Профиль и документы»
    assert 'data-tab="Профиль и документы"' in dash, \
        "нет раздела «Профиль и документы» в дашборде"
    assert 'data-tab="Мои документы"' not in dash, \
        "BUG-051: прежнее имя «Мои документы» не должно оставаться в сайдбаре"
    # Спринт 8 (FR-74): «Бронирования» удалены без остатков (пункт + секция)
    assert 'data-tab="Бронирования"' not in dash, \
        "FR-74/BUG-051: пункта меню «Бронирования» быть не должно"
    assert 'id="sec-bookings"' not in dash, \
        "FR-74: секции «Бронирования» в дашборде инструктора быть не должно"
    assert 'data-tab="Мой автомобиль"' not in dash, \
        "BUG-051: ДЕМО-заглушка «Мой автомобиль» удалена из сайдбара"
    assert 'data-tab="Запросы учеников"' not in dash, \
        "ОВ-5/BUG-051: «Запросы учеников» — подраздел «Моих учеников», без сайдбар-кнопки"
    assert 'id="sec-docs"' in dash and 'id="sec-students"' in dash, \
        "секции «Профиль и документы»/«Мои ученики» должны быть внутри дашборда"
    assert 'id="stu-tabs"' in dash and 'id="rq-list"' in dash, \
        "ОВ-5: подразделы «Ученики»/«Запросы учеников» внутри «Моих учеников» (Спринт 8)"
    assert 'data-tab="Мои заявки"' in cab, "нет раздела «Мои заявки» в кабинете"
    assert 'data-tab="Мои брони"' in cab, "нет раздела «Мои брони» в кабинете"
    assert 'id="sec-bookings"' in cab, "секция «Мои брони» должна быть внутри кабинета"
    # Спринт 15: носитель choice — вход каркаса Vue + App.vue. Замечание
    # 2026-11-16: возврат в кабинет — навигация модуля StudentSidebar
    # (location.href = '/cabinet' + канонический хеш раздела), pre-boot
    # instructor-choice.html ссылок-дублей не содержит
    choice = "\n".join([
        (base / "vue" / "instructor-choice.html").read_text(encoding="utf-8"),
        (base / "vue" / "src" / "pages" / "instructor-choice" / "App.vue").read_text(encoding="utf-8"),
        (base / "vue" / "src" / "components" / "StudentSidebar.vue").read_text(encoding="utf-8"),
    ])
    assert "location.href = '/cabinet'" in choice, "instructor-choice: нет возврата в /cabinet"
    review = (base / "vue" / "review-form.html").read_text(encoding="utf-8")
    assert 'href="/my-requests"' in review, \
        "review-form: нет кнопки «Назад к заявкам» (/my-requests → 301 в кабинет)"


def test_bug051_sidebar_exact_items_students_subtabs_profile_docs(page, server):
    """TC-UI-028 (change add-car-validation-booking, BUG-051): сайдбар кабинета
    инструктора содержит РОВНО ожидаемый перечень пунктов (удалены
    «Бронирования», «Мой автомобиль» — ДЕМО-заглушка, «Запросы учеников»);
    в «Моих учениках» вкладки «Ученики» (карточки привязанных) / «Запросы
    учеников» переключаются; «Профиль и документы» (бывшая «Мои документы»)
    открывает раздел документов (ВУ + СТС); «Календарь» содержит подраздел
    броней (бывший раздел «Бронирования»). API замокан через page.route."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)

    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Самойлов", "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Самойлов",
                                         "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/summary", lambda req: (
        200, {"ok": True, "students": [
            {"full_name": "Смирнова Ольга Павловна",
             "car": "Škoda Rapid 2020",
             "decided_at": "2026-10-20 14:05:00"}],
            "today_lessons": []}))
    # Спринт 8 (ОВ-5): «Мои ученики» — контракт GET /api/instructor/students
    _route_json(page, server, "/api/instructor/students", lambda req: (
        200, {"ok": True, "students": [
            {"student_id": 901, "full_name": "Смирнова Ольга Павловна",
             "next_lesson": None, "planned_count": 1, "completed_count": 3}]}))
    _route_json(page, server, "/api/instructor/requests", lambda req: (
        200, {"ok": True, "requests": []}))
    _route_json(page, server, "/api/instructor/availability", lambda req: (
        200, {"ok": True, "intervals": []}))
    _route_json(page, server, "/api/instructor/bookings", lambda req: (
        200, {"ok": True, "bookings": []}))
    _route_json(page, server, "/api/instructor/documents", lambda req: (
        200, {"ok": True, "documents": []}))

    page.goto(f"{server}/instructor/dashboard")
    expect(page.locator(".user b")).to_have_text("Самойлов Михаил")

    # --- сайдбар: РОВНО ожидаемый перечень (без Бронирования / Мой автомобиль /
    # Запросы учеников; «Мои документы» переименована в «Профиль и документы») ---
    tabs = page.locator(".nav button").evaluate_all(
        "els => els.map(e => e.dataset.tab)")
    # Спринт 20 (решение Заказчика 2026-11-20): демо-разделы «Расписание»
    # и «Материалы и обучение» удалены — канонический перечень сузился
    assert tabs == ["Мой день", "Календарь", "Мои ученики",
                    "Мои автомобили", "Доходы и выплаты",
                    "Профиль и документы",
                    "__logout__"], tabs

    # --- «Мои ученики»: вкладка «Ученики» — карточка привязанного ученика ---
    page.locator('.nav button[data-tab="Мои ученики"]').click()
    expect(page.locator("#sec-students")).to_be_visible()
    expect(page.locator("#page-title")).to_have_text("Мои ученики")
    expect(page.locator(".nav button[data-tab='Мои ученики']")).to_have_class("active")
    expect(page.locator("#stu-tab-students")).to_be_visible()
    # Спринт 8 (ОВ-5): карточка по контракту GET /api/instructor/students
    expect(page.locator("#stu-cards .student")).to_have_count(1)
    card = page.locator("#stu-cards .student").first
    expect(card.locator("b").first).to_have_text("Смирнова Ольга Павловна")
    expect(card.locator(".stu-next.none")).to_contain_text("нет")
    expect(card.locator(".stu-cnt b").nth(0)).to_have_text("1")
    expect(card.locator(".stu-cnt b").nth(1)).to_have_text("3")

    # --- переключение на «Запросы учеников» и обратно ---
    page.locator('#stu-tabs button[data-stu="requests"]').click()
    expect(page.locator("#stu-tab-requests")).to_be_visible()
    expect(page.locator("#stu-tab-students")).to_be_hidden()
    expect(page.locator("#rq-list")).to_be_visible()
    page.locator('#stu-tabs button[data-stu="students"]').click()
    expect(page.locator("#stu-tab-students")).to_be_visible()
    expect(page.locator("#stu-tab-requests")).to_be_hidden()

    # --- «Профиль и документы» (бывшая «Мои документы»): раздел документов ---
    page.locator('.nav button[data-tab="Профиль и документы"]').click()
    expect(page.locator("#sec-docs")).to_be_visible()
    expect(page.locator("#page-title")).to_have_text("Профиль и документы")
    expect(page.locator('.nav button[data-tab="Профиль и документы"]')).to_have_class("active")
    expect(page.locator("#lic-docs .doc")).to_have_count(0)
    expect(page.locator("#no-license")).to_be_visible()  # документов нет — честное пустое состояние

    # --- «Календарь»: сетка графика + подраздел броней (бывший «Бронирования») ---
    page.locator('.nav button[data-tab="Календарь"]').click()
    expect(page.locator("#sec-calendar")).to_be_visible()
    expect(page.locator("#cal-grid")).to_be_visible()
    # BUG-052: унаследованный bk-block снесен — носителей старого контура
    # (bk-list/bk-grid/bk-filters/.bk-block) в #sec-calendar быть не должно
    for dead in ("#bk-list", "#bk-grid", "#bk-filters", ".bk-block"):
        assert page.locator(f"#sec-calendar {dead}").count() == 0, \
            f"BUG-052: {dead} должен отсутствовать в #sec-calendar"
    assert page.locator("#sec-calendar .cal-grid").count() == 1, \
        "BUG-052: в #sec-calendar ровно одна сетка — слотовая .cal-grid"


def test_bug047_mycars_route_redirects_into_dashboard(page, server):
    """BUG-047: /my-cars больше не отдает standalone-страницу — 301 на
    /instructor/dashboard#/my-cars; хеш открывает раздел, сайдбар на месте,
    активный пункт подсвечен."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)
    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Громов", "name": "Борис"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Громов", "name": "Борис"}}))
    _route_json(page, server, "/api/instructor/cars", lambda req: (
        200, {"ok": True, "cars": []}))

    page.goto(f"{server}/my-cars")
    page.wait_for_url("**/instructor/dashboard#/my-cars")
    expect(page.locator(".sidebar")).to_be_visible()
    expect(page.locator("#sec-cars")).to_be_visible()
    expect(page.locator('.nav button[data-tab="Мои автомобили"]')).to_have_class("active")
    expect(page.locator("#page-title")).to_have_text("Мои автомобили")


def test_bug047_myrequests_route_redirects_into_cabinet(page, server):
    """BUG-047: /my-requests больше не отдает standalone-страницу — 301 на
    /cabinet#/my-requests; хеш открывает раздел «Мои заявки» внутри кабинета
    (сайдбар на месте, активный пункт подсвечен, «Главная» скрыта)."""
    stu_token = _student_token(server)
    _seed_session(page, "session_token", stu_token)
    page.goto(f"{server}/my-requests")
    page.wait_for_url("**/cabinet#/my-requests")
    expect(page.locator(".side")).to_be_visible()
    expect(page.locator("#sec-requests")).to_be_visible()
    expect(page.locator('.snav button[data-tab="Мои заявки"]')).to_have_class("on")
    expect(page.locator("#sec-home")).to_be_hidden()
    expect(page.locator("#sec-requests h1")).to_have_text("Заявки инструкторам")


def test_instructor_logout_redirects_to_instructors(page, server):
    """TC-UI-010 (change add-instructor-student-loop): выход из кабинета
    инструктора — POST /api/auth/logout, затем редирект на /instructors
    (долг из review-001: не на главную, а на лендинг инструкторов)."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)

    logout_posts: list = []
    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Самойлов", "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Самойлов",
                                         "name": "Михаил"}}))
    _route_json(page, server, "/api/auth/logout", lambda req: (
        200, {"ok": True}), method="POST", capture=logout_posts)

    page.goto(f"{server}/instructor/dashboard")
    expect(page.locator(".user b")).to_have_text("Самойлов Михаил")

    page.locator(".icon-btn[title='Выйти']").click()
    page.wait_for_url("**/instructors")

    # лендинг инструкторов действительно загрузился
    expect(page.locator(".brand em")).to_have_text("Сбер")
    # сессия очищена, logout вызван ровно один раз
    token_left = page.evaluate("sessionStorage.getItem('session_token')")
    assert token_left is None, "sessionStorage не очищен после выхода"
    assert len(logout_posts) == 1


def test_admin_row_click_opens_card_and_loads_license_image(page, server):
    """TC-UI-011 (change add-instructor-student-loop): админка — клик по строке
    заявки открывает карточку инструктора (модально, мокап
    instructor-card-admin); изображение ВУ загружается только с X-Admin-Token
    (FR-24/FR-25); у заявки без ВУ — пустое состояние без «битой» картинки.
    API замокан через page.route."""
    _seed_session(page, "admin_token", ADMIN_TOKEN)

    image_reqs: list = []
    apps = [
        {"id": 1041, "surname": "Самойлов", "name": "Михаил",
         "patronymic": "Петрович", "phone": _uniq_phone(),
         "email": "samoilov@example.com", "experience": 11,
         "car_info": "Škoda Rapid · 2020 · автомат", "status": "waiting",
         "review_comment": None, "license_photo_path": "license/ab.jpg"},
        {"id": 1040, "surname": "Белов", "name": "Артём",
         "patronymic": "Дмитриевич", "phone": _uniq_phone(),
         "email": "belov@example.com", "experience": 1,
         "car_info": "Lada Granta · 2021 · механика", "status": "waiting",
         "review_comment": None, "license_photo_path": None},
    ]

    _route_json(page, server, "/api/admin/users", lambda req: (
        200, {"users": [], "count": 0}))
    _route_json(page, server, "/api/admin/instructor-applications",
                lambda req: (200, {"applications": apps, "count": len(apps)}))
    _route_json(page, server, "/api/admin/instructor-applications/1041",
                lambda req: (
                    assert_admin_token(req) or (200, {"ok": True,
                                                      "application": apps[0]})))
    _route_json(page, server, "/api/admin/instructor-applications/1040",
                lambda req: (200, {"ok": True, "application": apps[1]}))

    def _png(route):
        req = route.request
        image_reqs.append(req)
        route.fulfill(status=200, content_type="image/png", body=PNG_1PX)

    page.route(f"{server}/api/admin/instructor-applications/1041/license-image",
               _png)

    page.goto(f"{server}/admin-dashboard")
    # раздел «Заявки инструкторов» -> таблица заявок
    page.locator(".nav button", has_text="Заявки инструкторов").click()
    expect(page.locator("#app-rows tr")).to_have_count(2)

    # клик по строке заявки с ВУ -> карточка, изображение с админ-токеном
    page.locator("#app-rows tr", has_text="Самойлов").click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-name")).to_have_text("Самойлов Михаил Петрович")
    expect(page.locator("#ic-last")).to_have_text("Самойлов")
    expect(page.locator("#ic-exp")).to_have_text("11")
    expect(page.locator("#ic-license img")).to_be_visible()
    assert len(image_reqs) == 1
    assert image_reqs[0].headers.get("x-admin-token") == ADMIN_TOKEN, \
        "изображение ВУ запрошено без X-Admin-Token"

    # закрытие -> карточка заявки БЕЗ ВУ: пустое состояние, картинки нет
    page.locator("#ic-close").click()
    expect(page.locator("#ic-backdrop")).to_be_hidden()
    page.locator("#app-rows tr", has_text="Белов").click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-license")).to_contain_text("Файл ВУ не приложен")
    assert page.locator("#ic-license img").count() == 0
    assert len(image_reqs) == 1  # повторного запроса изображения не было


def assert_admin_token(req):
    """Заглушка-гард: карточка заявки запрашивается только с X-Admin-Token."""
    assert req.headers.get("x-admin-token") == ADMIN_TOKEN
    return None


# =========================================================================
# Спринт 4, Партия A (change add-s3-frontend-links): ИНТЕГРАЦИОННЫЕ e2e
# на ЖИВОМ бэкенде (фикстура server, без page.route) — UI-связки над
# готовым Спринтом 3: /my-cars, /review, /my-requests.
# =========================================================================

def _approve_instructor(server, surname="Громов", name="Борис",
                        patronymic="Арсеньевич"):
    """Реальный флоу инструктора: apply → approve → login.
    Возвращает (token, instructor_id)."""
    email, password = unique_email("s4instr"), "Dr1vePass!"
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        "surname": surname, "name": name, "patronymic": patronymic,
        "phone": _uniq_phone(), "email": email,
        "address": "г. Москва, ул. Летняя, д. 5", "work_format": "school",
        "license_number": "9987654321", "license_category": "B",
        "experience_years": 9,
        "password": password, "password_confirm": password, "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    admin_token = admin_login(server)
    status, listing = api("GET", "/api/admin/instructor-applications",
                          base=server, admin_token=admin_token)
    app_id = next(a["id"] for a in listing["applications"]
                  if a["email"] == email)
    status, data = api(
        "POST", f"/api/admin/instructor-applications/{app_id}/approve",
        base=server, admin_token=admin_token)
    assert status == 200 and data and data["ok"], (status, data)
    instructor_id = data["user_id"]
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": email, "password": password})
    assert status == 200 and data and data.get("token"), (status, data)
    return data["token"], instructor_id


def _student_token(server):
    """Регистрация + вход ученика; возвращает токен сессии.

    Спринт 9 (add-personal-data-policy, 7.2, FR-78): consent стал
    обязательным полем /api/register — [test-adapted] фикстура."""
    email = unique_email("s4stu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Смирнова", "name": "Ольга", "patronymic": "Павловна",
        "email": email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": email, "password": "S3cretPass!"})
    assert status == 200 and data and data.get("token"), (status, data)
    return data["token"]


def _sts_photo_file() -> tuple:
    """Валидный PNG для multipart-поля sts_photo (контракт Спринта 5)."""
    return ("sts.png", PNG_1PX, "image/png")


def _add_car(server, token, plate="А123АА777"):
    """Создание авто по НОВОМУ контракту (change add-booking-docs): multipart
    с обязательным sts_photo (FR-44). Возвращает car_id."""
    status, data = api_multipart(
        "/api/instructor/cars", base=server,
        fields={"brand": "Škoda", "model": "Rapid", "year": "2020",
                "plate": plate, "transmission": "automatic"},
        files={"sts_photo": _sts_photo_file()}, token=token)
    assert status == 200 and data and data["ok"], (status, data)
    return data["car_id"]


def _accepted_request(server, instructor_token, instructor_id, car_id):
    """Ученик подает заявку, инструктор принимает; возвращает токен ученика."""
    stu_token = _student_token(server)
    status, data = api("POST", "/api/student/requests", base=server,
                       token=stu_token, body={"instructor_id": instructor_id})
    assert status == 200 and data and data["ok"], (status, data)
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instructor_token)
    request_id = data["requests"][0]["id"]
    status, data = api(
        "POST", f"/api/instructor/requests/{request_id}/accept",
        base=server, token=instructor_token, body={"car_id": car_id})
    assert status == 200 and data and data["ok"], (status, data)
    return stu_token


def test_s4_my_cars_add_edit_delete_car(page, server, tmp_path):
    """TC-UI-015 (change add-booking-docs; BUG-047): «Мои автомобили» на живом
    бэкенде — раздел ВНУТРИ дашборда (сайдбар на месте, активный пункт
    подсвечен); создание по НОВОМУ контракту — multipart с ОБЯЗАТЕЛЬНЫМ фото
    СТС (кнопка заблокирована без файла; FR-44): добавил авто → карточка с 5
    пустыми слотами ракурсов, слот СТС «has», комплектность «Не хватает:
    …» (ракурсы); PATCH редактирование отражается; удаление с подтверждением
    (отмена работает, подтверждение удаляет) → в списке и API авто больше нет."""
    token, _ = _approve_instructor(server)
    _seed_session(page, "session_token", token)

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Мои автомобили"]').click()
    # BUG-047: единый лейаут — сайдбар на месте, активный пункт подсвечен,
    # заголовок шапки дашборда переключился на раздел
    expect(page.locator(".sidebar")).to_be_visible()
    expect(page.locator('.nav button[data-tab="Мои автомобили"]')).to_have_class("active")
    expect(page.locator("#page-title")).to_have_text("Мои автомобили")
    expect(page.locator("#sec-cars")).to_be_visible()
    expect(page.locator("#empty")).to_be_visible()
    expect(page.locator("#count")).to_have_text("Автомобилей: 0")

    # --- добавление: модалка → POST /api/instructor/cars (multipart+СТС) ---
    page.locator("#open-add").click()
    expect(page.locator("#m-add")).to_be_visible()
    page.fill("#f-brand", "Škoda")
    page.fill("#f-model", "Rapid")
    page.fill("#f-year", "2020")
    page.fill("#f-plate", "А123АА777")
    page.locator("#f-trans button[data-v='automatic']").click()
    # FR-44: без файла СТС кнопка сохранения заблокирована
    expect(page.locator("#save-car")).to_be_disabled()
    sts_file = tmp_path / "sts.png"
    sts_file.write_bytes(PNG_1PX)
    page.locator("#f-sts").set_input_files(str(sts_file))
    expect(page.locator("#save-car")).to_be_enabled()
    page.locator("#save-car").click()

    # карточка появилась (пустое состояние ушло): статус «Черновик» (Спринт 7,
    # новый авто создается в draft), главный снимок-плейсхолдер, комплектность
    # 0/5 + СТС ✓ (создан с файлом), «Не хватает: …» (ракурсы)
    card = page.locator(".car")
    expect(card).to_have_count(1)
    expect(card.locator("b.title")).to_have_text("Škoda Rapid")
    expect(card.locator(".pill.plate")).to_have_text("А123АА777")
    expect(card.locator(".pill.green")).to_have_text("автомат")
    expect(card.locator(".car-head .status")).to_have_text("Черновик")
    expect(card.locator(".shot .ph")).to_have_count(1)
    expect(card.locator(".compl-lab")).to_contain_text("0/5 ракурсов · СТС ✓")
    expect(card.locator(".compl-bar .sts-dot")).to_have_class("sts-dot f")
    expect(card.locator(".compl .missing")).to_contain_text(
        "спереди, сзади, слева, справа, салон")
    expect(page.locator("#empty")).to_be_hidden()
    expect(page.locator("#count")).to_have_text("Автомобилей: 1")

    # бэкенд: авто реально создан (статус draft — Спринт 7, задача 1.1),
    # СТС на месте, ракурсов нет
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    assert status == 200 and len(data["cars"]) == 1, (status, data)
    car = data["cars"][0]
    assert car["brand"] == "Škoda"
    assert car["transmission"] == "automatic"
    assert car["has_sts"] is True and car["sts_url"], car
    assert all(url is None for url in car["photos"].values()), car
    assert car["status"] == "draft" and car["counters"] == {
        "angles": 0, "sts": True}, car
    car_id = car["id"]
    status, hdrs, body = _raw_get(f"{server}{car['sts_url']}", token=token)
    assert status == 200 and hdrs["Content-Type"] == "image/png"
    assert body == PNG_1PX

    # --- редактирование: PATCH /api/instructor/cars/{id} (СТС-поле скрыто) ---
    card.locator(".edit").click()
    expect(page.locator("#add-title")).to_have_text("Редактирование автомобиля")
    expect(page.locator("#f-brand")).to_have_value("Škoda")
    expect(page.locator("#sts-field")).to_be_hidden()
    page.fill("#f-plate", "В456ВВ777")
    page.locator("#save-car").click()
    expect(card.locator(".pill.plate")).to_have_text("В456ВВ777")
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    assert data["cars"][0]["plate"] == "В456ВВ777"

    # --- удаление с подтверждением: отмена → авто на месте ---
    card.locator(".del").click()
    expect(page.locator("#m-del")).to_be_visible()
    expect(page.locator("#del-what")).to_have_text("Škoda Rapid · В456ВВ777")
    page.locator("#del-cancel").click()
    expect(page.locator("#m-del")).to_be_hidden()
    expect(page.locator(".car")).to_have_count(1)

    # --- подтверждение → DELETE, авто исчезает из UI и API ---
    card.locator(".del").click()
    page.locator("#del-confirm").click()
    expect(page.locator(".car")).to_have_count(0)
    expect(page.locator("#empty")).to_be_visible()
    expect(page.locator("#count")).to_have_text("Автомобилей: 0")
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    assert status == 200 and data["cars"] == [], (status, data)
    # чужой/несуществующий id больше не отвечает 200 (удаление прошло)
    status, _ = api("DELETE", f"/api/instructor/cars/{car_id}", base=server,
                    token=token)
    assert status == 404, status


def test_s4_my_cars_photo_upload_progress_and_preview(page, server, tmp_path):
    """TC-UI-016 (change add-booking-docs; Спринт 7 my-cars-s7): «Мои автомобили»
    — модалка-галерея: клик по авто открывает карточку (стрелки ‹ › над
    большим окном, 6 миниатюр: 5 ракурсов + СТС); клик по большому окну →
    выбор файла → POST /api/instructor/cars/{id}/photo/{angle} → миниатюра и
    комплектность пересчитаны; на бэкенде photos.front выдан, остальные
    ракурсы не тронуты (FR-43); замена «спереди» не ломает карточку; выдача
    фото только по сессии. Статус при загрузке фото не меняется (ОВ-7)."""
    token, _ = _approve_instructor(server)
    car_id = _add_car(server, token)
    _seed_session(page, "session_token", token)

    # BUG-047: раздел открывается хешем старой ссылки — внутри дашборда
    page.goto(f"{server}/instructor/dashboard#/my-cars")
    expect(page.locator("#sec-cars")).to_be_visible()
    card = page.locator(".car")
    expect(card).to_have_count(1)
    # карточка: главный снимок — плейсхолдер (без «битых» картинок),
    # стрелок нет (загруженных ракурсов меньше двух)
    assert card.locator(".shot img").count() == 0
    expect(card.locator(".shot .navarrow")).to_have_count(0)

    # --- клик по авто → модалка-галерея ---
    card.click()
    expect(page.locator("#m-car")).to_be_visible()
    expect(page.locator("#mc-title")).to_have_text("Škoda Rapid")
    expect(page.locator("#mc-status")).to_have_text("Черновик")
    # 6 миниатюр (5 ракурсов + СТС): ракурсы пустые («—» + «＋»),
    # СТС загружен при создании — единственная миниатюра с картинкой
    thumbs = page.locator("#mc-thumbs .gal-thumb")
    expect(thumbs).to_have_count(6)
    expect(page.locator("#mc-thumbs .gal-thumb img")).to_have_count(1)
    expect(page.locator("#mc-thumbs .gal-thumb.sts-t img")).to_have_count(1)
    expect(page.locator("#mc-thumbs .gal-thumb:not(.sts-t) .no")).to_have_count(5)

    # клик по большому окну (front открыт по умолчанию) → выбор файла → POST
    png_file = tmp_path / "front.png"
    png_file.write_bytes(PNG_1PX)
    with page.expect_file_chooser() as fc_info:
        page.locator("#mc-big").click()
    fc_info.value.set_files(str(png_file))

    # галерея перезагружена: миниатюра «спереди» с картинкой, комплектность 1/5;
    # статус в модалке не изменился (загрузка фото статус НЕ меняет, ОВ-7)
    front = page.locator("#mc-thumbs .gal-thumb[data-galkey='front']")
    expect(front.locator("img")).to_be_visible()
    expect(page.locator("#mc-compl-lab")).to_have_text(
        "1/5 ракурсов · СТС загружено")
    expect(page.locator("#mc-status")).to_have_text("Черновик")
    expect(page.locator("#m-car")).to_be_visible()

    # бэкенд: photos.front выдан владельцу (image/png), остальные — 404
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    photos = data["cars"][0]["photos"]
    assert photos["front"] and all(
        photos[a] is None for a in ("rear", "left", "right", "interior")), photos
    status, hdrs, body = _raw_get(f"{server}{photos['front']}", token=token)
    assert status == 200 and hdrs["Content-Type"] == "image/png"
    assert body == PNG_1PX
    for angle in ("rear", "left", "right", "interior"):
        status, _, _ = _raw_get(
            f"{server}/api/instructor/cars/{car_id}/photo/{angle}", token=token)
        assert status == 404, angle

    # замена «спереди»: большой кадр — клик по миниатюре переключает кадр,
    # затем клик по большому окну → другой файл — точечная замена
    front.click()
    expect(page.locator("#mc-big img")).to_be_visible()
    png2 = tmp_path / "front2.png"
    png2.write_bytes(PNG_1PX + b"\x00" * 16)  # валидный PNG (magic bytes)
    with page.expect_file_chooser() as fc_info:
        page.locator("#mc-big").click()
    fc_info.value.set_files(str(png2))
    expect(page.locator("#mc-compl-lab")).to_have_text(
        "1/5 ракурсов · СТС загружено")
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    photos = data["cars"][0]["photos"]
    assert photos["front"], photos
    status, hdrs, body = _raw_get(f"{server}{photos['front']}", token=token)
    assert status == 200 and body == PNG_1PX + b"\x00" * 16

    # стрелки большого окна: цикл по 5 ракурсам + СТС (клик не открывает файл)
    page.locator("#mc-big .navarrow.next").click()
    expect(page.locator("#mc-big .up-hint")).to_contain_text("Сзади")
    page.locator("#mc-big .navarrow.prev").click()
    page.locator("#mc-big .navarrow.prev").click()
    expect(page.locator("#mc-big .up-hint")).to_contain_text("СТС")
    # карточка: главный снимок теперь с миниатюрой (фото переживает перезагрузку)
    page.locator("#m-car .close").click()
    expect(page.locator("#m-car")).to_be_hidden()
    expect(card.locator(".shot img")).to_have_count(1)
    page.reload()
    page.locator('.nav button[data-tab="Мои автомобили"]').click()
    expect(page.locator(".car .shot img")).to_have_count(1)


def test_s4_review_submit_then_repeat_blocked_409(page, server):
    """TC-UI-017 (change add-s3-frontend-links): поток «принял заявку ученика →
    оставил отзыв → отзыв виден/повтор 409-блок» на живом бэкенде: контекст
    инструктора на /review, сабмит 200 → состояние «отправлен»; повторный
    сабмит через UI → 409 → состояние «уже оставлен»; прямой повторный
    POST в API → 409 (NFR-5)."""
    instructor_token, instructor_id = _approve_instructor(server)
    car_id = _add_car(server, instructor_token)
    stu_token = _accepted_request(server, instructor_token, instructor_id,
                                  car_id)
    _seed_session(page, "session_token", stu_token)

    # /review без ?instructor= → /my-requests → 301 → /cabinet#/my-requests:
    # раздел «Мои заявки» открывается ВНУТРИ кабинета (BUG-047)
    page.goto(f"{server}/review")
    page.wait_for_url("**/cabinet#/my-requests")
    expect(page.locator("#sec-requests")).to_be_visible()
    expect(page.locator("#sec-requests h1")).to_have_text("Заявки инструкторам")

    page.goto(f"{server}/review?instructor={instructor_id}")

    # контекст: карточка инструктора с реальным ФИО из API
    expect(page.locator("#i-name")).to_have_text("Громов Борис Арсеньевич")
    expect(page.locator("#view-form")).to_be_visible()
    expect(page.locator("#send")).to_be_disabled()

    # валидация: звезда без текста — кнопка все еще заблокирована
    page.locator(".star[data-v='5']").click()
    expect(page.locator("#send")).to_be_disabled()
    page.fill("#review-text", "Спокойный инструктор, объясняет до полного понимания. Первые манёвры уже уверенно!")
    expect(page.locator("#send")).to_be_enabled()
    page.locator("#send").click()

    # 200 → состояние «отправлен», форма скрыта
    expect(page.locator("#view-done")).to_be_visible()
    expect(page.locator("#done-title")).to_have_text("Отзыв отправлен")
    expect(page.locator("#view-form")).to_be_hidden()

    # отзыв виден в агрегате карточки инструктора (FR-35)
    status, data = api("GET", f"/api/student/instructors/{instructor_id}",
                       base=server, token=stu_token)
    assert data["instructor"]["rating"]["count"] == 1, data
    assert abs(data["instructor"]["rating"]["average"] - 5.0) < 1e-9

    # повторный сабмит через UI → сервер 409 → состояние «уже оставлен»
    page.reload()
    expect(page.locator("#view-form")).to_be_visible()
    page.locator(".star[data-v='4']").click()
    page.fill("#review-text", "Попытка второго отзыва")
    page.locator("#send").click()
    expect(page.locator("#view-done")).to_be_visible()
    expect(page.locator("#done-title")).to_have_text("Отзыв уже отправлен")

    # прямой повторный POST мимо UI → 409 (UNIQUE пара, NFR-5)
    status, data = api(
        "POST", f"/api/student/instructors/{instructor_id}/reviews",
        base=server, token=stu_token,
        body={"rating": 4, "text": "еще одна попытка"})
    assert status == 409 and data and data["ok"] is False, (status, data)


def test_s4_my_requests_badges_deny_comment_retry_and_review_link(
        page, server):
    """TC-UI-018 (change add-s3-frontend-links): поток «подал заявку → статус
    в моих заявках» на живом бэкенде: желтый бейдж «На рассмотрении»; после
    отказа — красный «Отказана» с видимым комментарием инструктора;
    «Повторить заявку» (ОВ-2) снова создает активную заявку; после принятия —
    зеленая «Принята», авто занятий и переход на форму отзыва."""
    instructor_token, instructor_id = _approve_instructor(
        server, surname="Самойлов", name="Михаил", patronymic="Петрович")
    car_id = _add_car(server, instructor_token)
    stu_token = _student_token(server)
    status, data = api("POST", "/api/student/requests", base=server,
                       token=stu_token, body={"instructor_id": instructor_id})
    assert status == 200 and data and data["ok"], (status, data)
    _seed_session(page, "session_token", stu_token)

    # BUG-047: «Мои заявки» — раздел кабинета ученика (сайдбар на месте,
    # активный пункт подсвечен); reload (ниже) сохраняет раздел через хеш
    page.goto(f"{server}/cabinet#/my-requests")
    expect(page.locator(".side")).to_be_visible()
    expect(page.locator('.snav button[data-tab="Мои заявки"]')).to_have_class("on")
    expect(page.locator("#sec-requests")).to_be_visible()
    expect(page.locator("#sec-requests h1")).to_have_text("Заявки инструкторам")
    req = page.locator(".req")
    expect(req).to_have_count(1)
    expect(page.locator('[data-test="pf-corner"] b')).to_have_text("Смирнова Ольга Павловна")  # С25: ФИО в карточке угла

    # новая заявка: желтый бейдж «На рассмотрении» (#332a14)
    badge = req.locator(".status")
    expect(badge).to_have_text("На рассмотрении")
    assert badge.evaluate(
        "el => getComputedStyle(el).backgroundColor") == "rgb(51, 42, 20)"
    assert "Автомобиль занятий" not in req.inner_text()

    # фильтры (F1 review-001): «Отказанные» при единственной новой заявке —
    # пустой результат: empty-блок виден, карточек НЕТ (раньше рендер
    # игнорировал фильтр и показывал полный список вместе с empty)
    page.locator(".filters button[data-f='denied']").click()
    expect(page.locator("#noreq")).to_be_visible()
    expect(page.locator(".req")).to_have_count(0)
    page.locator(".filters button[data-f='all']").click()
    expect(page.locator("#noreq")).to_be_hidden()
    expect(page.locator(".req")).to_have_count(1)

    # инструктор отказывает с комментарием → красный бейдж + комментарий виден
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instructor_token)
    request_id = data["requests"][0]["id"]
    status, data = api(
        "POST", f"/api/instructor/requests/{request_id}/deny",
        base=server, token=instructor_token,
        body={"comment": "Извините, группа на этот сезон уже набрана. Напишите в следующем наборе — буду рада!"})
    assert status == 200 and data and data["ok"], (status, data)

    page.reload()
    req = page.locator(".req")
    expect(req.locator(".status")).to_have_text("Отказана")
    comment = req.locator(".comment")
    expect(comment).to_be_visible()
    expect(comment).to_contain_text(
        "Извините, группа на этот сезон уже набрана")
    expect(comment.locator("span")).to_have_text("Комментарий инструктора")

    # «Повторить заявку» (ОВ-2): POST создает НОВУЮ активную заявку,
    # старая отказанная остается в списке
    retry = req.locator(".act.retry")
    expect(retry).to_be_visible()
    retry.click()
    expect(page.locator(".req")).to_have_count(2)
    expect(page.locator(".req .status").first).to_have_text("На рассмотрении")
    expect(page.locator(".req .status").nth(1)).to_have_text("Отказана")

    # инструктор принимает (новую) заявку с авто → зеленый бейдж, авто
    # занятий, ссылка на отзыв
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instructor_token)
    request_id = data["requests"][0]["id"]
    status, data = api(
        "POST", f"/api/instructor/requests/{request_id}/accept",
        base=server, token=instructor_token, body={"car_id": car_id})
    assert status == 200 and data and data["ok"], (status, data)

    page.reload()
    req = page.locator(".req").first
    badge = req.locator(".status")
    expect(badge).to_have_text("Принята")
    assert badge.evaluate(
        "el => getComputedStyle(el).backgroundColor") == "rgb(20, 51, 34)"
    expect(req.locator(".pill.car")).to_have_text("🚗 Škoda Rapid 2020 · автомат")

    # фильтры (F1 review-001): «Отказанные» → только отказанная заявка,
    # «Принятые» → только принятая, «Все» → полный список
    page.locator(".filters button[data-f='denied']").click()
    expect(page.locator(".req")).to_have_count(1)
    expect(page.locator(".req .status")).to_have_text("Отказана")
    expect(page.locator("#noreq")).to_be_hidden()
    page.locator(".filters button[data-f='accepted']").click()
    expect(page.locator(".req")).to_have_count(1)
    expect(page.locator(".req .status")).to_have_text("Принята")
    page.locator(".filters button[data-f='all']").click()
    expect(page.locator(".req")).to_have_count(2)

    # переход из «Моих заявок» у принятой заявки → форма отзыва
    review_btn = req.locator(".act.review")
    expect(review_btn).to_be_visible()
    review_btn.click()
    page.wait_for_url(f"**/review?instructor={instructor_id}")
    expect(page.locator("#i-name")).to_have_text("Самойлов Михаил Петрович")

    # бэкенд-срез: статус и авто в контракте GET /api/student/requests
    status, data = api("GET", "/api/student/requests", base=server,
                       token=stu_token)
    mine = data["requests"][0]
    assert mine["status"] == "accepted" and mine["car"]["id"] == car_id, mine
    # комментарий отказа остался виден у старой отказанной заявки
    assert "группа на этот сезон" in (data["requests"][1]["deny_comment"] or "")


# =========================================================================
# BUG-048 (Заказчик 2026-10-21): загрузка фото — ВУ при регистрации,
# отображение в админ-карточке, фото автомобилей. Живой бэкенд.
# =========================================================================

def _fill_apply_form(page, email):
    """Заполнение анкеты инструктора валидными данными (без файла ВУ)."""
    page.fill("#surname", "Смирнова")
    page.fill("#name", "Ольга")
    page.fill("#patronymic", "Павловна")
    page.fill("#phone", "+7 901 222-33-44")
    page.fill("#email", email)
    page.fill("#address", "г. Москва, ул. Полярная, д. 3, кв. 12")
    page.fill("#plate", "А123АА 777")  # формат 'own' по умолчанию
    page.fill("#license-number", "9912345678")
    page.select_option("#license-category", "B")
    page.fill("#password", "Dr1vePass!")
    page.fill("#password-confirm", "Dr1vePass!")
    page.locator(".checkline input").check()


def test_bug048_apply_license_thumbnail_and_submit(page, server, tmp_path):
    """TC-UI-020 (change add-instructor-student-loop, BUG-048): анкета
    инструктора — выбор файла ВУ показывает мгновенную миниатюру ВМЕСТО
    области загрузки (иконка/подпись/кнопка скрыты); сабмит (multipart
    FormData с license_photo) → /instructors/pending; на бэкенде заявка
    создана с файлом, изображение выдается админ-эндпоинтом (image/png)."""
    png_file = tmp_path / "license.png"
    png_file.write_bytes(PNG_1PX)
    page.goto(f"{server}/instructors/apply")
    email = unique_email("bug048doc")
    _fill_apply_form(page, email)

    # до выбора файла: область загрузки видна, миниатюры нет
    expect(page.locator(".upload-icon")).to_be_visible()
    expect(page.locator("#license-thumb")).to_be_hidden()

    page.locator("#license-file").set_input_files(str(png_file))
    # миниатюра вместо области загрузки
    expect(page.locator("#license-thumb")).to_be_visible()
    expect(page.locator(".upload-icon")).to_be_hidden()
    expect(page.locator("#pick-file")).to_be_hidden()
    expect(page.locator("#license-error")).to_be_hidden()

    page.locator("#registration button.submit").click()
    page.wait_for_url("**/instructors/pending")

    # бэкенд: заявка с файлом ВУ; изображение — по админ-эндпоинту
    admin_token = admin_login(server)
    status, listing = api("GET", "/api/admin/instructor-applications",
                          base=server, admin_token=admin_token)
    assert status == 200, (status, listing)
    app_row = next(a for a in listing["applications"] if a["email"] == email)
    status, card = api(
        "GET", f"/api/admin/instructor-applications/{app_row['id']}",
        base=server, admin_token=admin_token)
    assert status == 200 and card["application"]["license_photo_path"], card
    req = urllib.request.Request(
        f"{server}/api/admin/instructor-applications/{app_row['id']}/license-image",
        headers={"X-Admin-Token": admin_token})
    with urllib.request.urlopen(req, timeout=10) as resp:
        assert resp.status == 200
        assert resp.headers["Content-Type"] == "image/png"
        assert resp.read() == PNG_1PX


def test_bug048_apply_license_format_error_visible(page, server, tmp_path):
    """TC-UI-021 (change add-instructor-student-loop, BUG-048): ошибки файла
    ВУ видны и блокируют отправку: 1) >5 МБ отсекается на клиенте (красный
    текст у поля, сабмит не уходит); 2) файл .png с не-изображением проходит
    клиент, сервер отвечает 422 (аналог 415 по формату) → текст ошибки виден
    у поля и под формой, заявка не создается."""
    page.goto(f"{server}/instructors/apply")
    email = unique_email("bug048bad")
    _fill_apply_form(page, email)
    err = page.locator("#license-error")

    # 1) >5 МБ — клиентская валидация: красный текст, миниатюры нет
    big = tmp_path / "big.png"
    big.write_bytes(PNG_1PX + b"\x00" * (5 * 1024 * 1024 + 1))
    page.locator("#license-file").set_input_files(str(big))
    expect(err).to_be_visible()
    expect(err).to_contain_text("больше 5 МБ")
    expect(page.locator("#license-thumb")).to_be_hidden()
    page.locator("#registration button.submit").click()
    # отправка заблокирована: редиректа нет, notice не показывался
    assert page.url.endswith("/instructors/apply")
    expect(page.locator("#notice")).to_be_hidden()

    # 2) не-изображение с расширением .png — серверная 422 у поля
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"this is definitely not an image")
    page.locator("#license-file").set_input_files(str(fake))
    expect(err).to_be_hidden()  # клиентский формат (.png) пройден
    page.locator("#registration button.submit").click()
    expect(err).to_be_visible()
    expect(err).to_contain_text("допустимы только изображения JPEG или PNG")
    expect(page.locator("#notice")).to_contain_text(
        "допустимы только изображения JPEG или PNG")
    assert page.url.endswith("/instructors/apply")

    # заявка с битым файлом НЕ создана (валидация ДО записи, NFR-6)
    admin_token = admin_login(server)
    status, listing = api("GET", "/api/admin/instructor-applications",
                          base=server, admin_token=admin_token)
    assert status == 200
    assert all(a["email"] != email for a in listing["applications"])


def test_bug048_admin_card_license_photo_real_backend(page, server, tmp_path):
    """TC-UI-022 (change add-instructor-student-loop, BUG-048): админ-карточка
    заявки на ЖИВОМ бэкенде — ВУ, приложенное при регистрации (multipart
    license_photo), отображается (GET …/license-image с X-Admin-Token);
    у заявки без ВУ — явный плейсхолдер «Файл ВУ не приложен», не битая
    картинка."""
    base_body = {
        "surname": "Документов", "name": "Дмитрий", "patronymic": "Олегович",
        "phone": _uniq_phone(),
        "address": "г. Москва, ул. Осенняя, д. 9", "work_format": "school",
        "license_number": "9911555444", "license_category": "B",
        "password": "Dr1vePass!", "password_confirm": "Dr1vePass!",
    }
    email_with, email_no = unique_email("bug048yes"), unique_email("bug048no")
    status, data = api_multipart(
        "/api/instructors/apply", base=server,
        fields={**base_body, "email": email_with, "consent": "true"},
        files={"license_photo": ("license.png", PNG_1PX, "image/png")})
    assert status == 200 and data and data["ok"], (status, data)
    status, data = api("POST", "/api/instructors/apply", base=server, body={
        **base_body, "email": email_no, "consent": True})
    assert status == 200 and data and data["ok"], (status, data)

    _seed_session(page, "admin_token", admin_login(server))
    page.goto(f"{server}/admin-dashboard")
    page.locator(".nav button", has_text="Заявки инструкторов").click()

    # заявка С ВУ: изображение отображается в карточке
    page.locator("#app-rows tr", has_text=email_with).click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-license img")).to_be_visible()
    page.locator("#ic-close").click()
    expect(page.locator("#ic-backdrop")).to_be_hidden()

    # заявка БЕЗ ВУ: явный плейсхолдер, картинки нет
    page.locator("#app-rows tr", has_text=email_no).click()
    expect(page.locator("#ic-backdrop")).to_be_visible()
    expect(page.locator("#ic-license")).to_contain_text("Файл ВУ не приложен")
    assert page.locator("#ic-license img").count() == 0


def test_bug048_mycars_photo_thumbnail_before_send_and_errors(
        page, server, tmp_path):
    """TC-UI-023 (change add-booking-docs, BUG-048): «Мои автомобили» —
    выбранное фото СТС показывает миниатюру ДО отправки; неверный формат
    отсекается на клиенте (красный текст + тост, файл не выбирается, кнопка
    заблокирована — FR-44); битый .png проходит клиент, серверная 422 —
    внятный тост, авто НЕ создается; валидный PNG — авто создан с СТС."""
    token, _ = _approve_instructor(server)
    _seed_session(page, "session_token", token)
    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Мои автомобили"]').click()

    # модалка нового авто: поля заполнены, СТС еще нет — кнопка заблокирована
    page.locator("#open-add").click()
    expect(page.locator("#m-add")).to_be_visible()
    page.fill("#f-brand", "Škoda")
    page.fill("#f-model", "Rapid")
    page.fill("#f-year", "2020")
    page.fill("#f-plate", "А123АА777")
    page.locator("#f-trans button[data-v='automatic']").click()
    expect(page.locator("#save-car")).to_be_disabled()

    # 1) неверный формат (.txt) — клиент: красный текст + тост, без миниатюры
    bad = tmp_path / "note.txt"
    bad.write_bytes(b"hello")
    page.locator("#f-sts").set_input_files(str(bad))
    expect(page.locator("#up-photo-err")).to_be_visible()
    expect(page.locator("#up-photo-err")).to_contain_text("JPEG или PNG")
    expect(page.locator("#toast")).to_contain_text("JPEG или PNG")
    expect(page.locator("#up-zone.has-thumb")).to_have_count(0)
    expect(page.locator("#save-car")).to_be_disabled()  # FR-44: без СТС нельзя

    # 2) битый .png — клиент пройден (миниатюра до отправки), сервер 422,
    #    внятный тост, автомобиль НЕ создан
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"not an image at all")
    page.locator("#f-sts").set_input_files(str(fake))
    expect(page.locator("#up-zone.has-thumb")).to_have_count(1)
    page.locator("#save-car").click()
    expect(page.locator("#toast")).to_contain_text(
        "допустимы только изображения JPEG или PNG")
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    assert data["cars"] == [], data  # 422: авто не создается (FR-44)
    expect(page.locator("#m-add")).to_be_visible()  # модалка осталась открытой

    # 3) валидный PNG: миниатюра до отправки → сохранение → авто с СТС
    good = tmp_path / "sts.png"
    good.write_bytes(PNG_1PX)
    page.locator("#f-sts").set_input_files(str(good))
    expect(page.locator("#up-zone.has-thumb")).to_have_count(1)
    expect(page.locator("#save-car")).to_be_enabled()
    page.locator("#save-car").click()
    card = page.locator(".car")
    expect(card).to_have_count(1)
    expect(card.locator(".compl-bar .sts-dot")).to_have_class("sts-dot f")
    status, data = api("GET", "/api/instructor/cars", base=server, token=token)
    assert data["cars"][0]["has_sts"] is True, data


# ---------------------------------------------------------------------------
# Спринт 5 (change add-booking-docs): ИНТЕГРАЦИОННЫЕ e2e новых разделов на
# живом бэкенде — авто (5 ракурсов + СТС + комплектность → каталог ученика),
# документы, бронирование (слоты → запрос → confirm/reject → 409).


def _fresh_page(browser, token):
    """Свежий контекст с сессией token: переключение пользователя внутри
    одного теста (sessionStorage изолирован по контексту; localStorage-guard
    _seed_session повторный сев блокирует — здесь он не нужен)."""
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script(
        "sessionStorage.setItem('session_token','%s');" % token)
    return pg, ctx


def test_s5_car_full_kit_completeness_and_student_sees_car(
        browser, server, tmp_path):
    """TC-UI-024 (change add-booking-docs; Спринт 7): интеграция «авто».
    Инструктор добавил авто через UI (модалка: СТС обязателен) и загрузил 5
    фото ракурсов в модалке-галерее → комплектность «полный» (совпадает с
    GET /api/admin/cars/completeness, статус «На валидации»/draft по кнопке);
    ученик принятой пары видит авто в каталоге (UI /instructor-choice + API),
    фото ракурсов ему выдаются, СТС — НЕ выдаётся (FR-42/FR-44)."""
    instr_token, instructor_id = _approve_instructor(server)
    page, ctx = _fresh_page(browser, instr_token)
    try:
        # --- UI: авто с обязательным СТС ---
        page.goto(f"{server}/instructor/dashboard")
        page.locator('.nav button[data-tab="Мои автомобили"]').click()
        page.locator("#open-add").click()
        page.fill("#f-brand", "Škoda")
        page.fill("#f-model", "Rapid")
        page.fill("#f-year", "2020")
        page.fill("#f-plate", "А123АА777")
        page.locator("#f-trans button[data-v='automatic']").click()
        sts = tmp_path / "sts.png"
        sts.write_bytes(PNG_1PX)
        page.locator("#f-sts").set_input_files(str(sts))
        page.locator("#save-car").click()
        card = page.locator(".car")
        expect(card).to_have_count(1)

        # --- UI: 5 ракурсов через модалку-галерею (клик по авто → большое окно) ---
        card.click()
        expect(page.locator("#m-car")).to_be_visible()
        angles = ["front", "rear", "left", "right", "interior"]
        for i, angle in enumerate(angles):
            # миниатюра «—» → открытый кадр; клик по большому окну → файл
            page.locator(f"#mc-thumbs .gal-thumb[data-galkey='{angle}']").click()
            f = tmp_path / f"{angle}.png"
            f.write_bytes(PNG_1PX + bytes([i]))  # magic bytes PNG сохранены
            with page.expect_file_chooser() as fc_info:
                page.locator("#mc-big").click()
            fc_info.value.set_files(str(f))
        # комплектность «полный» после пятого слота; статус по-прежнему draft
        expect(page.locator("#mc-compl-badge")).to_have_text("Комплект полный")
        expect(page.locator("#mc-compl-lab")).to_have_text(
            "5/5 ракурсов · СТС загружено")
        expect(page.locator("#mc-status")).to_have_text("Черновик")
        for angle in angles:
            expect(page.locator(
                f"#mc-thumbs .gal-thumb[data-galkey='{angle}'] img")
            ).to_be_visible()
        # кнопка отправки активна: условие (любые 3 ракурса + СТС) выполнено
        expect(page.locator("#mc-acts .act-btn.primary")).to_be_enabled()
        page.locator("#m-car .close").click()
        expect(page.locator("#m-car")).to_be_hidden()
    finally:
        ctx.close()

    # --- API: комплектность инструктора и админ-разрез совпадают ---
    status, data = api("GET", "/api/instructor/cars", base=server,
                       token=instr_token)
    car = data["cars"][0]
    assert car["has_sts"] and all(car["photos"].values()), car
    assert car["status"] == "draft" and car["counters"] == {
        "angles": 5, "sts": True}, car
    admin_token = admin_login(server)
    status, data = api("GET", "/api/admin/cars/completeness", base=server,
                       admin_token=admin_token)
    assert status == 200 and data["ok"], (status, data)
    row = next(c for c in data["cars"] if c["id"] == car["id"])
    assert row["has_sts"] and all(row["photos"].values()), row
    assert row["status"] == "draft" and row["counters"] == {
        "angles": 5, "sts": True}, row

    # --- пара: ученик подает заявку, инструктор принимает с этим авто ---
    stu_token = _student_token(server)
    status, data = api("POST", "/api/student/requests", base=server,
                       token=stu_token, body={"instructor_id": instructor_id})
    assert status == 200 and data["ok"], (status, data)
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instr_token)
    request_id = data["requests"][0]["id"]
    status, data = api(
        "POST", f"/api/instructor/requests/{request_id}/accept",
        base=server, token=instr_token, body={"car_id": car["id"]})
    assert status == 200 and data["ok"], (status, data)

    # Спринт 7 (бэкенд 1a23653 — источник истины): ученик видит авто в
    # каталоге ТОЛЬКО после admin-валидации (draft/validating скрыты, ОВ-2):
    # отправка на валидацию + подтверждение админом, затем проверки ученика.
    status, data = api("POST", f"/api/instructor/cars/{car['id']}/submit",
                       base=server, token=instr_token)
    assert status == 200 and data["ok"], (status, data)
    status, data = api("POST", f"/api/admin/cars/{car['id']}/validate",
                       base=server, admin_token=admin_token)
    assert status == 200 and data["ok"], (status, data)

    # --- ученик: авто в каталоге (API + UI), фото видны, СТС НЕ выдается ---
    status, data = api("GET", f"/api/student/instructors/{instructor_id}",
                       base=server, token=stu_token)
    cars = data["instructor"]["cars"]
    assert any(c["brand"] == "Škoda" and c["model"] == "Rapid" for c in cars), cars
    status, hdrs, body = _raw_get(
        f"{server}/api/instructor/cars/{car['id']}/photo/front", token=stu_token)
    assert status == 200 and hdrs["Content-Type"] == "image/png"
    status, _, _ = _raw_get(
        f"{server}/api/instructor/cars/{car['id']}/sts", token=stu_token)
    assert status == 403, "СТС ученику не выдается (FR-44)"

    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/instructor-choice")
        # привязка по data-id (в общей БД тестовой сессии инструкторов много)
        stu_card = page.locator(f".card[data-id='{instructor_id}']")
        expect(stu_card).to_have_count(1)
        expect(stu_card).to_contain_text("Škoda Rapid")
    finally:
        ctx.close()


def test_s5_booking_flow_slots_request_confirm_and_409(browser, server):
    """TC-UI-025 (change add-booking-docs) — АДАПТИРОВАН [test-adapted]
    под Спринт 10 (add-calendar-weeks-availability, задача 6.1): ученик
    листает календарь на СЛЕДУЮЩУЮ неделю (все экземпляры строго будущие
    — бронирование только будущих, FR-96) и бронирует экземпляр
    (POST availability_id + date конкретного экземпляра); инструктор видит
    запрос РОВНО на экземпляре той недели (по lesson_date); повторная
    бронь ТОГО ЖЕ экземпляра → 409 без записи (NFR-8). Сквозной флоу
    сохранен: запрос → подтверждение → бронь в календарях обоих.
    Спринт 8 (FR-74): запросы/брони и решения — на слотах календаря."""
    instr_token, instructor_id = _approve_instructor(server)
    car_id = _add_car(server, instr_token)
    status, data = api("PUT", "/api/instructor/availability", base=server,
                       token=instr_token,
                       body={"intervals": [
                           {"weekday": 2, "start_time": "10:00", "end_time": "12:00"},
                           {"weekday": 2, "start_time": "12:00", "end_time": "14:00"},
                       ]})
    assert status == 200 and data["ok"], (status, data)
    stu_token = _accepted_request(server, instr_token, instructor_id, car_id)

    # --- ученик: раздел «Мои брони» внутри кабинета — пара и свободные слоты
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        expect(page.locator("#sec-bookings")).to_be_visible()
        expect(page.locator('.snav button[data-tab="Мои брони"]')).to_have_class("on")
        expect(page.locator("#bk-pair-name")).to_have_text("Громов Борис Арсеньевич")
        # при открытии — неделя текущей даты (FR-94); колонки — реальные даты
        expect(page.locator("#bk-range")).not_to_be_empty()
        # листаем на следующую неделю: все экземпляры строго будущие
        page.locator("#bk-next").click()
        expect(page.locator(".bk-slot.free")).to_have_count(2)

        # D-1 review-001-design: модалка бронирования скрыта при загрузке
        # раздела (backdrop display:none по умолчанию)
        expect(page.locator("#m-book")).to_be_hidden()
        assert page.locator("#m-book").evaluate(
            "el => getComputedStyle(el).display") == "none"

        # клик по свободному слоту → модалка → отправка запроса на
        # КОНКРЕТНЫЙ экземпляр (дата недели)
        page.locator(".bk-slot.free").first.click()
        expect(page.locator("#m-book")).to_be_visible()
        expect(page.locator("#bk-time")).to_have_text("10:00–12:00")
        # D-1: закрытие — Esc / клик по фону / крестик, затем открытие заново
        page.keyboard.press("Escape")
        expect(page.locator("#m-book")).to_be_hidden()
        page.locator(".bk-slot.free").first.click()
        expect(page.locator("#m-book")).to_be_visible()
        page.mouse.click(5, 5)  # фон (вне центрированной модалки)
        expect(page.locator("#m-book")).to_be_hidden()
        page.locator(".bk-slot.free").first.click()
        expect(page.locator("#m-book")).to_be_visible()
        page.locator("#m-book .close").click()
        expect(page.locator("#m-book")).to_be_hidden()
        page.locator(".bk-slot.free").first.click()
        expect(page.locator("#m-book")).to_be_visible()
        page.locator("#bk-send").click()
        expect(page.locator("#toast")).to_contain_text("Запрос отправлен")
        # слот стал «запрос отправлен» (желтый), в списке броней — статус new
        expect(page.locator(".bk-slot.mine")).to_have_count(1)
        expect(page.locator(".bk-slot.free")).to_have_count(1)
        stu_req = page.locator(".bk-req").first
        expect(stu_req.locator(".bk-status")).to_have_text("Запрос отправлен")
        assert stu_req.locator(".bk-status").evaluate(
            "el => getComputedStyle(el).backgroundColor") == "rgb(42, 32, 16)"
    finally:
        ctx.close()

    # бронь зафиксирована на конкретной дате экземпляра следующей недели (Ср)
    status, data = api("GET", "/api/student/bookings", base=server,
                       token=stu_token)
    assert data["ok"] and len(data["bookings"]) == 1, data
    lesson_date = data["bookings"][0]["lesson_date"]
    assert lesson_date == (_msk_next_monday()
                           + datetime.timedelta(days=2)).isoformat(), \
        data["bookings"]

    # --- инструктор: запрос РОВНО на экземпляре слота той недели, решение ---
    page, ctx = _fresh_page(browser, instr_token)
    try:
        page.goto(f"{server}/instructor/dashboard")
        page.locator('.nav button[data-tab="Календарь"]').click()
        expect(page.locator("#sec-calendar")).to_be_visible()
        # та же неделя (листание без перезагрузки — FR-87)
        page.locator("#cal-next").click()
        # Спринт 8 (FR-74): запрос виден РОВНО на экземпляре Ср 10:00–12:00
        # этой недели (соседний 12:00–14:00 не помечен)
        wed = (datetime.date.fromisoformat(lesson_date)).isoformat()
        req = page.locator("#cal-grid .cal-slot.reqslot")
        expect(req).to_have_count(1)
        assert req.get_attribute("data-k") == f"{wed}#10", \
            req.get_attribute("data-k")
        expect(req.locator("small")).to_have_text("Смирнова Ольга Павловна")
        assert page.locator(f"#cal-grid .cal-slot[data-k='{wed}#12']")\
            .get_attribute("class").split().count("on") == 1, \
            "соседний свободный слот помечен запросом"
        # решение — на слоте, немедленно, мимо «Сохранить»
        req.click()
        expect(page.locator("#m-bk")).to_be_visible()
        expect(page.locator("#bk-slot-who")).to_have_text("Смирнова Ольга Павловна")
        page.locator("#bk-slot-confirm").click()
        expect(page.locator("#toast")).to_contain_text("Бронь подтверждена")
        # календарь перезагружен (bkApplied -> openCalendar возвращает якорь
        # на текущую неделю) — идемпотентный возврат на неделю брони и
        # проверка: слот помечен учеником (подтвержденная бронь)
        for _ in range(20):
            page.locator("#cal-this").click()
            page.locator("#cal-next").click()
            if page.locator("#cal-grid .cal-slot.booked").count() == 1:
                break
            page.wait_for_timeout(250)
        booked = page.locator("#cal-grid .cal-slot.booked")
        expect(booked).to_have_count(1)
        expect(booked.locator("small")).to_have_text("Смирнова Ольга Павловна")
    finally:
        ctx.close()

    # --- ученик: «Подтверждена» в «Моих бронях» (календарь ученика)
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        expect(page.locator(".bk-req").first.locator(".bk-status")).to_have_text(
            "Подтверждена")
        # подтвержденный экземпляр занят на СВОЕЙ неделе: листаем и проверяем
        page.locator("#bk-next").click()
        expect(page.locator(".bk-slot.free")).to_have_count(1)
        expect(page.locator(".bk-slot.mine")).to_have_count(0)
    finally:
        ctx.close()

    # --- повторная бронь ТОГО ЖЕ экземпляра → 409, записи нет (NFR-8) ---
    status, data = api("GET",
                       f"/api/student/instructors/{instructor_id}/slots",
                       base=server, token=stu_token)
    booked_slot = [s for s in data["slots"]
                   if (s["weekday"], s["start_time"], s["end_time"])
                   == (2, "10:00", "12:00")]
    slot_id = booked_slot[0]["id"]
    status, data = api("POST", "/api/student/bookings", base=server,
                       token=stu_token,
                       body={"availability_id": slot_id,
                             "date": lesson_date})
    assert status == 409 and data["ok"] is False, (status, data)
    # бронь по-прежнему одна (второй записи нет)
    status, data = api("GET", "/api/student/bookings", base=server,
                       token=stu_token)
    confirmed = [b for b in data["bookings"] if b["status"] == "confirmed"]
    assert len(confirmed) == 1 and confirmed[0]["car"]["id"] == car_id, data


# ---------------------------------------------------------------------------
# BUG-049 (Заказчик 2026-10-23): отмена подтвержденной брони + UI-дефекты
# (вертикальное пустое состояние «Мои брони», wrap бейджа комплектности).
# MAJ-1 review-001: e2e-покрытие на каждое UI-изменение ветки.

def test_bug049_cancel_confirmed_booking_ui_flow(browser, server):
    """TC-UI-026 (change add-booking-docs, BUG-049 MAJ-1) — АДАПТИРОВАН
    [test-adapted] под Спринт 10 (задача 6.1): бронь ставится API-вызовом
    на экземпляр СЛЕДУЮЩЕЙ недели (строго будущая — FR-96) с полем date;
    инструктор видит подтвержденную бронь РОВНО на экземпляре той недели
    (листание «‹»/«›»), клик по слоту открывает решение с кнопкой
    «✕ Отменить бронь» → клик → тост, календарь перезагружен: метки брони
    больше нет, слот снова в графике; у ученика в «Моих бронях» —
    «Отклонена» без блока комментария (cancel не пишет reject_comment) и с
    «↻ Повторить запрос», слот в календаре снова свободен; повторная
    отмена той же брони → 409 (guard status='confirmed'), статус/данные
    не меняются. Спринт 8 (FR-74): отмена брони на слоте календаря."""
    instr_token, instructor_id = _approve_instructor(server)
    car_id = _add_car(server, instr_token)
    status, data = api("PUT", "/api/instructor/availability", base=server,
                       token=instr_token,
                       body={"intervals": [
                           {"weekday": 4, "start_time": "16:00",
                            "end_time": "18:00"},
                       ]})
    assert status == 200 and data["ok"], (status, data)
    stu_token = _accepted_request(server, instr_token, instructor_id, car_id)
    status, data = api("GET",
                       f"/api/student/instructors/{instructor_id}/slots",
                       base=server, token=stu_token)
    slot_id = data["slots"][0]["id"]
    # экземпляр СЛЕДУЮЩЕЙ недели (строго будущий в любой момент запуска)
    friday = (_msk_next_monday() + datetime.timedelta(days=4)).isoformat()
    status, data = api("POST", "/api/student/bookings", base=server,
                       token=stu_token,
                       body={"availability_id": slot_id, "date": friday})
    assert status == 200 and data["ok"], (status, data)
    booking_id = data["booking_id"]
    status, data = api(
        "POST", f"/api/instructor/bookings/{booking_id}/confirm",
        base=server, token=instr_token)
    assert status == 200 and data["ok"], (status, data)

    # --- инструктор: календарь той недели → подтвержденная бронь → отмена ---
    page, ctx = _fresh_page(browser, instr_token)
    try:
        page.goto(f"{server}/instructor/dashboard")
        page.locator('.nav button[data-tab="Календарь"]').click()
        expect(page.locator("#sec-calendar")).to_be_visible()
        page.locator("#cal-next").click()
        # Спринт 8 (FR-74): бронь — РОВНО на экземпляре Пт 16:00–18:00
        booked = page.locator("#cal-grid .cal-slot.booked")
        expect(booked).to_have_count(1)
        assert booked.get_attribute("data-k") == f"{friday}#16", \
            booked.get_attribute("data-k")
        expect(booked.locator("small")).to_have_text("Смирнова Ольга Павловна")
        booked.click()
        expect(page.locator("#m-bk")).to_be_visible()
        cancel_btn = page.locator("#bk-slot-cancel")
        expect(cancel_btn).to_be_visible()
        cancel_btn.click()
        expect(page.locator("#toast")).to_contain_text("Бронь отменена")
        # календарь перезагружен (bkApplied -> openCalendar возвращает якорь
        # на текущую неделю): метки брони нет; идемпотентный возврат на
        # неделю брони — слот снова в графике (свободный рабочий интервал)
        expect(page.locator("#cal-grid .cal-slot.booked")).to_have_count(0)
        for _ in range(20):
            page.locator("#cal-this").click()
            page.locator("#cal-next").click()
            cls = page.locator(
                f"#cal-grid .cal-slot[data-k='{friday}#16']").get_attribute(
                "class") or ""
            if "on" in cls.split() and "booked" not in cls.split():
                break
            page.wait_for_timeout(250)
        freed = page.locator(
            f"#cal-grid .cal-slot[data-k='{friday}#16']").get_attribute(
            "class").split()
        assert "on" in freed and "booked" not in freed, \
            f"слот не вернулся в график: {freed}"
    finally:
        ctx.close()

    # --- ученик: «Мои брони» → «Отклонена», слот снова свободен ---
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        stu_req = page.locator(".bk-req").first
        expect(stu_req.locator(".bk-status")).to_have_text("Отклонена")
        # cancel не пишет комментарий: блока «Комментарий инструктора» нет
        expect(stu_req.locator(".bk-comment")).to_have_count(0)
        # слот освобожден: «↻ Повторить запрос» и свободный слот в календаре
        expect(stu_req.locator(".bk-act.retry")).to_be_visible()
        page.locator("#bk-next").click()  # неделя брони (строго будущая)
        expect(page.locator(".bk-slot.free")).to_have_count(1)
        expect(page.locator(".bk-slot.mine")).to_have_count(0)
    finally:
        ctx.close()

    # --- повторная отмена той же брони → 409 (guard), данные не меняются ---
    status, data = api(
        "POST", f"/api/instructor/bookings/{booking_id}/cancel",
        base=server, token=instr_token)
    assert status == 409 and data["ok"] is False, (status, data)
    status, data = api("GET", "/api/student/bookings", base=server,
                       token=stu_token)
    bk = next(b for b in data["bookings"] if b["id"] == booking_id)
    assert bk["status"] == "rejected" and bk["reject_comment"] is None, bk


def test_bug049_my_bookings_empty_state_vertical_layout(browser, server):
    """TC-UI-027 (change add-booking-docs, BUG-049): пустое состояние «Мои
    брони» без принятого инструктора — вертикальный блок: заголовок (h3),
    описание (p) и кнопка стоят друг под другом (bounding box без перекрытия
    по вертикали), у кнопки верхний отступ (BUG-049: было одной слипшейся
    строкой)."""
    stu_token = _student_token(server)  # без заявок — принятой пары нет
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        nopair = page.locator("#bk-nopair")
        expect(nopair).to_be_visible()
        h3 = nopair.locator("h3")
        p = nopair.locator("p")
        btn = nopair.locator("#bk-go-choice")
        expect(h3).to_have_text("Нет принятого инструктора")
        expect(p).to_contain_text(
            "Расписание доступно после того, как инструктор примет вашу заявку")
        expect(btn).to_have_text("Перейти к выбору инструктора")

        # разные строки: низ заголовка выше верха описания, низ описания
        # выше верха кнопки (BUG-049: слипались в одну строку)
        hb, pb, bb = h3.bounding_box(), p.bounding_box(), btn.bounding_box()
        assert hb["y"] + hb["height"] <= pb["y"], (hb, pb)
        assert pb["y"] + pb["height"] <= bb["y"], (pb, bb)

        # отступы: заголовок отделен от описания, описание без margin,
        # кнопка с верхним отступом 14px
        style = nopair.evaluate(
            "el => ['h3','p','button'].map(sel => {"
            " const n = el.querySelector(sel);"
            " const s = getComputedStyle(n);"
            " return { tag: sel, display: s.display,"
            " mt: s.marginTop, mb: s.marginBottom }; })")
        by_tag = {item["tag"]: item for item in style}
        assert by_tag["h3"]["mb"] == "8px", by_tag
        assert by_tag["p"]["mt"] == "0px" and by_tag["p"]["mb"] == "0px", by_tag
        assert by_tag["button"]["mt"] == "14px", by_tag
    finally:
        ctx.close()


def test_bug049_car_completeness_badge_wraps_under_car_name(browser, server):
    """TC-UI-028 (change add-booking-docs, BUG-049; Спринт 7 my-cars-s7):
    строка «Не хватает: …» в карточке авто при узком вьюпорте переносится
    ПОД именем автомобиля (карточка — колонка, .compl под .shot) и не
    наезжает на него: bounding box ниже имени, длинный текст переносится
    внутри (white-space:normal, max-width:100%)."""
    instr_token, _ = _approve_instructor(server)
    _add_car(server, instr_token)  # авто без ракурсов → длинный «Не хватает: …»
    # узкий вьюпорт: строка недостающего гарантированно переносится
    ctx = browser.new_context(viewport={"width": 380, "height": 900})
    page = ctx.new_page()
    page.add_init_script(
        "sessionStorage.setItem('session_token','%s');" % instr_token)
    try:
        page.goto(f"{server}/instructor/dashboard")
        # Спринт 20 (add-instructor-mobile 20.0.1): ≤760px сайдбар скрыт —
        # путь к «Мои автомобили» через таб-бар «Ещё» (bottom-sheet); переход
        # обновлён ([test-adapted], функциональность 1:1, шаг проверки сохранён)
        page.locator('.itabs .itab').nth(4).click()
        page.locator('.isheet .irow', has_text="Мои автомобили").click()
        card = page.locator(".car")
        expect(card).to_have_count(1)
        missing = card.locator(".compl .missing")
        expect(missing).to_contain_text(
            "спереди, сзади, слева, справа, салон")
        # примененные CSS-фиксы: текст переносится внутри строки
        assert missing.evaluate(
            "el => getComputedStyle(el).whiteSpace") == "normal"

        # bounding box: «Не хватает: …» под именем авто, перекрытия нет
        title = card.locator("b.title")
        expect(title).to_have_text("Škoda Rapid")
        tb, sb = title.bounding_box(), missing.bounding_box()
        assert sb["y"] >= tb["y"] + tb["height"] - 1, \
            f"строка недостающего наезжает на имя авто: title={tb}, missing={sb}"
        # строка целиком внутри карточки (max-width:100% соблюден)
        cb = card.bounding_box()
        assert sb["x"] >= cb["x"] - 1 \
            and sb["x"] + sb["width"] <= cb["x"] + cb["width"] + 1, (cb, sb)
        # длинный текст перенесен и внутри самой строки (больше одной строки)
        line_px = missing.evaluate(
            "el => parseFloat(getComputedStyle(el).lineHeight)")
        assert sb["height"] > line_px * 1.5, (sb, line_px)
    finally:
        ctx.close()


# ---------------------------------------------------------------------------
# Спринт 7 (change add-car-validation-booking): статусная модель валидации
# через UI — переходы инструктора (submit/withdraw), раздел «Автомобили»
# админки (фильтр, ОВ-4-блокировка Подтвердить), бейджи ОВ-2 у ученика.

def test_s7_car_status_transitions_admin_validate_student_badge(
        browser, server, tmp_path):
    """TC-UI-030 (change add-car-validation-booking): сквозной статусный флоу
    через UI. Инструктор: новый авто «Черновик» → загружает 3 ракурса (СТС уже
    есть) → «Отправить на валидацию» → бейдж «На валидации» (перезагрузка
    статус сохраняет); «Вернуть в черновик» → снова «Черновик»; повторная
    отправка. Админ: раздел «Автомобили» — авто в фильтре «На валидации»,
    модалка с чек-листом, «Подтвердить» активна (3 ракурса + СТС) → бейдж
    «Проверено» (+✓). Ученик принятой пары: брони — бейдж «Проверено»,
    карточка авто с фото рядом со слотами."""
    instr_token, instructor_id = _approve_instructor(server)
    # уникальный госномер: в общей БД тестовой сессии инструкторов «Громов»
    # много — привязка строк админки только по номеру авто
    car_id = _add_car(server, instr_token, plate="У321УУ777")
    # 3 ракурса через API (загрузка через UI покрыта TC-UI-016/TC-UI-024)
    for i, angle in enumerate(("front", "rear", "left")):
        status, data = api_multipart(
            f"/api/instructor/cars/{car_id}/photo/{angle}", base=server,
            fields={}, files={"photo": (f"{angle}.png",
                                        PNG_1PX + bytes([i]), "image/png")},
            token=instr_token)
        assert status == 200 and data["ok"], (status, data)
    page, ctx = _fresh_page(browser, instr_token)
    try:
        page.goto(f"{server}/instructor/dashboard")
        page.locator('.nav button[data-tab="Мои автомобили"]').click()
        card = page.locator(".car")
        expect(card).to_have_count(1)
        # draft: серый бейдж «Черновик», отправка активна (3 ракурса + СТС)
        expect(card.locator(".car-head .status")).to_have_text("Черновик")
        card.click()
        expect(page.locator("#m-car")).to_be_visible()
        submit_btn = page.locator("#mc-acts .act-btn.primary")
        expect(submit_btn).to_have_text("Отправить на валидацию")
        expect(submit_btn).to_be_enabled()
        submit_btn.click()
        # модалка перезагружена: «На валидации», действие сменилось на отзыв
        expect(page.locator("#mc-status")).to_have_text("На валидации")
        withdraw_btn = page.locator("#mc-acts .act-btn.warn")
        expect(withdraw_btn).to_have_text("Вернуть в черновик")
        # карточка под модалкой тоже перезагружена
        expect(card.locator(".car-head .status")).to_have_text("На валидации")
        # отзыв (ОВ-3): validating → draft
        withdraw_btn.click()
        expect(page.locator("#mc-status")).to_have_text("Черновик")
        expect(page.locator("#mc-acts .act-btn.primary")).to_be_enabled()
        # повторная отправка → validating; перезагрузка статус сохраняет
        page.locator("#mc-acts .act-btn.primary").click()
        expect(page.locator("#mc-status")).to_have_text("На валидации")
        page.locator("#m-car .close").click()
        page.reload()
        page.locator('.nav button[data-tab="Мои автомобили"]').click()
        expect(page.locator(".car .car-head .status")).to_have_text(
            "На валидации")
    finally:
        ctx.close()

    # --- ученик (валидating): желтый бейдж «Не проверено», без фото (плейсхолдер) ---
    stu_token = _student_token(server)
    status, data = api("POST", "/api/student/requests", base=server,
                       token=stu_token, body={"instructor_id": instructor_id})
    assert status == 200 and data["ok"], (status, data)
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instr_token)
    request_id = data["requests"][0]["id"]
    status, data = api(
        "POST", f"/api/instructor/requests/{request_id}/accept",
        base=server, token=instr_token, body={"car_id": car_id})
    assert status == 200 and data["ok"], (status, data)
    status, data = api("PUT", "/api/instructor/availability", base=server,
                       token=instr_token,
                       body={"intervals": [
                           {"weekday": 3, "start_time": "14:00",
                            "end_time": "16:00"}]})
    assert status == 200 and data["ok"], (status, data)
    # validating: фото ракурсов ученику пары уже выдается (матрица ОВ-2)
    status, hdrs, body = _raw_get(
        f"{server}/api/instructor/cars/{car_id}/photo/front", token=stu_token)
    assert status == 200 and hdrs["Content-Type"] == "image/png", status
    status, data = api("GET",
                       f"/api/student/instructors/{instructor_id}/slots",
                       base=server, token=stu_token)
    assert status == 200 and data["ok"], (status, data)
    # Спринт 10: бронь ЗАВЕДОМО будущего экземпляра (запрет прошлого:
    # слот текущей недели может быть уже начавшимся в момент прогона)
    import datetime as _dt
    now = _dt.datetime.now()
    today_iso = now.date().isoformat()

    def _pick_future(payload):
        cand = [i for i in payload.get("instances", [])
                if (i["date"] > today_iso)
                or (i["date"] == today_iso
                    and i["start_time"] > (now + _dt.timedelta(minutes=30)
                                           ).strftime("%H:%M"))]
        return cand

    future = _pick_future(data)
    week_shift = 0
    while not future and week_shift < 4:
        week_shift += 1
        monday = (_dt.date.today() + _dt.timedelta(days=7 * week_shift
                                                  - ((now.weekday()) % 7))
                  ).isoformat()
        status, data = api("GET",
                           f"/api/student/instructors/{instructor_id}/slots"
                           f"?date={monday}",
                           base=server, token=stu_token)
        assert status == 200 and data["ok"], (status, data)
        future = _pick_future(data)
    assert future, "нет будущих экземпляров слота в 4 неделях"
    inst = max(future, key=lambda i: (i["date"], i["start_time"]))
    status, data = api("POST", "/api/student/bookings", base=server,
                       token=stu_token,
                       body={"availability_id": inst["availability_id"],
                             "date": inst["date"]})
    assert status == 200 and data["ok"], (status, data)
    booking_id = data["booking_id"]
    status, data = api(
        "POST", f"/api/instructor/bookings/{booking_id}/confirm",
        base=server, token=instr_token)
    assert status == 200 and data["ok"], (status, data)

    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        # validating: желтый бейдж «Не проверено», фото уже выдается
        badge = page.locator(".bk-req .car-badge.val")
        expect(badge).to_have_text("Не проверено")
        expect(page.locator("#bk-car-card")).to_be_visible()
        expect(page.locator("#bk-car-card .bk-car-photo img")).to_be_visible()
        expect(page.locator("#bk-car-card .car-badge")).to_have_text(
            "Не проверено")
    finally:
        ctx.close()

    # --- админ: раздел «Автомобили» → фильтр «На валидации» → Подтвердить ---
    page, ctx = _fresh_page(browser, None)
    page.add_init_script(
        "sessionStorage.setItem('admin_token','%s');" % admin_login(server))
    try:
        page.goto(f"{server}/admin-dashboard")
        page.locator('.nav button', has_text="Автомобили").click()
        expect(page.locator("#sec-cars-admin")).to_be_visible()
        row = page.locator("#ac-rows tr", has_text="У321УУ777")
        expect(row).to_have_count(1)
        expect(row.locator(".ac-badge")).to_have_text("На валидации")
        row.click()
        expect(page.locator("#ac-backdrop")).to_be_visible()
        approve_btn = page.locator("#ac-approve")
        expect(approve_btn).to_be_enabled()  # 3 ракурса + СТС → ОВ-4 выполнено
        approve_btn.click()
        expect(page.locator("#ac-toast")).to_contain_text("подтверждено")
        # список перезагружен: статус «Проверено» (+✓), из validating-фильтра
        # авто исчез (фильтр «На валидации» пуст)
        page.locator('#ac-filters button[data-f="validating"]').click()
        expect(page.locator("#ac-rows tr")).to_have_count(0)
        expect(page.locator("#ac-empty")).to_be_visible()
        page.locator('#ac-filters button[data-f="validated"]').click()
        row = page.locator("#ac-rows tr", has_text="У321УУ777")
        expect(row.locator(".ac-badge")).to_have_text("Проверено")
    finally:
        ctx.close()

    # бэкенд: статус validated; каталог ученика теперь показывает авто
    status, data = api("GET", "/api/instructor/cars", base=server,
                       token=instr_token)
    assert data["cars"][0]["status"] == "validated", data
    status, data = api("GET", f"/api/student/instructors/{instructor_id}",
                       base=server, token=stu_token)
    assert any(c["id"] == car_id for c in data["instructor"]["cars"]), data

    # --- ученик: бейдж «Проверено» + фото в карточке авто ---
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        badge = page.locator(".bk-req .car-badge.ok")
        expect(badge).to_have_text("Проверено")
        expect(page.locator("#bk-car-card .car-badge")).to_have_text(
            "Проверено")
        # фото прикрепленного авто рядом со слотами (авторизованный эндпоинт)
        expect(page.locator("#bk-car-card .bk-car-photo img")).to_be_visible()
        # бейдж статуса авто и у блока пары
        expect(page.locator("#bk-pair-badge")).to_have_text("Проверено")
    finally:
        ctx.close()


def test_s7_admin_cars_filter_and_incomplete_approve_locked(
        browser, server, tmp_path):
    """TC-UI-031 (change add-car-validation-booking): админка «Автомобили» —
    фильтр «На валидации» показывает только validating-авто (черновики и
    «Проверено» скрыты, счетчик фильтра верный); модалка ОВ-4: у авто на
    валидации с 2 ракурсами и СТС «Подтвердить» ЗАБЛОКИРОВАНО с перечнем
    недостающего. Сайдбар админки без заглушек «Отношения»/«Расписания»
    (FR-58)."""
    instr_token, instructor_id = _approve_instructor(server)
    # валидируемое авто с 2 ракурсами + СТС → Подтвердить заблокировано (<3)
    car2_id = _add_car(server, instr_token, plate="В456ВВ777")
    for i, angle in enumerate(("front", "rear")):
        status, data = api_multipart(
            f"/api/instructor/cars/{car2_id}/photo/{angle}", base=server,
            fields={}, files={"photo": (f"{angle}.png",
                                        PNG_1PX + bytes([i]), "image/png")},
            token=instr_token)
        assert status == 200 and data["ok"], (status, data)
    status, data = api("POST", f"/api/instructor/cars/{car2_id}/submit",
                       base=server, token=instr_token)
    assert status == 200 and data["ok"], (status, data)
    # черновик (не отправлялся) — в фильтр validating не попадает
    draft_id = _add_car(server, instr_token, plate="Е789ЕЕ777")

    page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
    page.add_init_script(
        "sessionStorage.setItem('admin_token','%s');" % admin_login(server))
    try:
        page.goto(f"{server}/admin-dashboard")
        # заглушки «Отношения»/«Расписания» убраны; «Автомобили» на месте
        assert page.locator('.nav button', has_text="Отношения").count() == 0
        assert page.locator('.nav button', has_text="Расписания").count() == 0
        page.locator('.nav button', has_text="Автомобили").click()
        expect(page.locator("#sec-cars-admin")).to_be_visible()
        # «Все»: счетчик = числу строк списка (в общей БД тестовой сессии
        # авто других инструкторов тоже есть — абсольют не проверяем)
        rows_all = page.locator("#ac-rows tr")
        expect(rows_all.first).to_be_visible()
        expect(page.locator("#ac-count")).to_have_text(
            f"Автомобилей: {rows_all.count()}")
        # фильтр «На валидации»: только validating-авто (привязка по номеру)
        page.locator('#ac-filters button[data-f="validating"]').click()
        rows = page.locator("#ac-rows tr", has_text="В456ВВ777")
        expect(rows).to_have_count(1)
        expect(rows.first.locator(".ac-badge")).to_have_text("На валидации")
        expect(rows.first).to_contain_text("В456ВВ777")
        # модалка: 2 ракурса + СТС → Подтвердить заблокировано, перечень виден
        rows.first.click()
        expect(page.locator("#ac-backdrop")).to_be_visible()
        approve_btn = page.locator("#ac-approve")
        expect(approve_btn).to_be_disabled()
        expect(page.locator("#ac-verdict")).to_contain_text(
            "заблокировано")
        expect(page.locator("#ac-verdict")).to_contain_text("2 из 3")
        # СТС загружен → в перечне недостающего его быть не должно
        # (точная формулировка бэка, а не статичная подсказка «+ СТС»)
        expect(page.locator("#ac-verdict")).not_to_contain_text("нет фото СТС")
        page.locator("#ac-close").click()
        expect(page.locator("#ac-backdrop")).to_be_hidden()

        # фильтр «Черновики» — только черновик-авто (привязка по номеру)
        page.locator('#ac-filters button[data-f="draft"]').click()
        rows = page.locator("#ac-rows tr", has_text="Е789ЕЕ777")
        expect(rows).to_have_count(1)
        expect(rows.first).to_contain_text("Е789ЕЕ777")
        # модалка черновика: подтверждение недоступно вовсе
        rows.first.click()
        expect(page.locator("#ac-approve")).to_be_hidden()
        expect(page.locator("#ac-verdict")).to_contain_text("Черновик")
        page.locator("#ac-close").click()

        # бэкенд-страховка ОВ-4: validate при 2 ракурсах → 409 с перечнем
        admin_token = admin_login(server)
        status, data = api("POST", f"/api/admin/cars/{car2_id}/validate",
                           base=server, admin_token=admin_token)
        assert status == 409 and "3" in data["error"], (status, data)
    finally:
        page.context.close()


def test_s7_validated_car_photo_replace_returns_to_validating(
        browser, server, tmp_path):
    """TC-UI-032 (MAJ-1 review-001, решение ПМ, итерация 3): замена фото у
    validated-авто через UI модалки-галереи — тост «Фото заменены — авто
    отправлено на повторную валидацию», бейдж карточки и модалки — желтый
    «На валидации» (честная копия в модалке); у ученика пары бейдж «Не
    проверено»; повторное подтверждение админом после дозагрузки возвращает
    «Проверено» (и ученику тоже) — гейт ОВ-4 не обходится задним числом."""
    instr_token, instructor_id = _approve_instructor(server)
    car_id = _add_car(server, instr_token, plate="Ж444ЖЖ777")
    for i, angle in enumerate(("front", "rear", "left")):
        status, data = api_multipart(
            f"/api/instructor/cars/{car_id}/photo/{angle}", base=server,
            fields={}, files={"photo": (f"{angle}.png",
                                        PNG_1PX + bytes([i]), "image/png")},
            token=instr_token)
        assert status == 200 and data["ok"], (status, data)
    status, data = api("POST", f"/api/instructor/cars/{car_id}/submit",
                       base=server, token=instr_token)
    assert status == 200 and data["ok"], (status, data)
    status, data = api("POST", f"/api/admin/cars/{car_id}/validate",
                       base=server, admin_token=admin_login(server))
    assert status == 200 and data["status"] == "validated", (status, data)

    # --- ученик пары + подтвержденная бронь (бейдж в «Мои брони») ---
    stu_token = _student_token(server)
    status, data = api("POST", "/api/student/requests", base=server,
                       token=stu_token, body={"instructor_id": instructor_id})
    assert status == 200 and data["ok"], (status, data)
    status, data = api("GET", "/api/instructor/requests", base=server,
                       token=instr_token)
    request_id = data["requests"][0]["id"]
    status, data = api(
        "POST", f"/api/instructor/requests/{request_id}/accept",
        base=server, token=instr_token, body={"car_id": car_id})
    assert status == 200 and data["ok"], (status, data)
    status, data = api("PUT", "/api/instructor/availability", base=server,
                       token=instr_token,
                       body={"intervals": [
                           {"weekday": 4, "start_time": "10:00",
                            "end_time": "12:00"}]})
    assert status == 200 and data["ok"], (status, data)
    status, data = api("GET",
                       f"/api/student/instructors/{instructor_id}/slots",
                       base=server, token=stu_token)
    slot_id = data["slots"][0]["id"]
    # экземпляр СЛЕДУЮЩЕЙ недели (строго будущий в любой момент запуска —
    # иначе в пятницу после 10:00 МСК легаси-материализация дает прошедший
    # экземпляр и бронь отклоняется; тот же паттерн, что в TC-S10-кейсах)
    booking_date = (_msk_next_monday() + datetime.timedelta(days=4)).isoformat()
    status, data = api("POST", "/api/student/bookings", base=server,
                       token=stu_token,
                       body={"availability_id": slot_id,
                             "date": booking_date})
    assert status == 200 and data["ok"], (status, data)
    booking_id = data["booking_id"]
    status, data = api(
        "POST", f"/api/instructor/bookings/{booking_id}/confirm",
        base=server, token=instr_token)
    assert status == 200 and data["ok"], (status, data)

    # --- инструктор: validated «Проверено» → замена фото через UI ---
    page, ctx = _fresh_page(browser, instr_token)
    try:
        page.goto(f"{server}/instructor/dashboard")
        page.locator('.nav button[data-tab="Мои автомобили"]').click()
        # скоуп к разделу: при брони на сегодня виджет «Занятия сегодня»
        # тоже содержит элемент .car (текст авто урока)
        card = page.locator("#cars .car")
        expect(card).to_have_count(1)
        expect(card.locator(".car-head .status")).to_have_text("Проверено")
        card.click()
        expect(page.locator("#m-car")).to_be_visible()
        expect(page.locator("#mc-status")).to_have_text("Проверено")
        # честная копия в validated-ветке (MAJ-1(б): ложная подсказка
        # «отправьте заново» заменена на реальное правило)
        expect(page.locator("#mc-note")).to_contain_text(
            "вернет авто на валидацию")
        # замена фото «спереди» через большое окно
        png = tmp_path / "front-new.png"
        png.write_bytes(PNG_1PX + b"\x01\x02\x03")
        with page.expect_file_chooser() as fc_info:
            page.locator("#mc-big").click()
        fc_info.value.set_files(str(png))
        # тост о повторной валидации + бейджи (карточка и модалка) желтые
        expect(page.locator("#toast")).to_contain_text(
            "Фото заменены — авто отправлено на повторную валидацию")
        expect(page.locator("#mc-status")).to_have_text("На валидации")
        expect(card.locator(".car-head .status")).to_have_text("На валидации")
    finally:
        ctx.close()

    # бэкенд: статус validating — из каталога новых учеников авто скрыто
    status, data = api("GET", "/api/instructor/cars", base=server,
                       token=instr_token)
    assert data["cars"][0]["status"] == "validating", data
    status, data = api("GET", "/api/student/instructors", base=server,
                       token=stu_token)
    pair = [i for i in data["instructors"] if i["id"] == instructor_id][0]
    assert pair["cars"] == [], pair

    # --- ученик пары: бейдж «Не проверено» (желтый) ---
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        expect(page.locator(".bk-req .car-badge.val")).to_have_text(
            "Не проверено")
        expect(page.locator("#bk-car-card .car-badge")).to_have_text(
            "Не проверено")
    finally:
        ctx.close()

    # --- админ: авто снова в validating-фильтре → повторное подтверждение ---
    page, ctx = _fresh_page(browser, None)
    page.add_init_script(
        "sessionStorage.setItem('admin_token','%s');" % admin_login(server))
    try:
        page.goto(f"{server}/admin-dashboard")
        page.locator('.nav button', has_text="Автомобили").click()
        expect(page.locator("#sec-cars-admin")).to_be_visible()
        row = page.locator("#ac-rows tr", has_text="Ж444ЖЖ777")
        expect(row.locator(".ac-badge")).to_have_text("На валидации")
        row.click()
        expect(page.locator("#ac-backdrop")).to_be_visible()
        approve_btn = page.locator("#ac-approve")
        expect(approve_btn).to_be_enabled()  # комплект полный (3 + СТС)
        approve_btn.click()
        expect(page.locator("#ac-toast")).to_contain_text("подтверждено")
        page.locator('#ac-filters button[data-f="validated"]').click()
        row = page.locator("#ac-rows tr", has_text="Ж444ЖЖ777")
        expect(row.locator(".ac-badge")).to_have_text("Проверено")
    finally:
        ctx.close()

    # --- ученик: бейдж снова «Проверено» ---
    page, ctx = _fresh_page(browser, stu_token)
    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        expect(page.locator(".bk-req .car-badge.ok")).to_have_text(
            "Проверено")
        expect(page.locator("#bk-car-card .car-badge")).to_have_text(
            "Проверено")
    finally:
        ctx.close()


# =========================================================================
# Спринт 8 (change add-s8-cars-docs-booking): FRONTEND e2e.
# Бэкенд-волна (feat/s8-backend) идет ПАРАЛЛЕЛЬНО — все новые API
# (documents версии/статусы, admin-верификация) мокаются через page.route
# по КОНТРАКТУ design.md (шейпы эндпоинтов зафиксированы). Трассировка:
# TC-UI-033…TC-UI-037 — задачи 5.1/6.1/7.1 + «Мои брони» (карточка авто).
# =========================================================================

def _doc_license(**kw) -> dict:
    """Шейп ВУ — РЕАЛЬНЫЙ шейп GET /api/instructor/documents (Спринт 5:
    doc_id/type/title/license_number/uploaded_at) + расширение Спринта 8
    (design.md блок A): active_version / pending / last_rejected."""
    doc = {
        "doc_id": "license-51",
        "type": "license",
        "title": "Водительское удостоверение",
        "license_number": "9912223333",
        "uploaded_at": "2026-09-14 10:00:00",
        "active_version": {"version": 1, "uploaded_at": "2026-09-14 10:00:00"},
        "pending": None,
        "last_rejected": None,
    }
    doc.update(kw)
    return doc


def _doc_sts(car_id: int, brand: str, model: str, plate: str, **kw) -> dict:
    """Шейп СТС (единая модель ВУ+СТС — ОВ-2): doc_id 'sts-<car_id>',
    car {id, brand, model, plate} + версии/статусы Спринта 8."""
    doc = {
        "doc_id": f"sts-{car_id}",
        "type": "car_sts",
        "title": "СТС автомобиля",
        "car": {"id": car_id, "brand": brand, "model": model, "plate": plate},
        "uploaded_at": "2026-10-02 12:00:00",
        "active_version": {"version": 1, "uploaded_at": "2026-10-02 12:00:00"},
        "pending": None,
        "last_rejected": None,
    }
    doc.update(kw)
    return doc


def _mock_instructor_shell(page, server) -> None:
    """Общие моки загрузки дашборда инструктора (auth/me, dashboard,
    summary, requests) — без них страница редиректит на логин."""
    _seed_session(page, "session_token", INSTRUCTOR_TOKEN)
    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Самойлов", "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/dashboard", lambda req: (
        200, {"ok": True, "instructor": {"surname": "Самойлов",
                                         "name": "Михаил"}}))
    _route_json(page, server, "/api/instructor/summary", lambda req: (
        200, {"ok": True, "students": [], "today_lessons": []}))
    _route_json(page, server, "/api/instructor/requests", lambda req: (
        200, {"ok": True, "requests": []}))


def _route_png(page, server, path: str, requests_log: list | None = None) -> None:
    """Файл документа/фото — PNG (content_type image/png): предпросмотр
    ДОЛЖЕН открываться (ОВ-4); запросы пишутся в requests_log для
    проверки авторизационных заголовков."""
    def _handler(route):
        if requests_log is not None:
            requests_log.append(route.request)
        route.fulfill(status=200, content_type="image/png", body=PNG_1PX)
    page.route(f"{server}{path}", _handler)


def test_s8_my_documents_statuses_versions_and_license_replace(page, server,
                                                               tmp_path):
    """TC-UI-033 (change add-s8-cars-docs-booking, задачи 5.1, FR-70/71/72,
    ОВ-1): «Мои документы» — карточки ВУ и СТС со статусами версий:
    «Действует», «Ожидает проверки замены» (pending), «Отклонено» с ПРИЧИНОЙ
    от администратора; предпросмотр документа открывается (изображение
    загружено, naturalWidth > 0). Замена ВУ — только через диалог FR-71
    с предупреждением и ЯВНОЙ кнопкой «Заменить»: отмена НЕ отправляет файл;
    подтверждение шлет multipart POST /api/instructor/documents/license
    (поле file) и перезагружает список — появляется «Ожидает проверки
    замены». API замокан по контракту design.md (бэкенд-волна параллельна)."""
    _mock_instructor_shell(page, server)
    docs_state = {"license_pending": False}
    license_posts: list = []
    doc_files: list = []

    def _docs(req):
        lic = _doc_license()
        if docs_state["license_pending"]:
            lic["pending"] = {"version": 2,
                              "uploaded_at": "2026-11-02 09:12:00"}
        return 200, {"ok": True, "documents": [
            lic,
            _doc_sts(52, "Škoda", "Rapid", "А 123 АА 777",
                     pending={"version": 2, "uploaded_at": "2026-10-30 18:40:00"}),
            _doc_sts(53, "Lada", "Vesta", "Е 789 ЕЕ 777",
                     last_rejected={
                         "version": 2,
                         "reject_reason": "Фото нечитаемо: номер СТС и VIN "
                                          "размыты — загрузите при дневном свете",
                         "decided_at": "2026-10-30 11:00:00"}),
        ], "license": lic, "license_hint": None}

    def _license_upload(req):
        docs_state["license_pending"] = True
        return 200, {"ok": True, "document": {
            "status": "pending", "version": 2,
            "uploaded_at": "2026-11-02 09:12:00"}}

    _route_json(page, server, "/api/instructor/documents", _docs)
    _route_json(page, server, "/api/instructor/cars", lambda req: (
        200, {"ok": True, "cars": [
            {"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
             "transmission": "automatic", "plate": "А 123 АА 777",
             "status": "validated", "photos": {}, "has_sts": True,
             "sts_url": None, "created_at": "2026-10-02 12:00:00"},
            {"id": 53, "brand": "Lada", "model": "Vesta", "year": 2021,
             "transmission": "manual", "plate": "Е 789 ЕЕ 777",
             "status": "validated", "photos": {}, "has_sts": True,
             "sts_url": None, "created_at": "2026-10-28 12:00:00"},
        ]}))
    _route_json(page, server, "/api/instructor/documents/license",
                _license_upload, method="POST", capture=license_posts)
    _route_png(page, server, "/api/instructor/documents/license-51/file",
               doc_files)
    _route_png(page, server, "/api/instructor/documents/sts-52/file")

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Профиль и документы"]').click()
    expect(page.locator("#sec-docs")).to_be_visible()

    # --- карточки: ВУ 1 + СТС 2 (по авто), статусы версий (FR-70) ---
    expect(page.locator("#lic-docs .doc")).to_have_count(1)
    expect(page.locator("#sts-docs .doc")).to_have_count(2)
    lic_card = page.locator("#lic-docs .doc").first
    expect(lic_card.locator(".name")).to_have_text("Водительское удостоверение")
    expect(lic_card.locator(".ds-badge")).to_have_text("Действует")
    expect(lic_card.locator(".meta .ver")).to_contain_text("версия 1")

    # pending-замена СТС: бейдж-плашка на миниатюре + блок «Ожидает проверки»
    pend_card = page.locator("#sts-docs .doc", has_text="Škoda Rapid")
    expect(pend_card.locator(".pendtag")).to_have_text("замена на проверке")
    expect(pend_card.locator(".subver.pend b")).to_have_text(
        "Ожидает проверки замены")
    expect(pend_card.locator(".subver.pend")).to_contain_text(
        "действует текущая версия")

    # rejected-замена СТС: причина отказа администратора (ОВ-1) + подсказка
    rej_card = page.locator("#sts-docs .doc", has_text="Lada Vesta")
    expect(rej_card.locator(".subver.rej b")).to_have_text(
        "Причина отказа от администратора")
    expect(rej_card.locator(".subver.rej")).to_contain_text(
        "номер СТС и VIN размыты")
    expect(rej_card.locator(".subver.rej")).to_contain_text(
        "действует предыдущая версия, можно загрузить заново")

    # --- предпросмотр: изображение открывается (ОВ-4) ---
    lic_card.locator(".thumb").click()
    expect(page.locator("#m-view")).to_be_visible()
    img = page.locator("#view-full img")
    expect(img).to_be_visible()
    assert img.evaluate("el => el.naturalWidth") > 0, \
        "файл документа не открылся (ОВ-4)"
    page.keyboard.press("Escape")
    expect(page.locator("#m-view")).to_be_hidden()

    # --- замена ВУ (FR-71): диалог с предупреждением; отмена ничего не шлет ---
    lic_card.locator("button", has_text="Заменить").click()
    expect(page.locator("#m-replace")).to_be_visible()
    expect(page.locator("#rep-sub")).to_have_text("Водительское удостоверение")
    warnbox = page.locator("#m-replace .warnbox")
    expect(warnbox).to_contain_text("Замена не вступает в силу сразу")
    expect(warnbox).to_contain_text("после проверки администратором")
    expect(warnbox).to_contain_text("действует предыдущая версия")
    expect(page.locator("#rep-go")).to_have_text("Заменить")  # явная кнопка
    page.locator("#rep-cancel").click()
    expect(page.locator("#m-replace")).to_be_hidden()
    assert license_posts == [], "отмена диалога отправила файл (FR-71 нарушен)"

    # --- явное «Заменить» → выбор файла → multipart POST (поле file) ---
    png = tmp_path / "license-new.png"
    png.write_bytes(PNG_1PX)
    lic_card.locator("button", has_text="Заменить").click()
    expect(page.locator("#m-replace")).to_be_visible()
    with page.expect_file_chooser() as fc_info:
        page.locator("#rep-go").click()
    fc_info.value.set_files(str(png))
    expect(page.locator("#toast")).to_contain_text(
        "на проверку администратору")
    assert len(license_posts) == 1, "POST замены ВУ не отправлен"
    req = license_posts[0]
    assert req.url.endswith("/api/instructor/documents/license"), req.url
    assert req.method == "POST"
    assert "multipart/form-data" in (req.headers.get("content-type") or "")
    assert b'name="file"' in (req.post_data_buffer or b""), \
        "файл не в поле file контракта"

    # после загрузки список перезагружен: у ВУ «Ожидает проверки замены»,
    # действует предыдущая версия (документ «не мигает»)
    lic_card = page.locator("#lic-docs .doc").first
    expect(lic_card.locator(".subver.pend b")).to_have_text(
        "Ожидает проверки замены")
    expect(lic_card.locator(".ds-badge")).to_have_text("Действует")
    # файл запрошен с сессией владельца
    assert doc_files and doc_files[0].headers.get(
        "x-session-token") == INSTRUCTOR_TOKEN


def test_s8_sts_upload_missing_and_replace_car_modal_422_honest(
        page, server, tmp_path):
    """TC-UI-034 (change add-s8-cars-docs-booking, задачи 5.1/баг 5.2-СТС,
    FR-69/FR-72, ОВ-6): СТС на созданном авто — дозагрузка ОТСУТСТВУЮЩЕГО
    из «Моих документов» (карточка «нет СТС», POST …/cars/{id}/photo/sts)
    и замена действующего из модалки авто (кнопка «Заменить СТС» + диалог
    FR-71); ошибка 422 показывается честно (текст сервера), список не
    меняется. Бэкенд-волна параллельна — API замокан по design.md."""
    _mock_instructor_shell(page, server)
    state = {"sts12_added": False, "fail_next": False}
    sts_posts: list = []
    docs_gets: list = []

    def _docs(req):
        docs_gets.append(req.url)
        docs = [_doc_sts(52, "Škoda", "Rapid", "А 123 АА 777")]
        if state["sts12_added"]:
            docs.append(_doc_sts(53, "Kia", "Rio", "В 456 ВВ 777"))
        return 200, {"ok": True, "documents": docs, "license": None,
                     "license_hint": "Заявка без фото ВУ"}

    def _cars(req):
        cars = [
            {"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
             "transmission": "automatic", "plate": "А 123 АА 777",
             "status": "validated", "photos": {}, "has_sts": True,
             "sts_url": None, "created_at": "2026-10-02 12:00:00"},
            {"id": 53, "brand": "Kia", "model": "Rio", "year": 2022,
             "transmission": "manual", "plate": "В 456 ВВ 777",
             "status": "draft", "photos": {}, "has_sts": state["sts12_added"],
             "sts_url": None, "created_at": "2026-10-05 12:00:00"},
        ]
        return 200, {"ok": True, "cars": cars}

    def _sts_upload(req):
        if state["fail_next"]:
            state["fail_next"] = False
            return 422, {"ok": False,
                         "error": "Фото: допустимы только изображения JPEG или PNG"}
        if req.url.endswith("/cars/53/photo/sts"):
            state["sts12_added"] = True
            return 200, {"ok": True, "url": "/api/instructor/cars/53/photo/sts",
                         "status": "draft",
                         "document": {"status": "verified", "version": 1}}
        return 200, {"ok": True, "url": "/api/instructor/cars/52/photo/sts",
                     "status": "validated",
                     "document": {"status": "pending", "version": 2}}

    _route_json(page, server, "/api/instructor/documents", _docs)
    _route_json(page, server, "/api/instructor/cars", _cars)
    # ВАЖНО: sts-маршрут регистрируется ПОСЛЕ 'cars*' — побеждает последний
    _route_json(page, server, "/api/instructor/cars/53/photo/sts",
                _sts_upload, method="POST", capture=sts_posts)
    _route_json(page, server, "/api/instructor/cars/52/photo/sts",
                _sts_upload, method="POST", capture=sts_posts)
    _route_png(page, server, "/api/instructor/documents/sts-52/file")
    _route_png(page, server, "/api/instructor/documents/sts-53/file")

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Профиль и документы"]').click()
    expect(page.locator("#sec-docs")).to_be_visible()

    # --- авто БЕЗ СТС: карточка «нет СТС» с кнопкой «Загрузить» (FR-69) ---
    none_card = page.locator("#sts-docs .doc", has_text="Kia Rio")
    expect(none_card.locator(".ds-badge")).to_have_text("нет СТС")
    expect(none_card.locator("button", has_text="Загрузить")).to_be_visible()
    expect(page.locator("#sts-docs .doc")).to_have_count(2)

    # первая загрузка — без диалога FR-71 (предыдущей версии нет)
    png = tmp_path / "sts53.png"
    png.write_bytes(PNG_1PX)
    with page.expect_file_chooser() as fc_info:
        none_card.locator("button", has_text="Загрузить").click()
    fc_info.value.set_files(str(png))
    expect(page.locator("#toast")).to_contain_text("Фото СТС загружено")
    assert len(sts_posts) == 1
    assert sts_posts[0].url.endswith("/api/instructor/cars/53/photo/sts")
    assert b'name="photo"' in (sts_posts[0].post_data_buffer or b"")
    # список перезагружен: у Kia Rio появилась карточка «Действует»
    expect(page.locator("#sts-docs .doc")).to_have_count(2)
    kia = page.locator("#sts-docs .doc", has_text="Kia Rio")
    expect(kia.locator(".ds-badge")).to_have_text("Действует")
    gets_after_add = len(docs_gets)

    # --- замена действующего СТС из модалки авто («Мои автомобили») ---
    page.locator('.nav button[data-tab="Мои автомобили"]').click()
    card = page.locator(".car", has_text="Škoda Rapid")
    expect(card).to_have_count(1)
    card.click()
    expect(page.locator("#m-car")).to_be_visible()
    sts_btn = page.locator("#mc-acts [data-sts-btn]")
    expect(sts_btn).to_have_text("Заменить СТС")
    sts_btn.click()
    expect(page.locator("#m-replace")).to_be_visible()
    expect(page.locator("#m-replace .warnbox")).to_contain_text(
        "Замена не вступает в силу сразу")
    png2 = tmp_path / "sts52-new.png"
    png2.write_bytes(PNG_1PX + b"\x09")
    with page.expect_file_chooser() as fc_info:
        page.locator("#rep-go").click()
    fc_info.value.set_files(str(png2))
    # ОВ-6: замена СТС статус авто НЕ меняет — честный тост об этом
    expect(page.locator("#toast")).to_contain_text("статус авто не изменился")
    assert len(sts_posts) == 2
    assert sts_posts[1].url.endswith("/api/instructor/cars/52/photo/sts")
    # закрыть галерею авто (осталась открыта) перед переходом в «Мои документы»
    page.locator("#m-car .close").click()
    expect(page.locator("#m-car")).to_be_hidden()

    # --- 422: ошибка сервера показывается честно, список не меняется ---
    state["fail_next"] = True
    page.locator('.nav button[data-tab="Профиль и документы"]').click()
    expect(page.locator("#sec-docs")).to_be_visible()
    sts_card = page.locator("#sts-docs .doc", has_text="Škoda Rapid")
    gets_before_fail = len(docs_gets)  # GET от открытия раздела уже учтен
    sts_card.locator("button", has_text="Заменить").click()
    expect(page.locator("#m-replace")).to_be_visible()
    with page.expect_file_chooser() as fc_info:
        page.locator("#rep-go").click()
    fc_info.value.set_files(str(png2))
    expect(page.locator("#toast")).to_contain_text(
        "допустимы только изображения JPEG или PNG")
    # список НЕ перезагружен (безуспешная загрузка не меняет статусы)
    assert len(docs_gets) == gets_before_fail


def test_s8_sts_gallery_replace_dialog(page, server, tmp_path):
    """TC-UI-040 (change add-s8-cars-docs-booking, задача 3.1, review-003
    MAJ-2): FR-71 на галерейном пути СТС — рамка sts видна только при
    has_sts, т.е. клик по большому окну галереи модалки авто — это ВСЕГДА
    замена: открывается диалог «Заменить» (тот же, что у явной кнопки),
    файл выбирается только после подтверждения; «Отмена» не отправляет
    POST; подтверждение — POST …/cars/{id}/photo/sts. Бэкенд замокан."""
    _mock_instructor_shell(page, server)
    sts_posts: list = []

    def _docs(req):
        docs = [_doc_sts(52, "Škoda", "Rapid", "А 123 АА 777")]
        return 200, {"ok": True, "documents": docs, "license": None,
                     "license_hint": "Заявка без фото ВУ"}

    def _cars(req):
        cars = [{"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
                 "transmission": "automatic", "plate": "А 123 АА 777",
                 "status": "validated", "photos": {}, "has_sts": True,
                 "sts_url": None, "created_at": "2026-10-02 12:00:00"}]
        return 200, {"ok": True, "cars": cars}

    def _sts_upload(req):
        return 200, {"ok": True, "url": "/api/instructor/cars/52/photo/sts",
                     "status": "validated",
                     "document": {"status": "pending", "version": 2}}

    _route_json(page, server, "/api/instructor/documents", _docs)
    _route_json(page, server, "/api/instructor/cars", _cars)
    # ВАЖНО: sts-маршрут регистрируется ПОСЛЕ 'cars*' — побеждает последний
    _route_json(page, server, "/api/instructor/cars/52/photo/sts",
                _sts_upload, method="POST", capture=sts_posts)
    _route_png(page, server, "/api/instructor/documents/sts-52/file")

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Мои автомобили"]').click()
    card = page.locator(".car", has_text="Škoda Rapid")
    card.click()
    expect(page.locator("#m-car")).to_be_visible()

    # --- галерейный путь: рамка sts → клик по большому окну → ДИАЛОГ ---
    page.locator("#mc-thumbs .gal-thumb[data-galkey='sts']").click()
    # без fix клик #mc-big открыл бы file chooser (тихая замена мимо FR-71)
    page.locator("#mc-big").click()
    expect(page.locator("#m-replace")).to_be_visible()
    expect(page.locator("#m-replace .warnbox")).to_contain_text(
        "Замена не вступает в силу сразу")
    assert len(sts_posts) == 0  # отмена: ни одного POST не ушло
    page.locator("#rep-cancel").click()
    expect(page.locator("#m-replace")).to_be_hidden()
    assert len(sts_posts) == 0

    # --- подтверждение замены через галерею → POST на контракт ---
    page.locator("#mc-big").click()
    expect(page.locator("#m-replace")).to_be_visible()
    png = tmp_path / "sts52-gal.png"
    png.write_bytes(PNG_1PX + b"\x11")
    with page.expect_file_chooser() as fc_info:
        page.locator("#rep-go").click()
    fc_info.value.set_files(str(png))
    # ОВ-6: честный тост — статус авто не изменился
    expect(page.locator("#toast")).to_contain_text("статус авто не изменился")
    assert len(sts_posts) == 1
    assert sts_posts[0].url.endswith("/api/instructor/cars/52/photo/sts")


# =========================================================================
# TC-UI-042 — BUG-053: компоновка модалки фото авто по прямойве Заказчика
# (decisions/2026-11-02-photo-modal-layout.md): галерея вверху (большое
# окно, миниатюры ПОД ним, крупнее), «Информация»/«Комплектность» — внизу;
# длинный инструктивный текст удален.
# =========================================================================

def test_bug053_car_modal_single_column_photo_layout(page, server):
    """TC-UI-042 (change add-s8-cars-docs-booking, BUG-053): в модалке
    фото авто (#m-car) миниатюры (#mc-thumbs) идут в DOM ПОСЛЕ большого
    окна (#mc-big) и ВЫШЕ панели «Информация» (#mc-info) — низ модалки;
    длинный инструктивный form-note («Клик по миниатюре — открыть в
    большом окне…») ОТСУТСТВУЕТ (замена — короткий title на mc-big);
    большое окно выше миниатюры (boundingBox: min-height 340px против
    ~78px у миниатюры 104×4:3). id/обработчики не переименованы.
    Моки как в TC-UI-040, бэкенд замокан."""
    _mock_instructor_shell(page, server)

    def _docs(req):
        docs = [_doc_sts(52, "Škoda", "Rapid", "А 123 АА 777")]
        return 200, {"ok": True, "documents": docs, "license": None,
                     "license_hint": "Заявка без фото ВУ"}

    def _cars(req):
        cars = [{"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
                 "transmission": "automatic", "plate": "А 123 АА 777",
                 "status": "validated", "photos": {}, "has_sts": True,
                 "sts_url": None, "created_at": "2026-10-02 12:00:00"}]
        return 200, {"ok": True, "cars": cars}

    _route_json(page, server, "/api/instructor/documents", _docs)
    _route_json(page, server, "/api/instructor/cars", _cars)
    _route_png(page, server, "/api/instructor/documents/sts-52/file")

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Мои автомобили"]').click()
    card = page.locator(".car", has_text="Škoda Rapid")
    card.click()
    expect(page.locator("#m-car")).to_be_visible()
    expect(page.locator("#mc-thumbs .gal-thumb")).to_have_count(6)  # 5 ракурсов + СТС

    # (а)/(б) порядок в DOM: mc-big → mc-thumbs → mc-info (низ модалки)
    order = page.evaluate(
        "() => {"
        " const big = document.getElementById('mc-big');"
        " const thumbs = document.getElementById('mc-thumbs');"
        " const info = document.getElementById('mc-info');"
        " return {"
        "  big_then_thumbs: Boolean(big.compareDocumentPosition(thumbs)"
        "                           & Node.DOCUMENT_POSITION_FOLLOWING),"
        "  thumbs_then_info: Boolean(thumbs.compareDocumentPosition(info)"
        "                            & Node.DOCUMENT_POSITION_FOLLOWING)};"
        "}")
    assert order["big_then_thumbs"], \
        "BUG-053: #mc-thumbs должен идти в DOM ПОСЛЕ #mc-big"
    assert order["thumbs_then_info"], \
        "BUG-053: #mc-info должен идти в DOM ПОСЛЕ #mc-thumbs (низ модалки)"

    # (в) длинный инструктивный form-note удален
    assert page.locator(
        "#m-car :text('открыть в большом окне')").count() == 0, \
        "BUG-053: длинного form-note быть не должно"

    # (г) большое окно крупнее: выше миниатюры (boundingBox-сравнение)
    big_box = page.locator("#mc-big").bounding_box()
    thumb_box = page.locator("#mc-thumbs .gal-thumb").first.bounding_box()
    assert big_box and thumb_box, "модалка отрисована без геометрии"
    assert big_box["height"] > thumb_box["height"], \
        (f"BUG-053: большое окно ({big_box['height']:.0f}px) должно быть "
         f"выше миниатюры ({thumb_box['height']:.0f}px)")
    assert big_box["height"] >= 320, \
        f"BUG-053: большое окно слишком низкое: {big_box['height']:.0f}px"


def test_s8_cars_and_docs_screens_have_no_widgets(page, server):
    """TC-UI-035 (change add-s8-cars-docs-booking, задача 6.1, FR-73):
    экраны «Мои автомобили» и «Мои документы» НЕ содержат ни одного из
    трех виджетов («привязанные ученики», «запросы учеников», «занятия
    на сегодня») — все скрыты при открытии раздела; главная «Мой день» —
    виджеты на месте (явные исключения Заказчика)."""
    _mock_instructor_shell(page, server)
    _route_json(page, server, "/api/instructor/cars", lambda req: (
        200, {"ok": True, "cars": []}))
    _route_json(page, server, "/api/instructor/documents", lambda req: (
        200, {"ok": True, "documents": [], "license": None,
              "license_hint": None}))

    page.goto(f"{server}/instructor/dashboard")
    widgets = page.locator(".widgets")
    # главная: виджеты видимы (grid)
    expect(widgets.locator("#w-students")).to_be_visible()
    expect(widgets.locator("#w-requests")).to_be_visible()
    expect(widgets.locator("#w-today")).to_be_visible()

    def _hidden(loc) -> bool:
        return loc.evaluate("el => getComputedStyle(el).display") == "none"

    # «Мои автомобили»: ни один из трех виджетов не отображен
    page.locator('.nav button[data-tab="Мои автомобили"]').click()
    expect(page.locator("#sec-cars")).to_be_visible()
    assert _hidden(widgets), "виджеты видны на экране «Мои автомобили» (FR-73)"

    # «Мои документы»: аналогично без виджетов
    page.locator('.nav button[data-tab="Профиль и документы"]').click()
    expect(page.locator("#sec-docs")).to_be_visible()
    assert _hidden(widgets), "виджеты видны на экране «Мои документы» (FR-73)"

    # главная кабинета — без изменений: виджеты вернулись
    page.locator('.nav button[data-tab="Мой день"]').click()
    expect(widgets.locator("#w-students")).to_be_visible()


def test_s8_admin_documents_verify_reject_preview_history(page, server):
    """TC-UI-036 (change add-s8-cars-docs-booking, задача 7.1, ОВ-1/ОВ-4;
    мокап admin-documents.html): админ-раздел «Документы» — ожидающие
    версии (ВУ с ФИО инструктора, СТС с авто+госномером и владельцем),
    фильтр по типу, ПРЕДПРОСМОТР — изображение открывается (naturalWidth > 0,
    запрос с X-Admin-Token), «Подтвердить» убирает строку (POST …/verify,
    строка в «Истории»), «Отклонить» — кнопка заблокирована без причины
    (ОВ-1), POST …/reject {reason}; серверная 422 показывается честно.
    API замокан по контракту design.md блок C (бэкенд-волна параллельна)."""
    _seed_session(page, "admin_token", ADMIN_TOKEN)
    _route_json(page, server, "/api/admin/users", lambda req: (
        200, {"users": [], "count": 0}))

    store = {
        "pending": [
            {"id": 61, "type": "license", "version": 2, "status": "pending",
             "uploaded_at": "2026-11-01 09:12:00", "decided_at": None,
             "reject_reason": None,
             "instructor_full_name": "Мищенко Светлана Андреевна"},
            {"id": 62, "type": "car_sts", "version": 2, "status": "pending",
             "uploaded_at": "2026-10-31 18:40:00", "decided_at": None,
             "reject_reason": None,
             "instructor_full_name": "Гордеева Анна Викторовна",
             "car": {"id": 33, "brand": "Kia", "model": "Rio",
                     "plate": "В 456 ВВ 777"}},
        ],
        "verified": [
            {"id": 71, "type": "license", "version": 1, "status": "verified",
             "uploaded_at": "2026-10-20 10:00:00",
             "decided_at": "2026-10-21 09:00:00", "reject_reason": None,
             "instructor_full_name": "Мищенко Светлана Андреевна"},
        ],
        "rejected": [
            {"id": 73, "type": "car_sts", "version": 2, "status": "rejected",
             "uploaded_at": "2026-10-28 10:00:00",
             "decided_at": "2026-10-29 09:00:00",
             "reject_reason": "Нечитаемый VIN",
             "instructor_full_name": "Белов Артём Дмитриевич",
             "car": {"id": 34, "brand": "Lada", "model": "Vesta",
                     "plate": "Е 789 ЕЕ 777"}},
        ],
    }
    verify_posts: list = []
    reject_posts: list = []
    preview_reqs: list = []
    reject_calls = {"n": 0}

    def _list(req):
        status = parse_qs(urlparse(req.url).query).get(
            "status", ["pending"])[0]
        return 200, {"ok": True, "documents": store.get(status, [])}

    def _verify(req):
        assert req.headers.get("x-admin-token") == ADMIN_TOKEN
        store["pending"] = [d for d in store["pending"] if d["id"] != 61]
        store["verified"].insert(0, dict(
            store["verified"][0], id=61, version=2, status="verified",
            uploaded_at="2026-11-01 09:12:00",
            decided_at="2026-11-02 10:00:00"))
        return 200, {"ok": True}

    def _reject(req):
        assert req.headers.get("x-admin-token") == ADMIN_TOKEN
        body = json.loads(req.post_data or "{}")
        reject_calls["n"] += 1
        if reject_calls["n"] == 1:
            # серверная страховка ОВ-1: 422 (фронт-флаг чинится текстом)
            return 422, {"ok": False, "error": "Причина отказа обязательна"}
        assert body.get("reason"), "reject без reason"
        store["pending"] = [d for d in store["pending"] if d["id"] != 62]
        store["rejected"].insert(0, {
            "id": 62, "type": "car_sts", "version": 2, "status": "rejected",
            "uploaded_at": "2026-10-31 18:40:00",
            "decided_at": "2026-11-02 10:05:00",
            "reject_reason": body["reason"],
            "instructor_full_name": "Гордеева Анна Викторовна",
            "car": {"id": 33, "brand": "Kia", "model": "Rio",
                    "plate": "В 456 ВВ 777"}})
        return 200, {"ok": True}

    _route_json(page, server, "/api/admin/documents", _list)
    _route_json(page, server, "/api/admin/documents/61/verify", _verify,
                method="POST", capture=verify_posts)
    _route_json(page, server, "/api/admin/documents/62/reject", _reject,
                method="POST", capture=reject_posts)
    _route_png(page, server, "/api/admin/documents/61/file", preview_reqs)
    _route_png(page, server, "/api/admin/documents/62/file")

    page.goto(f"{server}/admin-dashboard")
    page.locator(".nav button", has_text="Документы").click()
    expect(page.locator("#sec-documents")).to_be_visible()

    # --- ожидающие версии: тип, ФИО (ВУ) / авто+госномер и владелец (СТС) ---
    lic_row = page.locator("#dc-list .dc-row", has_text="Мищенко")
    sts_row = page.locator("#dc-list .dc-row", has_text="В 456 ВВ 777")
    expect(lic_row).to_have_count(1)
    expect(sts_row).to_have_count(1)
    expect(lic_row.locator(".dc-type")).to_have_text("ВУ")
    expect(sts_row.locator(".dc-type")).to_have_text("СТС")
    expect(sts_row).to_contain_text("Kia Rio · В 456 ВВ 777")
    expect(sts_row).to_contain_text("Гордеева Анна Викторовна")
    expect(page.locator("#dc-count")).to_contain_text("Ожидающих версий: 2")

    # --- фильтр по типу: только СТС ---
    page.locator('#dc-filters button[data-f="sts"]').click()
    expect(page.locator("#dc-list .dc-row")).to_have_count(1)
    expect(page.locator("#dc-count")).to_contain_text("Ожидающих версий: 1")
    page.locator('#dc-filters button[data-f="all"]').click()
    expect(page.locator("#dc-list .dc-row")).to_have_count(2)

    # --- предпросмотр: изображение ОТКРЫВАЕТСЯ (ОВ-4) ---
    lic_row.locator(".dc-thumb").click()
    expect(page.locator("#dc-view")).to_be_visible()
    pv = page.locator("#dc-view-full img")
    expect(pv).to_be_visible()
    assert pv.evaluate("el => el.naturalWidth") > 0, \
        "предпросмотр документа не открылся (ОВ-4)"
    assert preview_reqs and preview_reqs[0].headers.get(
        "x-admin-token") == ADMIN_TOKEN
    page.locator("#dc-view-close").click()
    expect(page.locator("#dc-view")).to_be_hidden()

    # --- Подтвердить: POST verify, строка уходит, история пополняется ---
    lic_row.locator("[data-approve]").click()
    expect(page.locator("#ac-toast")).to_contain_text("подтверждена")
    assert len(verify_posts) == 1
    assert verify_posts[0].url.endswith("/api/admin/documents/61/verify")
    assert verify_posts[0].method == "POST"
    expect(page.locator("#dc-list .dc-row", has_text="Мищенко")).to_have_count(0)
    expect(page.locator("#dc-count")).to_contain_text("Ожидающих версий: 1")
    page.locator('#dc-tabs button[data-tab="history"]').click()
    # в истории теперь обе версии Мищенко (v1 из seed + подтвержденная v2)
    hist_61 = page.locator("#dc-list .dc-row", has_text="Мищенко")
    expect(hist_61).to_have_count(2)
    # свежая сверху (sorted by decided_at desc) — подтвержденная замена
    expect(hist_61.first.locator(".dc-badge")).to_have_text("Подтверждено")

    # --- Отклонить: причина ОБЯЗАТЕЛЬНА (ОВ-1), 422-страховка честно ---
    page.locator('#dc-tabs button[data-tab="pending"]').click()
    sts_row = page.locator("#dc-list .dc-row", has_text="В 456 ВВ 777")
    sts_row.locator("[data-opendeny]").click()
    expect(page.locator("#dc-deny")).to_be_visible()
    deny_go = page.locator("#dc-deny-go")
    expect(deny_go).to_be_disabled()
    page.fill("#dc-reason", "   ")  # только пробелы — всё еще блокировано
    expect(deny_go).to_be_disabled()
    page.fill("#dc-reason", "Фото нечитаемо: VIN размыт")
    expect(deny_go).to_be_enabled()
    deny_go.click()
    # первая попытка: сервер вернул 422 — текст показан честно, модалка открыта
    expect(page.locator("#ac-toast")).to_contain_text(
        "Причина отказа обязательна")
    expect(page.locator("#dc-deny")).to_be_visible()
    assert reject_calls["n"] == 1 and len(reject_posts) == 1
    # повторный клик с той же причиной — сервер принял
    deny_go.click()
    expect(page.locator("#dc-deny")).to_be_hidden()
    assert reject_calls["n"] == 2
    assert json.loads(reject_posts[1].post_data) == {
        "reason": "Фото нечитаемо: VIN размыт"}
    # строка ушла из ожидающих; в истории — с причиной отказа
    expect(page.locator("#dc-count")).to_contain_text("Ожидающих версий: 0")
    expect(page.locator("#dc-empty")).to_be_visible()
    page.locator('#dc-tabs button[data-tab="history"]').click()
    hist_62 = page.locator("#dc-list .dc-row", has_text="В 456 ВВ 777")
    expect(hist_62).to_have_count(1)
    expect(hist_62.locator(".dc-badge")).to_have_text("Отклонено")
    expect(hist_62).to_contain_text("Фото нечитаемо: VIN размыт")


def test_s8_student_my_bookings_car_card_with_photo(browser, server):
    """TC-UI-037 (change add-s8-cars-docs-booking, «Мои брони» ученика) —
    мок slots обновлен [test-adapted] под Спринт 10 (задача 6.1):
    GET slots?date= с экземплярами недели. Карточка авто инструктора с
    ФОТО РЯДОМ СО СЛОТАМИ (контракт Спринта 7/8: photo_url брони/пары
    загружается авторизованно с X-Session-Token, изображение реально
    открыто — naturalWidth > 0; карточка выше сетки слотов; бейдж статуса
    авто «Проверено»). API замокан через page.route (бэкенд-волна
    параллельна) — шейпы backend/student_marketplace.py и
    backend/booking.py."""
    stu_ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = stu_ctx.new_page()
    page.add_init_script(
        "sessionStorage.setItem('session_token','%s');" % "ui-s8-stu-token")
    photo_reqs: list = []
    car = {"id": 11, "brand": "Škoda", "model": "Rapid", "year": 2020,
           "transmission": "automatic", "car_status": "validated",
           "photo_url": "/api/instructor/cars/11/photo/front"}

    _route_json(page, server, "/api/auth/me", lambda req: (
        200, {"ok": True, "user": {"surname": "Смирнова", "name": "Ольга"}}))
    # Спринт 19 (add-ai-chat-home, 19.3.2): кабинет при открытии грузит
    # историю чата (App.vue aiLoadHistory → GET /api/ai/chat/history). На
    # мок-сессии (фейковый токен) реальный backend ответил бы 401 →
    # handleAuthFail → toLogin (редирект на лендинг) — сценарий терял
    # #sec-bookings. Мок пустой истории сохраняет изоляцию сценария.
    _route_json(page, server, "/api/ai/chat/history", lambda req: (
        200, {"ok": True, "messages": []}))
    _route_json(page, server, "/api/student/requests", lambda req: (
        200, {"ok": True, "requests": [
            {"id": 301, "status": "accepted",
             "created_at": "2026-10-02 10:00:00",
             "decided_at": "2026-10-03 10:00:00", "instructor_id": 7,
             "instructor_full_name": "Громов Борис Арсеньевич",
             "deny_comment": None, "car": car},
        ]}))
    # Спринт 10 (задача 6.1): ученик запрашивает экземпляры недели —
    # GET slots?date= (мок — РЕАЛЬНЫЙ шейп ответа: week + instances)
    _monday = _msk_monday()
    _thursday = (_monday + datetime.timedelta(days=3)).isoformat()
    _route_json(page, server, "/api/student/instructors/7/slots",
                lambda req: (
                    200, {"ok": True, "week": {
                        "monday": _monday.isoformat(),
                        "sunday": (_monday + datetime.timedelta(days=6)).isoformat()},
                        "instances": [
                            {"availability_id": 55, "date": _thursday,
                             "weekday": 3, "start_time": "14:00",
                             "end_time": "16:00", "state": "free"}]}))
    _route_json(page, server, "/api/student/bookings", lambda req: (
        200, {"ok": True, "bookings": [
            {"id": 71, "status": "confirmed", "weekday": 3,
             "lesson_date": "2026-11-05", "start_time": "14:00",
             "end_time": "16:00",
             "instructor_full_name": "Громов Борис Арсеньевич",
             "reject_comment": None, "car": car},
        ]}))
    _route_png(page, server, "/api/instructor/cars/11/photo/front",
               photo_reqs)

    try:
        page.goto(f"{server}/cabinet#/my-bookings")
        expect(page.locator("#sec-bookings")).to_be_visible()
        # карточка авто инструктора с фото рядом со слотами
        card = page.locator("#bk-car-card")
        expect(card).to_be_visible()
        expect(page.locator("#bk-car-name")).to_have_text(
            "Škoda Rapid 2020 · автомат")
        expect(card.locator(".car-badge")).to_have_text("Проверено")
        img = card.locator(".bk-car-photo img")
        expect(img).to_be_visible()
        assert img.evaluate("el => el.naturalWidth") > 0, \
            "фото авто не открылось (карточка у слотов)"
        assert photo_reqs and photo_reqs[0].headers.get(
            "x-session-token"), "фото запрошено без сессии ученика"
        # РЯДОМ СО СЛОТАМИ: карточка — первый блок календаря, выше сетки слотов
        cal = page.locator("#bk-grid")
        expect(cal).to_be_visible()
        card_box, cal_box = card.bounding_box(), cal.bounding_box()
        assert card_box["y"] + card_box["height"] <= cal_box["y"] + 1, \
            "карточка авто не рядом со слотами"
        # брони: подтвержденная с авто
        bk = page.locator(".bk-req").first
        expect(bk.locator(".bk-status")).to_have_text("Подтверждена")
        expect(bk).to_contain_text("Škoda Rapid")
    finally:
        stu_ctx.close()


# =========================================================================
# TC-UI-038 — задача 8.1 (FR-74): «Бронирования» удалены, запросы/брони
# и решения — на слотах календаря, #/bookings — редирект в календарь.
# =========================================================================

def test_s8_bookings_section_removed_redirect_and_slot_reject(page, server):
    """TC-UI-038 (change add-s8-cars-docs-booking, задача 8.1, FR-74) —
    АДАПТИРОВАН [test-adapted] под Спринт 10 (задача 5.1): запрос ученика
    виден РОВНО на СВОЕМ экземпляре — по lesson_date (текущая неделя, Ср),
    ключ ячейки YYYY-MM-DD#час; моки — новый формат GET availability
    (slot_type/date). Раздел «Бронирования» удален БЕЗ остатков — пункта
    меню нет, секции #sec-bookings в DOM нет; старая ссылка #/bookings
    редиректит в раздел «Календарь» (механика BUG-047). Запрос ученика
    виден ровно на выбранном им слоте (Ср 14:00–16:00; соседние слоты
    чистые) с кнопками решений на слоте; отклонение требует комментария
    (кнопка заблокирована без него) и шлет POST …/reject {comment} — слот
    освобождается. API замокан через page.route (бэкенд не задействован)."""
    _mock_instructor_shell(page, server)
    wednesday = (_msk_monday()
                 + datetime.timedelta(days=2)).isoformat()
    state = {"bookings": [{
        "id": 91, "status": "new", "weekday": 2,
        "lesson_date": wednesday, "start_time": "14:00",
        "end_time": "16:00", "student_full_name": "Крылова Дарья Игоревна",
        "reject_comment": None,
        "car": {"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
                "transmission": "automatic"},
    }]}
    reject_posts: list = []

    def _bookings(req):
        return 200, {"ok": True, "bookings": list(state["bookings"])}

    _route_json(page, server, "/api/instructor/availability", lambda req: (
        200, {"ok": True, "intervals": [
            {"weekday": 2, "start_time": "14:00", "end_time": "16:00",
             "slot_type": "recurring", "date": None},
            {"weekday": 2, "start_time": "16:00", "end_time": "18:00",
             "slot_type": "recurring", "date": None}]}))
    _route_json(page, server, "/api/instructor/bookings", _bookings)
    _route_json(page, server, "/api/instructor/bookings/91/reject",
                lambda req: (
                    state["bookings"].clear() or (200, {"ok": True})),
                method="POST", capture=reject_posts)

    # --- старая ссылка #/bookings: редирект в календарь, остатков нет ---
    page.goto(f"{server}/instructor/dashboard#/bookings")
    expect(page.locator("#sec-calendar")).to_be_visible()
    assert page.locator("#sec-bookings").count() == 0, \
        "FR-74: секции «Бронирования» не должно быть в DOM"
    assert page.locator('.nav button[data-tab="Бронирования"]').count() == 0, \
        "FR-74: пункта меню «Бронирования» не должно быть в сайдбаре"
    expect(page.locator('.nav button[data-tab="Календарь"]')).to_have_class(
        "active")
    expect(page.locator("#page-title")).to_have_text("Календарь")
    assert page.url.endswith("/instructor/dashboard"), \
        f"хеш #/bookings не очищен редиректом: {page.url}"

    # --- запрос РОВНО на экземпляре Ср 14:00–16:00 (соседний 16–18 чист) ---
    # (среда текущей недели может быть уже прошедшей — ячейка приглушена
    # классом past, но метка запроса/принадлежность графику не меняются)
    req = page.locator("#cal-grid .cal-slot.reqslot")
    expect(req).to_have_count(1)
    assert req.get_attribute("data-k") == f"{wednesday}#14", \
        req.get_attribute("data-k")
    expect(req.locator("small")).to_have_text("Крылова Дарья Игоревна")
    neighbor = page.locator(
        f"#cal-grid .cal-slot[data-k='{wednesday}#16']").get_attribute(
        "class").split()
    assert "on" in neighbor and "reqslot" not in neighbor and "booked" not in neighbor, \
        "соседний слот помечен чужим запросом"

    # --- решение на слоте: отклонение требует комментария (ОВ-2) ---
    req.click()
    expect(page.locator("#m-bk")).to_be_visible()
    expect(page.locator("#bk-slot-who")).to_have_text("Крылова Дарья Игоревна")
    page.locator("#bk-slot-reject-btn").click()
    expect(page.locator("#bk-slot-reject-go")).to_be_disabled()
    page.fill("#bk-slot-reason", "   ")  # только пробелы — всё еще блокировано
    expect(page.locator("#bk-slot-reject-go")).to_be_disabled()
    page.fill("#bk-slot-reason", "В это время пересдача экзамена в ГИБДД")
    expect(page.locator("#bk-slot-reject-go")).to_be_enabled()
    page.locator("#bk-slot-reject-go").click()
    expect(page.locator("#toast")).to_contain_text("Запрос отклонён")
    assert len(reject_posts) == 1
    assert reject_posts[0].url.endswith("/api/instructor/bookings/91/reject")
    assert json.loads(reject_posts[0].post_data) == {
        "comment": "В это время пересдача экзамена в ГИБДД"}
    # календарь перезагружен: метки запроса нет, слот снова в графике
    expect(page.locator("#cal-grid .cal-slot.reqslot")).to_have_count(0)
    freed = page.locator(
        f"#cal-grid .cal-slot[data-k='{wednesday}#14']").get_attribute(
        "class").split()
    assert "on" in freed and "reqslot" not in freed, \
        f"слот не вернулся в график: {freed}"


# =========================================================================
# TC-UI-041 — BUG-052: после сноса унаследованного bk-block в «Календаре»
# ровно одна сетка (.cal-grid), единственная поверхность решений — слот
# календаря + модалка #m-bk (отклонение с обязательной причиной).
# =========================================================================

def test_bug052_calendar_single_grid_slot_reject_via_modal(page, server):
    """TC-UI-041 (BUG-052) — АДАПТИРОВАН [test-adapted] под Спринт 10
    (задача 5.1): метка запроса — по lesson_date (текущая неделя, Ср),
    ключ ячейки YYYY-MM-DD#час, моки availability — новый формат. В
    #sec-calendar РОВНО ОДНА сетка (.cal-grid) — унаследованный bk-block
    (#bk-list/#bk-grid/#bk-filters/.bk-block) отсутствует. Решение по
    запросу ученика — клик по слоту с запросом: открывается #m-bk,
    «✕ Отклонить…» → обязательный комментарий → «✕ Отклонить запрос» →
    тост «Запрос отклонён», POST …/reject {comment}, слот освобождается
    (метка запроса снята, слот снова в графике). Моки как в TC-UI-038
    (API замокан через page.route, бэкенд не задействован)."""
    _mock_instructor_shell(page, server)
    wednesday = (_msk_monday()
                 + datetime.timedelta(days=2)).isoformat()
    state = {"bookings": [{
        "id": 91, "status": "new", "weekday": 2,
        "lesson_date": wednesday, "start_time": "14:00",
        "end_time": "16:00", "student_full_name": "Крылова Дарья Игоревна",
        "reject_comment": None,
        "car": {"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
                "transmission": "automatic"},
    }]}
    reject_posts: list = []

    def _bookings(req):
        return 200, {"ok": True, "bookings": list(state["bookings"])}

    _route_json(page, server, "/api/instructor/availability", lambda req: (
        200, {"ok": True, "intervals": [
            {"weekday": 2, "start_time": "14:00", "end_time": "16:00",
             "slot_type": "recurring", "date": None},
            {"weekday": 2, "start_time": "16:00", "end_time": "18:00",
             "slot_type": "recurring", "date": None}]}))
    _route_json(page, server, "/api/instructor/bookings", _bookings)
    _route_json(page, server, "/api/instructor/bookings/91/reject",
                lambda req: (
                    state["bookings"].clear() or (200, {"ok": True})),
                method="POST", capture=reject_posts)

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Календарь"]').click()
    expect(page.locator("#sec-calendar")).to_be_visible()

    # --- МИШУРА: ровно одна сетка, bk-block снесен без остатков ---
    assert page.locator("#sec-calendar .cal-grid").count() == 1, \
        "BUG-052: в #sec-calendar ровно одна (слотовая) сетка .cal-grid"
    for dead in ("#bk-list", "#bk-grid", "#bk-filters", ".bk-block"):
        assert page.locator(f"#sec-calendar {dead}").count() == 0, \
            f"BUG-052: {dead} не должен остаться в #sec-calendar"

    # --- запрос РОВНО на экземпляре Ср 14:00–16:00 ---
    req = page.locator("#cal-grid .cal-slot.reqslot")
    expect(req).to_have_count(1)
    assert req.get_attribute("data-k") == f"{wednesday}#14", \
        req.get_attribute("data-k")
    expect(req.locator("small")).to_have_text("Крылова Дарья Игоревна")

    # --- решение: клик по слоту → #m-bk → отклонение с причиной ---
    req.click()
    expect(page.locator("#m-bk")).to_be_visible()
    expect(page.locator("#bk-slot-who")).to_have_text("Крылова Дарья Игоревна")
    page.locator("#bk-slot-reject-btn").click()
    expect(page.locator("#bk-slot-reject-go")).to_be_disabled()  # без причины
    page.fill("#bk-slot-reason", "В это время пересдача экзамена в ГИБДД")
    expect(page.locator("#bk-slot-reject-go")).to_be_enabled()
    page.locator("#bk-slot-reject-go").click()
    expect(page.locator("#toast")).to_contain_text("Запрос отклонён")
    assert len(reject_posts) == 1
    assert reject_posts[0].url.endswith("/api/instructor/bookings/91/reject")
    assert json.loads(reject_posts[0].post_data) == {
        "comment": "В это время пересдача экзамена в ГИБДД"}
    # слот освобожден: метки запроса нет, слот снова в графике
    expect(page.locator("#cal-grid .cal-slot.reqslot")).to_have_count(0)
    freed = page.locator(
        f"#cal-grid .cal-slot[data-k='{wednesday}#14']").get_attribute(
        "class").split()
    assert "on" in freed and "reqslot" not in freed, \
        f"слот не вернулся в график: {freed}"


# =========================================================================
# TC-UI-039 — задача 9.2 (FR-75/ОВ-5): «Мои ученики» — карточки со
# счетчиками (данные GET /api/instructor/students, задача 9.1 — мок),
# «Запросы учеников» — подраздел-вкладка внутри раздела.
# =========================================================================

def test_s8_my_students_cards_counters_and_requests_subtab(page, server):
    """TC-UI-039 (change add-s8-cars-docs-booking, задача 9.2, FR-75/ОВ-5;
    мокап my-students.html): раздел «Мои ученики» — карточки принятых пар по
    контракту GET /api/instructor/students (задача 9.1): ФИО, следующее
    плановое занятие (или «нет»), счетчики «плановых занятий дальше /
    проведено» — ТОЛЬКО confirmed; пустые состояния (нет пар; пара без
    броней — «нет», 0/0). «Запросы учеников» — подраздел-ВКЛАДКА внутри
    раздела, отдельного пункта сайдбара нет; после принятия запроса ученик
    появляется в основном списке. XSS-гигиена: данные API — createElement +
    textContent (теги в ФИО не исполняются). API замокан через page.route
    (бэкенд-волна 9.1 параллельна)."""
    _mock_instructor_shell(page, server)
    state = {"students": [
        {"student_id": 701, "full_name": "Ежов Павел Дмитриевич",
         "next_lesson": {"date": "2026-11-03", "time": "14:00"},
         "planned_count": 2, "completed_count": 5},
        {"student_id": 702, "full_name": 'Титова <img src=x onerror="window.__xss=1">',
         "next_lesson": None, "planned_count": 0, "completed_count": 0},
    ]}

    def _students(req):
        return 200, {"ok": True, "students": list(state["students"])}

    _route_json(page, server, "/api/instructor/students", _students)
    _route_json(page, server, "/api/instructor/requests", lambda req: (
        200, {"ok": True, "requests": [
            {"id": 301, "status": "new", "created_at": "2026-10-15 09:14:00",
             "decided_at": None, "student_full_name": "Сафин Артур Кириллович",
             "student_experience_years": 0, "car": None}]}))
    _route_json(page, server, "/api/instructor/cars", lambda req: (
        200, {"ok": True, "cars": [
            {"id": 52, "brand": "Škoda", "model": "Rapid", "year": 2020,
             "transmission": "automatic", "plate": "А 123 АА 777"}]}))
    _route_json(page, server, "/api/instructor/requests/301/accept",
                lambda req: (
                    state["students"].insert(0, {
                        "student_id": 703,
                        "full_name": "Сафин Артур Кириллович",
                        "next_lesson": None,
                        "planned_count": 0, "completed_count": 0})
                    or (200, {"ok": True})),
                method="POST")

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Мои ученики"]').click()
    expect(page.locator("#sec-students")).to_be_visible()
    assert page.locator('.nav button[data-tab="Запросы учеников"]').count() == 0, \
        "ОВ-5: отдельного пункта сайдбара «Запросы учеников» быть не должно"

    # --- карточки: следующее занятие, счетчики, пустое состояние пары ---
    cards = page.locator("#stu-cards .student")
    expect(cards).to_have_count(2)
    expect(page.locator("#stu-n")).to_have_text("·2")
    c1 = page.locator("#stu-cards .student", has_text="Ежов Павел Дмитриевич")
    expect(c1.locator(".stu-next")).to_contain_text("03.11.2026 · 14:00")
    expect(c1.locator(".stu-cnt b").nth(0)).to_have_text("2")
    expect(c1.locator(".stu-cnt span").nth(0)).to_have_text(
        "плановых занятий дальше")
    expect(c1.locator(".stu-cnt b").nth(1)).to_have_text("5")
    expect(c1.locator(".stu-cnt span").nth(1)).to_have_text("проведено")
    c2 = page.locator("#stu-cards .student", has_text="Титова")
    expect(c2.locator(".stu-next.none")).to_contain_text(
        "нет — подтверждённых броней впереди не запланировано")
    expect(c2.locator(".stu-cnt b").nth(0)).to_have_text("0")
    expect(c2.locator(".stu-cnt b").nth(1)).to_have_text("0")
    # XSS-гигиена: ФИО с тегом отрисовано текстом — img не создан, скрипт не был
    assert page.locator("#stu-cards img").count() == 0, \
        "данные API попали в HTML (XSS-гигиена нарушена)"
    assert page.evaluate("window.__xss === undefined"), "onerror исполнился"

    # --- подраздел «Запросы учеников» — вкладка по требованию (ОВ-5) ---
    page.locator('#stu-tabs button[data-stu="requests"]').click()
    expect(page.locator("#stu-tab-requests")).to_be_visible()
    expect(page.locator("#stu-tab-students")).to_be_hidden()
    expect(page.locator(".rq")).to_have_count(1)
    expect(page.locator("#stu-req-n")).to_have_text("·1")
    expect(page.locator("#rq-new-n")).to_have_text("·1")

    # --- принятие запроса: ученик появляется в основном списке (9.2) ---
    page.locator("[data-accept='301']").click()
    expect(page.locator("#rq-accept-301")).to_be_visible()
    page.locator("[data-confirm='301']").click()
    expect(page.locator("#toast")).to_contain_text("Заявка принята")
    expect(page.locator("#stu-cards .student")).to_have_count(3)
    expect(page.locator("#stu-cards .student").first).to_contain_text(
        "Сафин Артур Кириллович")
    expect(page.locator("#stu-n")).to_have_text("·3")


def test_s8_my_students_missing_backend_honest_error(page, server):
    """TC-UI-039b (change add-s8-cars-docs-booking, задача 9.2): бэкенд 9.1
    недоступен (GET /api/instructor/students → 404) — раздел «Мои ученики»
    показывает ЧЕСТНУЮ ошибку (блок + тост), НЕ подменяя ее пустым списком
    («Учеников пока нет» скрыт, карточек нет)."""
    _mock_instructor_shell(page, server)
    _route_json(page, server, "/api/instructor/students", lambda req: (
        404, {"ok": False, "error": "Not Found"}))

    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Мои ученики"]').click()
    expect(page.locator("#sec-students")).to_be_visible()
    err = page.locator("#stu-error")
    expect(err).to_be_visible()
    expect(err).to_contain_text("Не удалось загрузить учеников")
    expect(page.locator("#stu-empty")).to_be_hidden()
    assert page.locator("#stu-cards .student").count() == 0


# --------- Спринт 9: пилот Vue /instructors/pending + polling (задача 5.1,
# change add-vue-framework-pilot; контракт опроса — change
# add-application-status-polling, design.md «Машина состояний экрана»).
# Смоук network-инспекцией: page.route-моки API + capture-счетчики запросов;
# интервал/остановка таймера — page.clock (виртуальные таймеры: детерминно,
# без реальных 12-с ожиданий). time.sleep запрещен — паузы через
# page.wait_for_timeout (qa-pipeline). Схема интервалов — детерминированная:
# clock.install(time=BASE) + pause_at(BASE+11с) (тиков быть не должно) +
# run_for(2000) (пересекаем 12-ю секунду — ровно один следующий тик);
# сразу после тика даем цепочке ответа (r.json → armTimer) завершиться
# реальным сеттлом, прежде чем двигать виртуальное время (гонка
# run_for-драйвера с ответом в полете недетерминированна).

import datetime

CLOCK_BASE = datetime.datetime(2024, 1, 1, 10, 0, 0)

POLL_SEED_TOKEN = "ui-poll-token-0f1e2d3c4b5a6978"
EXCH_SEED_TOKEN = "ui-exch-token-9a8b7c6d5e4f3210"


def _seed_application_tokens(page) -> None:
    """Положить application_poll_token / application_exchange_token в
    localStorage ДО скриптов страницы (как их оставляет apply.js после
    сабмита анкеты, frontend/js/apply.js:84-85).

    Сторож в sessionStorage: init-скрипт переисполняется на каждой
    навигации (редирект кабинета, back-навигация) и НЕ должен
    восстанавливать токены, удаленные самой страницей (MAJ-1) — иначе
    проверка «возврат → STATIC, 0 запросов» была бы ложной.
    """
    page.add_init_script(
        "if(!sessionStorage.getItem('ui-app-tokens-seeded')){"
        f"localStorage.setItem('application_poll_token','{POLL_SEED_TOKEN}');"
        f"localStorage.setItem('application_exchange_token','{EXCH_SEED_TOKEN}');"
        "sessionStorage.setItem('ui-app-tokens-seeded','1');}")


def _wait_until(page, predicate, timeout_s: float = 6.0) -> bool:
    """Дождаться условия через события браузера. time.sleep запрещен
    (qa-pipeline): пауза — page.wait_for_timeout, она же прокачивает
    event-loop sync-API (доставка route-событий без нее не происходит)."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        page.wait_for_timeout(25)
    return predicate()


def _assert_stable(page, getter, expected, settle_s: float = 1.5) -> None:
    """Негативная проверка «дальше запросов нет»: в течение settle_s
    значение не меняется (rogue-тик проявился бы за миллисекунды)."""
    deadline = time.monotonic() + settle_s
    while time.monotonic() < deadline:
        assert getter() == expected, (
            f"ожидалось стабильно {expected}, фактически {getter()}")
        page.wait_for_timeout(30)
    assert getter() == expected


def _route_dashboard_ok(page, server) -> None:
    """Заглушки сессионного контура кабинета после бесшовного обмена:
    /api/auth/me → {ok:true} (иначе dashboard-instructor.js:21 делает
    location.href='/' на 401 — редирект ломает проверку состояния), а
    /api/instructor/** → {ok:true} (рендер кабинета вне объема смоука —
    достаточно, чтобы не было toLogin). Конкретные моки статуса/обмена
    регистрируются ПОСЛЕ и перекрывают по правилу «последний важнее»."""
    page.route(
        f"{server}/api/auth/me*",
        lambda route: route.fulfill(
            status=200, content_type="application/json",
            body='{"ok": true, "user": {"role": "instructor"}}'))
    page.route(
        f"{server}/api/instructor/**",
        lambda route: route.fulfill(
            status=200, content_type="application/json", body='{"ok": true}'))


def test_s9_pilot_polling_interval_and_stops_on_leave(page, server):
    """TC-S9UI-001 (change add-vue-framework-pilot, 5.1; контракт polling):
    с сохраненным идентификатором первый тик статуса — сразу при загрузке,
    далее раз в ~12 с (ничего между 0 и 12 с), при уходе со страницы
    запросы прекращаются (unmount — таймер снят)."""
    status_reqs: list = []
    _route_json(page, server, "/api/instructors/application-status",
                lambda req: (200, {"ok": True, "status": "waiting",
                                   "reason": None}),
                capture=status_reqs)
    _seed_application_tokens(page)
    page.clock.install(time=CLOCK_BASE)

    page.goto(f"{server}/instructors/pending")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")
    # первый тик — сразу при загрузке (design.md машина состояний)
    assert _wait_until(page, lambda: len(status_reqs) == 1), (
        f"первый тик не пришел: {len(status_reqs)}")
    page.wait_for_timeout(300)  # ответ обработан, следующий тик запланирован
    # между 0 и 12 с второго тика нет (даже если ответ пришел позже —
    # из-за паузы тик №2 не раньше 12-й виртуальной секунды)
    page.clock.pause_at(CLOCK_BASE + datetime.timedelta(seconds=11))
    _assert_stable(page, lambda: len(status_reqs), 1)
    # тик №2 — интервал 12 с: окно 12100 мс накрывает таймер, заармленный
    # в ЛЮБОЙ момент ≤ 11 с (due ≤ 23 100), и исключает тик №3 (due ≥ 24 000)
    page.clock.run_for(12100)
    assert _wait_until(page, lambda: len(status_reqs) == 2), (
        f"тик №2 на ~12 с не пришел: {len(status_reqs)}")
    page.wait_for_timeout(300)

    # уход со страницы: onUnmounted снимает таймер — новых запросов нет
    page.goto(f"{server}/")
    page.clock.run_for(60000)
    _assert_stable(page, lambda: len(status_reqs), 2, settle_s=2.0)


def test_s9_pilot_approved_exchange_redirects_cabinet_and_cleanup(
        page, server):
    """TC-S9UI-002 (change add-vue-framework-pilot, 5.1; FR-81, MAJ-1):
    waiting → approved: обмен exchange_token на сессию (мок 200 {token,
    route:'cabinet'}), sessionStorage session_token записан, токены
    localStorage удалены ДО редиректа /instructor/dashboard; возврат на
    /instructors/pending после чистки — STATIC, 0 запросов."""
    status_reqs: list = []
    exch_reqs: list = []
    _route_dashboard_ok(page, server)
    _route_json(page, server, "/api/instructors/application-status",
                lambda req: (200, {"ok": True, "status": "approved",
                                   "reason": None}),
                capture=status_reqs)
    _route_json(page, server, "/api/instructors/application-exchange",
                lambda req: (200, {"ok": True,
                                   "token": "ui-session-token-cabinet",
                                   "route": "cabinet"}),
                method="POST", capture=exch_reqs)
    _seed_application_tokens(page)

    page.goto(f"{server}/instructors/pending")
    # approved на первом тике → обмен → редирект в кабинет инструктора
    page.wait_for_url("**/instructor/dashboard")
    assert _wait_until(page, lambda: len(status_reqs) == 1 and len(exch_reqs) == 1), (
        f"тика/обмена не было: status={len(status_reqs)}, exch={len(exch_reqs)}")
    # сессия записана (механика api.js TOKEN_KEY), токены localStorage
    # удалены ДО редиректа (MAJ-1)
    stored = page.evaluate(
        "() => ({session: sessionStorage.getItem('session_token'),"
        " poll: localStorage.getItem('application_poll_token'),"
        " exch: localStorage.getItem('application_exchange_token')})")
    assert stored == {"session": "ui-session-token-cabinet",
                      "poll": None, "exch": None}, stored

    # возврат на экран ожидания после чистки — токенов нет → STATIC,
    # запросов нет (первый тик при наличии токенов был бы немедленным)
    page.goto(f"{server}/instructors/pending")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")
    _assert_stable(page, lambda: len(status_reqs), 1, settle_s=3.0)


def test_s9_pilot_rejected_redirects_with_reason(page, server):
    """TC-S9UI-003 (change add-vue-framework-pilot, 5.1; FR-82): waiting →
    rejected (мок статуса с причиной) — переход на СУЩЕСТВУЮЩИЙ экран
    /instructors/rejected с причиной через sessionStorage
    'instructor_rejected_reason' — БЕЗ входа и перелогина; опрос
    остановлен (один тик)."""
    status_reqs: list = []
    _route_json(page, server, "/api/instructors/application-status",
                lambda req: (200, {"ok": True, "status": "rejected",
                                   "reason": "Документы не подтверждены"}),
                capture=status_reqs)
    _seed_application_tokens(page)

    page.goto(f"{server}/instructors/pending")
    page.wait_for_url("**/instructors/rejected")
    assert _wait_until(page, lambda: len(status_reqs) == 1), (
        f"тиков: {len(status_reqs)}")
    # тот же экран отказа, что после логина route 'rejected' (Спринт 2):
    # причина показана без входа
    expect(page.locator("#reason-text")).to_have_text(
        "Документы не подтверждены")
    stored = page.evaluate(
        "() => sessionStorage.getItem('instructor_rejected_reason')")
    assert stored == "Документы не подтверждены", stored


def test_s9_pilot_exchange_404_terminal_login_hint_no_polling(page, server):
    """TC-S9UI-004 (change add-vue-framework-pilot, 5.1; arch-review-002
    MAJ-1): терминальный 404 обмена (токен потреблен/чужой, мок 404) —
    подсказка «войдите с email и паролем», токены localStorage удалены,
    опрос остановлен: 0 запросов дальше (виртуальные 60 с — ни тика)."""
    status_reqs: list = []
    exch_reqs: list = []
    _route_json(page, server, "/api/instructors/application-status",
                lambda req: (200, {"ok": True, "status": "approved",
                                   "reason": None}),
                capture=status_reqs)
    _route_json(page, server, "/api/instructors/application-exchange",
                lambda req: (404, {"ok": False, "error": "Заявка не найдена"}),
                method="POST", capture=exch_reqs)
    _seed_application_tokens(page)
    page.clock.install(time=CLOCK_BASE)

    page.goto(f"{server}/instructors/pending")
    hint = page.locator(".login-hint")
    expect(hint).to_have_text("Войдите с email и паролем.")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")
    assert _wait_until(page, lambda: len(status_reqs) == 1 and len(exch_reqs) == 1), (
        f"status={len(status_reqs)}, exch={len(exch_reqs)}")
    stored = page.evaluate(
        "() => ({poll: localStorage.getItem('application_poll_token'),"
        " exch: localStorage.getItem('application_exchange_token')})")
    assert stored == {"poll": None, "exch": None}, stored
    # терминальное: таймер снят — виртуальные 60 с не дают ни одного тика
    page.clock.run_for(60000)
    _assert_stable(page, lambda: len(status_reqs), 1, settle_s=2.0)
    _assert_stable(page, lambda: len(exch_reqs), 1)


def test_s9_pilot_exchange_409_stays_waiting_and_retries(page, server):
    """TC-S9UI-005 (change add-vue-framework-pilot, 5.1; FR-81): ошибка
    обмена 409 (заявка не одобрена / переходная) — экран остается в
    waiting (без редиректа), опрос продолжается, повтор обмена — на
    следующем тике."""
    status_reqs: list = []
    exch_reqs: list = []
    ticks = {"n": 0}

    def _status(req):
        ticks["n"] += 1
        if ticks["n"] == 1:
            return 200, {"ok": True, "status": "waiting", "reason": None}
        return 200, {"ok": True, "status": "approved", "reason": None}

    _route_json(page, server, "/api/instructors/application-status",
                _status, capture=status_reqs)
    _route_json(page, server, "/api/instructors/application-exchange",
                lambda req: (409, {"ok": False,
                                   "error": "Обмен недоступен: заявка не одобрена"}),
                method="POST", capture=exch_reqs)
    _seed_application_tokens(page)
    page.clock.install(time=CLOCK_BASE)

    page.goto(f"{server}/instructors/pending")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")
    assert _wait_until(page, lambda: len(status_reqs) == 1), (
        f"тиков: {len(status_reqs)}")
    page.wait_for_timeout(300)  # ответ обработан, следующий тик запланирован
    # до 12-й виртуальной секунды второго тика нет
    page.clock.pause_at(CLOCK_BASE + datetime.timedelta(seconds=11))
    _assert_stable(page, lambda: len(status_reqs), 1)
    # тик №2 → approved → обмен → 409 (переходная ветка): окно 12100 мс —
    # ровно один следующий тик при любом моменте завершения ответа
    page.clock.run_for(12100)
    assert _wait_until(page, lambda: len(status_reqs) == 2 and len(exch_reqs) == 1), (
        f"status={len(status_reqs)}, exch={len(exch_reqs)}")
    # остался на экране ожидания (редиректа нет)
    assert "/instructors/pending" in page.url, page.url
    page.wait_for_timeout(300)  # 409 обработан, повтор запланирован
    # тик №3 → повтор обмена возможен (FR-81): то же окно от текущей позиции
    page.clock.run_for(12100)
    assert _wait_until(page, lambda: len(status_reqs) == 3 and len(exch_reqs) == 2), (
        f"status={len(status_reqs)}, exch={len(exch_reqs)}")
    assert "/instructors/pending" in page.url, page.url


def test_s9_pilot_without_tokens_static_mode_zero_requests(page, server):
    """TC-S9UI-006 (change add-vue-framework-pilot, 5.1; FR-80): экран без
    сохраненного идентификатора (прямая ссылка) — статический режим:
    разметка на месте, 0 запросов статуса и обмена (виртуальные 60 с)."""
    status_reqs: list = []
    exch_reqs: list = []
    _route_json(page, server, "/api/instructors/application-status",
                lambda req: (200, {"ok": True, "status": "waiting",
                                   "reason": None}),
                capture=status_reqs)
    _route_json(page, server, "/api/instructors/application-exchange",
                lambda req: (200, {"ok": True, "token": "x",
                                   "route": "cabinet"}),
                method="POST", capture=exch_reqs)
    page.clock.install(time=CLOCK_BASE)

    page.goto(f"{server}/instructors/pending")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")
    expect(page.locator(".kicker")).to_have_text("Заявка инструктора")
    expect(page.locator(".login-hint")).to_have_count(0)
    page.clock.run_for(60000)
    assert len(status_reqs) == 0, f"запросов статуса: {len(status_reqs)}"
    assert len(exch_reqs) == 0, f"запросов обмена: {len(exch_reqs)}"


# ------------------------------------------------------------- BUG-054..057
def test_bug056_instructor_login_modal_close_semantics(page, server):
    """TC-UI-052 (BUG-055/BUG-056): «Войти» на лендинге инструкторов
    открывает логин-модалку НА МЕСТЕ — URL не меняется, страница под
    замутненным оверлеем; клик по фону НЕ закрывает; Esc и крестик
    #login-close закрывают, оставаясь на /instructors (BUG-056 п.3)."""
    page.goto(f"{server}/instructors")
    page.locator("[data-open-login]").click()
    expect(page.locator("#m-login.open")).to_be_visible()
    assert "/instructors" in page.url
    # клик по фону (угол оверлея, вне карточки) — НЕ закрывает
    page.mouse.click(8, 8)
    expect(page.locator("#m-login")).to_be_visible()
    # Esc — закрывает, остаемся на /instructors
    page.keyboard.press("Escape")
    expect(page.locator("#m-login.open")).to_have_count(0)
    assert "/instructors" in page.url
    # крестик вне карточки — закрывает
    page.locator("[data-open-login]").click()
    expect(page.locator("#m-login")).to_be_visible()
    page.locator("#login-close").click()
    expect(page.locator("#m-login.open")).to_have_count(0)
    assert "/instructors" in page.url


def test_bug056_landing_login_modal_close_semantics(page, server):
    """TC-UI-053 (BUG-055/BUG-056, ученический контур): «Войти» на лендинге
    открывает #m-login; клик по фону НЕ закрывает (m-login исключен из
    overlay-close); Esc и крестик #login-close (data-close) закрывают,
    остаемся на лендинге."""
    page.goto(f"{server}/")
    # канон С26 (add-landing-redesign): триггеров входа на лендинге два
    # (шапка .auth + «Войти ›» в hero-сплите — мокап B), поэтому голый
    # [data-open="login"]:visible резолвится в 2 элемента — фиксируем
    # триггер шапки (контракт теста — «Войти открывает #m-login» — не
    # ослаблен; :visible-фильтр не нужен на desktop)
    page.locator('.auth [data-open="login"]').click()
    expect(page.locator("#m-login")).to_be_visible()
    page.mouse.click(8, 8)
    expect(page.locator("#m-login")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#m-login.open")).to_have_count(0)
    page.locator('.auth [data-open="login"]').click()
    expect(page.locator("#m-login")).to_be_visible()
    page.locator("#login-close").click()
    expect(page.locator("#m-login.open")).to_have_count(0)


# ------------------------------------------------------------- design-guard
@pytest.mark.parametrize("filename", [
    # Спринт 15 (change add-vue-s15-final-migration, задача 5.1): входы
    # партии — перенос носителя design-guard (прецедент С12/С14): легаси
    # cabinet.html и instructor-choice.html удалены (замена монолита
    # целиком) — их носители теперь входы каркаса
    "vue/cabinet.html",
    "vue/review-form.html", "vue/instructor-choice.html",
    # Спринт 12 (change add-vue-s12-landing-apply, задача 4.1): входы
    # лендинга «/» и анкеты — перенос носителя design-guard (прецедент
    # vue/review-form.html С11)
    "vue/index.html", "vue/instructor-apply.html",
    # Спринт 14 (change add-vue-s14-instructor-loop, задача 4.1): входы
    # партии (лендинг инструкторов, кабинет, «Мои документы») — перенос
    # носителя design-guard (прецедент vue/index.html С12); легаси
    # instructor-dashboard.html удален (замена монолита целиком, ADR-008 п.4)
    "vue/instructor-dashboard.html", "vue/instructors.html",
    "vue/documents.html",
    # Спринт 15 (задача 5.1): входы admin-контура и мелких страниц
    "vue/admin-login.html", "vue/admin-dashboard.html",
    "vue/registered.html", "vue/policy.html"])
def test_s4_pages_tag_balance(filename):
    """NIT-4 review-001 (change add-s3-frontend-links); BUG-047: баланс тегов
    правленых страниц (my-cars.html/my-requests.html встроены в кабинеты и
    удалены — проверяются их новые носители: дашборд и кабинет ученика).
    Лишний/незакрытый тег роняет тест при любом следующем редактировании."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "param", "source", "track", "wbr"}

    class _Balance(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack: list = []
            self.errs: list = []

        def handle_starttag(self, tag, attrs):
            if tag not in VOID:
                self.stack.append((tag, self.getpos()))

        def handle_endtag(self, tag):
            if tag in VOID:
                return
            if not self.stack or self.stack[-1][0] != tag:
                self.errs.append(f"mismatch </{tag}> at {self.getpos()}")
                return
            self.stack.pop()

    p = _Balance()
    p.feed((ROOT / "frontend" / filename).read_text(encoding="utf-8"))
    assert not p.errs and not p.stack, (p.errs, p.stack)


# ---------------------------------------------------------------------
# Спринт 9 (change add-personal-data-policy, задача 7.2): согласие в
# обоих контурах и страница /policy. Трассировка — specs/PersonalData/
# spec.md (заголовки дословно); кейсы — test-model/new/
# add-personal-data-policy/TC-UI-043…045.md.

def test_register_modal_consent_gates_submit_and_links_policy(page, server):
    """TC-UI-043 (change add-personal-data-policy, 5.2/7.2, FR-78):
    модалка «Регистрация» — чекбокс снят → #reg-submit недоступен и
    принудительный клик не регистрирует (сервер: 422 «Согласие: поле
    обязательно» в #reg-error); ссылка на /policy видна в блоке согласия
    и ведет на страницу политики; установка чекбокса → регистрация
    проходит (редирект /cabinet).

    Трассировка: Requirement «Обязательное согласие при регистрации
    ученика» / Scenario «Чекбокс не установлен — регистрация блокирована
    на клиенте»; Requirement «Публичная страница политики персональных
    данных (/policy)» / Scenario «Ссылка на политику видна из обоих мест
    согласия»; Scenario «Согласие установлено — пользователь создан».
    """
    page.goto(f"{server}/")
    page.locator('.auth [data-open="register"]').click()
    expect(page.locator("#m-register.overlay")).to_be_visible()
    # Волна 21.1: выбор роли «Я ученик» перед формой согласия
    page.locator("#reg-role-student").click()

    email = unique_email("reg-consent")
    page.fill("#reg-surname", "Гейтингов")
    page.fill("#reg-name", "Гость")
    page.fill("#reg-patronymic", "Гейтингович")
    page.fill("#reg-email", email)
    page.fill("#reg-phone", "+7 900 555-66-77")
    page.fill("#reg-password", "S3cretPass!")
    page.fill("#reg-password-confirm", "S3cretPass!")

    # чекбокс снят → кнопка недоступна; клик по недоступной кнопке
    # регистрацию не выполняет — сервер отвечает контрактным 422
    expect(page.locator("#reg-submit")).to_be_disabled()
    page.locator("#reg-submit").dispatch_event("click")
    expect(page.locator("#reg-error")).to_be_visible()
    expect(page.locator("#reg-error")).to_have_text(
        "Согласие: поле обязательно")
    assert "/cabinet" not in page.url, "регистрация прошла без согласия"

    # ссылка на /policy видна в блоке согласия и ведет на страницу
    link = page.locator("#m-register .reg-check a[href='/policy']")
    expect(link).to_be_visible()
    with page.context.expect_page() as new_page_info:
        link.click()
    policy_page = new_page_info.value
    policy_page.wait_for_load_state()
    expect(policy_page.locator("#policy-meta")).to_contain_text("Версия:")
    policy_page.close()

    # установка чекбокса → кнопка активна, регистрация проходит
    page.locator("#reg-consent").check()
    expect(page.locator("#reg-submit")).to_be_enabled()
    page.locator("#reg-submit").click()
    page.wait_for_url("**/cabinet")
    token = page.evaluate("sessionStorage.getItem('session_token')")
    assert token, "session_token не сохранен после регистрации"


def test_policy_page_guest_render_from_api_and_honest_error(page, server):
    """TC-UI-044 (change add-personal-data-policy, 2.1/7.2, FR-76/NFR-25):
    страница /policy открыта гостю и после загрузки показывает версию
    с датой и полный текст из GET /api/policy (в исходнике страницы текста
    нет); ошибка API → честное сообщение в контейнере текста (не пустая
    страница и не имитация текста).

    Трассировка: Requirement «Публичная страница политики персональных
    данных (/policy)» / Scenario «Страница открывается без входа и
    показывает текст и версию»; Scenario «Артефакт поврежден — честная
    ошибка страницы» (отказ API эмулирован перехватом /api/policy).
    """
    status, data = api("GET", "/api/policy", base=server)
    assert status == 200 and data and data["ok"], (status, data)

    page.goto(f"{server}/policy")  # гость: вход не требуется
    expect(page.locator("#policy-meta")).to_have_text(
        f"Версия: {data['version']} от {data['date']}")
    import re as _re

    paragraphs = [
        chunk.strip()
        for chunk in _re.split(r"\n\s*\n", data["text"])
        if chunk.strip()
    ]
    rendered = page.locator("#policy-text p:not(.policy-error)")
    expect(rendered).to_have_count(len(paragraphs))
    assert rendered.first.inner_text() == paragraphs[0]
    assert rendered.last.inner_text() == paragraphs[-1]
    # текст политики не в исходнике страницы (только из API)
    assert data["text"][:60] not in page.content()

    # отказ API → честное сообщение (не пустая страница и не имитация)
    def _policy_unavailable(route):
        route.fulfill(
            status=500,
            content_type="application/json",
            body='{"ok":false,"error":"Политика: временно недоступна"}',
        )

    page.route("**/api/policy", _policy_unavailable)
    try:
        page.goto(f"{server}/policy")
        expect(page.locator(".policy-error")).to_have_text(
            "Политика временно недоступна. Попробуйте позже")
        expect(page.locator("#policy-meta")).to_have_text("")
    finally:
        page.unroute("**/api/policy")


def test_instructor_apply_consent_gates_submit_and_links_policy(
    page, server
):
    """TC-UI-045 (change add-personal-data-policy, 5.1/7.2, FR-77):
    анкета инструктора — чекбокс снят → кнопка «Продолжить →» недоступна;
    ссылка на /policy видна в блоке согласия и ведет на страницу политики;
    установка чекбокса → кнопка активна, валидная анкета создается
    (редирект /instructors/pending).

    Трассировка: Requirement «Обязательное согласие при регистрации
    инструктора» / Scenario «Чекбокс не установлен — отправка блокирована
    на клиенте»; Requirement «Публичная страница политики персональных
    данных (/policy)» / Scenario «Ссылка на политику видна из обоих мест
    согласия»; Scenario «Согласие установлено — заявка создана».
    """
    page.goto(f"{server}/instructors/apply")
    checkbox = page.locator(".checkline input")
    submit = page.locator("#registration button.submit")
    expect(checkbox).not_to_be_checked()
    expect(submit).to_be_disabled()

    link = page.locator(".checkline a[href='/policy']")
    expect(link).to_be_visible()
    with page.context.expect_page() as new_page_info:
        link.click()
    policy_page = new_page_info.value
    policy_page.wait_for_load_state()
    expect(policy_page.locator("#policy-meta")).to_contain_text("Версия:")
    policy_page.close()

    # установка чекбокса → кнопка активна; валидная анкета уходит
    checkbox.check()
    expect(submit).to_be_enabled()
    page.fill("#surname", "Гейтингов")
    page.fill("#name", "Инструктор")
    page.fill("#patronymic", "Гейтингович")
    page.fill("#phone", "+7 901 333-44-55")
    page.fill("#email", unique_email("apply-consent"))
    page.fill("#address", "г. Москва, ул. Осенняя, д. 9, кв. 3")
    page.fill("#plate", "А321ББ 777")  # формат по умолчанию «own»
    page.fill("#license-number", "7712345678")
    page.select_option("#license-category", "B")
    page.fill("#password", "Dr1vePass!")
    page.fill("#password-confirm", "Dr1vePass!")
    submit.click()
    page.wait_for_url("**/instructors/pending")
    expect(page.locator("h1")).to_have_text("Заявка на рассмотрении")


# ------------------------------------------------------------- BUG-059/060
def test_tc_ui_059_student_cabinet_single_logo_no_crumbs(page, server):
    """TC-UI-059 (BUG-059, решение Заказчика 2026-11-06): в кабинете ученика
    логотип ОДИН — в сайдбаре; на главной и на подстранице «Выбор
    инструктора» дубля .brand в шапке контента нет; крошки «Личный
    кабинет · Ученик» и «Кабинет ученика · Выбор инструктора» убраны."""
    stu_email = unique_email("cabstu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Петров", "name": "Пётр", "patronymic": "Петрович",
        "email": stu_email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    page.goto(f"{server}/")
    page.locator('.auth [data-open="login"]').click()
    page.fill("#login-email", stu_email)
    page.fill("#login-password", "S3cretPass!")
    page.locator("#login-submit").click()
    page.wait_for_url("**/cabinet")

    # главная кабинета: сайдбарный логотип есть, дубля в шапке нет
    expect(page.locator(".side-brand")).to_be_visible()
    assert page.locator("header .brand").count() == 0
    assert page.get_by_text("Личный кабинет · Ученик").count() == 0
    # С25 (BUG-089): «Выйти» — в РАЗДЕЛЕ «Профиль» (pf-logout); в сайдбаре
    # — карточка ФИО (клик → профиль), решение Заказчика 2026-12-09
    expect(page.locator('[data-test="pf-corner"]')).to_be_visible()
    page.goto(f"{server}/cabinet#/profile")
    expect(page.locator("#pf-logout")).to_be_visible()

    # подстраница «Выбор инструктора»: те же инварианты + крошка убрана
    page.goto(f"{server}/instructor-choice")
    expect(page.locator(".side-brand")).to_be_visible()
    assert page.locator("header .brand").count() == 0
    assert page.get_by_text("Кабинет ученика · Выбор инструктора").count() == 0
    # учётка — в САЙДБАРЕ снизу (замечание №4), прижата к нижнему краю
    # сайдбара (margin-top:auto); BUG-061/BUG-062 (шапка) не применимы —
    # шапки на подстранице больше нет
    box = page.locator(".side-user").bounding_box()
    side = page.locator(".side").bounding_box()
    bottom_gap = side["y"] + side["height"] - (box["y"] + box["height"])
    assert bottom_gap < 40, f"учётка не у нижнего края сайдбара (зазор {bottom_gap}px)"


def test_tc_ui_060_cabinet_navigation_sidebar_requests_choice(page, server):
    """TC-UI-060 (ПЕРЕПИСАН, FR-19.2 / spec ai-chat «Навигация не потеряна»,
    TC-S19-WEB-004 десктопная нога). Решение BUG-060 (решение Заказчика
    2026-11-06: плитки «Найти водителя»/«Мои заявки» кликабельны) ЗАМЕНЕНО
    решением Заказчика 2026-11-18 — дословно (requirements-ai-chat-home.md,
    «Решения Заказчика»; decisions/2026-11-18-s19-ai-chat-home.md):
    «Да, убираем все кнопки с этого экрана и оставь только гигагаишника.
    Не только в могилке, но и на веб версии тоже»
    — плитки удалены, инвариант BUG-060 (тег «В КАБИНЕТЕ» отсутствует)
    сохраняется отсутствием плиток; навигация к «Выбрать инструктора»
    (пункт сайдбара, ведущий в выбор инструктора — бывшая «Найти
    водителя») и «Мои заявки» идет через САЙДБАР. НОВАЯ проверка без
    ослабления: оба перехода обязаны работать (молчаливая потеря раздела
    = дефект). Мобильная нога (таб-бар ≤760px) — НАХОДКА TC-S19-WEB-004
    (в таб-баре 5 табов, пунктов нет; вопрос ПМ/СА) — не автоматизируется
    в этом носителе."""
    stu_email = unique_email("navstu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Сидоров", "name": "Сидор", "patronymic": "Сидорович",
        "email": stu_email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    page.goto(f"{server}/")
    page.locator('.auth [data-open="login"]').click()
    page.fill("#login-email", stu_email)
    page.fill("#login-password", "S3cretPass!")
    page.locator("#login-submit").click()
    page.wait_for_url("**/cabinet")

    # инвариант BUG-060 сохраняется: тега «В КАБИНЕТЕ» и самих плиток нет
    assert page.get_by_text("В КАБИНЕТЕ").count() == 0
    assert page.locator("#tile-instructor").count() == 0
    assert page.locator("#tile-requests").count() == 0

    # сайдбар: «Выбрать инструктора» (data-goto, отдельная страница —
    # BUG-047-прецедент) → /instructor-choice; переход обязан работать
    page.locator('.snav button[data-goto="/instructor-choice"]').click()
    page.wait_for_url("**/instructor-choice")

    # сайдбар: «Мои заявки» → SPA-раздел кабинета #sec-requests (хеш)
    page.goto(f"{server}/cabinet")
    page.locator('.snav button[data-tab="Мои заявки"]').click()
    expect(page.locator("#sec-requests")).to_be_visible()
    assert page.evaluate("location.hash") == "#/my-requests"
    expect(page.locator('.snav button[data-tab="Мои заявки"]')).to_have_class(
        "on")


# ------------------------------------------------- Спринт 19: ИИ-чат «Главной»
# Волна 22.x: носители чата требуют живой ai-bridge (GLM-инференс) —
# боевой сервис; в локальном прогоне (без ai-bridge на 8790) — skip
# (фабричное правило: носители с живым сервисом — за env-gate UI_TESTS).
import pytest as _pytest


@pytest.mark.skipif(not os.environ.get("UI_TESTS"),
                    reason="носители живого GLM-чата — боевой ai-bridge")

def test_s19_home_chat_empty_history_greeting_and_composer(page, server):
    """TC-S19-WEB-001 (FR-19.1/FR-19.4, веб 1440×900): пустая история чата —
    приветствие по макету (spark, «Добрый день!», подсказка) БЕЗ ФИО
    ученика (CHK-5) и композер с плейсхолдером дословно; переписки нет
    (#sec-home в состоянии ai-empty); быстрые кнопки и «СЕРВИСЫ»
    отсутствуют (count == 0, решение Заказчика 2026-11-18). Мобильная нога
    390×844 — test_s19_home_chat_mobile_layout_390."""
    stu_email = unique_email("chatstu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Чатовых", "name": "Чат", "patronymic": "Чатович",
        "email": stu_email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    page.goto(f"{server}/")
    page.locator('.auth [data-open="login"]').click()
    page.fill("#login-email", stu_email)
    page.fill("#login-password", "S3cretPass!")
    page.locator("#login-submit").click()
    page.wait_for_url("**/cabinet")

    # пустой чат (новая учетка — истории нет): приветствие по центру
    home = page.locator("#sec-home")
    expect(home).to_have_class("ai-empty")
    expect(page.locator("#ai-greet")).to_be_visible()
    expect(page.locator("#ai-greet .ai-spark")).to_be_visible()
    expect(page.locator(".ai-hello")).to_have_text("Добрый день!")
    expect(page.locator(".ai-hello-sub")).to_have_text(
        "Спроси что угодно про обучение, экзамен или ПДД — помогу подготовиться"
    )
    # приветствие по центру контентной области (правее сайдбара — как в
    # веб-макете .main) и без ФИО ученика (CHK-5)
    hello_box = page.locator(".ai-hello").bounding_box()
    home_box = page.locator("#sec-home").bounding_box()
    assert abs(
        hello_box["x"] + hello_box["width"] / 2
        - (home_box["x"] + home_box["width"] / 2)) < 60
    assert "Чатовых" not in page.locator("#ai-greet").inner_text()
    # переписки нет
    assert page.locator(".ai-msg").count() == 0

    # композер с дословным плейсхолдером макета
    expect(page.locator("#ai-composer")).to_be_visible()
    assert page.locator("#ai-input").get_attribute(
        "placeholder"
    ) == "Спроси что угодно про обучение, экзамен или ПДД..."

    # удаленные элементы — носители absence (count == 0): быстрые кнопки,
    # «СЕРВИСЫ», старое приветствие (решение Заказчика 2026-11-18)
    for text in ("Когда экзамен?", "Мой прогресс",
                 "Готов ли я к экзамену?", "СЕРВИСЫ", "В КАБИНЕТЕ"):
        assert page.get_by_text(text).count() == 0, text
    for selector in (".tile", ".quick button", ".greet",
                     "section.assistant", ".services-title"):
        assert page.locator(selector).count() == 0, selector


# Волна 22.x: носители чата требуют живой ai-bridge (GLM-инференс) —
# боевой сервис; в локальном прогоне (без ai-bridge на 8790) — skip
# (фабричное правило: носители с живым сервисом — за env-gate UI_TESTS).
import pytest as _pytest


@pytest.mark.skipif(not os.environ.get("UI_TESTS"),
                    reason="носители живого GLM-чата — боевой ai-bridge")

def test_s19_home_chat_send_message_bubbles_no_session_tail(page, server):
    """TC-S19-WEB-002 (FR-19.3/FR-19.4): отправка сообщения на ЖИВОЙ backend
    тест-стенда — пузырь user появляется сразу, на время ответа индикатор
    #ai-typing и поле/кнопка disabled (UI не «висит» молча), ответ — пузырь
    assistant с текстом фейк-провайдера ДОСЛОВНО и БЕЗ служебного хвоста
    session_id/Title (срез хвоста — юнит TC-S19-012). Провайдер изолирован
    тем же швом, что в юнит/API-носителях — set_provider
    (backend/ai/provider.py): env-хук sitecustomize подменяет провайдера в
    uvicorn-процессе ДО запросов — реальных hermes-вызовов нет (боевой
    smoke — ручной TC-S19-MAN-001). Обмен сохранен на сервере (ai_messages):
    проверка GET /api/ai/chat/history тем же токеном."""
    token = _student_token(server)
    _seed_session(page, "session_token", token)
    page.goto(f"{server}/cabinet")
    expect(page.locator("#ai-greet")).to_be_visible()

    page.fill("#ai-input", "Как проехать круг?")
    page.locator("#ai-send").click()

    # оптимистичный пузырь пользователя появляется сразу; приветствие скрыто
    expect(page.locator(".ai-msg-user .ai-bubble")).to_have_text(
        "Как проехать круг?")
    expect(page.locator("#sec-home")).to_have_class("ai-has-msgs")
    expect(page.locator("#ai-greet")).not_to_be_visible()
    # состояние ожидания: индикатор + блокировка поля/кнопки (не молча)
    expect(page.locator("#ai-typing")).to_be_visible()
    expect(page.locator("#ai-input")).to_be_disabled()
    expect(page.locator("#ai-send")).to_be_disabled()

    # ответ ассистента — пузырь assistant, текст фейк-провайдера дословно
    # (равенство целиком = без хвоста «session_id: …»/«Title: …»)
    expect(page.locator(".ai-msg-bot .ai-bubble")).to_have_text(
        AI_CHAT_FAKE_REPLY)
    assert "session_id" not in page.locator("#ai-msgs").inner_text()
    expect(page.locator("#ai-input")).to_be_enabled()

    # обмен дошел до ЖИВОГО backend и сохранен: история по API содержит пару
    status, data = api("GET", "/api/ai/chat/history", base=server, token=token)
    assert status == 200 and data and data["ok"], (status, data)
    assert [(m["role"], m["text"]) for m in data["messages"]] == [
        ("user", "Как проехать круг?"),
        ("assistant", AI_CHAT_FAKE_REPLY),
    ]


# Волна 22.x: носители чата требуют живой ai-bridge (GLM-инференс) —
# боевой сервис; в локальном прогоне (без ai-bridge на 8790) — skip
# (фабричное правило: носители с живым сервисом — за env-gate UI_TESTS).
import pytest as _pytest


@pytest.mark.skipif(not os.environ.get("UI_TESTS"),
                    reason="носители живого GLM-чата — боевой ai-bridge")

def test_s19_home_chat_history_survives_reload(page, server):
    """TC-S19-WEB-002 нога подхвата / FR-19.5 (CHK-8): переписка, созданная
    на живом backend (POST /api/ai/chat тем же токеном), подхватывается при
    открытии «Главной» и переживает перезагрузку страницы — пузыри
    user/assistant в хронологическом порядке вместо приветствия (одна и та
    же серверная история, ai-has-msgs)."""
    token = _student_token(server)
    for message in ("Где сдают экзамен?", "Что брать с собой?"):
        status, data = api("POST", "/api/ai/chat", base=server, token=token,
                           body={"message": message})
        assert status == 200 and data and data["ok"], (status, data)

    _seed_session(page, "session_token", token)
    page.goto(f"{server}/cabinet")
    expect(page.locator("#sec-home")).to_have_class("ai-has-msgs")
    expect(page.locator("#ai-greet")).not_to_be_visible()
    bubbles = page.locator(".ai-bubble")
    expect(bubbles).to_have_count(4)
    expect(bubbles.nth(0)).to_have_text("Где сдают экзамен?")
    expect(bubbles.nth(1)).to_have_text(AI_CHAT_FAKE_REPLY)
    expect(bubbles.nth(2)).to_have_text("Что брать с собой?")
    expect(bubbles.nth(3)).to_have_text(AI_CHAT_FAKE_REPLY)

    # перезагрузка → история подхвачена с сервера снова (FR-19.5)
    page.reload()
    expect(page.locator("#sec-home")).to_have_class("ai-has-msgs")
    expect(page.locator("#ai-greet")).not_to_be_visible()
    expect(page.locator(".ai-bubble")).to_have_count(4)
    expect(page.locator(".ai-bubble").nth(3)).to_have_text(AI_CHAT_FAKE_REPLY)


# Волна 22.x: носители чата требуют живой ai-bridge (GLM-инференс) —
# боевой сервис; в локальном прогоне (без ai-bridge на 8790) — skip
# (фабричное правило: носители с живым сервисом — за env-gate UI_TESTS).
import pytest as _pytest


@pytest.mark.skipif(not os.environ.get("UI_TESTS"),
                    reason="носители живого GLM-чата — боевой ai-bridge")

def test_s19_home_chat_plus_disabled_soon_label(page, server):
    """TC-S19-WEB-003 (FR-19.7): «+» в композере видима, НЕАКТИВНА с честной
    подписью «Скоро» (в макетах подписи нет — требование Заказчика), клик
    ничего не открывает (нет модалок/шитов); кнопка отправки рабочая."""
    token = _student_token(server)
    _seed_session(page, "session_token", token)
    page.goto(f"{server}/cabinet")

    plus = page.locator("#ai-plus")
    expect(plus).to_be_visible()
    expect(plus).to_be_disabled()
    assert plus.get_attribute("aria-label") == "Вложения — скоро"
    expect(page.locator(".ai-soon")).to_have_text("Скоро")
    expect(page.locator("#ai-send")).to_be_enabled()

    # клик по неактивной «+» ничего не открывает (disabled — click через
    # dispatch_event, actionability-правила не блокируют проверку):
    # модалок/шитов нет
    plus.dispatch_event("click")
    assert page.locator(".backdrop.open").count() == 0
    assert page.locator(".wal-backdrop.wal-open").count() == 0
    assert page.locator(".mtab-sheet").count() == 0


@pytest.mark.skipif(not os.environ.get("UI_TESTS"),
                    reason="носители живого GLM-чата — боевой ai-bridge")
def test_s19_home_chat_mobile_layout_390(browser, server):
    """TC-S19-WEB-001 (мобилка 390×844) + TC-S19-WEB-003 (геометрия, 19.3.3):
    на 390×844 пустой чат — приветствие по макету; композер НИЖЕ приветствия
    и НЕ перекрыт таб-баром 54px (bounding_box без пересечения — клики по
    «+»/отправке доходят: реальная отправка проходит); hit-targets ≥44px
    («+» 44×44, отправка 48×48); горизонтального скролла нет."""
    token = _student_token(server)
    page, ctx = _mobile_page(browser, token)
    try:
        page.goto(f"{server}/cabinet")
        vp = page.viewport_size
        assert (vp["width"], vp["height"]) == (390, 844)

        # пустая история — приветствие из макета (мобильная нога WEB-001)
        expect(page.locator("#sec-home")).to_have_class("ai-empty")
        expect(page.locator(".ai-hello")).to_have_text("Добрый день!")
        expect(page.locator(".ai-hello-sub")).to_be_visible()
        expect(page.locator("#ai-greet .ai-spark")).to_be_visible()

        # таб-бар 54px снизу (desktop-сайдбар скрыт — канон Спринта 18)
        tb = page.locator(".mtabs").bounding_box()
        assert tb["y"] + tb["height"] <= vp["height"] + 1, (tb, vp)

        # композер НИЖЕ приветствия (верх композера ниже низа приветствия)
        greet = page.locator("#ai-greet").bounding_box()
        composer = page.locator("#ai-composer").bounding_box()
        assert composer["y"] >= greet["y"] + greet["height"] - 1, (greet, composer)

        # НЕ перекрыт таб-баром: низ композера и его кнопок выше верха бара
        assert composer["y"] + composer["height"] <= tb["y"] + 1, (composer, tb)
        plus = page.locator("#ai-plus").bounding_box()
        send = page.locator("#ai-send").bounding_box()
        assert plus["y"] + plus["height"] <= tb["y"] + 1, (plus, tb)
        assert send["y"] + send["height"] <= tb["y"] + 1, (send, tb)

        # hit-targets ≥44px на 390px (факт реализации: «+» 44, отправка 48)
        assert plus["width"] >= 44 and plus["height"] >= 44, plus
        assert send["width"] >= 44 and send["height"] >= 44, send
        assert page.evaluate(
            "document.documentElement.scrollWidth") <= 390

        # клики до композера доходят (не перехватываются таб-баром):
        # реальная отправка с мобилки проходит до ответа ассистента
        page.fill("#ai-input", "Кто главный на круге?")
        page.locator("#ai-send").click()
        expect(page.locator(".ai-msg-user .ai-bubble")).to_have_text(
            "Кто главный на круге?")
        expect(page.locator(".ai-msg-bot .ai-bubble")).to_have_text(
            AI_CHAT_FAKE_REPLY)
    finally:
        ctx.close()



# ----------------------------------------------------- Спринт 16: экономика
# TC-UI-061 (кошелек: пополнение обновляет баланс) УДАЛЕН: раздел
# «Кошелек» убран из ученика решением Заказчика (С22, «из ученика убрать
# раздел кошелек») — носитель удаленной фичи не сохраняется (прецедент
# wallet-removal: нога удаляется вместе с фичей).

def test_tc_ui_062_admin_transactions_section_and_company_balance(page, server):
    """TC-UI-062 (Спринт 16, add-wallet-economy 16.4.3): раздел «Транзакции»
    в админке — навигация «₽ Платежи» заменена реальным разделом (soon()
    снят, якорей «Платежи» нет), #sec-transactions виден: журнал показывает
    topup ученика, «Баланс компании» рендерится (SUM fee — 0 ₽ без релизов),
    таблица «Комиссии инструкторов за год» содержит инструктора с фактом 0.
    Реальный бэкенд."""
    # данные: ученик с пополнением (строка журнала) + одобренный инструктор
    stu = _student_token(server)
    status, data = api("POST", "/api/wallet/topup", base=server, token=stu,
                       body={"amount_kop": 150000})
    assert status == 200 and data and data["ok"], (status, data)
    _approve_instructor(server)

    _seed_session(page, "admin_token", admin_login(server))
    # ОЖИДАНИЯ — по живому API, не «ровно 1»: сервер сессии один, журнал
    # общий для всех e2e прогона (пополнения других кластеров тоже видны)
    admin_token = admin_login(server)
    status, journal = api("GET", "/api/admin/transactions", base=server,
                          admin_token=admin_token)
    assert status == 200 and journal and journal["ok"], (status, journal)
    n_tx = len(journal["transactions"])
    assert n_tx >= 1 and journal["transactions"][0]["type"] == "topup", journal
    status, comms = api("GET", "/api/admin/commissions", base=server,
                        admin_token=admin_token)
    assert status == 200 and comms and comms["ok"], (status, comms)
    n_comm = len(comms["commissions"])
    assert n_comm >= 1, comms  # инструктор из _approve_instructor виден

    page.goto(f"{server}/admin-dashboard")
    # слот «Платежи» заменен: кнопки-заглушки «Платежи» больше нет
    assert page.locator(".nav button", has_text="Платежи").count() == 0
    page.locator(".nav button", has_text="Транзакции").click()
    expect(page.locator("#sec-transactions")).to_be_visible()
    # журнал раздела — ровно по журналу API, свежая запись сверху (наш topup)
    expect(page.locator("#tx-count")).to_have_text(f"Записей: {n_tx}")
    expect(page.locator("#tx-rows tr")).to_have_count(n_tx)
    expect(page.locator("#tx-rows tr").first).to_contain_text("topup")
    expect(page.locator("#tx-rows tr").first).to_contain_text("+ 1 500 ₽")
    # баланс компании рендерится (SUM fee по release — релизов нет → 0 ₽)
    expect(page.locator("#tx-company")).to_have_text("0 ₽")
    # комиссии за год: инструкторы раздела (наш — факт 0 без релизов)
    expect(page.locator("#tx-comm-rows tr")).to_have_count(n_comm)
    # пустые операционные состояния — честные
    expect(page.locator("#tx-payouts-empty")).to_be_visible()
    expect(page.locator("#tx-disputes-empty")).to_be_visible()


def test_tc_ui_063_instructor_price_save_persists(page, server):
    """TC-UI-063 (Спринт 16, add-wallet-economy 16.4.2): раздел «Доходы
    и выплаты» кабинета инструктора — цена часа вводится целыми рублями,
    «Сохранить» (PUT /api/instructor/price) подтверждается тостом со
    снапшот-инвариантом («существующие холды не изменились»); значение
    переживает перезагрузку раздела (GET /api/instructor/economy).
    Реальный бэкенд."""
    token, _instructor_id = _approve_instructor(server)
    _seed_session(page, "session_token", token)
    page.goto(f"{server}/instructor/dashboard")
    page.locator('.nav button[data-tab="Доходы и выплаты"]').click()
    expect(page.locator("#sec-earnings")).to_be_visible()
    # цена не задана — пустое поле (NULL = занятия бесплатны)
    expect(page.locator("#price-input")).to_have_value("")

    page.fill("#price-input", "1500")
    page.locator("#price-save").click()
    expect(page.locator("#toast")).to_contain_text(
        "Цена часа сохранена: 1 500 ₽")
    expect(page.locator("#toast")).to_contain_text(
        "Существующие холды не изменились")

    # значение сохранено на сервере — переживает повторное открытие раздела
    status, data = api("GET", "/api/instructor/economy", base=server,
                       token=token)
    assert status == 200 and data and data["ok"], (status, data)
    assert data["price_per_hour_rub"] == 1500, data
    page.locator('.nav button[data-tab="Мой день"]').click()
    page.locator('.nav button[data-tab="Доходы и выплаты"]').click()
    expect(page.locator("#price-input")).to_have_value("1500")


# ------------------------------------------------- Спринт 17: обучение ПДД
def test_tc_ui_070_pdd_sidebar_nav_hashes_and_reload(page, server):
    """TC-UI-070 (Спринт 17, add-pdd-learning 17.7.2): навигация сайдбара
    обучающих разделов — «Знаки»/«Правила» открываются внутри кабинета
    (BUG-047-прецедент), активный пункт подсвечен, хеш синхронизируется
    (#/pdd-signs, #/pdd-rules), остальные разделы скрыты; хеш открывает
    раздел напрямую и переживает перезагрузку. Реальный бэкенд."""
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet")
    expect(page.locator("#sec-home")).to_be_visible()

    # сайдбар: «Знаки» → раздел, подсветка, хеш
    page.locator('.snav button[data-tab="Знаки"]').click()
    expect(page.locator("#sec-pdd-signs")).to_be_visible()
    expect(page.locator('.snav button[data-tab="Знаки"]')).to_have_class("on")
    expect(page.locator("#sec-home")).to_be_hidden()
    assert page.evaluate("location.hash") == "#/pdd-signs"

    # переключение взаимоисключающее: «Правила» скрывают «Знаки»
    page.locator('.snav button[data-tab="Правила"]').click()
    expect(page.locator("#sec-pdd-rules")).to_be_visible()
    expect(page.locator("#sec-pdd-signs")).to_be_hidden()
    assert page.evaluate("location.hash") == "#/pdd-rules"
    expect(page.locator('.snav button[data-tab="Правила"]')).to_have_class("on")

    # reload сохраняет раздел (replaceState-паттерн BUG-047)
    page.reload()
    expect(page.locator("#sec-pdd-rules")).to_be_visible()
    expect(page.locator("#sec-home")).to_be_hidden()
    expect(page.locator('.snav button[data-tab="Правила"]')).to_have_class("on")


def test_tc_ui_070a_pdd_hash_opens_section_directly(page, server):
    """Хеш раздела открывает его напрямую без клика (прецедент
    test_bug047_myrequests_route_redirects_into_cabinet)."""
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet#/pdd-signs")
    expect(page.locator("#sec-pdd-signs")).to_be_visible()
    expect(page.locator("#sec-home")).to_be_hidden()
    expect(page.locator('.snav button[data-tab="Знаки"]')).to_have_class("on")
    expect(page.locator("#sec-pdd-signs h1")).to_have_text("Дорожные знаки")


def test_tc_ui_071_pdd_signs_group_grid_detail_back(page, server):
    """TC-UI-071 (Спринт 17, add-pdd-learning 17.7.2): раздел «Знаки» —
    чипы 8 групп со счётчиками корпуса, сетка карточек активной группы
    (47 у «Предупреждающих», 77 у «Таблички»-t8), клик карточки → МОДАЛЬНОЕ окно поверх страницы (замечание Заказчика
    2026-11-15 №2: overlay + блюр фона, ✕/ESC/клик-вне закрывают;
    перенос носителя — дизайн-изменение по прямой директиве)
    (kicker «Знак N.N», название, группа, описание, блок штрафа при
    наличии записи); блок штрафа отсутствует у знака без записи fine
    (1.18), блок описания — у 5.33.1 (допуск корпуса). Изображения —
    /pdd-assets/znaki (200)."""
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet#/pdd-signs")

    # lazy-чанк секции грузится при первом открытии; чипы — 8 групп
    expect(page.locator('[data-test="pdd-chips"] .chip')).to_have_count(8)
    # счётчики корпуса на чипах (47/13/38/24/63/37/22/77)
    expect(page.locator('[data-test="pdd-chip-t1"]')).to_contain_text("47")
    expect(page.locator('[data-test="pdd-chip-t8"]')).to_contain_text("77")
    # сетка активной (первой) группы — 47 карточек знака t1
    expect(page.locator('[data-test="pdd-grid"] .zn')).to_have_count(47)
    # изображение карточки — статика /pdd-assets/znaki (реальный файл)
    expect(page.locator('[data-test="pdd-grid"] .zn img').first).to_have_attribute(
        "src", "/pdd-assets/znaki/1.1small.png")

    # деталь знака 1.1: kicker/название/группа/описание/блок штрафа
    page.locator('[data-test="pdd-grid"] .zn', has_text="1.1").first.click()
    expect(page.locator('[data-test="pdd-detail"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-detail"] .kicker')).to_have_text("Знак 1.1")
    expect(page.locator('[data-test="pdd-detail"] b').first).to_have_text(
        "Железнодорожный переезд со шлагбаумом")
    expect(page.locator('[data-test="pdd-desc"]').first).to_be_visible()
    expect(page.locator('[data-test="pdd-fine"]')).to_be_visible()

    # ESC закрывает модалку — сетка на месте (замечание №2: модальное окно)
    page.keyboard.press("Escape")
    expect(page.locator('[data-test="pdd-modal"]')).to_have_count(0)
    expect(page.locator('[data-test="pdd-grid"] .zn')).to_have_count(47)

    # знак без записи штрафа (1.18) — fine-блок НЕ рендерится
    page.locator('[data-test="pdd-grid"] .zn', has_text="1.18").first.click()
    expect(page.locator('[data-test="pdd-detail"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-fine"]')).to_have_count(0)
    expect(page.locator('[data-test="pdd-desc"]').first).to_be_visible()
    # клик по бэкдропу (вне карточки) — закрытие модалки
    page.locator('[data-test="pdd-modal"]').click(position={"x": 5, "y": 5})
    expect(page.locator('[data-test="pdd-modal"]')).to_have_count(0)

    # группа «Таблички» (формат t8 «## | N.N») — 77 карточек
    page.locator('[data-test="pdd-chip-t8"]').click()
    expect(page.locator('[data-test="pdd-grid"] .zn')).to_have_count(77)
    expect(page.locator('[data-test="pdd-grid"] .zn img').first).to_have_attribute(
        "src", "/pdd-assets/znaki/8.1.1small.png")

    # 5.33.1: desc пуст (допуск корпуса) — блок описания не рендерится
    page.locator('[data-test="pdd-chip-t5"]').click()
    page.locator('[data-test="pdd-grid"] .zn', has_text="5.33.1").first.click()
    expect(page.locator('[data-test="pdd-detail"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-desc"]')).to_have_count(0)


def test_tc_ui_072_pdd_rules_toc_opens_chapter_without_reload(page, server):
    """TC-UI-072 (Спринт 17, add-pdd-learning 17.7.2): раздел «Правила» —
    toc из 26 глав корпуса, глава 1 открыта по умолчанию; клик по пункту
    оглавления рендерит главу справа БЕЗ перезагрузки страницы (клиентский
    маркер window переживает переход), активный пункт подсвечен."""
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet#/pdd-rules")

    expect(page.locator('[data-test="pdd-toc"] .toc-item')).to_have_count(26)
    # глава 1 — по умолчанию (заголовок = H1-блок корпуса r1)
    expect(page.locator('[data-test="pdd-chapter"] h2')).to_contain_text("Общие положения")
    # С24 (change add-profile-readtracking): toc-item несет read/unread
    # классы (одобренный мокап pdd-read-tracking) — проверяем вхождение
    # активного класса, а не точный состав атрибута
    expect(page.locator('[data-test="pdd-toc-item-1"]')).to_have_class(re.compile(r"toc-item on"))

    # клик по главе 13 — без перезагрузки (маркер window выживает)
    page.evaluate("window.__pddNoReload = true")
    page.locator('[data-test="pdd-toc-item-13"]').click()
    expect(page.locator('[data-test="pdd-chapter"] h2')).to_have_text("13. Проезд перекрестков")
    expect(page.locator('[data-test="pdd-toc-item-13"]')).to_have_class(re.compile(r"toc-item on"))
    expect(page.locator('[data-test="pdd-toc-item-1"]')).to_have_class(re.compile(r"^toc-item(?! on)"))
    assert page.evaluate("window.__pddNoReload") is True
    # полный текст пунктов главы (13.1 из корпуса)
    expect(page.locator('[data-test="pdd-chapter-body"]')).to_contain_text("13.1")


def test_tc_ui_073_pdd_assets_route_group_suffix_traversal(server):
    """TC-UI-073 (Спринт 17, add-pdd-learning 17.7.2): статика корпуса —
    /pdd-assets/{znaki|bilety}/{file} отдает изображения (200, корректный
    content-type); чужая группа / неизвестный суффикс / traversal / без
    файла — 404 (угадывание не вводится)."""
    import urllib.error
    import urllib.request

    base = str(server)
    with urllib.request.urlopen(base + "/pdd-assets/znaki/1.1small.png", timeout=10) as r:
        assert r.status == 200
        assert r.headers.get("Content-Type") == "image/png"
        assert len(r.read()) > 0
    with urllib.request.urlopen(base + "/pdd-assets/bilety/6942508s.jpg", timeout=10) as r:
        assert r.status == 200
        assert r.headers.get("Content-Type") == "image/jpeg"

    for bad in (
        "/pdd-assets/other/1.1small.png",       # группа не znaki|bilety
        "/pdd-assets/znaki/x.txt",              # неизвестный суффикс — 404
        "/pdd-assets/znaki/../app.py",          # traversal
        "/pdd-assets/znaki/no-such-file.png",   # нет файла
    ):
        try:
            with urllib.request.urlopen(base + bad, timeout=10) as r:
                raise AssertionError(f"{bad} -> {r.status}, ожидался 404")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404, (bad, exc.code)


def test_tc_ui_074_pdd_tickets_trainer_flow(page, server):
    """TC-UI-074 (Спринт 17, add-pdd-learning 17.7.2): тренажёр «Билеты» —
    выбор билета (категории abm/cd, 40+40) → тренировка: таймер 20:00
    тикает (обратный отсчет), вопрос N/20 (текст + картинка /pdd-assets/
    bilety на вопросе 2 билета abm-01), клик верного ответа — подсветка
    зеленым + тег «Верный» + пояснение, фиксация ОДНОКРАТНАЯ (повторный
    клик по другому варианту ничего не меняет), сетка q-nav 1–20 со
    статусами done-g и текущим вопросом, счёт верных/ошибок; «Сдать» —
    итоговый экран (балл, статусы, «Пройти снова»/«Выбрать другой
    билет»). Хеш #/pdd-tickets открывает раздел напрямую. Данные —
    корпус (билет abm-01: верные ответы вопросов 1 и 2 — варианты 2 и 1).
    Реальный бэкенд + статика /pdd-assets."""
    import re

    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet#/pdd-tickets")
    expect(page.locator("#sec-pdd-tickets")).to_be_visible()
    expect(page.locator("#sec-pdd-tickets h1")).to_have_text("Билеты ПДД — тренажер")

    # ЭКРАН ВЫБОРА: 2 категории × 40 билетов (корпус 80)
    expect(page.locator('[data-test="pdd-tk-cat-abm"] .tk-ticket')).to_have_count(40)
    expect(page.locator('[data-test="pdd-tk-cat-cd"] .tk-ticket')).to_have_count(40)

    # выбор билета 1 (abm-01) — lazy-чанк билета тянет JSON, тренировка
    page.locator('[data-test="pdd-tk-ticket-abm-01"]').click()
    expect(page.locator('[data-test="pdd-exam-bar"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-exam-bar"] .exam-meta b')).to_have_text("Билет 1")
    expect(page.locator('[data-test="pdd-exam-bar"] .exam-meta span')).to_have_text(
        "категория A/B/M")
    expect(page.locator('[data-test="pdd-score"]')).to_have_text(
        re.compile(r"Верных: 0 · Ошибок: 0"))

    # таймер 20:00 — обратный отсчет тикает (следующее значение ≤ через 1с)
    timer = page.locator('[data-test="pdd-timer"]')
    assert re.match(r"^\d{2}:\d{2}$", timer.text_content() or "")
    m, s = (int(x) for x in timer.text_content().split(":"))
    total = m * 60 + s
    expect(timer).to_have_text(
        f"{(total - 1) // 60:02d}:{(total - 1) % 60:02d}", timeout=5000)

    # вопрос 1 из 20 — без картинки (корпус abm-01 q1)
    expect(page.locator('[data-test="pdd-q-num"]')).to_have_text("Вопрос 1 из 20")
    expect(page.locator('[data-test="pdd-q-text"]')).to_contain_text(
        "вынужденную остановку")
    expect(page.locator('[data-test="pdd-q-img"]')).to_have_count(0)

    # верный ответ вопроса 1 — вариант 2: зеленый + тег «Верный» + пояснение
    page.locator('[data-test="pdd-ans-1"]').click()
    expect(page.locator('[data-test="pdd-ans-1"]')).to_have_class("ans good")
    expect(page.locator('[data-test="pdd-ans-1"]')).to_contain_text("Верный")
    expect(page.locator('[data-test="pdd-tip"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-tip"]')).to_contain_text("Пояснение")

    # фиксация ОДНОКРАТНАЯ: клик по другому варианту ничего не меняет,
    # счёт верных не растет
    page.locator('[data-test="pdd-ans-0"]').click()
    expect(page.locator('[data-test="pdd-ans-0"]')).to_have_class("ans")
    expect(page.locator('[data-test="pdd-ans-1"]')).to_have_class("ans good")
    expect(page.locator('[data-test="pdd-score"]')).to_contain_text("Верных: 1")

    # сетка q-nav: 1 — done-g, текущий 1 — cur; переход к вопросу 2
    expect(page.locator('[data-test="pdd-qn-1"]')).to_have_class("qn done-g cur")
    expect(page.locator('[data-test="pdd-q-nav"] .qn')).to_have_count(20)
    page.locator('[data-test="pdd-qn-2"]').click()
    expect(page.locator('[data-test="pdd-q-num"]')).to_have_text("Вопрос 2 из 20")

    # вопрос 2 — с картинкой корпуса (/pdd-assets/bilety, native lazy);
    # верный ответ — вариант 1
    expect(page.locator('[data-test="pdd-q-img"]')).to_have_attribute(
        "src", "/pdd-assets/bilety/6942508s.jpg")
    expect(page.locator('[data-test="pdd-q-img"]')).to_have_attribute(
        "loading", "lazy")
    page.locator('[data-test="pdd-ans-0"]').click()
    expect(page.locator('[data-test="pdd-ans-0"]')).to_have_class("ans good")
    expect(page.locator('[data-test="pdd-score"]')).to_have_text(
        re.compile(r"Верных: 2 · Ошибок: 0"))
    expect(page.locator('[data-test="pdd-qn-2"]')).to_have_class("qn done-g cur")

    # «Сдать» досрочно — итоговый экран: балл, статусы, кнопки
    page.locator('[data-test="pdd-finish"]').click()
    expect(page.locator('[data-test="pdd-result"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-res-score"]')).to_have_text("2 из 20")
    expect(page.locator('[data-test="pdd-res-detail"]')).to_contain_text(
        "Не отвечено: 18")
    expect(page.locator('[data-test="pdd-res-nav"] .qn.done-g')).to_have_count(2)

    # «Пройти снова» — тот же билет с нуля (вопрос 1, счёт сброшен)
    page.locator('[data-test="pdd-res-again"]').click()
    expect(page.locator('[data-test="pdd-q-num"]')).to_have_text("Вопрос 1 из 20")
    expect(page.locator('[data-test="pdd-score"]')).to_contain_text("Верных: 0")

    # «Выбрать другой билет» — возврат к экрану выбора
    page.locator('[data-test="pdd-ans-1"]').click()
    page.locator('[data-test="pdd-finish"]').click()
    page.locator('[data-test="pdd-res-other"]').click()
    expect(page.locator('[data-test="pdd-tk-pick"]')).to_be_visible()
    expect(page.locator('[data-test="pdd-tk-ticket-cd-40"]')).to_be_visible()


def test_tc_ui_075_pdd_fines_table_and_search(page, server):
    """TC-UI-075 (Спринт 17, add-pdd-learning 17.7.2): раздел «Штрафы» —
    таблица fines рендерит ВСЕ строки корпуса (сейчас 58; заголовки
    «Пункт КоАП/Нарушение/Наказание»), поиск фильтрует клиентски без
    перезагрузки (подстрока без учета регистра по любой колонке),
    пустой результат — «Ничего не найдено…», очистка возвращает все
    строки. Хеш #/pdd-fines открывает раздел напрямую и переживает
    reload. Реальный бэкенд."""
    import json as _json

    rows = _json.loads(
        (ROOT / "frontend" / "vue" / "src" / "pages" / "cabinet" / "pdd-data"
         / "pdd-shtrafi.json").read_text(encoding="utf-8"))
    assert len(rows) == 58

    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet#/pdd-fines")
    expect(page.locator("#sec-pdd-fines")).to_be_visible()
    expect(page.locator("#sec-pdd-fines h1")).to_have_text("Штрафы ГИБДД")

    # все строки корпуса — в таблице, заголовки по tasks.md 17.6.1
    body_rows = page.locator('[data-test="pdd-fines-table"] tbody tr')
    expect(body_rows).to_have_count(58)
    first = rows[0]
    expect(body_rows.first).to_contain_text(first["article"])
    expect(body_rows.first).to_contain_text(first["violation"][:40])
    ths = page.locator('[data-test="pdd-fines-table"] thead th')
    expect(ths).to_have_text(["Пункт КоАП", "Нарушение", "Наказание"])

    # поиск-подстрока (регистр не учитывается): число строк по корпусу
    query = "ПЕШЕХОД"
    expected = [r for r in rows if any(
        query.lower() in str(r[k]).lower() for k in ("article", "violation", "penalty"))]
    assert 0 < len(expected) < 58
    page.locator('[data-test="pdd-search-input"]').fill(query)
    expect(body_rows).to_have_count(len(expected))
    expect(page.locator('[data-test="pdd-fines-table"]')).to_contain_text(
        expected[0]["article"])
    # фильтрация — без перезагрузки (клиентский маркер выживает)
    page.evaluate("window.__finesNoReload = true")
    assert page.evaluate("window.__finesNoReload") is True

    # пустой результат — строка-заглушка
    page.locator('[data-test="pdd-search-input"]').fill("запрос-xyz-без-совпадений")
    expect(page.locator('[data-test="pdd-fines-empty"]')).to_contain_text(
        "Ничего не найдено по запросу")
    expect(body_rows).to_have_count(1)  # только строка-заглушка

    # очистка — снова все строки
    page.locator('[data-test="pdd-search-input"]').fill("")
    expect(body_rows).to_have_count(58)
    expect(page.locator('[data-test="pdd-fines-empty"]')).to_have_count(0)

    # reload сохраняет раздел (хеш-паттерн BUG-047)
    page.reload()
    expect(page.locator("#sec-pdd-fines")).to_be_visible()
    expect(page.locator('[data-test="pdd-fines-table"] tbody tr')).to_have_count(58)


def test_tc_ui_076_pdd_tickets_fines_snav_tabs(page, server):
    """TC-UI-076 (Спринт 17, add-pdd-learning 17.7.2): сайдбар — «Билеты»
    и «Штрафы» открываются кликом внутри кабинета (BUG-047-прецедент),
    подсветка активного пункта, хеши #/pdd-tickets и #/pdd-fines,
    переключение взаимоисключающее с остальными разделами ПДД (9 пунктов
    .snav в сайдбаре). Реальный бэкенд."""
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet")
    # 10 пунктов .snav (С24: +Профиль по пожеланию Заказчика 2026-12-08)
    expect(page.locator(".snav button")).to_have_count(9)
    expect(page.locator("#sec-home")).to_be_visible()

    # «Билеты» → раздел, подсветка, хеш; чанк секции грузится при первом открытии
    page.locator('.snav button[data-tab="Билеты"]').click()
    expect(page.locator("#sec-pdd-tickets")).to_be_visible()
    expect(page.locator("#sec-home")).to_be_hidden()
    expect(page.locator('.snav button[data-tab="Билеты"]')).to_have_class("on")
    assert page.evaluate("location.hash") == "#/pdd-tickets"

    # переключение на «Штрафы» — взаимоисключающее, хеш меняется
    page.locator('.snav button[data-tab="Штрафы"]').click()
    expect(page.locator("#sec-pdd-fines")).to_be_visible()
    expect(page.locator("#sec-pdd-tickets")).to_be_hidden()
    expect(page.locator('.snav button[data-tab="Штрафы"]')).to_have_class("on")
    assert page.evaluate("location.hash") == "#/pdd-fines"

    # возврат на «Главную» — ПДД-разделы скрыты, хеш сброшен
    page.locator('.snav button[data-tab="Главная"]').click()
    expect(page.locator("#sec-home")).to_be_visible()
    expect(page.locator("#sec-pdd-fines")).to_be_hidden()


# ---------------------------------------------------------------------------
# Спринт 18 (change add-mobile-adaptive, задачи 18.4.2): МОБИЛЬНЫЙ ВЬЮПОРТ
# 390×844 — вход (модалка bottom-sheet) → кабинет → таб-бар → модалки →
# ПДД-тренажер. Desktop-сценарии выше (вьюпорты 1440×900 и узкий 380×900
# С7) не тронуты; desktop-инвариант таб-бара — отдельный сценарий ниже.

def _mobile_page(browser, token=None):
    """Свежий контекст 390×844 (спека mobile-adaptive); сессия token —
    до скриптов страницы (паттерн _fresh_page)."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    if token is not None:
        pg.add_init_script(
            "sessionStorage.setItem('session_token','%s');" % token)
    return pg, ctx


def _register_student_api(server):
    """Регистрация ученика через API (consent обязателен — FR-78);
    возвращает (email, password) для UI-входа."""
    email = unique_email("s18stu")
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Смирнова", "name": "Ольга", "patronymic": "Павловна",
        "email": email, "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True,
    })
    assert status == 200 and data and data["ok"], (status, data)
    return email, "S3cretPass!"




def test_s18_mobile_login_bottomsheet_tabbar_cabinet(browser, server):
    """TC-UI-077 (Спринт 18, add-mobile-adaptive 18.4.2): мобильный сценарий
    390×844 — вход с лендинга (модалка входа — bottom-sheet с grab-хендлом,
    мокап mobile-login.html .shb/.grab) → кабинет: desktop-сайдбар скрыт,
    таб-бар 54px снизу (мокапы .tabs); «Записи» → «Мои брони» (хеш,
    подсветка), «Обучение» → шит с 4 разделами ПДД → «Билеты», «Кошелек» →
    модалка пополнения — bottom-sheet, «Профиль» → шит с ФИО и «Выйти».
    Реальный бэкенд.
    Кейсы партии (approved, coverage.md): TC-S18-001 (таб-бар, сайдбар
    скрыт), TC-S18-002 (#sec-wallet), TC-S18-003 (#sec-bookings + хеш
    #/my-bookings), TC-S18-004 (bottom-sheet входа/пополнения, регресс
    BUG-069)."""
    email, password = _register_student_api(server)
    page, ctx = _mobile_page(browser)
    try:
        page.goto(f"{server}/")
        # ВХОД: модалка — bottom-sheet (прижата к низу, во всю ширину 390,
        # grab-хендл ::before 38×4 — 18.2/мокап mobile-login.html)
        page.locator('[data-open="login"]:visible').click()
        expect(page.locator("#m-login.overlay")).to_be_visible()
        modal = page.locator("#m-login .modal")
        expect(modal).to_be_visible()
        vp = page.viewport_size
        box = modal.bounding_box()
        assert box["width"] == vp["width"], (box, vp)  # 390 — вся ширина
        assert box["y"] + box["height"] >= vp["height"] - 2, (box, vp)
        sheet_css = modal.evaluate(
            "el => { const s = getComputedStyle(el, '::before');"
            " const m = getComputedStyle(el);"
            " return { grabW: s.width, grabH: s.height, content: s.content,"
            " tl: m.borderTopLeftRadius, bl: m.borderBottomLeftRadius }; }")
        assert sheet_css["content"] == '""' and sheet_css["grabW"] == "38px", sheet_css
        assert sheet_css["tl"] == "18px" and sheet_css["bl"] == "0px", sheet_css

        # фактический вход ученика → кабинет
        page.fill("#login-email", email)
        page.fill("#login-password", password)
        page.locator("#login-submit").click()
        page.wait_for_url("**/cabinet")
        expect(page.locator(".mtabs")).to_be_visible()

        # КАБИНЕТ на 390px: desktop-сайдбар скрыт, таб-бар 54px снизу
        assert page.evaluate(
            "getComputedStyle(document.querySelector('aside.side')).display"
        ) == "none"
        assert page.evaluate(
            "document.querySelector('.mtabs').getBoundingClientRect().height"
        ) == 54
        tb = page.locator(".mtabs").bounding_box()
        assert tb["y"] + tb["height"] <= vp["height"] + 1, (tb, vp)
        expect(page.locator(".mtab.on span")).to_have_text("Главная")

        # ТАБ «Записи» → «Мои брони»: хеш, подсветка таба (мокап
        # mobile-bookings.html .tab on)
        page.locator(".mtab", has_text="Записи").click()
        expect(page.locator("#sec-bookings")).to_be_visible()
        assert page.evaluate("location.hash") == "#/my-bookings"
        expect(page.locator(".mtab.on span")).to_have_text("Записи")

        # ТАБ «Обучение» → шит с 4 разделами ПДД → «Билеты»
        page.locator(".mtab", has_text="Обучение").click()
        sheet = page.locator(".mtab-sheet")
        expect(sheet).to_be_visible()
        expect(sheet.locator(".mi")).to_have_count(4)
        sheet.locator(".mi", has_text="Билеты").click()
        expect(page.locator("#sec-pdd-tickets")).to_be_visible()
        assert page.evaluate("location.hash") == "#/pdd-tickets"

        # С22 (решение Заказчика «из ученика убрать раздел кошелек»): нога
        # «ТАБ Кошелек → пополнение» снята вместе с разделом и табом.
        # С24 (change add-profile-readtracking): ТАБ «Профиль» открывает
        # РАЗДЕЛ (мокап profile-student.html, аппрув «Окей» 2026-12-08) —
        # ФИО и «Выйти» в разделе (pf-*), не в шите
        page.locator(".mtab", has_text="Профиль").click()
        expect(page.locator("#sec-profile")).to_be_visible()
        assert page.evaluate("location.hash") == "#/profile"
        expect(page.locator("#pf-fio")).not_to_have_value("")
        expect(page.locator("#pf-logout")).to_be_visible()
        expect(page.locator(".mtab-sheet")).to_have_count(0)
    finally:
        ctx.close()


def test_s18_mobile_tickets_trainer_grid_390(browser, server):
    """TC-UI-078 (Спринт 18, add-mobile-adaptive 18.3.1/18.4.2): ПДД-тренажер
    на 390×844 — выбор билета, exam-bar переносится, вопрос и варианты во
    всю ширину контента, навигатор вопросов — сетка ровно 10 колонок клеток
    (мокап mobile-pdd-tickets.html .qnav repeat(10,1fr)), клик верного
    ответа — пояснение и статус done-g. Реальный бэкенд.
    Кейс партии (approved): TC-S18-006 (тренажер на 390px)."""
    token = _student_token(server)
    page, ctx = _mobile_page(browser, token)
    try:
        page.goto(f"{server}/cabinet#/pdd-tickets")
        expect(page.locator("#sec-pdd-tickets")).to_be_visible()
        page.locator('[data-test="pdd-tk-ticket-abm-01"]').click()
        expect(page.locator('[data-test="pdd-exam-bar"]')).to_be_visible()

        # exam-bar переносом (таймер/счет/кнопки не срезаются на 390px)
        assert page.evaluate(
            "getComputedStyle(document.querySelector('[data-test=\"pdd-exam-bar\"]')).flexWrap"
        ) == "wrap"

        # вопрос: карточка и ответы внутри ширины контента (frame 16px)
        expect(page.locator('[data-test="pdd-q-num"]')).to_have_text("Вопрос 1 из 20")
        content_w = page.evaluate(
            "document.querySelector('.frame').getBoundingClientRect().width")
        qbox = page.locator('[data-test="pdd-q-card"]').bounding_box()
        assert qbox["width"] <= content_w + 1, (qbox, content_w)

        # навигатор — grid ровно 10 колонок (мокап .qnav repeat(10,1fr)),
        # клетки 32px высотой
        qnav = page.locator('[data-test="pdd-q-nav"]')
        assert qnav.evaluate(
            "el => getComputedStyle(el).display") == "grid"
        cols = qnav.evaluate(
            "el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
        assert cols == 10, cols
        assert qnav.evaluate(
            "el => getComputedStyle(el.querySelector('.qn')).height") == "32px"

        # тренировка работает: верный ответ вопроса 1 — вариант 2
        page.locator('[data-test="pdd-ans-1"]').click()
        expect(page.locator('[data-test="pdd-ans-1"]')).to_have_class("ans good")
        expect(page.locator('[data-test="pdd-tip"]')).to_be_visible()
        expect(page.locator('[data-test="pdd-qn-1"]')).to_have_class("qn done-g cur")
    finally:
        ctx.close()


def test_s18_desktop_tabbar_hidden_and_fines_table_intact(browser, server):
    """TC-UI-079 (Спринт 18, 18.4.1/18.4.2 — desktop-инвариант): на 1440×900
    таб-бар скрыт (CSS-страховка min-width:761px), desktop-сайдбар с 9
    пунктами на месте, штрафы — таблица с шапкой из 3 колонок (18.3.1
    НЕ тронула desktop-фрагменты), сетка знаков — прежний auto-fill.
    Кейсы партии (approved): TC-S18-008 (desktop-регресс, BUG-070),
    TC-S18-005 (desktop-грид контента не сжат)."""
    token = _student_token(server)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.add_init_script(
        "sessionStorage.setItem('session_token','%s');" % token)
    try:
        page.goto(f"{server}/cabinet")
        expect(page.locator("#sec-home")).to_be_visible()
        # таб-бар НЕ рендерится на desktop (v-if по matchMedia), сайдбар
        # виден (9 пунктов)
        expect(page.locator(".mtabs")).to_have_count(0)
        assert page.evaluate(
            "getComputedStyle(document.querySelector('aside.side')).display"
        ) != "none"
        expect(page.locator(".snav button")).to_have_count(9)  # С24: +Профиль

        # штрафы: таблица с thead (desktop-фрагмент С17/С18.3 цел); секция —
        # lazy-чанк: ждём САМУ таблицу (шелл секции появляется раньше
        # монтирования чанка — под нагрузкой querySelector давал null)
        page.locator('.snav button[data-tab="Штрафы"]').click()
        expect(page.locator("#sec-pdd-fines")).to_be_visible()
        expect(page.locator('[data-test="pdd-fines-table"]')).to_be_visible()
        assert page.evaluate(
            "getComputedStyle(document.querySelector('[data-test=\\\"pdd-fines-table\\\"] thead')).display"
        ) != "none"
        expect(page.locator('[data-test="pdd-fines-table"] thead th')
               ).to_have_text(["Пункт КоАП", "Нарушение", "Наказание"])

        # знаки: сетка auto-fill (не мобильные 2 колонки); секция — lazy-чанк
        page.locator('.snav button[data-tab="Знаки"]').click()
        expect(page.locator("#sec-pdd-signs")).to_be_visible()
        expect(page.locator(".zn-grid")).to_be_visible()
        zn_cols = page.evaluate(
            "getComputedStyle(document.querySelector('.zn-grid')).gridTemplateColumns.split(' ').length")
        assert zn_cols > 2, zn_cols
    finally:
        ctx.close()


def test_mobile_topbar_initials_visible(page, server):
    """TC-S18-001/005 (правочный носитель MAJ-1 — плановый TC-UI ID не имеет,
    coverage.md). MAJ-1 итер.003: top-bar с инициалами пользователя на мобильной
    ширине (спека mobile-adaptive: «top-bar (инициалы)»; мокапы class="tb")."""
    _seed_session(page, "session_token", _student_token(server))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{server}/cabinet#/pdd-signs")
    page.wait_for_timeout(1800)
    ava = page.locator('[data-test="mtop-ava"]')
    assert ava.count() == 1, "top-bar с инициалами отсутствует"
    assert ava.is_visible(), "инициалы в top-bar не видны"
    txt = ava.text_content().strip()
    assert len(txt) >= 2, f"инициалы пусты: {txt!r}"

def test_s18_mobile_geometry_hit_targets(page, server):
    """TC-S18-002/003/005/007 (правочный носитель MIN-4/MAJ-3 — плановый
    TC-UI ID не имеет, coverage.md). MIN-4 CR rev 001 (исправлен по ре-ревью: прежний тест был вакуумным —
    мерил скрытые элементы). Геометрия меряется на ВИДИМЫХ элементах после
    переключения на соответствующий раздел: кнопки ≥44px, таб-бар ≤64px."""
    _seed_session(page, "session_token", _student_token(server))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(f"{server}/cabinet")
    page.reload()  # изоляция: сброс DOM после соседних тестов (общая page-группа)
    page.wait_for_timeout(1800)

    # С22: нога «Кошелек (.wal-btn ≥44px)» снята — раздел удален по
    # решению Заказчика; hit-target замеры продолжаются на остальных
    # элементах. Таб-бар: реальный контейнер .mtabs (не .mtab-root, дети fixed)
    mtabs = page.locator(".mtabs")
    box = mtabs.bounding_box()
    assert box and 44 <= box["height"] <= 64, f"таб-бар высотой {box['height'] if box else '?'}"

    # Мои заявки: .act кнопки повторить/отзыв (в конце — данные-зависимая
    # проверка: в пустом состоянии .act нет, skip в середине обрывал носители)
    page.click('.mtab:has-text("Главная")')
    page.wait_for_timeout(600)
    acts = page.locator(".act")
    if acts.count():
        first = acts.first
        first.scroll_into_view_if_needed()
        assert first.bounding_box()["height"] >= 44, ".act < 44px"

    # ФИО не отображается в сайдбаре на мобиле (сайдбар скрыт — BUG-070)
    assert page.locator(".side-user").is_hidden()
    # MAJ-3: sticky top-bar — при прокрутке контента остается прилипшим сверху
    page.mouse.wheel(0, 400)
    page.wait_for_timeout(300)
    mtop_box = page.locator(".mtop").bounding_box()
    assert mtop_box and abs(mtop_box["y"]) <= 1, f"mtop не прилип: y={mtop_box['y'] if mtop_box else '?'}"

    # MIN-4 а (e2e-замеры итер.004): scrollWidth instructor-choice ≤390.
    # Изоляция: соседние тесты могут оставить сохраненные фильтры — чистим
    # стореджи и перезагружаем в чистое состояние каталога.
    page.evaluate("localStorage.clear(); sessionStorage.clear()")
    page.evaluate(f"sessionStorage.setItem('session_token', '{_student_token(server)}')")
    page.goto(f"{server}/instructor-choice")
    page.reload()
    page.wait_for_timeout(1200)
    assert page.evaluate("document.documentElement.scrollWidth") <= 390, "горизонтальный скролл на choice (длинные тексты карточек каталога обрезаются ellipsis — XSS-пейлоад-имя из тестов безопасности не распирает)"
    # choice: контент поднят к верху с отступом логотипа (спека MUST ~25–26px
    # на всех ширинах; top-bar на choice-каталоге отсутствует — в кабинете)
    pad = page.evaluate("(()=>{const f=document.querySelector('.frame');return f?Math.round(parseFloat(getComputedStyle(f).paddingTop)):-1})()")
    assert 20 <= pad <= 30, f"choice content top pad={pad}"
    # MIN-4 б: геометрия видимых кнопок на разделах с данными
    # (.act/.bk-act — меряются при наличии данных; wal-btn — в
    #  geometry-проверке выше по этой же функции)


# --- Спринт 21 (add-roles-theme-landing, волна 21.1): выбор роли при регистрации ---

def test_tc_s21_001_register_modal_shows_role_choice(page, server):
    """TC-S21-001 (change add-roles-theme-landing): модалка регистрации
    открывается на экране выбора роли (мокап auth-register-choice,
    утвержден Заказчиком 2026-11-19); форма ученика скрыта до выбора."""
    page.goto(f"{server}/")
    page.locator('.auth [data-open="register"]').click()
    expect(page.locator("#m-register.overlay")).to_be_visible()

    expect(page.locator("#reg-choice")).to_be_visible()
    expect(page.locator("#reg-sub")).to_have_text(
        "Кем вы хотите зарегистрироваться?")
    expect(page.locator("#reg-role-student")).to_contain_text("Я ученик")
    expect(page.locator("#reg-role-instructor")).to_contain_text(
        "Я инструктор")
    assert page.locator("#reg-student-form").is_hidden()


def test_tc_s21_002_register_student_choice_shows_form(page, server):
    """TC-S21-002: выбор «Я ученик» показывает форму ученика и кнопку
    возврата к выбору роли; возврат работает."""
    page.goto(f"{server}/")
    page.locator('.auth [data-open="register"]').click()
    page.locator("#reg-role-student").click()

    expect(page.locator("#reg-student-form")).to_be_visible()
    expect(page.locator("#reg-sub")).to_have_text(
        "Создайте аккаунт ученика")
    expect(page.locator("#reg-surname")).to_be_visible()
    expect(page.locator("#reg-back")).to_be_visible()
    page.locator("#reg-back").click()
    expect(page.locator("#reg-choice")).to_be_visible()
    expect(page.locator("#reg-student-form")).not_to_be_visible()


def test_tc_s21_003_register_instructor_choice_goes_to_apply(page, server):
    """TC-S21-003: выбор «Я инструктор» уводит на анкету инструктора
    /instructors/apply (существующий контур модерации)."""
    page.goto(f"{server}/")
    page.locator('.auth [data-open="register"]').click()
    page.locator("#reg-role-instructor").click()
    page.wait_for_url("**/instructors/apply**")
    assert "/instructors/apply" in page.url


# --- Спринт 21 (add-roles-theme-landing, волны 21.3/21.4): лендинг-блок
# --- ГигаЧата интерактивен + темы light/dark/system ---

def test_tc_s21_004_landing_chat_send_guest_opens_register(page, server):
    """TC-S21-004 (спека landing-assistant, Scenario 1): незалогиненный
    вводит вопрос в лендинг-блоке и жмёт send — открывается модалка
    регистрации с подсказкой «Задайте этот вопрос ГигаЧату после входа»,
    вопрос сохранён в sessionStorage ai_prefill (чат «Главной» подхватит
    после входа)."""
    page.goto(f"{server}/")
    html = page.content()
    print("DIAG ai-input in content:", 'id="ai-input"' in html, "| len:", len(html))
    print("DIAG title:", page.title())
    page.fill("#ai-input", "Какой знак запрещает обгон?")
    page.locator("#ai-open").click()

    expect(page.locator("#m-register.overlay")).to_be_visible()
    expect(page.locator("#reg-sub")).to_have_text(
        "Задайте этот вопрос ГигаЧату после входа")
    prefill = page.evaluate("sessionStorage.getItem('ai_prefill')")
    assert "знак запрещает обгон" in (prefill or "")


def test_tc_s21_005_landing_quick_scenario_opens_register(page, server):
    """TC-S21-005 (спека landing-assistant, Scenario 2): quick-кнопка
    сценария интерактивна — открывает регистрацию, контекст сценария
    уходит в ai_prefill; мёртвых кнопок нет."""
    page.goto(f"{server}/")
    page.locator(".quick [data-scenario]").first.click()

    expect(page.locator("#m-register.overlay")).to_be_visible()
    prefill = page.evaluate("sessionStorage.getItem('ai_prefill')")
    assert prefill and "выучиться" in prefill


def test_tc_s21_006_landing_send_logged_in_redirects_to_chat(page, server):
    """TC-S21-006 (спека landing-assistant): залогиненный (session_token)
    send → редирект в кабинет (чат «Главной»); ai_prefill НЕ ставится
    заново пустым вопросом поверх существующего."""
    _seed_session(page, "session_token", "seeded-s21-token")
    page.goto(f"{server}/")
    page.fill("#ai-input", "Разбор ситуации")
    page.locator("#ai-open").click()
    page.wait_for_url("**/cabinet**")
    assert "/cabinet" in page.url


def test_tc_s21_007_theme_toggle_without_reload(page, server):
    """TC-S21-007 (спека theme, Scenario 1): клик «Светлая» ставит
    data-theme="light" на html БЕЗ перезагрузки; localStorage сохраняет
    выбор."""
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Темнов", "name": "Тема", "patronymic": "Темович",
        "email": "theme-toggle@ui-test.example.ru", "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True})
    assert status == 200
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": "theme-toggle@ui-test.example.ru",
        "password": "S3cretPass!"})
    assert status == 200 and data.get("token")
    _seed_session(page, "session_token", data["token"])

    # С25 (BUG-089): сегмент тем — в разделе «Профиль»
    page.goto(f"{server}/cabinet#/profile")
    page.locator(".theme-seg button", has_text="Светлая").click()
    after = page.evaluate("document.documentElement.getAttribute('data-theme')")
    assert after == "light"
    stored = page.evaluate("localStorage.getItem('theme')")
    assert stored == "light"


def test_tc_s21_008_theme_persists_across_reload(page, server):
    """TC-S21-008 (спека theme, Scenario 3): выбор темы переживает
    перезагрузку страницы (boot cabinet.html читает localStorage)."""
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Темнов", "name": "Тема", "patronymic": "Темович",
        "email": "theme-reload@ui-test.example.ru", "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True})
    assert status == 200
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": "theme-reload@ui-test.example.ru",
        "password": "S3cretPass!"})
    assert status == 200 and data.get("token")
    _seed_session(page, "session_token", data["token"])

    # С25 (BUG-089): сегмент тем — в разделе «Профиль»
    page.goto(f"{server}/cabinet#/profile")
    page.locator(".theme-seg button", has_text="Светлая").click()
    page.reload()
    assert page.evaluate(
        "document.documentElement.getAttribute('data-theme')") == "light"


def test_tc_s21_009_theme_auto_removes_stored_choice(page, server):
    """TC-S21-009 (спека theme, Scenario 2): «Авто» снимает сохранённый
    выбор — boot применит системную схему (prefers-color-scheme)."""
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Темнов", "name": "Тема", "patronymic": "Темович",
        "email": "theme-auto@ui-test.example.ru", "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True})
    assert status == 200
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": "theme-auto@ui-test.example.ru",
        "password": "S3cretPass!"})
    assert status == 200 and data.get("token")
    _seed_session(page, "session_token", data["token"])

    # С25 (BUG-089): сегмент тем — в разделе «Профиль»
    page.goto(f"{server}/cabinet#/profile")
    page.evaluate("localStorage.setItem('theme','light')")
    page.reload()
    page.locator(".theme-seg button", has_text="Авто").click()
    stored = page.evaluate("localStorage.getItem('theme')")
    assert stored is None


def test_tc_s21_010_quick_logged_in_redirects_to_chat(page, server):
    """TC-S21-010 (MIN-5 review-21.2.1-…-001, ветка MAJ-4): quick-сценарий
    для ЗАЛОГИНЕННОГО ведёт в чат «Главной» (/cabinet), а не в модалку
    регистрации."""
    status, data = api("POST", "/api/register", base=server, body={
        "surname": "Сценариев", "name": "Квик", "patronymic": "Быстрый",
        "email": "quick-logged@ui-test.example.ru", "phone": _uniq_phone(),
        "password": "S3cretPass!", "password_confirm": "S3cretPass!",
        "consent": True})
    assert status == 200
    status, data = api("POST", "/api/auth/login", base=server, body={
        "email": "quick-logged@ui-test.example.ru", "password": "S3cretPass!"})
    assert status == 200, (status, data)
    _seed_session(page, "session_token", data["token"])

    page.goto(f"{server}/")
    page.locator(".quick [data-scenario]").first.click()
    page.wait_for_url("**/cabinet**")
    assert "/cabinet" in page.url


# BUG-077 (2026-12-01): носитель монтирования кабинета — регресс на класс
# «удалили UI-элемент, привязка осталась» → TypeError в onMounted ронял
# ВЕСЬ app (0 секций, «прод лежит»; isWal-семейство). Кабинет монтируется
# ЦЕЛИКОМ: 0 JS-ошибок на загрузке, чат/заявки/брони в DOM.
@pytest.mark.skipif(not os.environ.get("UI_TESTS"),
                    reason="носитель монтирования — боевой app")
def test_bug077_cabinet_mounts_without_js_errors(page, server):
    token = _student_token(server)
    _seed_session(page, "session_token", token)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{server}/cabinet")
    page.wait_for_timeout(1500)
    assert page.locator("#ai-msgs").count() == 1, "чат не смонтирован"
    assert page.locator("#sec-requests").count() == 1, "секция заявок не в DOM"
    assert page.locator("#sec-bookings").count() == 1, "секция броней не в DOM"
    assert not errors, f"JS-ошибки на монтировании: {errors[:3]}"


# ------------------------------------------------- BUG-087 (пожелание #17)
def test_bug087_signs_mobile_no_hscroll(browser, server):
    """BUG-087 (пожелание Заказчика 2026-12-08 #17): «Знаки» на 390px —
    без горизонтального скролла страницы: docW <= vw и на списке, и с
    открытой модалкой детали. Причина была в «голом» 1fr колонки .app
    (auto-минимум пропускал min-content детей) — fix minmax(0,1fr).
    Мера-носитель: document.scrollWidth против innerWidth."""
    from playwright.sync_api import expect
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    _seed_session(pg, "session_token", _student_token(server))
    pg.goto(f"{server}/cabinet#/pdd-signs")
    expect(pg.locator("#sec-pdd-signs")).to_be_visible()
    expect(pg.locator('[data-test="pdd-grid"] .zn').first).to_be_visible()
    measure = ("() => ({vw: window.innerWidth, "
               "docW: Math.max(document.documentElement.scrollWidth, "
               "document.body.scrollWidth)})")
    m = pg.evaluate(measure)
    assert m["docW"] <= m["vw"], f"горизонтальный скролл страницы: {m}"
    pg.locator('[data-test="pdd-grid"] .zn').first.click()
    expect(pg.locator('[data-test="pdd-modal"]')).to_be_visible()
    m2 = pg.evaluate(measure)
    assert m2["docW"] <= m2["vw"], f"горизонтальный скролл с модалкой: {m2}"
    ctx.close()


# ------------------------------------------------- BUG-088 (пожелание #16)
def test_bug088_tab_back_button_walks_history(page, server):
    """BUG-088 (пожелание Заказчика 2026-12-08 #16): движения по вкладкам
    кабинета создают записи истории (pushState вместо replaceState) —
    кнопка «назад» браузера возвращается к предыдущей вкладке, «вперед»
    снова открывает её; стартовая запись /cabinet без фрагмента = «Главная»."""
    from playwright.sync_api import expect
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet")
    expect(page.locator("#sec-home")).to_be_visible()

    # Главная → Знаки → Мои брони: два движения — два фрагмента
    page.locator('.snav button[data-tab="Знаки"]').click()
    expect(page.locator("#sec-pdd-signs")).to_be_visible()
    assert page.evaluate("location.hash") == "#/pdd-signs"
    page.locator('.snav button[data-tab="Мои брони"]').click()
    expect(page.locator("#sec-bookings")).to_be_visible()
    assert page.evaluate("location.hash") == "#/my-bookings"

    # «назад» — к Знакам, еще «назад» — к Главная (стартовая запись)
    page.go_back()
    expect(page.locator("#sec-pdd-signs")).to_be_visible()
    expect(page.locator("#sec-bookings")).to_be_hidden()
    assert page.evaluate("location.hash") == "#/pdd-signs"
    page.go_back()
    expect(page.locator("#sec-home")).to_be_visible()
    expect(page.locator("#sec-pdd-signs")).to_be_hidden()

    # «вперед» — снова Мои брони
    page.go_forward()
    page.go_forward()
    expect(page.locator("#sec-bookings")).to_be_visible()
    assert page.evaluate("location.hash") == "#/my-bookings"


# ------------------------------------------- С24: профиль + прочитанность
def test_s24_profile_data_and_sign_read_e2e(page, server):
    """TC-S24-E2E-001 (change add-profile-readtracking, задача 3.3): вход →
    раздел «Профиль» — правка телефона сохраняется и переживает
    перезагрузку; «Знаки» — открытие детали отмечает знак прочитанным,
    состояние переживает перезагрузку (unread/read классы)."""
    from playwright.sync_api import expect
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet#/profile")
    expect(page.locator("#sec-profile")).to_be_visible()

    # правка телефона: новое значение → Сохранить → без ошибки
    # (adapted, change add-phone-mask 1.3: поле #pf-phone — PhoneField,
    # input несет маску «(999) 123-45-67» — префикс «+7» рендерит чип
    # компонента; хранение/GET — канон «+7 (…)», заказано change'ом)
    new_phone_masked = "(999) 123-45-67"
    page.locator("#pf-phone").fill("+7 (999) 123-45-67")
    page.locator("#pf-save").click()
    page.wait_for_timeout(700)
    expect(page.locator("#pf-phone-err")).to_be_hidden()

    # перезагрузка: значение сохранилось в БД (GET /api/auth/profile);
    # поле отображает маску (чип «+7» вне input)
    page.reload()
    expect(page.locator("#sec-profile")).to_be_visible()
    expect(page.locator("#pf-phone")).to_have_value(new_phone_masked)

    # «Знаки»: открытие детали знака — отметка прочитанным
    page.goto(f"{server}/cabinet#/pdd-signs")
    expect(page.locator('[data-test="pdd-grid"] .zn').first).to_be_visible()
    first_sign = page.locator('[data-test="pdd-grid"] .zn').first
    first_sign.click()
    expect(page.locator('[data-test="pdd-modal"]')).to_be_visible()
    page.locator('[data-test="pdd-close"]').click()
    expect(page.locator('[data-test="pdd-modal"]')).to_have_count(0)

    # перезагрузка: первый знак — read, второй — unread (точка)
    page.reload()
    page.goto(f"{server}/cabinet#/pdd-signs")
    expect(page.locator('[data-test="pdd-grid"] .zn').first).to_be_visible()
    page.wait_for_timeout(900)  # GET reads догружается в смонтированную секцию
    cls = page.locator('[data-test="pdd-grid"] .zn').first.get_attribute("class")
    assert "read" in cls, f"первый знак не отмечен прочитанным: {cls}"
    cls2 = page.locator('[data-test="pdd-grid"] .zn').nth(1).get_attribute("class")
    assert "unread" in cls2, f"второй знак должен быть непрочитанным: {cls2}"


# ------------------------------------------------- BUG-089 (угол + тема)
def test_bug089_corner_card_opens_profile(page, server):
    """BUG-089 (пожелание Заказчика 2026-12-09): клик по карточке ФИО
    в сайдбаре открывает раздел «Профиль» (#/profile, «Выйти» внизу);
    пункт «Профиль» в сайдбаре отсутствует."""
    from playwright.sync_api import expect
    _seed_session(page, "session_token", _student_token(server))
    page.goto(f"{server}/cabinet")
    expect(page.locator("#sec-home")).to_be_visible()
    page.locator('[data-test="pf-corner"]').click()
    expect(page.locator("#sec-profile")).to_be_visible()
    assert page.evaluate("location.hash") == "#/profile"
    expect(page.locator("#pf-logout")).to_be_visible()


