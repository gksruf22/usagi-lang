# parser test

import pytest

from usagi.errors import UsagiError
from usagi.lexer import tokenize
from usagi.nodes import (
    Add,
    Address,
    Alloc,
    Assign,
    Break,
    Call,
    Continue,
    Deref,
    Divide,
    Equal,
    Free,
    Function,
    Greater,
    If,
    InputInt,
    InputStr,
    Less,
    Modulo,
    Multiply,
    Not,
    Number,
    Print,
    PrintChar,
    PrintNoNewline,
    PrintStr,
    Program,
    Return,
    SetCell,
    Variable,
    While,
)
from usagi.parser import parse

def parse_source(source):
    return parse(tokenize(source))


# 정상

def test_빈메인블록():
    program = parse_source("미야아아\n야하핫")
    assert isinstance(program, Program)
    assert program.main == Function("main", 0, [], 1)

def test_출력문():
    program = parse_source("미야아아\n야하 우라\n야핫 우라라\n루루루루루 우라라라\n야하핫")
    body = program.main.body
    assert body == [
        Print(Number(1, 2), 2),
        PrintNoNewline(Number(2, 3), 3),
        PrintChar(Number(3, 4), 4),
    ]

def test_곱하기_묶기():
    program = parse_source("미야아아\n야하 우라라 우라라라 우라라라라\n야하핫")
    expr = program.main.body[0].expr
    assert expr == Multiply(Multiply(Number(2, 2), Number(3, 2), 2), Number(4, 2), 2) 

def test_메인앞뒤_주석_빈줄():
    source = "푸루야우라우라 시작\n\n미야아아\n야하 우\n야하핫\n\n푸루야우라우라 끝"
    program = parse_source(source)
    assert program.main.body == [Print(Number(0, 4), 4)]


# 에러
@pytest.mark.parametrize(
    "source, line, message",
    [
        ("", None, "메인 블록(미야아아)이 없음"),
        ("야하 우라", None, "메인 블록(미야아아)이 없음"),
        ("야하 우라\n미야아아\n야하핫", 1, "메인 블록 밖에 문장이 있음"),
        ("미야아아\n야하핫\n야하 우라", 3, "메인 블록 밖에 문장이 있음"),
        ("미야아아\n야하핫\n미야아아\n야하핫", 3, "메인 블록이 두 개 있음"),
        ("미야아아\n야하 우라", 1, "블록 끝(야하핫)이 없음"),
        ("미야아아 야하\n야하핫", 1, "메인 시작(미야아아) 뒤에 다른 단어가 있음"),
        ("미야아아\n야하핫 우라", 2, "블록 끝(야하핫) 뒤에 다른 단어가 있음"),
        ("미야아아\n야하\n야하핫", 2, "출력할 값이 없음"),
        ("미야아아\n우라\n야하핫", 2, "문장을 시작할 수 없는 단어"),
        ("미야아아\n야하 우라 야하 우라\n야하핫", 2, "한 줄에 문장은 하나만 쓸 수 있음"),
    ],
)
def test_문법에러(source, line, message):
    with pytest.raises(UsagiError) as info:
        parse_source(source)
    assert info.value.line == line
    assert info.value.message == message


# 2단계

def first_expr(code):
    return parse_source(f"미야아아\n야하 {code}\n야하핫").main.body[0].expr
 
 
def test_대입문():
    body = parse_source("미야아아\n푸루 흐응 우라라\n야하핫").main.body
    assert body == [Assign(1, Number(2, 2), 2)]
 
 
def test_입력문():
    body = parse_source("미야아아\n쥬르리 푸루루\n야하핫").main.body
    assert body == [InputInt(2, 2)]
 
 
def test_변수_읽기():
    assert first_expr("푸루루") == Variable(2, 2)
 
 
def test_곱하기_먼저():
    assert first_expr("우라 이야 우라라 우라라라") == Add(
        Number(1, 2), Multiply(Number(2, 2), Number(3, 2), 2), 2
    )
 
 
def test_더하기는_왼쪽부터():
    assert first_expr("우라 이야 우라라 이야 우라라라") == Add(
        Add(Number(1, 2), Number(2, 2), 2), Number(3, 2), 2
    )
 
 
def test_곱하기_나누기_왼쪽부터():
    assert first_expr("우라라라 우라라라라라우라라 이야 우라") == Add(
        Divide(Multiply(Number(3, 2), Number(5, 2), 2), Number(2, 2), 2),
        Number(1, 2),
        2,
    )
 
 
