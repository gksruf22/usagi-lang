# interpreter test

import io

import pytest

from usagi.errors import UsagiError
from usagi.interpreter import run
from usagi.lexer import tokenize
from usagi.parser import parse
 
 
def run_source(source, input_text=""):
    """소스 코드를 렉서 → 파서 → 인터프리터에 차례로 출력된 글자를 반환."""
    out = io.StringIO()
    inp = io.StringIO(input_text)
    run(parse(tokenize(source)), out, inp)
    return out.getvalue()
 
 
def num(n):
    return "우" + "라" * n


# 숫자 출력

def test_빈_메인():
    assert run_source("미야아아\n야하핫") == ""

 
def test_숫자():
    source = (
        "미야아아\n"
        "  야하 우라라 우라라라\n"   # 2 × 3
        "  야하 우루 우라라라\n"     # -1 × 3
        "  야하 우\n"                # 0
        "  야핫 우라\n"              # 줄바꿈 없이 1
        "  야핫 우라라\n"            # 줄바꿈 없이 2
        "야하핫"
    )
    assert run_source(source) == "6\n-3\n0\n12"
 
 
def test_음수끼리_곱():
    assert run_source("미야아아\n야하 우루루 우루루루\n야하핫") == "6\n"


# 문자 출력
def test_Hi_출력():
    source = (
        "미야아아\n"
        f"  루루루루루 {num(8)} {num(9)}\n"            # H = 72
        f"  루루루루루 {num(3)} {num(5)} {num(7)}\n"   # i = 105
        f"  루루루루루 {num(2)} {num(5)}\n"            # 줄바꿈 = 10
        "야하핫"
    )
    assert run_source(source) == "Hi\n"
 
 
def test_한글_출력():
    source = f"미야아아\n루루루루루 {num(32)} {num(32)} {num(43)}\n야하핫"
    assert run_source(source) == "가"

# 에러
@pytest.mark.parametrize(
    "expr, code",
    [
        ("우", 0), # 0은 쓸 수 없음
        ("우루", -1), # 음수
        (f"{num(216)} {num(256)}", 55296), # 0xD800 (서로게이트 시작)
        (f"{num(1024)} {num(1088)}", 1114112), # 0x110000 (유니코드 범위 밖)
    ],
)
def test_잘못된_문자_코드는_에러(expr, code):
    with pytest.raises(UsagiError) as info:
        run_source(f"미야아아\n야하 우라\n루루루루루 {expr}\n야하핫")
    assert info.value.line == 3
    assert info.value.message == f"출력할 수 없는 문자 코드: {code}"


# 2단계
def main(*lines):
    return "미야아아\n" + "\n".join(lines) + "\n야하핫"

def test_변수_대입_읽기():
        source = main(
            "푸루 흐응 우라라라", # 푸루 = 3
            "푸루루 흐응 푸루 우라라", # 푸루루 = 3 × 2 = 6
            "야하 푸루루",
            "푸루루 흐응 푸루루 이야 우루 푸루", # 푸루루 = 6 - 3 = 3
            "야하 푸루루",
            "야하 푸루루푸루", # 3 / 3 = 1
        )
        assert run_source(source) == "6\n3\n1\n"

@pytest.mark.parametrize(
    "expr, expected",
    [
        ("우라 이야 우라라 우라라라", 7), # 1 + 2 × 3
        ("우라라라 우라라라라라우라라 이야 우라", 8), # (3 × 5) / 2 + 1
        ("우라라라라라 이야 우루 우라라", 3), # 5 - 2
        ("우라라라라라라라 핫 우라라라", 1), # 7 % 3
        ("우라라라라라라라우라라", 3), # 7 / 2
        ("우루루루루루루루우라라", -3), # -7 / 2 (0 쪽으로 버림)
        ("우루루루루루루루 핫 우라라", -1), # -7 % 2 (왼쪽 수의 부호)
        ("우라라라라라라라우루루", -3), # 7 / -2
        ("우라라라라라라라 핫 우루루", 1), # 7 % -2
        ("우라라라라라라라라우라라우라라", 2), # (8 / 2) / 2
    ],
)

def test_연산(expr, expected):
    assert run_source(main(f"야하 {expr}")) == f"{expected}\n"

