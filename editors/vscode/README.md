# UsagiLang (우사기랭) for VS Code

[우사기랭](https://github.com/gksruf22/usagi-lang) `.usagi` 파일을 위한 VS Code 확장입니다.

- 키워드 색칠: 블록·조건·반복, 입출력·메모리, 연산, 함수, 변수, 정수, 주석
- `미야아아`·`하?`·`푸루야`·`유후…` 줄과 짝이 되는 `야하핫`까지 접기
- 블록을 열면 다음 줄 자동 들여쓰기, `야하핫`·`하아?`를 치면 내어쓰기
- `Cmd+/`(Windows `Ctrl+/`)로 `푸루야우라우라` 주석 넣고 빼기
- 우사기 아이콘: 탐색기의 `.usagi` 파일 아이콘과 확장 목록 아이콘 (VS Code 1.64 이상)

## 설치

[릴리스](https://github.com/gksruf22/usagi-lang/releases)에서 `usagi-lang-*.vsix`를 받아
VS Code 명령 팔레트 → **Extensions: Install from VSIX...** 로 설치합니다.

직접 만들려면 이 폴더에서:

```
npx @vscode/vsce package --skip-license
```
