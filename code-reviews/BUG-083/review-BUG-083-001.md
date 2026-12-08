<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | 2026-12-07 -->

# Review-BUG-083-001

Периметр: deploy/container/nginx.conf — J26 deploy-дифф покрыт BUG-маркером (прецедент BUG-076). Носитель tests/api/test_bug083_nginx_headers.py (HSTS; оба location с add_header повторяют заголовки). Живая проверка после деплоя — curl -I.

## Вердикт: approve