def test_계산기():
    source = main("쥬르리 푸루", "쥬르리 푸루루", "야하 푸루 이야 푸루루")
    assert run_source(source, "3\n4\n") == "7\n"

def test_입력은_앞뒤공백_음수허용():
    assert run_source(main("쥬르리 푸루", "야하 푸루"), "  -42  \n") == "-42\n"

@pytest.mark.parametrize(
    "source, input_text, line, message",
    [
        (main("야하 푸루루"), "", 2, "아직 값을 넣지 않은 변수: 푸루루"),
        (main("야하 우라우"), "", 2, "0으로 나눌 수 없음"),
        (main("야하 우라 핫 우"), "", 2, "0으로 나눌 수 없음"),
        (main("푸루 흐응 우", "야하 우라푸루"), "", 3, "0으로 나눌 수 없음"),
        (main("쥬르리 푸루"), "", 2, "더 읽을 입력이 없음"),
        (main("쥬르리 푸루"), "abc\n", 2, "정수 입력에 숫자가 아닌 값: abc"),
        (main("쥬르리 푸루"), "3.5\n", 2, "정수 입력에 숫자가 아닌 값: 3.5"),
        (main("쥬르리 푸루"), "우라라\n", 2, "정수 입력에 숫자가 아닌 값: 우라라"),
    ],
)
def test_2단계_실행에러(source, input_text, line, message):
    with pytest.raises(UsagiError) as info:
        run_source(source, input_text)
    assert info.value.line == line
    assert info.value.message == message

# 3단계

# 비교와 NOT

@pytest.mark.parametrize(
    "expr, expected",
    [
        ("우라 우나 우라", 1),             # 1 == 1
        ("우라 우나 우라라", 0),           # 1 == 2
        ("우라라 우-라- 우라", 1),         # 2 > 1
        ("우라 우-라- 우라", 0),           # 1 > 1
        ("우라 -라-우 우라라", 1),         # 1 < 2
        ("우라라 -라-우 우라", 0),         # 2 < 1
        ("우루 -라-우 우", 1),             # -1 < 0
        ("우라 이야 우라 우나 우라라", 1), # (1 + 1) == 2
        ("우라 우나 우라 우나 우라", 1),   # (1 == 1) == 1
        ("우-이- 우", 1),                  # NOT 0
        ("우-이- 우라라라", 0),            # NOT 3 (0이 아니면 참)
        ("우-이- 우라 우나 우라", 0),      # NOT (1 == 1)
        ("우-이- 우-이- 우라라라", 1),     # NOT NOT 3
    ],
)
def test_비교와_NOT(expr, expected):
    assert run_source(main(f"야하 {expr}")) == f"{expected}\n"


def test_그리고는_변수에_담아_곱하기():
    # 푸루 > 0 그리고 푸루 < 3
    lines = [
        "쥬르리 푸루",
        "푸루루 흐응 푸루 우-라- 우",
        "푸루루루 흐응 푸루 -라-우 우라라라",
        "야하 푸루루 푸루루루",
    ]
    assert run_source(main(*lines), "2\n") == "1\n"
    assert run_source(main(*lines), "5\n") == "0\n"


# 조건문

@pytest.mark.parametrize(
    "condition, expected",
    [
        ("우라", "1\n"),    # 참이면 하? 아래
        ("우", "2\n"),      # 거짓이면 하아? 아래
        ("우루", "1\n"),    # 음수도 0이 아니므로 참
    ],
)
def test_조건문_아니면(condition, expected):
    source = main(
        f"하? {condition}",
        "야하 우라",
        "하아?",
        "야하 우라라",
        "야하핫",
    )
    assert run_source(source) == expected


def test_조건문_거짓이고_아니면_없음():
    source = main("하? 우", "야하 우라", "야하핫", "야하 우라라")
    assert run_source(source) == "2\n"


@pytest.mark.parametrize(
    "number, expected",
    [
        ("1", "1\n"),
        ("2", "2\n"),
        ("7", "0\n"),
    ],
)
def test_아니면_만약(number, expected):
    source = main(
        "쥬르리 푸루",
        "하? 푸루 우나 우라",
        "야하 우라",
        "하아?",
        "하? 푸루 우나 우라라",
        "야하 우라라",
        "하아?",
        "야하 우",
        "야하핫",
        "야하핫",
    )
    assert run_source(source, f"{number}\n") == expected


