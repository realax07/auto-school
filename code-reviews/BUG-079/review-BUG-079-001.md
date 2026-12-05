<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | дата: 2026-12-01 -->

# Review-BUG-079-001 — ревью usage-логирования ai-bridge

Периметр: app.py _glm_call — печать usage после каждого ответа GLM в
stderr; диф 10 строк, поведение API не меняется (только лог).

Верификация: CI docker-build + test-flow-control pass; после деплоя —
живой вызов чата, строка 'GLM usage' в логе контейнера (промпт/completion
токены видны).

## Вердикт: approve
