# usagi lang interpreter

import re
import sys
import threading

from usagi.environment import Environment, variable_name
from usagi.errors import UsagiError
from usagi.keywords import MAIN_WORD
from usagi.memory import Block, Pointer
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
    Return,
    SetCell,
    Variable,
    While,
)

# 문자 출력 유니코드 범위
MIN_CHAR_CODE = 1
MAX_CHAR_CODE = 0x10FFFF
SURROGATE_START = 0xD800
SURROGATE_END = 0xDFFF

INTEGER_INPUT = re.compile(r"-?[0-9]+")

DEFAULT_MAX_STEPS = 1_000_000  # 문장 1개 = 1단계, 반복 1회 = 1단계
MAX_CALL_DEPTH = 1_000  # 재귀 깊이 제한

# 우사기랭 호출 하나에 파이썬 함수가 여러 겹 쌓이므로(블록, 식 안쪽까지) 파이썬 재귀 한도를 넉넉히 올린다.
# 한도만 올리면 기본 스택(Windows 1MB, macOS·Linux 8MB)이 먼저 넘쳐 프로그램이 튕기므로(특히 Python 3.10)
# 큰 스택을 가진 스레드에서 실행한다.
# ponytail: 함수 안 블록·식이 아주 깊으면 호출 깊이 제한보다 먼저 이 한도에 걸린다 (cli가 "너무 깊게 겹쳐 있음"으로 알려줌)
PYTHON_RECURSION_LIMIT = 50_000
THREAD_STACK_SIZE = 255 * 1024 * 1024  # Windows의 Python은 256MB 미만만 허용

class BreakLoop(Exception):
    pass

class ContinueLoop(Exception):
    pass

class ReturnValue(Exception):
    def __init__(self, value):
        self.value = value

def run(program, out=None, inp=None, max_steps=DEFAULT_MAX_STEPS, trace=None):
    interpreter = Interpreter(out, inp, max_steps, trace)
    run_with_big_stack(lambda: interpreter.run(program))

def run_with_big_stack(work):
    errors = []

    def target():
        try:
            work()
        except BaseException as error:  # 메인 스레드에서 다시 던져 cli가 처리하게 한다
            errors.append(error)

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(PYTHON_RECURSION_LIMIT)
    threading.stack_size(THREAD_STACK_SIZE)
    try:
        # daemon: Ctrl + C로 메인 스레드가 먼저 끝나도 프로그램이 끝나게
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
    finally:
        threading.stack_size(0)
    thread.join()
    sys.setrecursionlimit(old_limit)

    if errors:
        raise errors[0]

def is_true(value):
    # 0이 아니면 참, 0이면 거짓
    return value != 0

def to_int(condition):
    # True/False를 1/0으로
    return 1 if condition else 0

def number_text(value, line):
    # 포인터는 <블록 3 + 1> 형식. 파이썬은 4300자리가 넘는 정수를 글자로 바꾸지 않는다 (ValueError)
    try:
        return str(value)
    except ValueError:
        raise UsagiError("출력하기에 너무 큰 수", line)

def check_not_pointer(left, right, line):
    if isinstance(left, Pointer) or isinstance(right, Pointer):
        raise UsagiError("포인터는 곱하거나 나눌 수 없음", line)

def check_comparable(left, right, line):
    if isinstance(left, Pointer) or isinstance(right, Pointer):
        raise UsagiError("포인터는 크기를 비교할 수 없음", line)

def add(left, right, line):
    # 포인터 + 정수는 같은 블록 안에서 칸을 옮긴다
    if isinstance(left, Pointer) and isinstance(right, Pointer):
        raise UsagiError("포인터끼리 더할 수 없음", line)
    if isinstance(left, Pointer):
        return left.moved(right)
    if isinstance(right, Pointer):
        return right.moved(left)
    return left + right

def c_divide(left, right):
    # 나눗셈: 몫을 0 쪽으로 버린다. python의 //는 내림이기에 직접 계산
    quotient = abs(left) // abs(right)
    if(left < 0) != (right < 0):
        quotient = -quotient
    return quotient

def c_modulo(left, right):
    return left - right * c_divide(left, right)

def trace_text(value):
    # 디버그 모드는 큰 수 때문에 에러를 내지 않는다
    try:
        return str(value)
    except ValueError:
        return "(너무 큰 수)"