# 반복문

def test_반복문_1부터_5까지():
    source = main(
        "푸루 흐응 우라",
        "푸루야 우-이- 푸루 우-라- 우라라라라라",
        "야하 푸루",
        "푸루 흐응 푸루 이야 우라",
        "야하핫",
    )
    assert run_source(source) == "1\n2\n3\n4\n5\n"


def test_반복문_조건이_처음부터_거짓():
    source = main("푸루야 우", "야하 우라", "야하핫", "야하 우라라")
    assert run_source(source) == "2\n"


def test_반복문_합계():
    # 1 + 2 + … + 10 = 55
    source = main(
        "푸루 흐응 우라",
        "푸루루 흐응 우",
        "푸루야 우-이- 푸루 우-라- 우라라라라라라라라라라",
        "푸루루 흐응 푸루루 이야 푸루",
        "푸루 흐응 푸루 이야 우라",
        "야하핫",
        "야하 푸루루",
    )
    assert run_source(source) == "55\n"


def test_탈출과_건너뛰기():
    # 10보다 작은 홀수
    source = main(
        "푸루 흐응 우",
        "푸루야 우라",
        "푸루 흐응 푸루 이야 우라",
        "하? 푸루 우-라- 우라라라라라라라라라",
        "하아아앗!",
        "야하핫",
        "하? 푸루 핫 우라라 우나 우",
        "으핫!",
        "야하핫",
        "야하 푸루",
        "야하핫",
    )
    assert run_source(source) == "1\n3\n5\n7\n9\n"


def test_탈출은_가장_가까운_반복문만():
    # 안쪽 반복문에서 하아아앗!을 해도 바깥 반복문은 계속된다
    # 줄마다 (푸루 × 10 + 푸루루)를 출력하는데, 푸루루가 2가 되면 안쪽 반복만 끝난다
    source = main(
        "푸루 흐응 우라",
        f"푸루야 우-이- 푸루 우-라- {num(3)}",
        "푸루루 흐응 우라",
        "푸루야 우라",
        f"야핫 푸루 {num(10)} 이야 푸루루",
        f"루루루루루 {num(32)}",                # 공백
        f"하? 푸루루 우나 {num(2)}",
        "하아아앗!",
        "야하핫",
        "푸루루 흐응 푸루루 이야 우라",
        "야하핫",
        f"루루루루루 {num(2)} {num(5)}",        # 줄바꿈
        "푸루 흐응 푸루 이야 우라",
        "야하핫",
    )
    assert run_source(source) == "11 12 \n21 22 \n31 32 \n"


def test_입력이_0일_때까지_더하기():
    source = main(
        "푸루루 흐응 우",
        "쥬르리 푸루",
        "푸루야 푸루",
        "푸루루 흐응 푸루루 이야 푸루",
        "쥬르리 푸루",
        "야하핫",
        "야하 푸루루",
    )
    assert run_source(source, "3\n4\n5\n0\n") == "12\n"


def test_반복문_안의_에러_줄번호():
    # 푸루가 2 → 1 → 0으로 줄어들다가, 0이 된 차례에 5번째 줄에서 0으로 나누기
    source = main(
        "푸루 흐응 우라라",              # 2번째 줄
        "푸루야 우라",                    # 3번째 줄
        "푸루 흐응 푸루 이야 우루",       # 4번째 줄: 푸루 - 1
        "야하 우라푸루",                  # 5번째 줄: 1 / 푸루
        "야하핫",
    )
    with pytest.raises(UsagiError) as info:
        run_source(source)
    assert info.value.line == 5
    assert info.value.message == "0으로 나눌 수 없음"


# 실행 단계 제한

def run_with_limit(source, max_steps):
    out = io.StringIO()
    run(parse(tokenize(source)), out, io.StringIO(), max_steps=max_steps)
    return out.getvalue()


def test_무한반복_단계제한():
    source = "미야아아\n푸루야 우라\n야하핫\n야하핫"
    with pytest.raises(UsagiError) as error:
        run_with_limit(source, 100)
    assert error.value.explain() == "[2번째 줄] 실행 단계 제한(100)을 넘음"


