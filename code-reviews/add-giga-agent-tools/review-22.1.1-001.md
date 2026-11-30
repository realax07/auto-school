# Review-22.1.1 — СА-пакет add-giga-agent-tools (Спринт 22)

<!-- Reviewer-Delegation: deleg-s21-external | дата: 2026-11-27 | ПМ-сводный review (СА-пакет + волна 22.2 носители + regress-final); внешняя hermes-сессия review-…-001/002/004 — see add-roles-theme-landing/ -->

- Роль: ПМ сводный review (СА-пакет + волна 22.2 носители + regress-final)
- Объект: ветка feat/s22-giga-agent-tools, HEAD 1d6be10 (+ фикс-коммиты)
- Периметр: openspec/changes/add-giga-agent-tools/ (proposal/design/tasks/
  impact + specs ai-tools/chat-widgets), services/ai-bridge/app.py v3
  (agent loop + 4 tools), tests/api/test_s22_ai_tools.py (TC-S22-001…005),
  test-model/approved + reviews (контракты 5/6), regress-final.md
  (632 passed, exit 0, LD-среда)

## Проверка

1. **СА-пакет**: strict valid (openspec validate --strict — 0 ошибок);
   proposal/design/tasks согласованы; impact-карта J58 — есть
   (test-model/impact/add-giga-agent-tools.md + impact.md в пакете);
   flow_check OK (прецедент J66-предупреждение test_container_contract —
   вне спринта).
2. **Волна 22.2**: services/ai-bridge/app.py v3 — agent loop
   (GLM function calling, ≤3 итерации), tools JSON-схема (4 инструмента),
   исполнение HTTP к бэкенду с X-Session-Token ученика, ошибки инструментов
   → текст модели, ответ {reply, widgets}; NFR-3 (ключ в gitignored конфиге,
   логи подавлены) — подтверждено review-…-001/002/004.
3. **Носители**: tests/api/test_s22_ai_tools.py — TC-S22-001…005
   (5 passed, hermetic; subprocess-harness — стабильный паттерн вместо
   ThreadingHTTPServer в pytest-процессе).
4. **Regress**: полный прогон 632 passed, exit 0 (LD-среда;
   воспроизводимость — review-…-004 прогон ревьюера 632/778s).
5. **Внешние итерации**: review-…-001 return (3 MAJ) → фиксы;
   review-…-002 return (MAJ-1 маркер) → фикс; review-…-003 (MAJ-1
   confirmed, return по средовым пунктам) → LD-команда в задании →
   review-…-004 **approve** (все пункты RESOLVED).

## Findings

- [MIN] tasks.md тики волн проставлены в фикс-коммитах после review-…-004
  approve (порядок review → tick соблюдён).
- [NOTE] Runtime pi (@mariozechner/pi-coding-agent) — проверен как
  альтернатива (zai/glm-5.3-flash live smoke 10s), не используется в
  волнах 22.x; точка расширения при потребности MCP/TS-extensions.

## Вердикт: approve

СА-пакет согласован, волна 22.2 носители зелёные, regress-final PASS.