def test_나머지():
    assert first_expr("우라라라라라라라 핫 우라라라") == Modulo(Number(7, 2), Number(3, 2), 2)
 
 
def test_빼기_음수_곱하고더하기():
    assert first_expr("우라라라라라 이야 우루 우라라") == Add(
        Number(5, 2), Multiply(Number(-1, 2), Number(2, 2), 2), 2
    )
 
 
@pytest.mark.parametrize(
    "source, line, message",
    [
        ("미야아아\n푸루 흐응\n야하핫", 2, "넣을 값이 없음"),
        ("미야아아\n푸루우라 흐응 우라\n야하핫", 2, "값을 넣을 곳은 변수 하나여야 함"),
        ("미야아아\n푸루\n야하핫", 2, "문장을 시작할 수 없는 단어"),
        ("미야아아\n푸루 우라\n야하핫", 2, "문장을 시작할 수 없는 단어"),
        ("미야아아\n쥬르리\n야하핫", 2, "입력을 넣을 곳은 변수 하나여야 함"),
        ("미야아아\n쥬르리 우라\n야하핫", 2, "입력을 넣을 곳은 변수 하나여야 함"),
        ("미야아아\n쥬르리 푸루우라\n야하핫", 2, "입력을 넣을 곳은 변수 하나여야 함"),
        ("미야아아\n쥬르리 푸루 푸루루\n야하핫", 2, "한 줄에 문장은 하나만 쓸 수 있음"),
        ("미야아아\n야하 우라 이야\n야하핫", 2, "계산할 값이 없음"),
        ("미야아아\n야하 우라 핫\n야하핫", 2, "계산할 값이 없음"),
        ("미야아아\n야하 이야 우라\n야하핫", 2, "출력할 값이 없음"),
        ("미야아아\n야하 우라 이야 핫 우라\n야하핫", 2, "계산할 값이 없음"),
        ("미야아아\n흐응 우라\n야하핫", 2, "문장을 시작할 수 없는 단어"),
    ],
)
def test_2단계_문법에러(source, line, message):
    with pytest.raises(UsagiError) as info:
        parse_source(source)
    assert info.value.line == line
    assert info.value.message == message

# 3단계

def main_body(*lines):
    return parse_source("미야아아\n" + "\n".join(lines) + "\n야하핫").main.body


# 비교와 NOT

@pytest.mark.parametrize(
    "word, node_class",
    [
        ("우나", Equal),
        ("우-라-", Greater),
        ("-라-우", Less),
    ],
)
def test_비교(word, node_class):
    assert first_expr(f"우라 {word} 우라라") == node_class(Number(1, 2), Number(2, 2), 2)


def test_비교는_더하기보다_나중():
    # 우라 이야 우라 우나 우라라 = (1 + 1) == 2
    assert first_expr("우라 이야 우라 우나 우라라") == Equal(
        Add(Number(1, 2), Number(1, 2), 2), Number(2, 2), 2
    )


def test_비교는_곱하기보다_나중():
    # 푸루 우-라- 우 푸루 = 푸루 > (0 × 푸루)
    assert first_expr("푸루 우-라- 우 푸루") == Greater(
        Variable(1, 2), Multiply(Number(0, 2), Variable(1, 2), 2), 2
    )


def test_비교_이어쓰면_왼쪽부터():
    # 우라 우나 우라 우나 우라 = (1 == 1) == 1
    assert first_expr("우라 우나 우라 우나 우라") == Equal(
        Equal(Number(1, 2), Number(1, 2), 2), Number(1, 2), 2
    )


def test_NOT은_가장_나중():
    # 우-이- 우라 우나 우라 = NOT (1 == 1)
    assert first_expr("우-이- 우라 우나 우라") == Not(
        Equal(Number(1, 2), Number(1, 2), 2), 2
    )


def test_NOT_두번():
    assert first_expr("우-이- 우-이- 우라") == Not(Not(Number(1, 2), 2), 2)


def test_비교_결과를_대입():
    assert main_body("푸루 흐응 우라 -라-우 우라라") == [
        Assign(1, Less(Number(1, 2), Number(2, 2), 2), 2)
    ]


# 조건문

def test_조건문():
    body = main_body(
        "하? 푸루 우나 우",
        "야하 우라",
        "야하핫",
    )
    assert body == [
        If(Equal(Variable(1, 2), Number(0, 2), 2), [Print(Number(1, 3), 3)], [], 2)
    ]