def test_단계제한_딱맞음():
    # 문장 3개 = 3단계
    source = "미야아아\n야하 우라\n야하 우라\n야하 우라\n야하핫"
    assert run_with_limit(source, 3) == "1\n1\n1\n"
    with pytest.raises(UsagiError):
        run_with_limit(source, 2)


def test_단계_세기_반복():
    # 대입 1 + 반복문 1 + (반복 1회 + 대입 1) × 3 = 8단계
    source = (
        "미야아아\n"
        "푸루 흐응 우라라라\n"
        "푸루야 푸루\n"
        "  푸루 흐응 푸루 이야 우루\n"
        "야하핫\n"
        "야하핫"
    )
    assert run_with_limit(source, 8) == ""
    with pytest.raises(UsagiError):
        run_with_limit(source, 7)


# 6단계: 함수

def test_함수_호출과_반환():
    source = (
        "유후후 우라라\n"
        "  야아아앗! 푸루 이야 푸루루\n"
        "야하핫\n"
        "미야아아\n"
        "  야하 유후후 후 우라 후 우라라\n"
        "야하핫"
    )
    assert run_source(source) == "3\n"


def test_인자는_왼쪽부터_계산해_차례로():
    # 1번 인자 - 2번 인자
    source = (
        "유후 우라라\n"
        "  야아아앗! 푸루 이야 우루 푸루루\n"
        "야하핫\n"
        "미야아아\n"
        "  야하 유후 후 우라라라라라라라라라라 후 우라라라\n"
        "야하핫"
    )
    assert run_source(source) == "7\n"


def test_재귀_팩토리얼():
    source = (
        "유후 우라\n"
        "  하? 푸루 -라-우 우라라\n"
        "    야아아앗! 우라\n"
        "  야하핫\n"
        "  야아아앗! 푸루 유후 후 푸루 이야 우루\n"
        "야하핫\n"
        "미야아아\n"
        "  쥬르리 푸루\n"
        "  야하 유후 후 푸루\n"
        "야하핫"
    )
    assert run_source(source, "20\n") == "2432902008176640000\n"


def test_상호_재귀_메인보다_뒤에_정의():
    source = (
        "미야아아\n"
        "  야하 유후 후 우라라라라라라라라라\n"   # 짝수(9)
        "  야하 유후 후 우라라라라라라라라라라\n" # 짝수(10)
        "야하핫\n"
        "유후 우라\n"
        "  하? 푸루 우나 우\n"
        "    야아아앗! 우라\n"
        "  야하핫\n"
        "  야아아앗! 유후후 후 푸루 이야 우루\n"
        "야하핫\n"
        "유후후 우라\n"
        "  하? 푸루 우나 우\n"
        "    야아아앗! 우\n"
        "  야하핫\n"
        "  야아아앗! 유후 후 푸루 이야 우루\n"
        "야하핫"
    )
    assert run_source(source) == "0\n1\n"


def test_반환_없이_끝나면_0():
    source = "유후 우\n  야핫 우라\n야하핫\n미야아아\n  야하 유후\n야하핫"
    assert run_source(source) == "10\n"


def test_값_없는_반환은_0():
    source = "유후 우\n  야아아앗!\n  야하 우라\n야하핫\n미야아아\n  야하 유후\n야하핫"
    assert run_source(source) == "0\n"


def test_호출문은_값을_버림():
    source = "유후 우라\n  야하 푸루\n  야아아앗! 우라라라\n야하핫\n미야아아\n  유후 후 우라라\n야하핫"
    assert run_source(source) == "2\n"


def test_반복문_안에서_반환():
    # 1부터 세다가 푸루(3)를 넘으면 그 수를 돌려줌
    source = (
        "유후 우라\n"
        "  푸루루 흐응 우라\n"
        "  푸루야 우라\n"
        "    하? 푸루루 우-라- 푸루\n"
        "      야아아앗! 푸루루\n"
        "    야하핫\n"
        "    푸루루 흐응 푸루루 이야 우라\n"
        "  야하핫\n"
        "야하핫\n"
        "미야아아\n"
        "  야하 유후 후 우라라라\n"
        "  야하 우라라\n"
        "야하핫"
    )
    assert run_source(source) == "4\n2\n"


