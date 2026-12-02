# usagi lang variable storage

from usagi.errors import UsagiError
from usagi.keywords import ALLOC_WORD, VARIABLE_HEAD, VARIABLE_UNIT

def variable_name(index):
    return VARIABLE_HEAD + VARIABLE_UNIT * index

class Environment:
    """함수 호출 한 번(또는 메인 블록)의 변수들.

    8단계부터는 포인터가 가리킬 수 있는 블록이기도 하다: n번째 칸(offset n-1) = n번 변수.
    함수가 끝나면 freed가 되어, 그 변수를 가리키던 포인터를 잡아낸다.
    """

    def __init__(self, owner):
        self.owner = owner # 함수 이름 (포인터 출력용)
        self.values = {}
        self.freed = False

    def get(self, index, line):
        if index not in self.values:
            raise UsagiError(f"아직 값을 넣지 않은 변수: {variable_name(index)}", line)
        return self.values[index]

    def set(self, index, value):
        self.values[index] = value

    # 포인터로 접근 (memory.Block과 같은 모양)
    def check(self, offset, line):
        if self.freed:
            raise UsagiError("이미 끝난 함수의 변수에 접근함", line)
        if offset < 0:
            raise UsagiError(f"{variable_name(1)}보다 앞의 변수에 접근함", line)

    def read(self, offset, line):
        self.check(offset, line)
        return self.get(offset + 1, line)

    def write(self, offset, value, line):
        self.check(offset, line)
        self.set(offset + 1, value)

    def free(self, offset, line):
        raise UsagiError(f"{ALLOC_WORD}로 만든 블록이 아님", line)

    def describe(self, offset):
        return f"<{self.owner}의 {offset + 1}번 변수>"
