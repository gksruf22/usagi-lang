# 출력 파일과 화면 설정
Output docs/images/factorial.gif

Set Shell "zsh"
Set FontFamily "D2Coding"
Set FontSize 22
Set Width 1100
Set Height 560
Set Padding 24
Set Theme "Catppuccin Mocha"
Set WindowBar Colorful
Set BorderRadius 10
Set TypingSpeed 35ms


# 준비 과정 (녹화에 안 나옴)
Hide
Type `export PATH="$PWD/.venv/bin:$PATH" && PROMPT='$ ' PROMPT_EOL_MARK='' && clear`
Enter
Show

# 본 장면: 재귀 팩토리얼 코드와 실행
Type "cat examples/step6/factorial.usagi"
Enter
Sleep 3s
Type "echo 20 | usagi examples/step6/factorial.usagi"
Enter
Sleep 3s