def test_조건문_아니면():
    body = main_body(
        "하? 푸루",
        "야하 우라",
        "하아?",
        "야하 우라라",
        "야핫 우라라라",
        "야하핫",
    )
    assert body == [
        If(
            Variable(1, 2),
            [Print(Number(1, 3), 3)],
            [Print(Number(2, 5), 5), PrintNoNewline(Number(3, 6), 6)],
            2,
        )
    ]


def test_빈_조건문():
    assert main_body("하? 우라", "하아?", "야하핫") == [If(Number(1, 2), [], [], 2)]


def test_조건문_뒤에_문장():
    body = main_body("하? 우라", "야하핫", "야하 우라라")
    assert body == [If(Number(1, 2), [], [], 2), Print(Number(2, 4), 4)]


def test_아니면_만약은_겹쳐쓰기():
    body = main_body(
        "하? 푸루 우나 우라",
        "야하 우라",
        "하아?",
        "하? 푸루 우나 우라라",
        "야하 우라라",
        "야하핫",
        "야하핫",
    )
    inner = If(Equal(Variable(1, 5), Number(2, 5), 5), [Print(Number(2, 6), 6)], [], 5)
    assert body == [
        If(Equal(Variable(1, 2), Number(1, 2), 2), [Print(Number(1, 3), 3)], [inner], 2)
    ]


# 반복문

def test_반복문():
    body = main_body(
        "푸루야 우-이- 푸루 우-라- 우라라라",
        "야하 푸루",
        "푸루 흐응 푸루 이야 우라",
        "야하핫",
    )
    condition = Not(Greater(Variable(1, 2), Number(3, 2), 2), 2)
    assert body == [
        While(
            condition,
            [
                Print(Variable(1, 3), 3),
                Assign(1, Add(Variable(1, 4), Number(1, 4), 4), 4),
            ],
            2,
        )
    ]


def test_탈출_건너뛰기():
    body = main_body("푸루야 우라", "하아아앗!", "으핫!", "야하핫")
    assert body == [While(Number(1, 2), [Break(3), Continue(4)], 2)]


def test_반복문_안_조건문_안의_탈출():
    body = main_body("푸루야 우라", "하? 우라", "하아아앗!", "야하핫", "야하핫")
    assert body == [While(Number(1, 2), [If(Number(1, 3), [Break(4)], [], 3)], 2)]


def test_반복문_겹치기():
    body = main_body("푸루야 우라", "푸루야 우라", "으핫!", "야하핫", "하아아앗!", "야하핫")
    assert body == [
        While(Number(1, 2), [While(Number(1, 3), [Continue(4)], 3), Break(6)], 2)
    ]


# 3단계 에러

@pytest.mark.parametrize(
    "lines, line, message",
    [
        # 조건이 없음
        (["하?", "야하핫"], 2, "조건이 없음"),
        (["푸루야", "야하핫"], 2, "조건이 없음"),
        # 비교·NOT 뒤에 값이 없음
        (["야하 우라 우나"], 2, "비교할 값이 없음"),
        (["야하 우라 -라-우 이야 우라"], 2, "비교할 값이 없음"),
        (["야하 우-이-"], 2, "비교할 값이 없음"),
        (["하? 우-이-", "야하핫"], 2, "비교할 값이 없음"),
        # 하아?
        (["하아?"], 2, "하?(조건문) 없이 하아?를 사용함"),
        (["하? 우라", "하아?", "하아?", "야하핫"], 4, "하?(조건문) 없이 하아?를 사용함"),
        (["푸루야 우라", "하아?", "야하핫"], 3, "하?(조건문) 없이 하아?를 사용함"),
        (["하? 우라", "하아? 우라", "야하핫"], 3, "하아? 뒤에 다른 단어가 있음"),
        # 탈출·건너뛰기 위치
        (["하아아앗!"], 2, "반복문 밖에서 하아아앗!을 사용함"),
        (["으핫!"], 2, "반복문 밖에서 으핫!을 사용함"),
        (["하? 우라", "하아아앗!", "야하핫"], 3, "반복문 밖에서 하아아앗!을 사용함"),
        (["푸루야 우라", "야하핫", "으핫!"], 4, "반복문 밖에서 으핫!을 사용함"),
        # 한 줄에 여러 개
        (["하? 우라 야하 우라", "야하핫"], 2, "한 줄에 문장은 하나만 쓸 수 있음"),
        (["푸루야 우라", "하아아앗! 우라", "야하핫"], 3, "한 줄에 문장은 하나만 쓸 수 있음"),
    ],
)
def test_3단계_문법에러(lines, line, message):
    source = "미야아아\n" + "\n".join(lines) + "\n야하핫"
    with pytest.raises(UsagiError) as info:
        parse_source(source)
    assert info.value.line == line
    assert info.value.message == message


