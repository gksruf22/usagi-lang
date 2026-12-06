# usagi lang parser

from usagi.errors import UsagiError
from usagi.keywords import (
    ADD,
    ADDRESS,
    ALLOC,
    ARGUMENT,
    ARGUMENT_WORD,
    ASSIGN,
    BLOCK_END,
    BLOCK_END_WORD,
    BREAK,
    BREAK_WORD,
    CONTINUE,
    CONTINUE_WORD,
    DEREF,
    DIVIDE,
    ELSE,
    ELSE_WORD,
    EQUAL,
    FREE,
    FUNCTION,
    FUNCTION_HEAD,
    FUNCTION_UNIT,
    GREATER,
    IF,
    IF_WORD,
    INPUT_INT,
    INPUT_STR,
    LESS,
    MAIN,
    MAIN_WORD,
    MODULO,
    NEWLINE,
    NOT,
    NUMBER,
    PRINT,
    PRINT_CHAR,
    PRINT_NO_NEWLINE,
    PRINT_STR,
    RETURN,
    VARIABLE,
    WHILE,
)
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

VALUE_KINDS = (NUMBER, VARIABLE, FUNCTION, ALLOC, DEREF, ADDRESS)

# 비교 토큰 종류 → 만들 노드
COMPARISONS = {
    EQUAL: Equal,
    GREATER: Greater,
    LESS: Less,
}

def parse(tokens):
    return Parser(tokens).parse_program()