def test_메인에서_반환하면_끝남():
    source = "미야아아\n  야하 우라\n  푸루야 우라\n    야아아앗!\n  야하핫\n  야하 우라라\n야하핫"
    assert run_source(source) == "1\n"


def test_함수마다_변수가_따로():
    # 함수 안의 푸루루는 메인의 푸루루와 다르다
    source = (
        "유후 우라\n"
        "  푸루루 흐응 우라라라라라라라라라\n"
        "  야아아앗! 푸루\n"
        "야하핫\n"
        "미야아아\n"
        "  푸루루 흐응 우라라\n"
        "  야하 유후 후 우라\n"
        "  야하 푸루루\n"
        "야하핫"
    )
    assert run_source(source) == "1\n2\n"


def test_함수_안에서_메인_변수를_볼_수_없음():
    source = "유후 우\n  야하 푸루\n야하핫\n미야아아\n  푸루 흐응 우라\n  유후\n야하핫"
    with pytest.raises(UsagiError) as error:
        run_source(source)
    assert error.value.explain() == "[2번째 줄] 아직 값을 넣지 않은 변수: 푸루"


def test_재귀_호출_깊이_제한():
    # 유후(n) = 1 + 유후(n - 1), 유후(0) = 0. 호출이 n + 1겹 쌓인다
    source = (
        "유후 우라\n"
        "  하? 푸루 우나 우\n"
        "    야아아앗! 우\n"
        "  야하핫\n"
        "  야아아앗! 우라 이야 유후 후 푸루 이야 우루\n"
        "야하핫\n"
        "미야아아\n"
        "  쥬르리 푸루\n"
        "  야하 유후 후 푸루\n"
        "야하핫"
    )
    assert run_source(source, "999\n") == "999\n"
    with pytest.raises(UsagiError) as error:
        run_source(source, "1000\n")
    assert error.value.explain() == "[5번째 줄] 함수 호출 깊이 제한(1000)을 넘음"


def test_끝없는_재귀_인자_없음():
    source = "유후 우\n  유후\n야하핫\n미야아아\n  유후\n야하핫"
    with pytest.raises(UsagiError) as error:
        run_source(source)
    assert error.value.explain() == "[2번째 줄] 함수 호출 깊이 제한(1000)을 넘음"


def test_함수_안_문장도_단계로_셈():
    # 메인의 호출문 1 + 함수 안 출력 1 = 2단계
    source = "유후 우\n  야하 우라\n야하핫\n미야아아\n  유후\n야하핫"
    assert run_with_limit(source, 2) == "1\n"
    with pytest.raises(UsagiError):
        run_with_limit(source, 1)


# 7단계: 메모리, 배열, 문자열

def test_블록_칸은_0으로_시작():
    assert run_source(main("푸루 흐응 츠츠우라우라 우라라라", "야하 야푸 푸루 이야 우라라")) == "0\n"

def test_칸에_넣고_읽기():
    source = main(
        "푸루 흐응 츠츠우라우라 우라라라",
        f"야푸 푸루 흐응 {num(7)}",
        "야푸 푸루 이야 우라라 흐응 우라라라",
        "야하 야푸 푸루",
        "야하 야푸 푸루 이야 우라라",
        "야하 우라 이야 야푸 푸루",      # 1 + *푸루
    )
    assert run_source(source) == "7\n3\n8\n"

def test_배열_합계():
    source = main(
        "푸루 흐응 츠츠우라우라 우라라라",
        "야푸 푸루 흐응 우라",
        "야푸 푸루 이야 우라 흐응 우라라",
        "야푸 푸루 이야 우라라 흐응 우라라라",
        "푸루루 흐응 우",
        "푸루루루 흐응 우",
        "푸루야 푸루루루 -라-우 우라라라",
        "  푸루루 흐응 푸루루 이야 야푸 푸루 이야 푸루루루",
        "  푸루루루 흐응 푸루루루 이야 우라",
        "야하핫",
        "야하 푸루루",
        "야다 푸루",
    )
    assert run_source(source) == "6\n"

