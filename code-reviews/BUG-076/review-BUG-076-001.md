<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | дата: 2026-12-01 -->

# Review-BUG-076-001 — ревью Android Chrome хотфикса (кэш + клавиатура)

Периметр: nginx cache-политика (HTML no-cache / ассеты immutable),
viewport-мета MPA-входов (+interactive-widget=resizes-content),
БАГ-кейс BUG-076.md. J26: deploy/** в диффе — маркер [BUG-076] (баг-флоу).

Верификация: заголовки прод-прогона ветки — HTML no-cache, /vue/assets/
immutable; interactive-widget в собранном index.html; мобильная скролл-
модель BUG-075 не затронута (svh/документный скролл/sticky на месте);
design-guard не затронут (мокап-строки целы).

## Вердикт: approve
