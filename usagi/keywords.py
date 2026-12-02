# usagi lang keywords

# 1. 토큰 종류 이름

# 1단계
MAIN = "MAIN" # 메인 블록 시작
BLOCK_END = "BLOCK_END" # 블록 끝
PRINT = "PRINT" # 숫자 출력(줄바꿈)
PRINT_NO_NEWLINE = "PRINT_NO_NEWLINE" # 숫자 출력
PRINT_CHAR = "PRINT_CHAR" # 글자 출력
NUMBER = "NUMBER" # 정수
NEWLINE = "NEWLINE" # 줄끝(lexer가 줄마다 넣음)

# 2단계
VARIABLE = "VARIABLE" # 변수
ASSIGN = "ASSIGN" # 대입
INPUT_INT = "INPUT_INT" # 정수 입력
ADD = "ADD" # 더하기
MODULO = "MODULO" # 나머지
DIVIDE = "DIVIDE" # 나누기(키워드가 아니라 lexer가 붙여 쓴 단어를 자른 자리에 넣음)

# 3단계
EQUAL = "EQUAL" # 같다
GREATER = "GREATER" # 크다
LESS = "LESS" # 작다
NOT = "NOT" # 아니다
IF = "IF" # 조건문 시작
ELSE = "ELSE" # 아니면
WHILE = "WHILE" # 반복문 시작
BREAK = "BREAK" # 반복 탈출
CONTINUE = "CONTINUE" # 다음 반복으로

# 6단계
FUNCTION = "FUNCTION" # 함수 번호 (정의와 호출에 같이 씀)
ARGUMENT = "ARGUMENT" # 인자 앞에 붙는 후
RETURN = "RETURN" # 반환

# 7단계
ALLOC = "ALLOC" # 블록 만들기
FREE = "FREE" # 블록 해제
DEREF = "DEREF" # 주소 따라가기 (역참조)
INPUT_STR = "INPUT_STR" # 문자열 입력
PRINT_STR = "PRINT_STR" # 문자열 출력

# 8단계
ADDRESS = "ADDRESS" # 변수의 주소

# 2. 키워드 철자

MAIN_WORD = "미야아아"
BLOCK_END_WORD = "야하핫"
PRINT_CHAR_WORD = "루루루루루"
ADD_WORD = "이야"
ASSIGN_WORD = "흐응"
INPUT_INT_WORD = "쥬르리"
IF_WORD = "하?"
ELSE_WORD = "하아?"
WHILE_WORD = "푸루야"
BREAK_WORD = "하아아앗!"
CONTINUE_WORD = "으핫!"
ARGUMENT_WORD = "후"
RETURN_WORD = "야아아앗!"
ALLOC_WORD = "츠츠우라우라"
FREE_WORD = "야다"
DEREF_WORD = "야푸"
INPUT_STR_WORD = "우아"
PRINT_STR_WORD = "야하야하야하"
ADDRESS_WORD = "이-"

# 3. 키워드 표

KEYWORDS = {
    MAIN_WORD: MAIN,
    BLOCK_END_WORD: BLOCK_END,
    "야하": PRINT,
    "야핫": PRINT_NO_NEWLINE,
    PRINT_CHAR_WORD: PRINT_CHAR,
    ASSIGN_WORD: ASSIGN,
    INPUT_INT_WORD: INPUT_INT,
    ADD_WORD: ADD,
    "핫": MODULO,
    "우나": EQUAL,
    "우-라-": GREATER,
    "-라-우": LESS,
    "우-이-": NOT,
    IF_WORD: IF,
    ELSE_WORD: ELSE,
    WHILE_WORD: WHILE,
    BREAK_WORD: BREAK,
    CONTINUE_WORD: CONTINUE,
    ARGUMENT_WORD: ARGUMENT,
    RETURN_WORD: RETURN,
    ALLOC_WORD: ALLOC,
    FREE_WORD: FREE,
    DEREF_WORD: DEREF,
    INPUT_STR_WORD: INPUT_STR,
    PRINT_STR_WORD: PRINT_STR,
    ADDRESS_WORD: ADDRESS,
}

# 4. 정수와 변수를 만드는 글자(lexer가 글자 수를 셀 때 쓴다)

NUMBER_HEAD = "우" # 정수 첫 글자
POSITIVE_UNIT = "라" # 개수만큼 +1
NEGATIVE_UNIT = "루" # 개수만큼 -1
VARIABLE_HEAD = "푸" # 변수 첫 글자
VARIABLE_UNIT = "루" # 개수 = 변수 번호
FUNCTION_HEAD = "유" # 함수 첫 글자
FUNCTION_UNIT = "후" # 개수 = 함수 번호

# 5. 주석 시작 글자

COMMENT_PREFIX = "푸루야우라우라"

# 6. 길이순 키워드 목록

KEYWORDS_BY_LENGTH = sorted(KEYWORDS, key=len, reverse=True)