def test_포인터_옮기기와_비교():
    source = main(
        "푸루 흐응 츠츠우라우라 우라라라",
        "푸루루 흐응 푸루 이야 우라라",
        "푸루루 흐응 푸루루 이야 우루",       # 뒤로 한 칸
        "야하 푸루루 우나 푸루 이야 우라",     # 같은 칸
        "야하 푸루 우나 푸루루",               # 다른 칸
        "야하 푸루 우나 우",                   # 빈 포인터가 아님
        "야하 우-이- 푸루",                    # 포인터는 참
        "야하 츠츠우라우라 우라 우나 츠츠우라우라 우라",  # 다른 블록
    )
    assert run_source(source) == "1\n0\n0\n0\n0\n"

def test_포인터_출력():
    source = main(
        "푸루 흐응 츠츠우라우라 우라라",
        "푸루루 흐응 츠츠우라우라 우라",
        "야하 푸루루 이야 우라",
        "야하 푸루",
    )
    assert run_source(source) == "<블록 2 + 1>\n<블록 1 + 0>\n"

def test_칸에_포인터를_넣기():
    # 2차원: 칸에 다른 블록의 포인터
    source = main(
        "푸루 흐응 츠츠우라우라 우라라",
        "야푸 푸루 이야 우라 흐응 츠츠우라우라 우라라",
        "푸루루 흐응 야푸 푸루 이야 우라",
        f"야푸 푸루루 이야 우라 흐응 {num(5)}",
        "야하 야푸 푸루루 이야 우라",                 # *(*(푸루 + 1) + 1)
        "야푸 푸루 흐응 푸루",                        # 첫 칸에 자기 자신
        "야하 야푸 야푸 푸루 우나 푸루",              # **푸루 == 푸루
    )
    assert run_source(source) == "5\n1\n"

def test_야푸_안의_야푸가_뒤를_모두_가져감():
    # 야푸 야푸 푸루 이야 우라 = *(*(푸루 + 1)), *(*푸루 + 1)이 아님
    source = main(
        "푸루 흐응 츠츠우라우라 우라라",
        "푸루루 흐응 츠츠우라우라 우라",
        f"야푸 푸루루 흐응 {num(7)}",
        "야푸 푸루 이야 우라 흐응 푸루루",
        "야하 야푸 야푸 푸루 이야 우라",
    )
    assert run_source(source) == "7\n"

def test_함수에_포인터를_넘겨_바꾸기():
    source = (
        "유후 우라\n"
        "  야푸 푸루 흐응 우라라라라라라라라라\n"
        "야하핫\n"
        "미야아아\n"
        "  푸루 흐응 츠츠우라우라 우라\n"
        "  유후 후 푸루\n"
        "  야하 야푸 푸루\n"
        "야하핫"
    )
    assert run_source(source) == "9\n"

def test_빈_포인터_해제는_아무것도_안함():
    assert run_source(main("야다 우", "야하 우라")) == "1\n"

def test_아주_큰_블록():
    # 칸은 값을 넣을 때만 메모리를 쓰므로 큰 블록도 바로 만들 수 있다
    source = main(
        "푸루 흐응 츠츠우라우라 우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 "
        "우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 "
        "우라라라라라라라라라라 우라라라라라라라라라라",
        "야푸 푸루 이야 우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 "
        "우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 "
        "우라라라라라라라라라라 우라라라라라라라라라라 이야 우루 흐응 우라",
        "야하 야푸 푸루 이야 우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 "
        "우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 우라라라라라라라라라라 "
        "우라라라라라라라라라라 우라라라라라라라라라라 이야 우루",
    )
    assert run_source(source) == "1\n"

def test_문자열_입력과_출력():
    source = main(
        "우아 푸루",
        "야하야하야하 푸루",
        "푸루루 흐응 우",
        "푸루야 야푸 푸루 이야 푸루루",
        "  푸루루 흐응 푸루루 이야 우라",
        "야하핫",
        "야하 푸루루",
    )
    assert run_source(source, " 우사기 Hi \n") == " 우사기 Hi 8\n"  # 앞뒤 공백도 글자

def test_문자열_입력이_끝나면_빈_포인터():
    source = main("우아 푸루", "우아 푸루루", "야하 푸루루 우나 우")
    assert run_source(source, "한 줄\n") == "1\n"

