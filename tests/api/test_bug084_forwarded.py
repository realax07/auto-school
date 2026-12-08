"""BUG-084 (аудит безопасности 2026-12-07, P2): BF-учет за reverse-proxy.

Трассировка: test-model/bugs/BUG-084.md; TC-SEC-084-001 (compose задает
FORWARDED_ALLOW_IPS для app — uvicorn доверяет XFF внутренней сети,
per-IP BF-учет не сворачивается в одну корзину).
"""

import re
from pathlib import Path

import pytest

try:
    _root = next(
        p for p in [Path(__file__).resolve().parents[2]]
        if (p / "docker-compose.yml").is_file()
    )
except StopIteration:
    pytest.skip(
        "docker-compose.yml недоступен: контракт проверяется вне образа",
        allow_module_level=True,
    )

COMPOSE = (_root / "docker-compose.yml").read_text(encoding="utf-8")


def test_app_env_sets_forwarded_allow_ips():
    # app-блок содержит FORWARDED_ALLOW_IPS (text-parse, как в
    # test_container_contract.py — yaml в образе не ставим)
    assert re.search(r'FORWARDED_ALLOW_IPS:\s*"\*"', COMPOSE), COMPOSE