def test_안쪽_블록_끝이_없으면_그_블록_줄():
    # 마지막까지 야하핫이 하나도 없으면, 가장 안쪽 블록(하?)의 줄을 알려준다
    with pytest.raises(UsagiError) as info:
        parse_source("미야아아\n하? 우라\n야하 우라")
    assert info.value.line == 2
    assert info.value.message == "블록 끝(야하핫)이 없음"


def test_야하핫이_하나_모자라면_메인_줄():
    # 조건문의 야하핫을 빠뜨리면 메인의 야하핫이 조건문을 닫는다.
    # 들여쓰기가 없으면 빠진 곳을 알 수 없어 메인의 줄(1)을 알려준다.
    with pytest.raises(UsagiError) as info:
        parse_source("미야아아\n하? 우라\n야하 우라\n야하핫")
    assert info.value.line == 1
    assert info.value.message == "블록 끝(야하핫)이 없음"



# 9단계: 블록 끝 에러 위치 (들여쓰기 참고)
@pytest.mark.parametrize(
    "source, line",
    [
        # 조건문의 야하핫을 빠뜨림: 덜 들여쓴 메인의 야하핫이 하?를 닫는다
        ("미야아아\n  하? 우라\n    야하 우라\n야하핫", 2),
        # 반복문 안 조건문: 가장 먼저 잘못 닫힌 하?
        ("미야아아\n  푸루야 우라\n    하? 우라\n      야하 우라\n  야하핫\n야하핫", 3),
        # 앞의 블록은 제대로 닫혔고, 뒤의 푸루야가 빠뜨림
        ("미야아아\n  하? 우라\n  야하핫\n  푸루야 우\n    야하 우라\n야하핫", 4),
        # 하아?가 있는 조건문
        ("미야아아\n  하? 우라\n  하아?\n    야하 우라\n야하핫", 2),
        # 탭 들여쓰기
        ("미야아아\n\t하? 우라\n\t\t야하 우라\n야하핫", 2),
        # 함수 안에서 빠뜨리고 다음에 메인 블록이 나옴
        ("유후 우\n  하? 우라\n    야하 우라\n야하핫\n미야아아\n야하핫", 2),
        # 들여쓰기는 맞지만 야하핫이 아예 모자람: 닫히지 않은 메인 블록
        ("미야아아\n  하? 우라\n    야하 우라\n  야하핫", 1),
    ],
)
def test_블록_끝_에러_위치_들여쓰기(source, line):
    with pytest.raises(UsagiError) as info:
        parse_source(source)
    assert info.value.line == line
    assert info.value.message == "블록 끝(야하핫)이 없음"


# 6단계: 함수

def test_함수_정의():
    source = "유후후 우라라\n야아아앗! 푸루 이야 푸루루\n야하핫\n미야아아\n야하핫"
    program = parse_source(source)
    assert program.functions == {
        2: Function("유후후", 2, [Return(Add(Variable(1, 2), Variable(2, 2), 2), 2)], 1),
    }
    assert program.main == Function("main", 0, [], 4)


def test_함수는_메인_앞뒤_어디든():
    source = "유후 우\n야하핫\n미야아아\n유후\n유후후\n야하핫\n유후후 우\n야하핫"
    program = parse_source(source)
    assert sorted(program.functions) == [1, 2]
    assert program.main.body == [Call(1, [], 4), Call(2, [], 5)]


def test_호출_인자():
    source = "유후후 우라라\n야하핫\n미야아아\n야하 유후후 후 우라 후 우라라 우라라라\n야하핫"
    expr = parse_source(source).main.body[0].expr
    assert expr == Call(2, [Number(1, 4), Multiply(Number(2, 4), Number(3, 4), 4)], 4)


def test_마지막_인자는_줄_끝까지():
    # 푸루 × 유후(푸루 + (-1))
    source = "유후 우라\n야하핫\n미야아아\n푸루 흐응 우라\n야하 푸루 유후 후 푸루 이야 우루\n야하핫"
    expr = parse_source(source).main.body[1].expr
    assert expr == Multiply(
        Variable(1, 5),
        Call(1, [Add(Variable(1, 5), Number(-1, 5), 5)], 5),
        5,
    )


