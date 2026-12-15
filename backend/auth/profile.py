"""PATCH /api/auth/profile и POST /api/auth/password (change
add-profile-readtracking, задачи 1.2/1.3); GET /api/auth/profile —
предзаполнение раздела «Профиль» (задача 2.2).

PATCH /api/auth/profile {phone, email} — правка контактных данных
СОБСТВЕННОЙ учетной записи (FR-P1): guard сессии — guards.require_role
(механика /api/student/* контура: без/с неверным токеном — 401
{"ok": false}, валидная сессия с чужой ролью — 403). Валидация — канон
регистрации (backend/auth/register.py): email «@» + точка в домене,
телефон ≥ 10 цифр; ошибки — первая, контрактного формата
422 {"ok": false, "error": "<Поле>: <причина>"} (механика register).
Уникальность: телефон — логин входа (login по телефону из поля email),
занят ДРУГОЙ записью → 422 «Телефон: уже занят»; email уникален среди
заполненных (UNIQUE users.email — вторая линия) → 422 «Email: уже
зарегистрирован».

POST /api/auth/password {old_password, new_password} — смена пароля
(FR-P2): старый ОБЯЗАТЕЛЕН — bcrypt-verify (неверный → 422), новый
≥ 8 символов (канон регистрации, проверка до bcrypt — механика
register: формат → проверка хранилища). Хэш обновляется (bcrypt,
cost 12 — единый _BCRYPT_ROUNDS), ответ {ok:true}; сессия НЕ
инвалидируется (реестр сессий auth.py не связан с паролем), старый
пароль после смены недействителен (login проверяет по хэшу из БД).

NFR-P2 (NFR-3 + политика 1.1): телефон и почта — персональные данные,
В ЛОГИ НЕ ПИШУТСЯ: в модуле нет print/logging-вызовов; ошибки —
контрактные тела без эхо-входа. SQL — только параметризованные
?-запросы (NFR-2). Контракты существующих эндпоинтов не меняются
(NFR-P3).
"""
import bcrypt
from fastapi import APIRouter, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import backend.core.db as db
import backend.core.guards as guards
# add-phone-mask (задача 1.4c): нормализация сравнения ПО ЦИФРАМ и канон
# хранения — единые хелперы register.py (design.md «Backend»)
from backend.auth.register import canonical_phone, normalize_phone_digits

router = APIRouter()

_BCRYPT_ROUNDS = 12  # единый cost с register.py/auth.py (sdd §3.1/§10.1)


class ProfileUpdate(BaseModel):
    # хендлерная валидация как register.py (MAJ-1): дефолты вместо required
    phone: str = ""
    email: str = ""


class PasswordChange(BaseModel):
    old_password: str = ""
    new_password: str = ""


def _contract_422(message: str) -> JSONResponse:
    """Контрактный формат Спринта 0: 422 {ok:false, error:"<Поле>: …"}."""
    return JSONResponse(status_code=422, content={"ok": False, "error": message})


