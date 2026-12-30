# Film Board

영상 한 편을 **A4 PDF 한 개**로 만듭니다. 첫 장에서 전체 샷의 흐름을 보고, 화면을 누르면 해당 샷의 프레임과 팔레트가 크게 열립니다.

[예제 PDF 보기](example/sample.pdf) · [프로젝트 ZIP 받기](https://github.com/hyun2xyz/film-board/archive/refs/heads/main.zip)

[![첫 장의 6샷과 두 번째 샷의 프레임·대표색 5개가 나란히 보이는 예제](example/preview.png)](example/sample.pdf)

## Codex가 처음이라면

1. 컴퓨터에 [ChatGPT 데스크톱 앱](https://chatgpt.com/download/)을 설치하고 로그인합니다. 앱에서 **Codex**를 선택합니다. [공식 시작 안내](https://developers.openai.com/codex/quickstart/)
2. 컴퓨터에 새 폴더를 만들고 분석할 영상 **한 편**을 넣습니다. 예제로 먼저 해보려면 비워 두세요.
3. Codex에서 그 폴더를 열고 아래 문장을 복사해 보냅니다.

```text
https://github.com/hyun2xyz/film-board 를 이 폴더 안의 film-board 폴더에 받아 줘.
AGENTS.md를 읽고 필요한 도구를 설치해 줘.
내가 넣은 영상의 첫 30초를 로컬에서 분석해 줘. 영상이 없으면 예제 영상을 써 줘.
원본은 그대로 두고 결과 PDF 한 개만 열 수 있게 링크로 줘.
```

첫 실행에는 코드와 분석 도구를 내려받을 권한이 필요할 수 있습니다. 분석 프로그램은 컴퓨터에서 실행되며 영상을 업로드하지 않습니다. 터미널에 명령어를 입력하거나 별도 분석 API 키를 만들 필요가 없습니다.

**결과**는 답변의 링크나 `film-board/output/pdf/`에서 엽니다. 예제는 12초, 6샷, 총 7쪽입니다. 같은 영상을 다시 분석하면 파일명에 `-02`처럼 번호가 붙습니다.

## 다음 영상부터

`film-board` 폴더를 열고 `input`에 영상을 넣은 뒤 원하는 구간을 말하세요.

- “이 영상 전체를 분석해 줘.”
- “1분 10초부터 30초만 PDF로 만들어 줘.”
- “컷이 너무 잘게 나뉘었어. 감도를 낮춰서 다시 만들어 줘.”

저장소를 직접 받기 어려우면 위 **프로젝트 ZIP 받기**를 누르고 압축을 풉니다. `AGENTS.md`가 보이는 폴더를 Codex에서 열고 “예제 영상으로 실행해 줘”라고 보내세요. 영상이 열리지 않을 때는 H.264로 저장한 MP4를 권장합니다.

## PDF 읽기

첫 장 하단의 색 띠는 샷이 길수록 가로로 길어집니다. 긴 영상은 첫 장에 최대 24개의 대표 화면을 고르고, 상세 페이지에는 모든 샷을 싣습니다. 각 샷의 큰 색상표에는 중간 프레임에서 뽑은 최대 5색의 HEX, RGB, 면적 비율이 표시됩니다. 왼쪽 아래 `← 01`을 누르면 첫 장으로 돌아갑니다.

[실행 규칙](AGENTS.md) · [A4 조판과 수치 기준](A4.md) · [무음 예제 영상](example/sample.mp4)

<details>
<summary>직접 실행하는 경우</summary>

Python 3.12와 [uv](https://docs.astral.sh/uv/getting-started/installation/)가 있으면 프로젝트 폴더에서 실행합니다. Windows에서는 `.venv/bin/python`을 `.venv\Scripts\python.exe`로 바꾸세요.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python film.py example/sample.mp4
.venv/bin/python film.py "input/movie.mp4" --start 01:10 --duration 30
```

`film.py --help`로 옵션을 확인할 수 있습니다. 테스트는 `.venv/bin/python -m unittest discover -s tests`로 실행합니다.

</details>

[PySceneDetect](https://github.com/Breakthrough/PySceneDetect) · [OpenCV](https://github.com/opencv/opencv-python) · [color-analysis-tool](https://github.com/MichailSemoglou/color-analysis-tool) · [Pillow](https://python-pillow.org/) · [ReportLab](https://www.reportlab.com/) · [나눔명조](https://github.com/google/fonts/tree/main/ofl/nanummyeongjo) ([OFL](fonts/OFL.txt))
