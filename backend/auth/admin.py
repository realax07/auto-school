"""POST /api/admin/login, GET /api/admin/users, GET /api/admin/users/export.csv,
require_admin (sdd.md §3.2–§3.5, задачи 3.1–3.3).

Токен: secrets.token_urlsafe(32), реестр в памяти {token: expires}, TTL 12 ч.
401 тело — {"ok": false}. CSV: UTF-8 с BOM, «;», санитизация MAJ-2,
дата — UTC→локаль (MIN-4), DD.MM.YYYY.
"""
import csv
import io
import secrets
import time
from datetime import datetime, timezone

import bcrypt
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

import backend.core.config as config
import backend.core.db as db

router = APIRouter()

_TOKEN_TTL_SECONDS = 12 * 60 * 60  # 12 ч
_CSV_BOM = b"\xef\xbb\xbf"
_DANGEROUS_PREFIXES = ("=", "+", "-", "@")
_ROLE_STUDENT = "Ученик"

# реестр выданных токенов: token -> expires (unix time)
_tokens: dict[str, float] = {}

# Анти-брутфорс админ-входа (BUG-080, аудит 2026-12-07): та же механика,
# что в auth.py (R-BF1–R-BF4), но СВОЙ реестр — отдельная корзина от
# пользовательского логина. Порог/окно/эскалация — те же значения.
_BF_MAX_FAILURES = 5
_BF_BASE_BLOCK_SECONDS = 30
_BF_MAX_BLOCK_SECONDS = 15 * 60
_BF_WINDOW_SECONDS = 15 * 60
_bf: dict[str, dict] = {}

# Фиктивный хэш: bcrypt выполняется всегда — тайминг не отличает
# неверный логин от неверного пароля (audit 01 #22).
_DUMMY_HASH = bcrypt.hashpw(secrets.token_bytes(18), bcrypt.gensalt(rounds=12))


class AdminLoginRequest(BaseModel):
    login: str = ""
    password: str = ""


def _unauthorized() -> JSONResponse:
    return JSONResponse(status_code=401, content={"ok": False})


def _block_seconds(level: int) -> float:
    # нарастающая эскалация: 30с, 2 мин, 8 мин, …, потолок 15 мин
    return min(_BF_BASE_BLOCK_SECONDS * (2 ** (level - 1)),
               _BF_MAX_BLOCK_SECONDS)


def _is_blocked(ip: str, now: float) -> bool:
    st = _bf.get(ip)
    if st is None:
        return False
    if now < st["blocked_until"]:
        return True
    if st["blocked_until"]:
        st["blocked_until"] = 0.0  # блокировка истекла — счетчик с нуля
    return False


def _record_failure(ip: str, now: float) -> None:
    st = _bf.setdefault(
        ip, {"fails": 0, "last_fail": 0.0, "level": 0, "blocked_until": 0.0}
    )
    if now - st["last_fail"] > _BF_WINDOW_SECONDS:
        st["fails"] = 0
    st["fails"] += 1
    st["last_fail"] = now
    if st["fails"] >= _BF_MAX_FAILURES:
        st["level"] += 1
        st["blocked_until"] = now + _block_seconds(st["level"])
        st["fails"] = 0


def _reset_failures(ip: str) -> None:
    st = _bf.get(ip)
    if st is not None:
        st["fails"] = 0
        st["last_fail"] = 0.0
        st["level"] = 0
        st["blocked_until"] = 0.0


@router.post("/api/admin/login")
def admin_login(data: AdminLoginRequest, request: Request):
    ip = request.client.host if request.client else ""
    now = time.time()

    # BUG-080: блокировка без проверки учетных данных, тот же 401
    if _is_blocked(ip, now):
        return _unauthorized()

    # постоянное время: compare_digest для логина + bcrypt всегда
    login_ok = secrets.compare_digest(data.login, config.admin_user())
    password_ok = False
    try:
        password_ok = bcrypt.checkpw(
            data.password.encode("utf-8"),
            (config.admin_password_hash() if login_ok
             else _DUMMY_HASH.decode("utf-8")).encode("utf-8"),
        )
    except ValueError:
        password_ok = False
    if not (login_ok and password_ok):
        _record_failure(ip, now)
        return _unauthorized()

    _reset_failures(ip)
    token = secrets.token_urlsafe(32)
    _tokens[token] = time.time() + _TOKEN_TTL_SECONDS
    return {"ok": True, "token": token}


def require_admin(x_admin_token: str | None = Header(default=None)) -> str:
    """Зависимость: валидный X-Admin-Token (есть, известен, не истек)."""
    token = x_admin_token or ""
    expires = _tokens.get(token)
    if expires is None or expires < time.time():
        raise HTTPException(status_code=401, detail="unauthorized")
    return token


def _fio(row) -> str:
    return f"{row['surname']} {row['name']} {row['patronymic']}"


@router.get("/api/admin/users")
def admin_users(_: str = Header(default=None, alias="X-Admin-Token")):
    try:
        require_admin(x_admin_token=_)
    except HTTPException:
        return _unauthorized()

    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT id, surname, name, patronymic, email, phone, created_at"
            " FROM users ORDER BY created_at DESC, id DESC"
        ).fetchall()
    finally:
        conn.close()

    users = [
        {
            "id": row["id"],
            "fio": _fio(row),
            "email": row["email"],
            "phone": row["phone"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
    return {"count": len(users), "users": users}


def _sanitize_csv_value(value: str) -> str:
    """MAJ-2: значение из пользовательских полей, начинающееся с =+-@,
    получает префикс ' (формула не исполняется в Excel/LibreOffice)."""
    if value.startswith(_DANGEROUS_PREFIXES):
        return "'" + value
    return value


def _format_local_date(created_at_utc: str) -> str:
    """MIN-4: created_at хранится в UTC (datetime('now')) → локальная зона
    перед форматированием DD.MM.YYYY."""
    parsed = datetime.strptime(created_at_utc, "%Y-%m-%d %H:%M:%S").replace(
        tzinfo=timezone.utc
    )
    local = parsed.astimezone()
    return local.strftime("%d.%m.%Y")


@router.get("/api/admin/users/export.csv")
def admin_users_export_csv(_: str = Header(default=None, alias="X-Admin-Token")):
    try:
        require_admin(x_admin_token=_)
    except HTTPException:
        return _unauthorized()

    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT surname, name, patronymic, email, phone, created_at"
            " FROM users ORDER BY created_at DESC, id DESC"
        ).fetchall()
    finally:
        conn.close()

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\n")
    writer.writerow(["ФИО", "Email", "Телефон", "Роль", "Дата регистрации"])
    for row in rows:
        writer.writerow(
            [
                _sanitize_csv_value(_fio(row)),
                _sanitize_csv_value(row["email"]),
                _sanitize_csv_value(row["phone"]),
                _ROLE_STUDENT,
                _format_local_date(row["created_at"]),
            ]
        )
    content = _CSV_BOM + buf.getvalue().encode("utf-8")
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="users.csv"'},
    )
