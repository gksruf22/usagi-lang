# usagi lang REPL (9단계): 파일 없이 한 줄씩 입력해 바로 실행한다
#
# - 미야아아 없이 문장을 바로 쓴다. 변수와 함수는 다음 입력에서도 남아 있다
# - 하?, 푸루야, 함수 정의(유후… 정수)를 열면 야하핫으로 닫을 때까지 이어서 읽는다
# - 미야아아로 시작하면 프로그램 하나를 통째로 실행한다 (파일 내용 붙여넣기)
# - 에러가 나도 끝나지 않고 다음 입력을 받는다. 끝내려면 Ctrl + D (Windows는 Ctrl + Z, Enter)

from usagi.errors import UsagiError
from usagi.interpreter import Interpreter, run_with_big_stack
from usagi.keywords import BLOCK_END, FUNCTION, IF, MAIN, NEWLINE, NUMBER, WHILE
from usagi.lexer import Token, tokenize
from usagi.parser import Parser, parse

PROMPT = "우사기> "
MORE_PROMPT = "   ...> " # 블록이 열려 있어 이어서 읽는 중
BANNER = "우사기랭 REPL: 미야아아 없이 문장을 바로 쓰세요. 끝내려면 Ctrl + D"

def is_definition(tokens, index):
    # 줄 맨 앞의 "유후… 정수"는 함수 정의 (호출은 뒤에 후가 오거나 아무것도 없다)
    at_line_start = index == 0 or tokens[index - 1].kind == NEWLINE
    return (
        at_line_start
        and tokens[index].kind == FUNCTION
        and index + 1 < len(tokens)
        and tokens[index + 1].kind == NUMBER
    )

def open_blocks(tokens):
    # 아직 닫히지 않은 블록 수
    depth = 0
    for index, token in enumerate(tokens):
        if token.kind in (MAIN, IF, WHILE) or is_definition(tokens, index):
            depth += 1
        elif token.kind == BLOCK_END:
            depth -= 1
    return depth

class Session:
    """REPL 한 번 동안 남아 있는 것: 인터프리터(메인 블록의 변수)와 정의한 함수들"""

    def __init__(self, out, inp, max_steps, trace):
        self.interpreter = Interpreter(out, inp, max_steps, trace)
        self.definitions = {} # 함수 번호 → 정의 토큰들. 같은 번호로 다시 정의하면 바꾼다

    def run(self, tokens):
        if not tokens:
            return

        if is_definition(tokens, 0):
            Parser(tokens).parse_function() # 문법만 먼저 검사. 부르는 함수는 실행할 때 검사한다
            self.definitions[tokens[0].value] = tokens
            return

        if tokens[0].kind != MAIN: # 입력한 문장을 메인 블록으로 감싼다
            tokens = [Token(MAIN, None, None), Token(NEWLINE, None, None), *tokens,
                      Token(BLOCK_END, None, None), Token(NEWLINE, None, None)]
        functions = [token for definition in self.definitions.values() for token in definition]
        program = parse(functions + tokens)

        self.interpreter.steps = 0 # 실행 단계 제한은 입력마다 따로
        run_with_big_stack(lambda: self.interpreter.run(program))

def read_line(inp, prompt, interactive):
    # 한 줄을 읽는다. 입력이 끝나면 None
    if interactive:
        try:
            return input(prompt)
        except EOFError:
            print()
            return None
    line = inp.readline()
    return line.rstrip("\r\n") if line else None

def repl(inp, out, report, max_steps, trace=None):
    """report: 에러(UsagiError, RecursionError, MemoryError)를 받아 보여주는 함수 (cli가 넘긴다)"""
    interactive = inp.isatty()
    if interactive:
        try:
            import readline # noqa: F401  방향키로 고치기, 위아래로 이전 입력 (Windows에는 없음)
        except ImportError:
            pass
        print(BANNER)

    session = Session(out, inp, max_steps, trace)
    lines = []
    while True:
        try:
            line = read_line(inp, MORE_PROMPT if lines else PROMPT, interactive)
        except KeyboardInterrupt: # 입력 중 Ctrl + C는 쓰던 블록을 버린다
            print()
            lines = []
            continue

        if line is not None:
            lines.append(line)
        try:
            tokens = tokenize("\n".join(lines))
            if line is not None and open_blocks(tokens) > 0:
                continue # 블록이 열려 있으면 이어서 읽는다
            session.run(tokens)
        except (UsagiError, RecursionError, MemoryError) as error:
            report(error)
        lines = []

        if line is None:
            return
