# usagi lang interpreter

import re
import sys

from usagi.environment import Environment
from usagi.errors import UsagiError
from usagi.nodes import (
    Add,
    Assign,
    Break,
    Continue,
    Divide,
    Equal,
    Greater,
    If,
    InputInt,
    Less,
    Modulo,
    Multiply,
    Not,
    Number,
    Print,
    PrintChar,
    PrintNoNewline,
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

class BreakLoop(Exception):
    pass

class ContinueLoop(Exception):
    pass

def run(program, out=None, inp=None, max_steps=DEFAULT_MAX_STEPS):
    Interpreter(out, inp, max_steps).run(program)

def is_true(value):
    # 0이 아니면 참, 0이면 거짓
    return value != 0

def to_int(condition):
    # True/False를 1/0으로
    return 1 if condition else 0

def number_text(value, line):
    # 파이썬은 4300자리가 넘는 정수를 글자로 바꾸지 않는다 (ValueError)
    try:
        return str(value)
    except ValueError:
        raise UsagiError("출력하기에 너무 큰 수", line)

def c_divide(left, right):
    # 나눗셈: 몫을 0 쪽으로 버린다. python의 //는 내림이기에 직접 계산
    quotient = abs(left) // abs(right)
    if(left < 0) != (right < 0):
        quotient = -quotient
    return quotient

def c_modulo(left, right):
    return left - right * c_divide(left, right)

class Interpreter:
    def __init__(self, out=None, inp=None, max_steps=DEFAULT_MAX_STEPS):
        self.out = out if out is not None else sys.stdout
        self.inp = inp if inp is not None else sys.stdin
        self.env = Environment()
        self.max_steps = max_steps
        self.steps = 0

    # 프로그램과 함수
    def run(self, program):
        self.run_function(program.main)

    def run_function(self, function):
        self.execute_block(function.body)

    def execute_block(self, statements):
        for statement in statements:
            self.execute(statement)

    # 문장
    def execute(self, node):
        self.count_step(node.line)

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
            return left * right

        if isinstance(node, Add):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            return left + right

        if isinstance(node, Divide):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            self.check_not_zero(right, node.line)
            return c_divide(left, right)

        if isinstance(node, Modulo):
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)
            self.check_not_zero(right, node.line)
            return c_modulo(left, right)

        if isinstance(node, Equal):
            return to_int(self.evaluate(node.left) == self.evaluate(node.right))

        if isinstance(node, Greater):
            return to_int(self.evaluate(node.left) > self.evaluate(node.right))

        if isinstance(node, Less):
            return to_int(self.evaluate(node.left) < self.evaluate(node.right))

        if isinstance(node, Not):
            return to_int(not is_true(self.evaluate(node.expr)))

        # 파서가 만들지 않는 노드가 들어온 경우 (인터프리터 버그)
        raise UsagiError(f"계산할 수 없는 식: {type(node).__name__}", node.line)

    # 도우미
    def count_step(self, line):
        self.steps += 1
        if self.steps > self.max_steps:
            raise UsagiError(f"실행 단계 제한({self.max_steps})을 넘음", line)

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
        if code < MIN_CHAR_CODE or code > MAX_CHAR_CODE:
            raise UsagiError(f"출력할 수 없는 문자 코드: {number_text(code, line)}", line)
        if SURROGATE_START <= code <= SURROGATE_END:
            raise UsagiError(f"출력할 수 없는 문자 코드: {code}", line)
        return chr(code)

    def write(self, text):
        self.out.write(text)
