# sound test: 실제 소리는 내지 않고 어떤 소리를 고르는지만 확인

import sys

import pytest

import usagi.cli
import usagi.sound
from usagi.sound import ERROR, SUCCESS


def test_소리_파일이_있음():
    assert SUCCESS.is_file() and ERROR.is_file()


@pytest.mark.parametrize(
    "source, sound",
    [
        ("미야아아\n야하 우라\n야하핫\n", SUCCESS),
        ("미야아아\n야하 우라루\n야하핫\n", ERROR),
    ],
)
def test_실행_소리(tmp_path, monkeypatch, source, sound):
    played = []
    monkeypatch.setattr(usagi.cli, "play", played.append)
    path = tmp_path / "test.usagi"
    path.write_text(source, encoding="utf-8")

    usagi.cli.main([str(path)])
    usagi.cli.main(["--quiet", str(path)])  # --quiet면 소리 없음
    usagi.cli.main(["convert", "a"])  # 변환기는 소리 없음
    assert played == [sound]


def test_재생_프로그램이_없으면_조용히_넘어감(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(usagi.sound.shutil, "which", lambda name: None)
    usagi.sound.play(SUCCESS)  # 에러 없이 끝나야 함