class Interpreter:
    def __init__(self, out=None, inp=None, max_steps=DEFAULT_MAX_STEPS, trace=None):
        self.out = out if out is not None else sys.stdout
        self.inp = inp if inp is not None else sys.stdin
        self.env = Environment(MAIN_WORD)
        self.max_steps = max_steps
        self.steps = 0
        self.functions = {}
        self.depth = 0 # 지금 함수 호출이 몇 겹 쌓였는지
        self.block_count = 0 # 지금까지 만든 블록 수 (블록 번호)
        self.trace = trace # 디버그 모드(--trace)에서 줄 번호와 변수 값을 쓸 곳

    # 프로그램과 함수
    def run(self, program):
        self.functions = program.functions
        try:
            self.execute_block(program.main.body)
        except ReturnValue:
            pass # 메인 블록에서 반환하면 프로그램이 끝난다

    def call(self, node):
        # 인자는 부른 쪽의 변수로 계산한다
        args = [self.evaluate(arg) for arg in node.args]

        if self.depth >= MAX_CALL_DEPTH:
            raise UsagiError(f"함수 호출 깊이 제한({MAX_CALL_DEPTH})을 넘음", node.line)

        # 호출마다 새 변수 저장소: 1번부터 인자, 그다음 번호부터 지역 변수
        function = self.functions[node.index]
        env = Environment(function.name)
        for index, value in enumerate(args, start=1):
            env.set(index, value)

        caller_env = self.env
        self.env = env
        self.depth += 1
        try:
            self.execute_block(function.body)
            return 0 # 반환 없이 끝나면 0
        except ReturnValue as result:
            return result.value
        finally:
            env.freed = True # 이 함수의 변수를 가리키는 포인터는 이제 쓸 수 없다
            self.env = caller_env
            self.depth -= 1

    def execute_block(self, statements):
        for statement in statements:
            self.execute(statement)

    # 문장
    def execute(self, node):
        self.count_step(node.line)
        if self.trace is not None:
            self.show_trace(node.line)

        if isinstance(node, Print):
            value = self.evaluate(node.expr)
            self.write(number_text(value, node.line) + "\n")

        elif isinstance(node, PrintNoNewline):
            value = self.evaluate(node.expr)
            self.write(number_text(value, node.line))

        elif isinstance(node, PrintChar):
            value = self.evaluate(node.expr)
            self.write(self.to_char(value, node.line))

        elif isinstance(node, Assign):
            value = self.evaluate(node.expr)
            self.env.set(node.index, value)

        elif isinstance(node, InputInt):
            value = self.read_int(node.line)
            self.env.set(node.index, value)

        elif isinstance(node, If):
            if is_true(self.evaluate(node.condition)):
                self.execute_block(node.then_body)
            else:
                self.execute_block(node.else_body)
        elif isinstance(node, While):
            while is_true(self.evaluate(node.condition)):
                self.count_step(node.line)
                try:
                    self.execute_block(node.body)
                except BreakLoop:
                    break
                except ContinueLoop:
                    continue

        elif isinstance(node, Break):
            raise BreakLoop()

        elif isinstance(node, Continue):
            raise ContinueLoop()

        elif isinstance(node, Return):
            value = 0 if node.expr is None else self.evaluate(node.expr)
            raise ReturnValue(value)

        elif isinstance(node, Call):
            self.call(node) # 돌려받은 값은 버린다

        elif isinstance(node, SetCell):
            pointer = self.need_pointer(self.evaluate(node.address), node.line)
            pointer.write(self.evaluate(node.expr), node.line)

        elif isinstance(node, Free):
            value = self.evaluate(node.expr)
            if value != 0: # 빈 포인터 해제는 아무것도 하지 않는다 (C의 free(NULL))
                if not isinstance(value, Pointer):
                    raise UsagiError(f"포인터가 아닌 값을 해제함: {number_text(value, node.line)}", node.line)
                value.block.free(value.offset, node.line)

        elif isinstance(node, InputStr):
            self.env.set(node.index, self.read_string())

        elif isinstance(node, PrintStr):
            pointer = self.need_pointer(self.evaluate(node.expr), node.line)
            while (code := pointer.read(node.line)) != 0:
                self.write(self.to_char(code, node.line))
                pointer = pointer.moved(1)

        else:
            # 파서가 만들지 않는 노드가 들어온 경우 (인터프리터 버그)
            raise UsagiError(f"실행할 수 없는 문장: {type(node).__name__}", node.line)

    # 식
    def evaluate(self, node):
        if isinstance(node, Number):
            return node.value

        if isinstance(node, Variable):
            return self.env.get(node.index, node.line)

        if isinstance(node, Multiply):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            check_not_pointer(left, right, node.line)
            return left * right

        if isinstance(node, Add):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            return add(left, right, node.line)

        if isinstance(node, Divide):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            check_not_pointer(left, right, node.line)
            self.check_not_zero(right, node.line)
            return c_divide(left, right)

        if isinstance(node, Modulo):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            check_not_pointer(left, right, node.line)
            self.check_not_zero(right, node.line)
            return c_modulo(left, right)

        if isinstance(node, Equal):
            return to_int(self.evaluate(node.left) == self.evaluate(node.right))

        if isinstance(node, Greater):
            left, right = self.evaluate(node.left), self.evaluate(node.right)
            check_comparable(left, right, node.line)
            return to_int(left > right)

        if isinstance(node, Less):
            left, right = self.evaluate(node.left), self.evaluate(node.right)
            check_comparable(left, right, node.line)
            return to_int(left < right)

        if isinstance(node, Not):
            return to_int(not is_true(self.evaluate(node.expr)))

        if isinstance(node, Call):
            return self.call(node)

        if isinstance(node, Alloc):
            return self.alloc(self.evaluate(node.size), node.line)

        if isinstance(node, Address):
            return Pointer(self.env, node.index - 1) # n번 변수 = n번째 칸

        if isinstance(node, Deref):
            return self.need_pointer(self.evaluate(node.address), node.line).read(node.line)

        # 파서가 만들지 않는 노드가 들어온 경우 (인터프리터 버그)
        raise UsagiError(f"계산할 수 없는 식: {type(node).__name__}", node.line)

    # 메모리
    def alloc(self, size, line):
        if isinstance(size, Pointer) or size < 1:
            raise UsagiError("블록의 칸 수는 1 이상의 정수여야 함", line)
        self.block_count += 1
        return Pointer(Block(self.block_count, size), 0)

    def need_pointer(self, value, line):
        # 주소를 따라가려면 포인터여야 한다
        if isinstance(value, Pointer):
            return value
        if value == 0:
            raise UsagiError("빈 포인터(우)를 따라감", line)
        raise UsagiError(f"포인터가 아닌 값을 따라감: {number_text(value, line)}", line)

    def read_string(self):
        # 한 줄을 글자 번호 블록으로 (끝에 0). 더 읽을 입력이 없으면 빈 포인터
        text = self.inp.readline()
        if text == "":
            return 0
        text = text.rstrip("\r\n")
        pointer = self.alloc(len(text) + 1, None)
        for offset, char in enumerate(text):
            pointer.block.cells[offset] = ord(char)
        return pointer

    # 도우미
    def count_step(self, line):
        self.steps += 1
        if self.steps > self.max_steps:
            raise UsagiError(f"실행 단계 제한({self.max_steps})을 넘음", line)

    def show_trace(self, line):
        # 문장을 실행하기 전의 줄 번호, 지금 함수, 변수 값: [3번째 줄] 미야아아: 푸루=1 푸루루=2
        self.out.flush() # 프로그램 출력과 순서가 섞이지 않게
        values = [f"{variable_name(index)}={trace_text(value)}" for index, value in sorted(self.env.values.items())]
        self.trace.write(" ".join([f"[{line}번째 줄] {self.env.owner}:", *values]) + "\n")

    def check_not_zero(self, value, line):
        if value == 0:
            raise UsagiError("0으로 나눌 수 없음", line)

    def read_int(self, line):
        text = self.inp.readline()

        if text == "":
            raise UsagiError("더 읽을 입력이 없음", line)

        text = text.strip()
        if not INTEGER_INPUT.fullmatch(text):
            raise UsagiError(f"정수 입력에 숫자가 아닌 값: {text}", line)
        try:
            return int(text)
        except ValueError:
            # 4300자리가 넘는 입력
            raise UsagiError("정수 입력이 너무 김", line)

    def to_char(self, code, line):
        if isinstance(code, Pointer):
            raise UsagiError("포인터는 글자로 출력할 수 없음", line)
        if code < MIN_CHAR_CODE or code > MAX_CHAR_CODE:
            raise UsagiError(f"출력할 수 없는 문자 코드: {number_text(code, line)}", line)
        if SURROGATE_START <= code <= SURROGATE_END:
            raise UsagiError(f"출력할 수 없는 문자 코드: {code}", line)
        return chr(code)

    def write(self, text):
        self.out.write(text)
