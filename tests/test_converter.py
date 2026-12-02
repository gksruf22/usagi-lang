# converter test (5단계)

import io

import pytest

from usagi.converter import convert, number_codes
from usagi.errors import UsagiError
from usagi.interpreter import run
from usagi.lexer import tokenize
from usagi.parser import parse

def run_source(source):
    out = io.StringIO()
    run(parse(tokenize(source)), out=out)
    return out.getvalue()

@pytest.mark.parametrize(
    "text",
    [
        "Hi",
        "안녕, 우사기!",
        "두 줄\n이상의 글\n",
        "탭\t공백  끝 ",
        "😀 이모지",
        "",
    ],
)
def test_변환한_코드를_실행하면_원래_텍스트(text):
    assert run_source(convert(text)) == text

def test_수_식이_맞는_값():
    # 모든 수의 식을 계산해 원래 수와 비교한다
    codes = number_codes(3000)
    lines = "".join(f"야하 {codes[number]}\n" for number in range(1, 3001))
    expected = "".join(f"{number}\n" for number in range(1, 3001))
    assert run_source(f"미야아아\n{lines}야하핫\n") == expected

def test_수_식이_라를_늘어놓기보다_짧음():
    codes = number_codes(50504)
    assert codes[1] == "우라"
    assert codes[9] == "우라라라 우라라라"          # 우라라라라라라라라라보다 짧음
    assert len(codes[50504]) < len("우" + "라" * 50504) // 100   # 안

@pytest.mark.parametrize("char", ["\0", "\ud800"])
def test_출력할_수_없는_글자(char):
    with pytest.raises(UsagiError) as info:
        convert(f"a{char}")
    assert info.value.message.startswith("우사기랭으로 출력할 수 없는 글자: U+")
