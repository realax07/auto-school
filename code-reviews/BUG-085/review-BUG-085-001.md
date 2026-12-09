<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | 2026-12-08 -->

# Review-BUG-085-001

Периметр: 5 источников разметки + 3 stylesheet + носитель. Проверено:
(1) двойная копия модалок — глазок в ОБОИХ (static pre-mount и Vue),
переключение по id через data-eye — инвариантно к копии; (2) инлайн onclick
не блокируется CSP (заголовка в nginx.conf нет — проверено grep);
(3) текстовых якорей LOGIN_MODAL_TEXTS (test_login_modal.py) глазок не
добавляет — иконка SVG без текста; (4) padding-right только на
input[type=password] — прочие поля не сдвинуты; (5) .on-состояние —
css-черта, без emoji (правило шрифта). Носитель 4 кейса GREEN (7 passed
в партии с BUG-086).

## Вердикт: approve
