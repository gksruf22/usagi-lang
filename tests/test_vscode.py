# VS Code 확장의 색칠 규칙이 keywords.py의 키워드를 모두 알고 있는지 확인

import json
import re
from pathlib import Path

import pytest

from usagi.keywords import COMMENT_PREFIX, KEYWORDS

VSCODE_DIR = Path(__file__).parent.parent / "editors" / "vscode"
GRAMMAR = json.loads((VSCODE_DIR / "syntaxes" / "usagi.tmLanguage.json").read_text(encoding="utf-8"))
RULES = GRAMMAR["repository"]


@pytest.mark.parametrize("word", KEYWORDS)
def test_키워드_색칠(word):
    patterns = [RULES[name]["match"] for name in ("control", "builtin", "operator")]
    assert any(re.fullmatch(p, word) for p in patterns), f"색칠 규칙에 없는 키워드: {word}"


def test_주석_색칠():
    assert re.fullmatch(RULES["comment"]["match"], f"  {COMMENT_PREFIX} 설명")


def test_설정_파일_읽기():
    package = json.loads((VSCODE_DIR / "package.json").read_text(encoding="utf-8"))
    json.loads((VSCODE_DIR / "language-configuration.json").read_text(encoding="utf-8"))
    assert package["contributes"]["languages"][0]["extensions"] == [".usagi"]