def test_안쪽_호출이_뒤의_후를_모두_가져감():
    # 유후(유후후(1, 2))
    source = "유후 우라\n야하핫\n유후후 우라라\n야하핫\n미야아아\n야하 유후 후 유후후 후 우라 후 우라라\n야하핫"
    expr = parse_source(source).main.body[0].expr
    assert expr == Call(1, [Call(2, [Number(1, 6), Number(2, 6)], 6)], 6)


def test_인자_없는_함수_뒤는_곱하기():
    source = "유후 우\n야하핫\n미야아아\n야하 유후 우라라\n야하핫"
    expr = parse_source(source).main.body[0].expr
    assert expr == Multiply(Call(1, [], 4), Number(2, 4), 4)


def test_반환_값_없음():
    source = "미야아아\n야아아앗!\n야하핫"
    assert parse_source(source).main.body == [Return(None, 2)]


def test_함수_안_반복문의_탈출():
    source = "유후 우\n푸루야 우라\n하아아앗!\n야하핫\n야하핫\n미야아아\n야하핫"
    body = parse_source(source).functions[1].body
    assert body == [While(Number(1, 2), [Break(3)], 2)]


# 6단계 에러

@pytest.mark.parametrize(
    "source, line, message",
    [
        # 매개변수 개수
        ("유후\n야하핫\n미야아아\n야하핫", 1, "매개변수 개수는 0 이상의 정수 하나여야 함"),
        ("유후 우루\n야하핫\n미야아아\n야하핫", 1, "매개변수 개수는 0 이상의 정수 하나여야 함"),
        ("유후 푸루\n야하핫\n미야아아\n야하핫", 1, "매개변수 개수는 0 이상의 정수 하나여야 함"),
        ("유후 우라 우라\n야하핫\n미야아아\n야하핫", 1, "매개변수 개수는 0 이상의 정수 하나여야 함"),
        ("유후 우라우라\n야하핫\n미야아아\n야하핫", 1, "매개변수 개수는 0 이상의 정수 하나여야 함"),
        # 정의 위치와 중복
        ("유후 우\n야하핫\n미야아아\n야하핫\n유후 우라\n야하핫", 5, "같은 번호의 함수가 두 개 있음: 유후"),
        ("미야아아\n유후 우\n야하핫\n야하핫", 2, "함수 정의는 메인 블록 밖에 써야 함"),
        ("유후 우\n유후후 우\n야하핫\n야하핫\n미야아아\n야하핫", 2, "함수 정의는 메인 블록 밖에 써야 함"),
        ("유후 우\n야하 우라\n미야아아\n야하핫", 1, "블록 끝(야하핫)이 없음"),
        # 호출
        ("미야아아\n야하 유후후\n야하핫", 2, "정의하지 않은 함수: 유후후"),
        ("유후 우\n야하핫\n미야아아\n유후후 후 우라\n야하핫", 4, "정의하지 않은 함수: 유후후"),
        ("유후후 우라라\n야하핫\n미야아아\n야하 유후후 후 우라\n야하핫", 4, "유후후의 매개변수는 2개인데 1개를 넘김"),
        ("유후 우\n야하핫\n미야아아\n유후 후 우라\n야하핫", 4, "유후의 매개변수는 0개인데 1개를 넘김"),
        ("유후 우라\n야하핫\n미야아아\n야하 유후 우라\n야하핫", 4, "유후의 매개변수는 1개인데 0개를 넘김"),
        ("유후 우라\n야하핫\n미야아아\n야하 유후 후\n야하핫", 4, "넘길 값이 없음"),
        ("유후 우라\n야하핫\n미야아아\n야하 유후 후 이야 우라\n야하핫", 4, "넘길 값이 없음"),
        ("미야아아\n야하 우라 후 우라\n야하핫", 2, "함수 호출 밖에서 후를 사용함"),
        ("미야아아\n하? 우라 후 우라\n야하핫", 2, "함수 호출 밖에서 후를 사용함"),
        ("미야아아\n후 우라\n야하핫", 2, "문장을 시작할 수 없는 단어"),
        # 반환
        ("미야아아\n야아아앗! 이야 우라\n야하핫", 2, "돌려줄 값이 없음"),
        ("미야아아\n야아아앗! 우라 야하 우라\n야하핫", 2, "한 줄에 문장은 하나만 쓸 수 있음"),
        # 함수 밖의 반복문
        ("유후 우\n하아아앗!\n야하핫\n미야아아\n야하핫", 2, "반복문 밖에서 하아아앗!을 사용함"),
    ],
)
def test_6단계_문법에러(source, line, message):
    with pytest.raises(UsagiError) as info:
        parse_source(source)
    assert info.value.line == line
    assert info.value.message == message


