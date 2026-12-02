# usagi lang converter: 텍스트 → 그 텍스트를 출력하는 우사기랭 코드

from usagi.errors import UsagiError
from usagi.interpreter import MAX_CHAR_CODE, MIN_CHAR_CODE, SURROGATE_END, SURROGATE_START
from usagi.keywords import (
    ADD_WORD,
    BLOCK_END_WORD,
    MAIN_WORD,
    NUMBER_HEAD,
    POSITIVE_UNIT,
    PRINT_CHAR_WORD,
)

# 더하기로 쪼갤 때 시험할 작은 수의 범위. 넓힐수록 코드는 짧아지고 계산은 느려진다.
# 32: 한글 전체 평균 약 75자, 계산 1초 이내
MAX_ADDEND = 32

def convert(text):
    codes = [code_of(char) for char in text]
    numbers = number_codes(max(codes, default=0))
    lines = [MAIN_WORD]
    lines += [f"  {PRINT_CHAR_WORD} {numbers[code]}" for code in codes]
    lines.append(BLOCK_END_WORD)
    return "\n".join(lines) + "\n"

def code_of(char):
    code = ord(char)
    if code < MIN_CHAR_CODE or code > MAX_CHAR_CODE or SURROGATE_START <= code <= SURROGATE_END:
        raise UsagiError(f"우사기랭으로 출력할 수 없는 글자: U+{code:04X}")
    return code

def number_codes(limit):
    """1부터 limit까지 각 수를 가장 짧게 쓰는 우사기랭 식 (글자 수 기준).

    세 가지 중 짧은 것: 라를 늘어놓기 / 두 수의 곱 / 두 수의 합.
    ponytail: 곱은 모든 약수, 합은 작은 수(MAX_ADDEND 이하)만 시험하는 휴리스틱이라 가장 짧다는 보장은 없다
    """
    # 약수 목록 (체 방식)
    divisors = [[] for _ in range(limit + 1)]
    small = 2
    while small * small <= limit:
        for number in range(small * small, limit + 1, small):
            divisors[number].append(small)
        small += 1

    # term: 더하기가 없는 식 (곱하기의 재료). 더하기가 섞이면 계산 순서 때문에 곱할 수 없다
    term = [NUMBER_HEAD] * (limit + 1)
    best = [NUMBER_HEAD] * (limit + 1)
    for number in range(1, limit + 1):
        shortest = NUMBER_HEAD + POSITIVE_UNIT * number
        for small in divisors[number]:
            candidate = f"{term[small]} {term[number // small]}"
            if len(candidate) < len(shortest):
                shortest = candidate
        term[number] = shortest

        for addend in range(1, min(MAX_ADDEND, number - 1) + 1):
            candidate = f"{best[number - addend]} {ADD_WORD} {best[addend]}"
            if len(candidate) < len(shortest):
                shortest = candidate
        best[number] = shortest
    return best