def test_줄바꿈_없는_마지막_줄과_CRLF():
    source = main("우아 푸루", "우아 푸루루", "야하야하야하 푸루", "야하야하야하 푸루루")
    assert run_source(source, "가\r\n나") == "가나"

def test_만든_문자열_출력():
    # 하나만 넣고 끝의 0은 처음부터 0
    source = main(
        "푸루 흐응 츠츠우라우라 우라라라",
        f"야푸 푸루 흐응 {num(8)} {num(9)}",                 # H = 72
        f"야푸 푸루 이야 우라 흐응 {num(3)} {num(5)} {num(7)}",  # i = 105
        "야하야하야하 푸루",
    )
    assert run_source(source) == "Hi"

@pytest.mark.parametrize(
    "lines, message",
    [
        (["야하 츠츠우라우라 우"], "블록의 칸 수는 1 이상의 정수여야 함"),
        (["야하 츠츠우라우라 우루"], "블록의 칸 수는 1 이상의 정수여야 함"),
        (["야하 츠츠우라우라 츠츠우라우라 우라"], "블록의 칸 수는 1 이상의 정수여야 함"),
        (["야하 야푸 우"], "빈 포인터(우)를 따라감"),
        (["야하 야푸 우라라라라라"], "포인터가 아닌 값을 따라감: 5"),
        (["야푸 우라 흐응 우라"], "포인터가 아닌 값을 따라감: 1"),
        (["야하야하야하 우"], "빈 포인터(우)를 따라감"),
        (["푸루 흐응 츠츠우라우라 우라라라", "야하 야푸 푸루 이야 우라라라"], "3칸짜리 블록의 4번째 칸에 접근함"),
        (["푸루 흐응 츠츠우라우라 우라라라", "야하 야푸 푸루 이야 우루"], "3칸짜리 블록의 0번째 칸에 접근함"),
        (["푸루 흐응 츠츠우라우라 우라", "야다 푸루", "야하 야푸 푸루"], "이미 해제한 블록에 접근함"),
        (["푸루 흐응 츠츠우라우라 우라", "야다 푸루", "야푸 푸루 흐응 우라"], "이미 해제한 블록에 접근함"),
        (["푸루 흐응 츠츠우라우라 우라", "야다 푸루", "야다 푸루"], "이미 해제한 블록을 또 해제함"),
        (["푸루 흐응 츠츠우라우라 우라라", "야다 푸루 이야 우라"], "블록의 첫 칸이 아닌 곳을 해제함"),
        (["야다 우라라라라라"], "포인터가 아닌 값을 해제함: 5"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 푸루 우라라"], "포인터는 곱하거나 나눌 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 우루 푸루"], "포인터는 곱하거나 나눌 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 푸루우라"], "포인터는 곱하거나 나눌 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 푸루 핫 우라라"], "포인터는 곱하거나 나눌 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 푸루 이야 푸루"], "포인터끼리 더할 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 푸루 우-라- 우"], "포인터는 크기를 비교할 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야하 우 -라-우 푸루"], "포인터는 크기를 비교할 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "루루루루루 푸루"], "포인터는 글자로 출력할 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라라", "야푸 푸루 흐응 푸루", "야하야하야하 푸루"], "포인터는 글자로 출력할 수 없음"),
        (["푸루 흐응 츠츠우라우라 우라", "야푸 푸루 흐응 우라", "야하야하야하 푸루"], "1칸짜리 블록의 2번째 칸에 접근함"),
    ],
)
def test_7단계_실행에러(lines, message):
    with pytest.raises(UsagiError) as info:
        run_source(main(*lines))
    assert info.value.line == len(lines) + 1
    assert info.value.message == message


# 8단계: 변수의 주소

SWAP = (
    "유후 우라라\n"
    "  푸루루루 흐응 야푸 푸루\n"
    "  야푸 푸루 흐응 야푸 푸루루\n"
    "  야푸 푸루루 흐응 푸루루루\n"
    "야하핫\n"
)

def test_포인터로_두_변수_바꾸기():
    source = SWAP + main("푸루 흐응 우라", "푸루루 흐응 우라라", "유후 후 이- 푸루 후 이- 푸루루", "야하 푸루", "야하 푸루루")
    assert run_source(source) == "2\n1\n"

