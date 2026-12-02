# usagi lang memory: 블록과 포인터 (7단계)

from usagi.errors import UsagiError

class Block:
    """츠츠우라우라로 만든 칸들. 번호는 만든 순서이고 다시 쓰지 않는다 (해제 후 접근을 잡기 위해)"""

    def __init__(self, number, size):
        self.number = number
        self.size = size
        self.cells = {} # 칸 번호 → 값. 넣은 적 없는 칸은 0 (큰 블록도 메모리를 바로 차지하지 않게)
        self.freed = False

    def check(self, offset, line):
        if self.freed:
            raise UsagiError("이미 해제한 블록에 접근함", line)
        if not 0 <= offset < self.size:
            raise UsagiError(f"{self.size}칸짜리 블록의 {offset + 1}번째 칸에 접근함", line)

    def read(self, offset, line):
        self.check(offset, line)
        return self.cells.get(offset, 0)

    def write(self, offset, value, line):
        self.check(offset, line)
        self.cells[offset] = value

    def describe(self, offset):
        return f"<블록 {self.number} + {offset}>"

    def free(self, offset, line):
        if self.freed:
            raise UsagiError("이미 해제한 블록을 또 해제함", line)
        if offset != 0:
            raise UsagiError("블록의 첫 칸이 아닌 곳을 해제함", line)
        self.freed = True

class Pointer:
    """몇 번 블록의 몇 번째 칸. 정수와 다른 종류의 값이다.
    block은 츠츠우라우라로 만든 Block이거나, 8단계의 변수 블록(Environment)이다"""

    __slots__ = ("block", "offset")

    def __init__(self, block, offset):
        self.block = block
        self.offset = offset

    def moved(self, count):
        return Pointer(self.block, self.offset + count)

    def read(self, line):
        return self.block.read(self.offset, line)

    def write(self, value, line):
        self.block.write(self.offset, value, line)

    def __eq__(self, other):
        # 같은 블록의 같은 칸이면 같다. 정수(빈 포인터 포함)와는 언제나 다르다
        return isinstance(other, Pointer) and self.block is other.block and self.offset == other.offset

    def __hash__(self):
        return hash((id(self.block), self.offset))

    def __str__(self):
        return self.block.describe(self.offset)

    __repr__ = __str__
