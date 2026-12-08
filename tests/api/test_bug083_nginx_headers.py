"""BUG-083 (аудит безопасности 2026-12-07, P2): заголовки nginx.

Трассировка: test-model/bugs/BUG-083.md; TC-SEC-083-001…TC-SEC-083-002
(HSTS на server-уровне; nosniff/XFO/HSTS дублируются в каждом location,
где объявлен собственный add_header — nginx не наследует их).
"""

from pathlib import Path

import pytest

CONF = (Path(__file__).resolve().parents[2]
        / "deploy" / "container" / "nginx.conf")

if not CONF.is_file():
    pytest.skip(
        "deploy/container/nginx.conf недоступен: контракт проверяется "
        "вне образа (в app-образе deploy/ нет)",
        allow_module_level=True,
    )


def _blocks(text: str) -> list[str]:
    out, depth, cur = [], 0, None
    for line in text.splitlines():
        if cur is None and line.strip().startswith("location"):
            cur, depth = [line], line.count("{") - line.count("}")
            continue
        if cur is not None:
            cur.append(line)
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                out.append("\n".join(cur))
                cur = None
    return out


def test_hsts_on_server_level():
    text = CONF.read_text(encoding="utf-8")
    assert "Strict-Transport-Security" in text


def test_locations_with_own_headers_repeat_security_headers():
    text = CONF.read_text(encoding="utf-8")
    checked = 0
    for block in _blocks(text):
        if "add_header Cache-Control" in block:
            checked += 1
            assert "X-Content-Type-Options nosniff" in block, block
            assert "X-Frame-Options" in block, block
            assert "Strict-Transport-Security" in block, block
    assert checked >= 2  # / и /vue/assets/ — оба контура
