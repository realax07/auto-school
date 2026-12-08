<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | 2026-12-07 -->

# Review-BUG-084-001

Периметр: docker-compose.yml — deploy-дифф, BUG-маркер покрывает (прецедент
BUG-076). app.environment FORWARDED_ALLOW_IPS="*": доверие ограничено —
app недоступен снаружи (порты не публикуются, сеть frontend внутренняя),
XFF формируется nginx'ом. Альтернатива «перечислить IP nginx» хрупка
(IP контейнера меняется при recreate). Носитель: compose-контракт тест.

## Вердикт: approve
