# usagi lang 실행 소리: 정상 실행이 끝나면 "우나", 에러가 나면 "하아" (--quiet로 끔)

import shutil
import subprocess
import sys
from pathlib import Path

SOUNDS = Path(__file__).parent / "sounds"
SUCCESS = SOUNDS / "una.wav"
ERROR = SOUNDS / "haa.wav"

# 운영체제에 들어 있는 재생 프로그램 (macOS, Linux). Windows는 파이썬의 winsound를 쓴다
PLAYERS = (["afplay"], ["aplay", "-q"], ["paplay"])

def play(path):
    # 소리를 낼 수 없는 환경이면 조용히 넘어간다 (소리 때문에 실행이 실패하면 안 된다)
    try:
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME) # 1초가 안 되는 소리가 끝날 때까지 기다림
            return
        for player in PLAYERS:
            if shutil.which(player[0]):
                # 기다리지 않는다: 우사기랭이 먼저 끝나도 소리는 끝까지 난다
                subprocess.Popen(
                    [*player, str(path)],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return
    except (OSError, RuntimeError):
        pass