# 7단계: 메모리, 배열, 문자열

def body_of(*lines):
    return parse_source("미야아아\n" + "\n".join(lines) + "\n야하핫").main.body

def test_블록_만들기는_덧셈식_전체():
    [statement] = body_of("푸루 흐응 츠츠우라우라 우라라 우라라라 이야 우라")
    assert statement == Assign(
        1, Alloc(Add(Multiply(Number(2, 2), Number(3, 2), 2), Number(1, 2), 2), 2), 2
    )

def test_야푸는_비교_앞까지():
    [statement] = body_of("야하 야푸 푸루 이야 푸루루 우나 우")
    address = Add(Variable(1, 2), Variable(2, 2), 2)
    assert statement == Print(Equal(Deref(address, 2), Number(0, 2), 2), 2)

def test_야푸를_뒤에_쓰면_더한_값():
    [statement] = body_of("야하 우라 이야 야푸 푸루")
    assert statement == Print(Add(Number(1, 2), Deref(Variable(1, 2), 2), 2), 2)

def test_곱하기_뒤의_야푸():
    [statement] = body_of("야하 우라라 야푸 푸루")
    assert statement == Print(Multiply(Number(2, 2), Deref(Variable(1, 2), 2), 2), 2)

def test_칸에_넣기():
    [statement] = body_of("야푸 푸루 이야 우라 흐응 야푸 푸루루")
    assert statement == SetCell(
        Add(Variable(1, 2), Number(1, 2), 2), Deref(Variable(2, 2), 2), 2
    )

def test_해제_문자열_입출력():
    assert body_of("야다 푸루", "우아 푸루루", "야하야하야하 푸루루") == [
        Free(Variable(1, 2), 2),
        InputStr(2, 3),
        PrintStr(Variable(2, 4), 4),
    ]

@pytest.mark.parametrize(
    "line_text, message",
    [
        ("푸루 흐응 츠츠우라우라", "만들 칸 수가 없음"),
        ("야하 야푸", "따라갈 주소가 없음"),
        ("야푸", "따라갈 주소가 없음"),
        ("야다", "해제할 주소가 없음"),
        ("우아", "입력을 넣을 곳은 변수 하나여야 함"),
        ("우아 푸루우라", "입력을 넣을 곳은 변수 하나여야 함"),
        ("야하야하야하", "출력할 값이 없음"),
        ("야푸 푸루", "문장을 시작할 수 없는 단어"),
        ("야푸 푸루 우나 우 흐응 우라", "문장을 시작할 수 없는 단어"),
        ("야푸 푸루 흐응", "넣을 값이 없음"),
    ],
)
def test_7단계_문법에러(line_text, message):
    with pytest.raises(UsagiError) as info:
        body_of(line_text)
    assert info.value.line == 2
    assert info.value.message == message


# 8단계: 변수의 주소

def test_주소는_변수_하나():
    [statement] = body_of("푸루루 흐응 이- 푸루 이야 우라")
    assert statement == Assign(2, Add(Address(1, 2), Number(1, 2), 2), 2)

def test_주소를_인자로_넘기기():
    program = parse_source("유후 우라라\n야하핫\n미야아아\n유후 후 이- 푸루 후 이- 푸루루\n야하핫")
    assert program.main.body == [Call(1, [Address(1, 4), Address(2, 4)], 4)]

def test_야푸_이_는_변수_그대로():
    [statement] = body_of("야하 야푸 이- 푸루")
    assert statement == Print(Deref(Address(1, 2), 2), 2)

@pytest.mark.parametrize(
    "line_text",
    [
        "야하 이-",
        "야하 이- 우라",
        "야하 이- 이- 푸루",
        "야하 이- 푸루우라",
        "야하 이- 유후",
    ],
)
def test_8단계_문법에러(line_text):
    with pytest.raises(UsagiError) as info:
        body_of(line_text)
    assert info.value.line == 2
    assert info.value.message == "주소를 얻을 곳은 변수 하나여야 함"
