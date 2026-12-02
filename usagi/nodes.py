# usagi lang AST 노드

from dataclasses import dataclass

# 식

@dataclass
class Number:
    value: int
    line: int

@dataclass
class Variable:
    index: int
    line: int

@dataclass
class Multiply:
    left: object
    right: object
    line: int

@dataclass
class Divide:
    left: object
    right: object
    line: int

@dataclass
class Modulo:
    left: object
    right: object
    line: int

@dataclass
class Add:
    left: object
    right: object
    line: int

@dataclass
class Equal:
    left: object
    right: object
    line: int

@dataclass
class Greater:
    left: object
    right: object
    line:  int

@dataclass
class Less:
    left: object
    right: object
    line: int

@dataclass
class Not:
    expr: object
    line: int

@dataclass
class Call:
    index: int # 함수 번호
    args: list # 인자 식들
    line: int

@dataclass
class Alloc:
    size: object # 칸 수 식
    line: int

@dataclass
class Deref:
    address: object # 주소 식
    line: int

@dataclass
class Address:
    index: int # 주소를 얻을 변수 번호
    line: int

# 문장

@dataclass
class Print:
    expr: object
    line: int

@dataclass
class PrintNoNewline:
    expr: object
    line: int

@dataclass
class PrintChar:
    expr: object
    line: int

@dataclass
class Assign:
    index: int
    expr: object
    line: int

@dataclass
class InputInt:
    index: int
    line: int

@dataclass
class If:
    condition: object
    then_body: list # 참일 때 실행할 문장들
    else_body: list # 거짓일 때 실행할 문장들 (하아?가 없으면 빈 목록)
    line: int

@dataclass
class While:
    condition: object
    body: list
    line: int

@dataclass
class Break:
    line: int

@dataclass
class Continue:
    line: int

@dataclass
class Return:
    expr: object # 없으면 None (0을 돌려줌)
    line: int

@dataclass
class SetCell:
    address: object # 주소 식
    expr: object # 넣을 값
    line: int

@dataclass
class Free:
    expr: object
    line: int

@dataclass
class InputStr:
    index: int # 포인터를 넣을 변수 번호
    line: int

@dataclass
class PrintStr:
    expr: object
    line: int

# 함수와 프로그램

@dataclass
class Function:
    name: str
    param_count: int
    body: list
    line: int

@dataclass
class Program:
    main: Function
    functions: dict # 함수 번호 → Function