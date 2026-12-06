# repl test (9단계)

import io

from usagi.repl import repl


def run_repl(text):
    """REPL에 text를 한 줄씩 넣고 (출력, 에러 설명 목록)을 돌려준다."""
    out = io.StringIO()
    errors = []
    repl(io.StringIO(text), out, lambda error: errors.append(error.explain()), max_steps=1000)
    return out.getvalue(), errors


def test_변수가_다음_입력에도_남음():
    assert run_repl("푸루 흐응 우라라\n야하 푸루 푸루\n") == ("4\n", [])


def test_블록은_야하핫까지_이어서_읽음():
    source = "푸루 흐응 우라라라\n푸루야 푸루\n  야핫 푸루\n  푸루 흐응 푸루 이야 우루\n야하핫\n"
    assert run_repl(source) == ("321", [])


def test_함수_정의와_호출():
    # 상호 재귀: 정의할 때는 아직 없는 함수를 불러도 된다
    source = (
        "유후 우라\n  하? 푸루\n    야아아앗! 유후후 후 푸루 이야 우루\n  야하핫\n  야아아앗! 우라\n야하핫\n"
        "유후후 우라\n  야아아앗! 유후 후 푸루\n야하핫\n"
        "야하 유후 후 우라라라\n"
    )
    assert run_repl(source) == ("1\n", [])


def test_함수_다시_정의():
    source = "유후 우\n  야아아앗! 우라\n야하핫\n유후 우\n  야아아앗! 우라라\n야하핫\n야하 유후\n"
    assert run_repl(source) == ("2\n", [])


def test_에러가_나도_계속():
    out, errors = run_repl("야하 우라루\n야하 푸루\n푸루 흐응 우라\n야하 푸루\n")
    assert out == "1\n"
    assert errors == ["[1번째 줄] 알 수 없는 단어: 우라루", "[1번째 줄] 아직 값을 넣지 않은 변수: 푸루"]


def test_미야아아로_시작하면_프로그램_통째로():
    assert run_repl("미야아아\n야하 우라\n야하핫\n") == ("1\n", [])


def test_정수_입력은_다음_줄에서():
    assert run_repl("쥬르리 푸루\n42\n야하 푸루\n") == ("42\n", [])


def test_실행_단계_제한은_입력마다():
    out, errors = run_repl("푸루야 우라\n야하핫\n야하 우라\n")
    assert out == "1\n"
    assert errors == ["[1번째 줄] 실행 단계 제한(1000)을 넘음"]


def test_닫지_않은_블록으로_끝남():
    out, errors = run_repl("하? 우라\n  야하 우라\n")
    assert errors == ["블록 끝(야하핫)이 없음"]


def test_빈_줄과_주석():
    assert run_repl("\n푸루야우라우라 설명\n야하 우\n") == ("0\n", [])
