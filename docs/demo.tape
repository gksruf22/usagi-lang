# 출력 파일과 화면 설정
Output docs/images/demo.gif

Set Shell "zsh"
Set FontFamily "D2Coding"
Set FontSize 22
Set Width 1100
Set Height 440
Set Padding 24
Set Theme "Catppuccin Mocha"
Set WindowBar Colorful
Set BorderRadius 10
Set TypingSpeed 35ms

# 준비 과정 (녹화에 안 나옴)
Hide
Type `export PATH="$PWD/.venv/bin:$PATH" && PROMPT='$ ' PROMPT_EOL_MARK='' && cd $(mktemp -d) && clear`
Enter
Show

# 본 장면
Type 'usagi convert "우사기" > usagi.usagi'
Enter
Sleep 800ms
Type "cat usagi.usagi"
Enter
Sleep 2.5s
Type "usagi usagi.usagi"
Enter
Sleep 3s