def test_변수_포인터로_읽고_쓰기():
    source = main(
        "푸루 흐응 우라라라",
        "푸루루 흐응 이- 푸루",
        "야푸 푸루루 흐응 우라라 야푸 푸루루",     # 푸루 = 2 × 푸루 (야푸를 뒤에)
        "야하 푸루",
    )
    assert run_source(source) == "6\n"

def test_변수_블록의_다음_칸은_다음_변수():
    source = main(
        f"푸루루루 흐응 {num(7)}",
        "푸루 흐응 이- 푸루 이야 우라라",          # 푸루루루를 가리킴
        "야하 야푸 푸루",
        "야푸 푸루 이야 우루 흐응 우라",           # 푸루루 = 1
        "야하 푸루루",
    )
    assert run_source(source) == "7\n1\n"

def test_변수_포인터_비교와_출력():
    source = (
        "유후 우라\n"
        "  야하 이- 푸루루\n"
        "야하핫\n"
    ) + main(
        "푸루 흐응 이- 푸루루",
        "야하 푸루 우나 이- 푸루루",
        "야하 푸루 우나 이- 푸루",
        "야하 푸루",
        "유후 후 우",
    )
    assert run_source(source) == "1\n0\n<미야아아의 2번 변수>\n<유후의 2번 변수>\n"

def test_재귀에서_바깥_호출의_변수에_더하기():
    # 1번 함수(n, 합계 주소): 합계에 n, n-1, …, 1을 더한다
    source = (
        "유후 우라라\n"
        "  하? 푸루 우나 우\n"
        "    야아아앗!\n"
        "  야하핫\n"
        "  야푸 푸루루 흐응 푸루 이야 야푸 푸루루\n"
        "  유후 후 푸루 이야 우루 후 푸루루\n"
        "야하핫\n"
    ) + main("푸루 흐응 우", f"유후 후 {num(10)} 후 이- 푸루", "야하 푸루")
    assert run_source(source) == "55\n"

def test_함수_안에서_만든_블록은_함수가_끝나도_남음():
    source = (
        "유후 우\n"
        "  푸루 흐응 츠츠우라우라 우라\n"
        f"  야푸 푸루 흐응 {num(4)}\n"
        "  야아아앗! 푸루\n"
        "야하핫\n"
    ) + main("야하 야푸 유후")
    assert run_source(source) == "4\n"

DANGLING = (
    "유후 우\n"
    "  푸루 흐응 우라\n"
    "  야아아앗! 이- 푸루\n"
    "야하핫\n"
)

@pytest.mark.parametrize(
    "source, line, message",
    [
        (DANGLING + main("야하 야푸 유후"), 6, "이미 끝난 함수의 변수에 접근함"),
        (DANGLING + main("푸루 흐응 유후", "야푸 푸루 흐응 우"), 7, "이미 끝난 함수의 변수에 접근함"),
        (main("푸루 흐응 우라", "야하 야푸 이- 푸루 이야 우루"), 3, "푸루보다 앞의 변수에 접근함"),
        (main("야하 야푸 이- 푸루루"), 2, "아직 값을 넣지 않은 변수: 푸루루"),
        (main("야다 이- 푸루"), 2, "츠츠우라우라로 만든 블록이 아님"),
        (main("푸루 흐응 우", "야하 이- 푸루 우라라"), 3, "포인터는 곱하거나 나눌 수 없음"),
    ],
)
def test_8단계_실행에러(source, line, message):
    with pytest.raises(UsagiError) as info:
        run_source(source)
    assert info.value.line == line
    assert info.value.message == message


# 9단계: 디버그 모드 (--trace)

def test_trace():
    source = (
        "미야아아\n"
        "푸루 흐응 우라라\n"
        "야하 유후 후 푸루\n"
        "야하핫\n"
        "유후 우라\n"
        "  야아아앗! 푸루 푸루\n"
        "야하핫\n"
    )
    out, trace = io.StringIO(), io.StringIO()
    run(parse(tokenize(source)), out, io.StringIO(), trace=trace)
    assert out.getvalue() == "4\n"  # 프로그램 출력은 그대로
    assert trace.getvalue() == (
        "[2번째 줄] 미야아아:\n"
        "[3번째 줄] 미야아아: 푸루=2\n"
        "[6번째 줄] 유후: 푸루=2\n"
    )
