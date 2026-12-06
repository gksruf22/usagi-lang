# cli test

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent

def quiet(args):
    # 테스트 중에는 실행 소리를 끈다 (변환기는 원래 소리가 없고 --quiet도 없음)
    return args if args[:1] == ("convert",) else ("--quiet", *args)

def usagi(*args, input_text=None):
    """python -m usagi --quiet <args>"""
    return subprocess.run(
        [sys.executable, "-m", "usagi", *quiet(args)],
        cwd=REPO_ROOT,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

def write_source(tmp_path, source):
    path = tmp_path / "test.usagi"
    path.write_text(source, encoding="utf-8")
    return str(path)

# 정상 실행
def test_실행(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하 우라라 우라라라\n야하핫\n")
    result = usagi(path)
    assert result.stdout == "6\n"
    assert result.stderr == ""
    assert result.returncode == 0

def test_tokens_옵션(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하핫\n")
    result = usagi("--tokens", path)
    assert "Token(kind='MAIN'" in result.stdout
    assert result.returncode == 0

def test_ast_옵션(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하 우라\n야하핫\n")
    result = usagi("--ast", path)
    assert result.stdout.startswith("Program(")
    assert "Print(" in result.stdout
    assert result.returncode == 0

# 에러
def test_에러_하아(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하 우라루\n야하핫\n")
    result = usagi(path)
    assert result.stderr == "하아?\n"
    assert result.returncode == 1
    assert "Traceback" not in result.stdout

def test_unusagi(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하 우라루\n야하핫\n")
    result = usagi("--unusagi", path)
    assert result.stderr == "[2번째 줄] 알 수 없는 단어: 우라루\n"
    assert result.returncode == 1

def test_없는파일(tmp_path):
    result = usagi("--unusagi", "없는파일.usagi")
    assert result.stderr == "파일을 찾을 수 없음: 없는파일.usagi\n"
    assert result.returncode == 1

def test_에러전_출력결과(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하 우라\n루루루루루 우\n야하핫\n")
    result = usagi(path)
    assert result.stdout == "1\n"
    assert result.stderr == "하아?\n"
    assert result.returncode == 1

def test_정수_입력(tmp_path):
    path = write_source(tmp_path, "미야아아\n쥬르리 푸루\n쥬르리 푸루루\n야하 푸루 이야 푸루루\n야하핫\n")
    result = usagi(path, input_text="3\n4\n")
    assert result.stdout == "7\n"
    assert result.returncode == 0

def test_trace(tmp_path):
    path = write_source(tmp_path, "미야아아\n푸루 흐응 우라\n야하 푸루\n야하핫\n")
    result = usagi("--trace", path)
    assert result.stdout == "1\n"
    assert result.stderr == "[2번째 줄] 미야아아:\n[3번째 줄] 미야아아: 푸루=1\n"
    assert result.returncode == 0

def test_repl():
    # 파일 없이 실행하면 REPL. 에러가 나도 다음 입력을 실행한다
    result = usagi(input_text="푸루 흐응 우라라\n야하 우라루\n야하 푸루\n")
    assert result.stdout == "2\n"
    assert result.stderr == "하아?\n"
    assert result.returncode == 0

def test_utf8이_아닌_입력():
    # 문자열 입력(우아)에 CP949로 저장한 한글을 넣으면 Traceback 대신 에러
    result = subprocess.run(
        [sys.executable, "-m", "usagi", "--quiet", "--unusagi", "examples/step7/reverse.usagi"],
        cwd=REPO_ROOT, input="가\n".encode("cp949"), capture_output=True,
    )
    assert result.stderr.decode("utf-8").strip() == "UTF-8로 읽을 수 없는 입력"
    assert result.returncode == 1

def test_max_steps_무한반복(tmp_path):
    path = write_source(tmp_path, "미야아아\n푸루야 우라\n야하핫\n야하핫\n")
    result = usagi("--unusagi", "--max-steps", "1000", path)
    assert result.stderr == "[2번째 줄] 실행 단계 제한(1000)을 넘음\n"
    assert result.returncode == 1

def test_max_steps_기본값(tmp_path):
    path = write_source(tmp_path, "미야아아\n푸루야 우라\n야하핫\n야하핫\n")
    result = usagi(path)
    assert result.stderr == "하아?\n"
    assert result.returncode == 1

def test_max_steps_잘못된값(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하핫\n")
    for value in ("0", "-5", "abc"):
        result = usagi("--max-steps", value, path)
        assert result.returncode == 2
        assert "Traceback" not in result.stderr


# 5단계: 변환기

def test_convert(tmp_path):
    result = usagi("convert", "안녕")
    assert result.returncode == 0
    path = write_source(tmp_path, result.stdout)
    assert usagi(path).stdout == "안녕"

def test_convert_텍스트_없음():
    result = usagi("convert")
    assert result.returncode == 2  # argparse 사용법 에러
    assert "Traceback" not in result.stderr


# 파이썬 예외 → 우사기랭 에러 (Traceback을 보이지 않음)

ON_WINDOWS = sys.platform == "win32"

def popen_usagi(*args):
    return subprocess.Popen(
        [sys.executable, "-m", "usagi", *quiet(args)],
        cwd=REPO_ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

def test_아주_긴_식(tmp_path):
    # 실행 중 파이썬 재귀 한도(PYTHON_RECURSION_LIMIT)보다 긴 식
    expression = " 이야 ".join(["우라"] * 60000)
    path = write_source(tmp_path, f"미야아아\n야하 {expression}\n야하핫\n")
    result = usagi("--unusagi", path)
    assert result.stderr == "식이 너무 길거나 블록이 너무 깊게 겹쳐 있음\n"
    assert result.returncode == 1

@pytest.mark.parametrize("opener", ["하? 우라", "푸루야 우"])
def test_깊게_겹친_블록(tmp_path, opener):
    source = "미야아아\n" + f"{opener}\n" * 500 + "야하핫\n" * 501
    path = write_source(tmp_path, source)
    result = usagi("--unusagi", path)
    assert result.stderr == "식이 너무 길거나 블록이 너무 깊게 겹쳐 있음\n"
    assert result.returncode == 1

def test_출력하기에_너무_큰_수(tmp_path):
    # 10을 5000번 곱한 수 (5001자리)
    source = (
        "미야아아\n"
        "푸루 흐응 우라\n"
        "푸루루 흐응 우" + "라" * 5000 + "\n"
        "푸루야 푸루루\n"
        "  푸루 흐응 푸루 우라라라라라라라라라\n"
        "  푸루루 흐응 푸루루 이야 우루\n"
        "야하핫\n"
        "야하 푸루\n"
        "야하핫\n"
    )
    path = write_source(tmp_path, source)
    result = usagi("--unusagi", path)
    assert result.stderr == "[8번째 줄] 출력하기에 너무 큰 수\n"
    assert result.returncode == 1

def test_너무_긴_정수_입력(tmp_path):
    path = write_source(tmp_path, "미야아아\n쥬르리 푸루\n야하핫\n")
    result = usagi("--unusagi", path, input_text="1" * 5000 + "\n")
    assert result.stderr == "[2번째 줄] 정수 입력이 너무 김\n"
    assert result.returncode == 1

def test_폴더를_실행(tmp_path):
    result = usagi("--unusagi", str(tmp_path))
    assert result.stderr == f"파일이 아니라 폴더임: {tmp_path}\n"
    assert result.returncode == 1

@pytest.mark.skipif(ON_WINDOWS or os.geteuid() == 0, reason="chmod로 읽기 권한을 막을 수 없음")
def test_권한_없는_파일(tmp_path):
    path = write_source(tmp_path, "미야아아\n야하핫\n")
    os.chmod(path, 0)
    result = usagi("--unusagi", path)
    assert result.stderr == f"파일을 읽을 권한이 없음: {path}\n"
    assert result.returncode == 1

@pytest.mark.skipif(ON_WINDOWS, reason="파이프 끊김 동작이 다름")
def test_출력_파이프_끊김(tmp_path):
    # usagi 파일 | head -1 과 같은 상황
    path = write_source(tmp_path, "미야아아\n푸루야 우라\n야하 우라\n야하핫\n야하핫\n")
    process = popen_usagi("--unusagi", path)
    process.stdout.readline()
    process.stdout.close()
    error = process.stderr.read().decode("utf-8")
    process.wait()
    assert error == "출력을 받는 곳이 닫힘\n"
    assert process.returncode == 1

@pytest.mark.skipif(ON_WINDOWS, reason="Windows는 SIGINT를 보낼 수 없음")
def test_ctrl_c(tmp_path):
    # 입력을 기다리는 동안 Ctrl + C
    path = write_source(tmp_path, "미야아아\n쥬르리 푸루\n야하핫\n")
    process = popen_usagi("--unusagi", path)
    time.sleep(1)
    process.send_signal(signal.SIGINT)
    _, error = process.communicate()
    assert error.decode("utf-8") == "실행을 멈춤 (Ctrl + C)\n"
    assert process.returncode == 130
