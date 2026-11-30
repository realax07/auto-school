<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | верификация живым прод-прогоном ветки fix/widgets-render-game-origin до merge | дата: 2026-11-30 -->

# Review-BUG-072-001 — ревью хотфикса: рендер виджетов чата, Origin игры, даты GLM

Периметр: 2b1f7fb (рендерер карточками + mdHtml + compose Origin), далее
ai-bridge фиксы (slots date, error-detail, SYSTEM_PROMPT дата), BUG-072.md.
Независимость ревью: при merge подтверждает Заказчик (SKIPPED в CI,
решение 2026-11-16).

Верификация (живой прод, ветка):
- игра: POST /game/api/session Origin 206.245.133.15 → 200; Origin
  10.10.10.10 → 403 (контракт игры сохранен);
- чат: Playwright по проду — instructors_list: [object Object] отсутствует,
  чипы авто carText, аватары-инициалы, «без стажа · ★ 5.0 (1 отзыв)»;
  slots_list 18 instances по дням; сырых пайпов markdown в пузырях нет
  (таблица рендерится);
- запись end-to-end: create_booking → booking_id 8 (200), «Покажи мои
  брони» → bookings_list (1 бронь, статус new);
- регрессия локальных юнитов: test_s22_ai_tools + unit/ — 62 passed;
  e2e носители живого чата — за env-gate UI_TESTS (боевой ai-bridge),
  прогон в CI test-flow-control.

Замечание (не блок): reply при booking_created — служебный «Готово —
данные выше», карточка виджета несёт смысл; улучшить формулировку в
следующей волне чата.

## Вердикт: approve
