"""Отметки прочитанности, попытки билетов и статистика профиля (change
add-profile-readtracking, задачи 1.4/1.5).

POST /api/student/reads {kind, item_id} — отметка материала прочитанным
(FR-P4): kind в ('sign','rule') — иначе 422; upsert ИДЕМПОТЕНТЕН —
INSERT OR IGNORE по UNIQUE(user_id,kind,item_id) (повторное открытие
того же знака/главы дубль не создает). GET /api/student/reads?kind=… —
СПИСОК прочитанных id СВОЕГО аккаунта: {ok:true, items:[item_id…]}
(isolation: WHERE user_id = user_id сессии, чужих отметок не видно).

POST /api/student/ticket-attempts {ticket_id, category, correct, total}
— попытка при финише тренажера (FR-P3): append-only строка в
ticket_attempts; валидация — обязательность строк, total ≥ 1, 0 ≤ correct
≤ total (иначе 422 контрактного формата).

GET /api/student/stats — агрегаты для раздела «Профиль» (NFR-P4):
tickets {attempts, avg_correct, best} — из ticket_attempts по user_id
сессии; materials {signs_read, signs_total, rules_read, rules_total} —
прочитано из material_reads, totals ИЗ КОРПУСА (знаки — записи
content/pdd/znaki-details.json, главы — файлы content/pdd/pravila/*.md),
НЕ хардкодом в API. Учёт попыток ведется с 2026-12-08 (proposal).

Guard сессии — guards.require_role как во всем /api/student/* контуре
(401 без/с неверным токеном, 403 с чужой ролью). ПДн в логи не пишутся
(NFR-P2: в модуле нет print/logging). SQL — только параметризованные
?-запросы (NFR-2).
"""
import json
from pathlib import Path

from fastapi import APIRouter, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import backend.core.db as db
import backend.core.guards as guards

router = APIRouter()

# допустимые типы материалов (FR-P4: kind: sign|rule)
READ_KINDS = ("sign", "rule")

# корпус ПДД (Спринт 17): totals статистики считаются из ДАННЫХ корпуса —
# путь от backend/student/reads.py → корень репозитория (тот же layout,
# что CONTENT_DIR в backend/app.py; Dockerfile COPY content/ content/).
_ROOT = Path(__file__).resolve().parents[2]
_CORPUS_DIR = _ROOT / "content" / "pdd"
_ZNAKI_DETAILS = _CORPUS_DIR / "znaki-details.json"
_PRAVILA_DIR = _CORPUS_DIR / "pravila"


class ReadMark(BaseModel):
    # хендлерная валидация как register.py (MAJ-1): дефолты вместо required
    kind: str = ""
    item_id: str = ""


class TicketAttempt(BaseModel):
    ticket_id: str = ""
    category: str = ""
    # -1-сентинел: отсутствие поля/0 у correct различимы (correct=0 —
    # легитимный результат «все неверно», отсутствие — ошибка)
    correct: int = -1
    total: int = 0


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"ok": False, "error": message})


def corpus_totals() -> tuple[int, int]:
    """(signs_total, rules_total) из данных корпуса (NFR-P4: НЕ хардкодом):
    знаки — записи znaki-details.json (генератор 17.2.1 join-ит его со
    znaki/*.md, номера bijective — тест генератора); главы правил —
    .md-файлы content/pdd/pravila (26)."""
    with _ZNAKI_DETAILS.open(encoding="utf-8") as fh:
        signs_total = len(json.load(fh))
    rules_total = len(list(_PRAVILA_DIR.glob("*.md")))
    return signs_total, rules_total


# --- 1.4: отметки прочитанности ------------------------------------------------


@router.post("/api/student/reads")
def mark_read(
    data: ReadMark,
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    """Отметка материала прочитанным (FR-P4) — идемпотентный upsert:
    INSERT OR IGNORE по UNIQUE(user_id,kind,item_id); повторный POST того
    же материала — 200, строка в БД одна."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    kind = data.kind.strip()
    if kind not in READ_KINDS:
        return _error(422, "Тип материала: недопустимое значение")
    item_id = data.item_id.strip()
    if not item_id:
        return _error(422, "Материал: поле обязательно")

    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO material_reads (user_id, kind, item_id)"
            " VALUES (?, ?, ?)",
            (user_id, kind, item_id),
        )
        conn.commit()
    finally:
        conn.close()
    return {"ok": True}


@router.get("/api/student/reads")
def list_reads(
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
    kind: str = "",
):
    """Список прочитанных id СВОЕГО аккаунта (FR-P4): GET
    /api/student/reads?kind=sign → {ok:true, items:["1.13", …]} — в порядке
    отметки (ORDER BY id). kind обязателен и валиден — иначе 422."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    kind = (kind or "").strip()
    if kind not in READ_KINDS:
        return _error(422, "Тип материала: недопустимое значение")

    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT item_id FROM material_reads"
            " WHERE user_id = ? AND kind = ? ORDER BY id",
            (user_id, kind),
        ).fetchall()
    finally:
        conn.close()
    return {"ok": True, "items": [row["item_id"] for row in rows]}


# --- 1.5: попытки билетов + статистика ------------------------------------------


@router.post("/api/student/ticket-attempts")
def save_ticket_attempt(
    data: TicketAttempt,
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    """Попытка билета при финише тренажера (FR-P3): append-only INSERT в
    ticket_attempts (время — DEFAULT datetime('now'))."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    ticket_id = data.ticket_id.strip()
    if not ticket_id:
        return _error(422, "Билет: поле обязательно")
    category = data.category.strip()
    if not category:
        return _error(422, "Категория: поле обязательно")
    if data.total < 1:
        return _error(422, "Всего вопросов: некорректное значение")
    if data.correct < 0 or data.correct > data.total:
        return _error(422, "Верных ответов: некорректное значение")

    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO ticket_attempts"
            " (user_id, ticket_id, category, correct, total)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, ticket_id, category, data.correct, data.total),
        )
        conn.commit()
    finally:
        conn.close()
    return {"ok": True}


@router.get("/api/student/stats")
def student_stats(
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    """Агрегаты статистики профиля (FR-P3/NFR-P4): билеты — попытки/средний
    (округление до 0.1)/лучший по СВОИМ попыткам; материалы — прочитано
    по kind + totals ИЗ КОРПУСА (321 знак / 26 глав — из данных)."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    signs_total, rules_total = corpus_totals()

    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT correct FROM ticket_attempts WHERE user_id = ?",
            (user_id,),
        ).fetchall()
        signs_read = conn.execute(
            "SELECT COUNT(*) AS n FROM material_reads"
            " WHERE user_id = ? AND kind = 'sign'",
            (user_id,),
        ).fetchone()["n"]
        rules_read = conn.execute(
            "SELECT COUNT(*) AS n FROM material_reads"
            " WHERE user_id = ? AND kind = 'rule'",
            (user_id,),
        ).fetchone()["n"]
    finally:
        conn.close()

    attempts = len(rows)
    if attempts:
        avg_correct = round(sum(row["correct"] for row in rows) / attempts, 1)
        best = max(row["correct"] for row in rows)
    else:
        avg_correct = 0
        best = 0

    return {
        "ok": True,
        "tickets": {
            "attempts": attempts,
            "avg_correct": avg_correct,
            "best": best,
        },
        "materials": {
            "signs_read": signs_read,
            "signs_total": signs_total,
            "rules_read": rules_read,
            "rules_total": rules_total,
        },
    }
