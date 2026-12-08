<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | 2026-12-07 -->

# Review-BUG-082-001

Периметр: services/ai-bridge/app.py — 4 HARNESS-принта переведены на
status-only (тела tool-ответов больше не в stderr). Носитель:
tests/api/test_bug082_harness_logs.py — для list_instructors и
get_my_bookings: статус в логе есть, ФИО/телефоны/email — нет.
Диагностируемость сохранена. Виджеты/клиентский канал не тронуты
(исправление касается только логирования).

## Вердикт: approve
