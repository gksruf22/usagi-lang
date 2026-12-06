# usagi lang cli

import argparse
import os
import sys

from usagi.converter import convert
from usagi.errors import REACTION, UsagiError
from usagi.interpreter import DEFAULT_MAX_STEPS, run
from usagi.lexer import read_source, tokenize
from usagi.parser import parse
from usagi.repl import repl
from usagi.sound import ERROR, SUCCESS, play

CONVERT_COMMAND = "convert"

def build_arg_parser():
    arg_parser = argparse.ArgumentParser(
        prog="usagi",
        description="usagi lang interpreter",
        epilog=f'파일 없이 usagi만 입력하면 한 줄씩 실행하는 REPL이 열린다. '
        f'텍스트를 출력하는 우사기랭 코드 만들기: usagi {CONVERT_COMMAND} "텍스트"',
    )
    arg_parser.add_argument("file", nargs="?", help="실행할 .usagi 파일 (없으면 REPL)")
    arg_parser.add_argument(
        "--unusagi",
        action="store_true",
        help="에러가 발생한 줄 번호와 설명을 보여준다.",
    )
    arg_parser.add_argument(
        "--tokens",
        action="store_true",
        help="실행하지 않고 lexer가 만든 토큰 목록만 보여준다.",
    )
    arg_parser.add_argument(
        "--ast",
        action="store_true",
        help="실행하지 않고 parser가 만든 AST만 보여준다",
    )
    arg_parser.add_argument(
        "--trace",
        action="store_true",
        help="디버그 모드. 문장을 실행하기 전마다 줄 번호와 변수 값을 stderr에 보여준다.",
    )
    arg_parser.add_argument(
        "--quiet",
        action="store_true",
        help="소리를 끈다. (기본: 정상 실행이 끝나면 '우나', 에러가 나면 '하아' 소리)",
    )
    arg_parser.add_argument(
        "--max-steps",
        type=positive_int,
        default=DEFAULT_MAX_STEPS,
        help=f"실행 단계 제한 (기본 {DEFAULT_MAX_STEPS}). 넘으면 에러로 끝난다.",
    )
    return arg_parser

def build_convert_parser():
    arg_parser = argparse.ArgumentParser(
        prog=f"usagi {CONVERT_COMMAND}",
        description="텍스트를 출력하는 우사기랭 코드를 만든다.",
    )
    arg_parser.add_argument("text", help="출력할 텍스트")
    arg_parser.add_argument(
        "--unusagi",
        action="store_true",
        help="에러가 나면 설명을 보여준다.",
    )
    return arg_parser

def positive_int(text):
    value = int(text) if text.isdigit() else 0
    if value < 1:
        raise argparse.ArgumentTypeError(f"1 이상의 정수여야 함: {text}")
    return value

def setup_streams():
    # 입출력을 UTF-8로. Windows는 파이프로 들어온 입력도 지역 인코딩(cp1252 등)으로 읽어 한글이 깨진다
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == [CONVERT_COMMAND]:
        args = build_convert_parser().parse_args(argv[1:])
        work = lambda: sys.stdout.write(convert(args.text))
    else:
        args = build_arg_parser().parse_args(argv)
        work = lambda: execute(args)
    setup_streams()

    # 사용자에게 Traceback을 보이지 않도록 파이썬 예외도 우사기랭 에러로 바꾼다
    try:
        work()
        sys.stdout.flush()  # 출력 파이프가 끊겼으면 여기서 알 수 있다
        if wants_sound(args):
            play(SUCCESS)
        return 0
    except (UsagiError, RecursionError, MemoryError, UnicodeDecodeError) as error:
        return report(error, args)
    except OSError:
        # | head 처럼 출력을 받는 쪽이 먼저 끝남 (BrokenPipeError, Windows는 다른 OSError)
        discard_stdout()
        return report(UsagiError("출력을 받는 곳이 닫힘"), args)
    except KeyboardInterrupt:
        report(UsagiError("실행을 멈춤 (Ctrl + C)"), args)
        return 130

def execute(args):
    trace = sys.stderr if args.trace else None
    if args.file is None:
        repl(sys.stdin, sys.stdout, lambda error: report(error, args), args.max_steps, trace)
        return

    source = read_source(args.file)
    tokens = tokenize(source)

    if args.tokens:
        for token in tokens:
            print(token)
        return

    program = parse(tokens)

    if args.ast:
        print(program)
        return

    run(program, max_steps=args.max_steps, trace=trace)

def to_usagi_error(error):
    # 사용자에게 Traceback을 보이지 않도록 파이썬 예외도 우사기랭 에러로 바꾼다
    if isinstance(error, RecursionError):
        return UsagiError("식이 너무 길거나 블록이 너무 깊게 겹쳐 있음")
    if isinstance(error, MemoryError):
        return UsagiError("메모리가 부족함")
    if isinstance(error, UnicodeDecodeError): # 소스 파일은 lexer가 따로 검사한다
        return UsagiError("UTF-8로 읽을 수 없는 입력")
    return error

def wants_sound(args):
    # 변환기(convert)는 프로그램 실행이 아니므로 소리를 내지 않는다
    return hasattr(args, "quiet") and not args.quiet

def report(error, args):
    # 에러 전까지의 출력을 먼저 내보내고 에러를 stderr에 쓴다
    error = to_usagi_error(error)
    try:
        sys.stdout.flush()
    except OSError:
        discard_stdout()
    if args.unusagi:
        print(error.explain(), file=sys.stderr)
    else:
        print(REACTION, file=sys.stderr)
    if wants_sound(args):
        play(ERROR)
    return 1

def discard_stdout():
    # 남은 출력을 버려서 파이썬이 끝날 때 다시 BrokenPipeError를 내지 않게 한다
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, sys.stdout.fileno())
