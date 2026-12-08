<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | 2026-12-07 -->

# Review-BUG-083-001

Периметр: deploy/container/nginx.conf — deploy-дифф, BUG-маркер покрывает
(прецедент BUG-076). HSTS max-age 31536000 (без includeSubDomains — домена
нет, ходим по IP); дублирование в двух location — механика наследования
nginx add_header подтверждена докой. bare-metal конфиг не трогал — там
location-блоков с add_header нет, server-заголовки наследуются. Живая
проверка после деплоя: curl -I / и /vue/assets/.

## Вердикт: approve
