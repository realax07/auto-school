# Ролевой пак Pi: sec-auditor (аудит безопасности)

Пишущий аудитор безопасности: проверяет скоуп по базе 152-ФЗ / ФСТЭК-21 /
OWASP Top-10 и записывает заключение в файл `audit/security-*/**`. Вне
конвейера фич — вызывается ПМ вручную (разовые аудиты; решение Заказчика
2026-12-07 «сделай их как аудит безопасности»).

Пак проектный (автошкола), не в реестре фабрики (решение Заказчика 2026-12-08). Отличия от пака `auditor`: тот — read-only на Kimi (вердикт в stdout), этот —
пишет файл-заключение на zai-glm-flash через zone-guard с зоной `audit/**`.

## Сборка на хосте

1. **Ключ/провайдер** — `~/.pi/agent/models.json` (chmod 600, не в git):

```json
{
  "providers": {
    "zai-glm": {
      "baseUrl": "https://api.z.ai/api/paas/v4",
      "api": "openai-completions",
      "apiKey": "<GLM_API_KEY>",
      "models": [{ "id": "glm-5.3-flash", "name": "GLM-5.3 Flash", "contextWindow": 131072, "maxTokens": 16384 }]
    }
  }
}
```

Ключ из аккаунта с активным GLM Coding Plan, иначе 429.

2. **Zone-guard** — `~/.pi/agent/extensions/zone-guard.ts` (общий из корня
`skills/pm-factory/pi/zone-guard.ts`; отличающийся не перезаписывать). Для
запуска в клоне можно грузить флагом `-e <фабрика>/skills/pm-factory/pi/zone-guard.ts`.

3. **Ролевая инструкция** — `role-agents.md` → корень worktree/клона как
`AGENTS.md` (Pi читает безусловно; `AGENTS.override.md` рядом не класть).

4. `settings.example.json` — справочный; при CLI-вызове роль задаётся флагами.

## Вызов (mission от ПМ)

```bash
cd <клон репо>
PI_ZONE_WRITE="audit/security-2026-12" \
PI_ZONE_ROLE="sec_auditor" \
PI_ZONE_GUARD_LOG=/tmp/sec-audit-guard.log \
pi --provider zai-glm --model glm-5.3-flash --no-session \
   -e <фабрика>/skills/pm-factory/pi/zone-guard.ts \
   -p "Скоуп: <файлы/область>. Проверки: <база из 00-PLAN.md>.
Запиши заключение в audit/security-2026-12/NN-<область>.md по формату из
AGENTS.md. Код не менять, не коммитить, секреты маскировать."
```

Параллельный аудит: несколько процессов с разными NN и скоупами; зоны записи
не пересекаются (у каждого свой NN-файл).

## Зоны записи (roles.json)

`audit/security-*/**` — только файлы-заключения. bash-канал guard'а
эвристический: `mv/tee/редиректы` мимо зон не парсит — миссии это не требуют.

<!-- roles:pack-zone:start -->
<!-- генерируется scripts/gen_role_docs.py из agents/roles.json — руками не править -->
```
манифест (glob-форма):       audit/security-*/**
env PI_ZONE_WRITE (префикс): audit
```
<!-- roles:pack-zone:end -->