@router.get("/api/auth/profile")
def get_profile(
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    """Текущие данные СВОЕЙ учетной записи для предзаполнения раздела
    «Профиль» (С24 2.2): ФИО (в форме readonly) + телефон/почта. Guard —
    require_role('student') (механика PATCH ниже: без/с неверным токеном —
    401 {"ok": false}, чужая роль — 403). ПДн — только в ответе своей
    сессии (impact «Аудит-трекер», NFR-P2): в логи не пишутся, SQL —
    параметризованный ?-запрос (NFR-2)."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT surname, name, patronymic, phone, email FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        # запись users по сессии отсутствует (вырожденный случай) — 401
        return JSONResponse(status_code=401, content={"ok": False})
    return {
        "ok": True,
        "user": {
            "surname": row["surname"],
            "name": row["name"],
            "patronymic": row["patronymic"],
            "phone": row["phone"],
            "email": row["email"],
        },
    }


def _email_format_error(email: str) -> str | None:
    """Формат email — канон register._validate: «@» и точка в домене."""
    local, _, domain = email.partition("@")
    if not local or not domain or "." not in domain:
        return "Email: неверный формат"
    domain_name, _, tld = domain.rpartition(".")
    if not domain_name or not tld:
        return "Email: неверный формат"
    return None


def _phone_format_error(phone: str) -> str | None:
    """Телефон — канон register._validate: не менее 10 цифр."""
    digits = sum(ch.isdigit() for ch in phone)
    if digits < 10:
        return "Телефон: укажите не менее 10 цифр"
    return None


@router.patch("/api/auth/profile")
def update_profile(
    data: ProfileUpdate,
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    """Правка телефона/почты своей учетной записи (FR-P1). Порядок
    проверок — канон register: обязательность → формат → уникальность
    (SELECT). Телефон уникален КАК ЛОГИН: совпадение с любой другой
    записью users → 422; add-phone-mask (задача 1.4c, spec «Нормализация
    сравнения телефонов») — сравнение ПО 10 ПОСЛЕДНИМ ЦИФРАМ, старые
    форматы хранения тоже блокируют дубль (вход по телефону — тоже по
    цифрам, auth.py)."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    # обязательность (канон register: email раньше телефона)
    if not data.email.strip():
        return _contract_422("Email: поле обязательно")
    if not data.phone.strip():
        return _contract_422("Телефон: поле обязательно")

    # формат — канон регистрации
    email = data.email.strip()
    phone = data.phone.strip()
    format_error = _email_format_error(email) or _phone_format_error(phone)
    if format_error is not None:
        return _contract_422(format_error)

    conn = db.get_conn()
    try:
        # уникальность телефона-логина среди ДРУГИХ записей (spec:
        # «занятый телефон — 422 «телефон уже занят», ошибка видима у поля);
        # add-phone-mask (задача 1.4c): сравнение по 10 последним цифрам —
        # старые форматы хранения тоже блокируют дубль; перебор — школьный
        # масштаб, design.md «Backend»
        phone_digits = normalize_phone_digits(phone)
        for r in conn.execute(
            "SELECT phone FROM users WHERE id <> ? AND phone <> ''",
            (user_id,),
        ).fetchall():
            if normalize_phone_digits(r["phone"]) == phone_digits:
                return _contract_422("Телефон: уже занят")
        # email уникален среди заполненных (UNIQUE users.email — вторая линия)
        taken_email = conn.execute(
            "SELECT 1 FROM users WHERE email = ? AND id <> ?",
            (email, user_id),
        ).fetchone()
        if taken_email is not None:
            return _contract_422("Email: уже зарегистрирован")

        # add-phone-mask (задача 1.4c): хранение — канон «+7 (XXX) XXX-XX-XX»;
        # существующие записи не трогаются (design.md «Backend»)
        conn.execute(
            "UPDATE users SET phone = ?, email = ? WHERE id = ?",
            (canonical_phone(phone), email, user_id),
        )
        conn.commit()
    finally:
        conn.close()
    return {"ok": True}


@router.post("/api/auth/password")
def change_password(
    data: PasswordChange,
    x_session_token: str | None = Header(default=None, alias="X-Session-Token"),
):
    """Смена пароля своей учетной записи (FR-P2): обязательность полей →
    новый ≥ 8 символов (канон, до bcrypt) → bcrypt-verify СТАРОГО
    (обязателен — иначе 422) → UPDATE password_hash. Сессия НЕ
    инвалидируется: реестр _sessions хранит user_id, пароль не участвует."""
    user_id, denial = guards.require_role(x_session_token, "student")
    if denial is not None:
        return denial

    if not data.old_password:
        return _contract_422("Текущий пароль: поле обязательно")
    if not data.new_password:
        return _contract_422("Новый пароль: поле обязательно")
    if len(data.new_password) < 8:
        return _contract_422("Новый пароль: не менее 8 символов")

    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if row is None:
            # запись users по сессии отсутствует (вырожденный случай) — 401
            return JSONResponse(status_code=401, content={"ok": False})
        try:
            old_ok = bcrypt.checkpw(
                data.old_password.encode("utf-8"),
                row["password_hash"].encode("utf-8"),
            )
        except ValueError:
            old_ok = False
        if not old_ok:
            # верный старый обязателен (spec: «иначе 422»)
            return _contract_422("Текущий пароль: неверный пароль")

        new_hash = bcrypt.hashpw(
            data.new_password.encode("utf-8"),
            bcrypt.gensalt(rounds=_BCRYPT_ROUNDS),
        ).decode("utf-8")
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_hash, user_id),
        )
        conn.commit()
    finally:
        conn.close()
    # сессия сохраняется — токен не трогаем (design: «session НЕ
    # инвалидируется»)
    return {"ok": True}