def function_name(index):
    return FUNCTION_HEAD + FUNCTION_UNIT * index

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens # 렉서가 만든 토큰 목록
        self.pos = 0 # 지금 보고 있는 토큰의 위치
        self.loop_depth = 0 # 지금 반복문 몇 개 안에 있는지 (탈출, 건너뛰기 위치 검사용)
        self.calls = [] # 읽은 호출들 (다 읽은 뒤 함수가 있는지, 인자 수가 맞는지 검사)
        self.closed = [] # 닫은 블록들의 (시작 토큰, 야하핫 토큰). 블록 끝 에러 위치를 찾을 때 쓴다


    # 기본 도구

    def peek(self): # 현재 토큰 확인
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def peek_kind(self): # 현재 토큰의 종류. 토큰이 없으면 None
        token = self.peek()
        return token.kind if token is not None else None

    def advance(self): # 토큰을 가져가고 위치를 한 칸 옮김
        token = self.peek()
        self.pos += 1
        return token

    def expect(self, kind, message, line): # 지금 토큰이 kind 면 먹고, 아니면 에러.
        token = self.peek()
        if token is None or token.kind != kind:
            raise UsagiError(message, line)
        return self.advance()


    # 문법 규칙: 프로그램, 블록

    def parse_program(self):
        """프로그램 = { 함수정의 } , 메인블록 , { 함수정의 }"""

        # 미야아아가 없는 경우
        if not any(token.kind == MAIN for token in self.tokens):
            raise UsagiError(f"메인 블록({MAIN_WORD})이 없음")

        main = None
        functions = {}

        while (token := self.peek()) is not None:
            if token.kind == MAIN:
                if main is not None:
                    raise UsagiError("메인 블록이 두 개 있음", token.line)
                main = self.parse_main()

            elif token.kind == FUNCTION:
                if token.value in functions:
                    raise UsagiError(f"같은 번호의 함수가 두 개 있음: {function_name(token.value)}", token.line)
                functions[token.value] = self.parse_function()

            else:
                raise UsagiError("메인 블록 밖에 문장이 있음", token.line)

        self.check_calls(functions)
        return Program(main, functions)

    def parse_function(self):
        """함수정의 = 함수 , 정수 , 줄끝 , { 문장 , 줄끝 } , "야하핫" , [ 줄끝 ]"""
        start = self.advance()
        message = "매개변수 개수는 0 이상의 정수 하나여야 함"
        count = self.expect(NUMBER, message, start.line)
        if count.value < 0:
            raise UsagiError(message, start.line)
        self.expect(NEWLINE, message, start.line)
        body = self.parse_block(start)
        return Function(function_name(start.value), count.value, body, start.line)

    def check_calls(self, functions):
        # 함수 정의를 모두 읽은 뒤에 검사해야 정의보다 위에서 부르는 호출도 확인할 수 있다
        for call in self.calls:
            name = function_name(call.index)
            function = functions.get(call.index)
            if function is None:
                raise UsagiError(f"정의하지 않은 함수: {name}", call.line)
            if len(call.args) != function.param_count:
                raise UsagiError(
                    f"{name}의 매개변수는 {function.param_count}개인데 {len(call.args)}개를 넘김",
                    call.line,
                )

    def parse_main(self):
        """메인블록 = "미야아아" , 줄끝 , { 문장 , 줄끝 } , "야하핫" , [ 줄끝 ]"""
        start = self.advance()
        self.expect(NEWLINE, f"메인 시작({MAIN_WORD}) 뒤에 다른 단어가 있음", start.line)
        body = self.parse_block(start)
        return Function("main", 0, body, start.line)

    def parse_body(self, opener):
        statements = []
        first_closed = len(self.closed) # 이 블록 안에서 닫힌 블록은 여기부터 기록된다

        while True:
            token = self.peek()

            # 블록 끝 전에 토큰이 다 떨어졌거나, 닫지 않은 함수 다음에 메인 블록이 나온 경우
            if token is None or token.kind == MAIN:
                line = self.missing_end_line(opener, first_closed)
                raise UsagiError(f"블록 끝({BLOCK_END_WORD})이 없음", line)

            # 블록 끝이나 아니면: 여기서 멈추고, 어떻게 할지는 부른 쪽이 결정
            if token.kind in (BLOCK_END, ELSE):
                return statements

            statements.append(self.parse_statement())

    def missing_end_line(self, opener, first_closed):
        # 안쪽 블록의 야하핫을 빠뜨리면 바깥 블록의 야하핫이 안쪽 블록을 닫는다.
        # 시작 줄보다 덜 들여쓴 야하핫으로 닫힌 블록이 있으면, 그 블록이 야하핫을 빠뜨린 곳이다
        for start, end in self.closed[first_closed:]:
            if end.indent < start.indent:
                return start.line
        return opener.line # 들여쓰기로 알 수 없으면 닫히지 않은 블록의 줄

    def expect_line_end(self, line):
        # 호출이 후를 모두 가져가므로 여기 남은 후는 호출 밖에서 쓴 것
        if self.peek_kind() == ARGUMENT:
            raise UsagiError(f"함수 호출 밖에서 {ARGUMENT_WORD}를 사용함", self.peek().line)
        self.expect(NEWLINE, "한 줄에 문장은 하나만 쓸 수 있음", line)

    def parse_block_end(self, opener):
        token = self.advance()
        self.expect(NEWLINE, f"블록 끝({BLOCK_END_WORD}) 뒤에 다른 단어가 있음", token.line)
        self.closed.append((opener, token))

    def parse_block(self, opener):
        statements = self.parse_body(opener)

        # 조건문이 아닌 곳에 하아?가 나온 경우
        if self.peek_kind() == ELSE:
            raise UsagiError(f"{IF_WORD}(조건문) 없이 {ELSE_WORD}를 사용함", self.peek().line)

        self.parse_block_end(opener)
        return statements

    
    # 문법 규칙: 문장

    def parse_statement(self):
        token = self.advance()

        # 블록이 있는 문장: 끝의 야하핫 줄까지 읽으므로 바로 돌려준다
        if token.kind == IF:
            return self.parse_if(token)
        if token.kind == WHILE:
            return self.parse_while(token)

        # 한 줄짜리 문장
        if token.kind == PRINT:
            node = Print(self.parse_expression(token, "출력할 값이 없음"), token.line)
        elif token.kind == PRINT_NO_NEWLINE:
            node = PrintNoNewline(self.parse_expression(token, "출력할 값이 없음"), token.line)
        elif token.kind == PRINT_CHAR:
            node = PrintChar(self.parse_expression(token, "출력할 값이 없음"), token.line)
        elif token.kind == VARIABLE:
            node = self.parse_assign(token)
        elif token.kind == INPUT_INT:
            node = self.parse_input(token, InputInt)
        elif token.kind == INPUT_STR:
            node = self.parse_input(token, InputStr)
        elif token.kind == PRINT_STR:
            node = PrintStr(self.parse_expression(token, "출력할 값이 없음"), token.line)
        elif token.kind == FREE:
            node = Free(self.parse_expression(token, "해제할 주소가 없음"), token.line)
        elif token.kind == DEREF:
            node = self.parse_set_cell(token)
        elif token.kind == BREAK:
            node = self.parse_loop_control(token, Break, BREAK_WORD)
        elif token.kind == CONTINUE:
            node = self.parse_loop_control(token, Continue, CONTINUE_WORD)
        elif token.kind == RETURN:
            node = self.parse_return(token)
        elif token.kind == FUNCTION:
            # 유후 우라처럼 함수 번호 뒤에 정수가 오면 함수 정의
            if self.peek_kind() == NUMBER:
                raise UsagiError("함수 정의는 메인 블록 밖에 써야 함", token.line)
            node = self.parse_call(token)
        else:
            raise UsagiError("문장을 시작할 수 없는 단어", token.line)

        # 문장이 끝나면 반드시 줄이 끝나야 함
        self.expect_line_end(token.line)
        return node

    def parse_assign(self, target):
        next_kind = self.peek_kind()

        # 왼쪽 변수 하나가 아닌 경우
        if next_kind == DIVIDE:
            raise UsagiError("값을 넣을 곳은 변수 하나여야 함", target.line)

        # 변수로 시작했는데 흐응이 없는 경우
        if next_kind != ASSIGN:
            raise UsagiError("문장을 시작할 수 없는 단어", target.line)

        self.advance()
        expr = self.parse_expression(target, "넣을 값이 없음")
        return Assign(target.value, expr, target.line)

    def parse_input(self, keyword, node_class):
        message = "입력을 넣을 곳은 변수 하나여야 함"
        target = self.expect(VARIABLE, message, keyword.line)

        # 변수 뒤에 나누기가 붙은 경우
        if self.peek_kind() == DIVIDE:
            raise UsagiError(message, keyword.line)

        return node_class(target.value, keyword.line)

    def parse_set_cell(self, keyword):
        """칸대입문 = "야푸" , 덧셈식 , "흐응" , 식"""
        address = self.parse_sum(keyword, "따라갈 주소가 없음")
        if self.peek_kind() != ASSIGN:
            raise UsagiError("문장을 시작할 수 없는 단어", keyword.line)
        self.advance()
        expr = self.parse_expression(keyword, "넣을 값이 없음")
        return SetCell(address, expr, keyword.line)

    def parse_if(self, keyword):
        condition = self.parse_expression(keyword, "조건이 없음")
        self.expect_line_end(keyword.line)

        then_body = self.parse_body(keyword)

        if self.peek_kind() == ELSE:
            else_token = self.advance()
            self.expect(NEWLINE, f"{ELSE_WORD} 뒤에 다른 단어가 있음", else_token.line)
            # 하아? 아래 블록에서 하이?가 또 나오면 parse_block이 에러를 낸다
            else_body = self.parse_block(keyword)
        else:
            else_body = []
            self.parse_block_end(keyword)

        return If(condition, then_body, else_body, keyword.line)

    def parse_while(self, keyword):
        condition = self.parse_expression(keyword, "조건이 없음")
        self.expect_line_end(keyword.line)

        # 반복문 안에 들어가는 동안만 하아아앗!, 으핫!을 쓸 수 있다
        self.loop_depth += 1
        body = self.parse_block(keyword)
        self.loop_depth -= 1

        return While(condition, body, keyword.line)

    def parse_loop_control(self, keyword, node_class, word):
        if self.loop_depth == 0:
            raise UsagiError(f"반복문 밖에서 {word}을 사용함", keyword.line)
        return node_class(keyword.line)

    def parse_return(self, keyword):
        if self.peek_kind() == NEWLINE:
            return Return(None, keyword.line)
        return Return(self.parse_expression(keyword, "돌려줄 값이 없음"), keyword.line)

    # 문법 규칙: 식(계산 순서: 항을 먼저 묶고 더하기는 나중)
    def parse_expression(self, owner, missing_message):
        if self.peek_kind() == NOT:
            operator = self.advance()
            expr = self.parse_expression(operator, "비교할 값이 없음")
            return Not(expr, operator.line)
        
        return self.parse_comparison(owner, missing_message)

    def parse_comparison(self, owner, missing_message):
        node = self.parse_sum(owner, missing_message)

        # 비교가 나오면 오른쪽 덧셈식을 읽어 무끈다. 왼쪽부터 차례로 묶인다.
        while self.peek_kind() in COMPARISONS:
            operator = self.advance()
            right = self.parse_sum(operator, "비교할 값이 없음")
            node = COMPARISONS[operator.kind](node, right, operator.line)

        return node

    def parse_sum(self, owner, missing_message):
        node = self.parse_term(owner, missing_message)

        # 이야가 나오면 오른쪽 항을 읽어 더하기로 묶는다. 왼쪽부터 차례로 묶인다.
        while self.peek_kind() == ADD:
            operator = self.advance()
            right = self.parse_term(operator, "계산할 값이 없음")
            node = Add(node, right, operator.line)

        return node

    def parse_term(self, owner, missing_message):
        node = self.parse_value(owner, missing_message)

        while True:
            kind = self.peek_kind()

            if kind in VALUE_KINDS:
                right = self.parse_value(owner, missing_message)
                node = Multiply(node, right, right.line)

            elif kind == DIVIDE:
                operator = self.advance()
                right = self.parse_value(operator, "계산할 값이 없음")
                node = Divide(node, right, operator.line)
 
            elif kind == MODULO:
                operator = self.advance()
                right = self.parse_value(operator, "계산할 값이 없음")
                node = Modulo(node, right, operator.line)

            else:
                return node

    def parse_value(self, owner, missing_message):
        token = self.peek()

        if token is not None and token.kind == NUMBER:
            self.advance()
            return Number(token.value, token.line)
 
        if token is not None and token.kind == VARIABLE:
            self.advance()
            return Variable(token.value, token.line)

        if token is not None and token.kind == FUNCTION:
            self.advance()
            return self.parse_call(token)

        # 괄호가 없으므로 칸 수와 주소는 뒤의 덧셈식 전체 (비교 앞까지)
        if token is not None and token.kind == ALLOC:
            self.advance()
            return Alloc(self.parse_sum(token, "만들 칸 수가 없음"), token.line)

        if token is not None and token.kind == DEREF:
            self.advance()
            return Deref(self.parse_sum(token, "따라갈 주소가 없음"), token.line)

        if token is not None and token.kind == ADDRESS:
            self.advance()
            message = "주소를 얻을 곳은 변수 하나여야 함"
            target = self.expect(VARIABLE, message, token.line)
            if self.peek_kind() == DIVIDE: # 푸루우라처럼 붙여 쓴 경우
                raise UsagiError(message, token.line)
            return Address(target.value, token.line)
 
        raise UsagiError(missing_message, owner.line)

    def parse_call(self, function):
        """호출 = 함수 , { "후" , 식 }"""
        # 괄호가 없으므로 인자 식은 다음 후나 줄 끝까지 이어진다
        args = []
        while self.peek_kind() == ARGUMENT:
            marker = self.advance()
            args.append(self.parse_expression(marker, "넘길 값이 없음"))

        call = Call(function.value, args, function.line)
        self.calls.append(call)
        return call