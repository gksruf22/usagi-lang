# 출력 파일과 화면 설정
Output docs/images/error.gif

Set Shell "zsh"
Set FontFamily "D2Coding"
Set FontSize 22
Set Width 1100
Set Height 340
Set Padding 24
Set Theme "Catppuccin Mocha"
Set WindowBar Colorful
Set BorderRadius 10
Set TypingSpeed 35ms


# 준비 과정 (녹화에 안 나옴): 사람 말이 섞인 프로그램
Hide
Type `export PATH="$PWD/.venv/bin:$PATH" && PROMPT='$ ' PROMPT_EOL_MARK='' && cd $(mktemp -d) && printf '미야아아\n  야하 안녕\n야하핫\n' > bad.usagi && clear`
Enter
Show

# 본 장면: 우사기는 사람 말을 하지 않는다
Type "cat bad.usagi"
Enter
Sleep 1.5s
Type "usagi bad.usagi"
Enter
Sleep 2s
Type "usagi --unusagi bad.usagi"
Enter
Sleep 3s
