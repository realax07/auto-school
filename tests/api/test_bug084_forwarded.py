"""BUG-084 (аудит безопасности 2026-12-07, P2): BF-учет за reverse-proxy.

Трассировка: test-model/bugs/BUG-084.md; TC-SEC-084-001 (compose задает
FORWARDED_ALLOW_IPS для app — uvicorn доверяет XFF внутренней сети,
per-IP BF-учет не сворачивается в одну корзину).
"""

from pathlib import Path

import yaml

COMPOSE = Path(__file__).resolve().parents[2] / "docker-compose.yml"


def test_app_env_sets_forwarded_allow_ips():
    cfg = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))
    env = cfg["services"]["app"]["environment"]
    assert isinstance(env, dict)
    assert env.get("FORWARDED_ALLOW_IPS") == "*"
