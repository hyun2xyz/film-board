# Film Board

이 폴더에서 영상 분석, 샷 분할, 스토리보드나 팔레트를 요청받으면 아래 순서로 처리한다. 사용자가 터미널을 쓸 필요가 없도록 설치와 실행을 맡는다.

## 원본과 결과

- [A4.md](A4.md)의 A4 세로 명조 조판을 따른다. 첫 장에 전체 요약, 이후 샷마다 한 장을 쓴다. **결과는 영상 한 편당 PDF 한 개**다.
- 화면과 색상표, 제목, 짧은 항목명, 단위, 수치만 넣는다. 요약문, 해석, 감상, 범례 문장, 사용법을 PDF에 쓰지 않는다.
- 원본은 로컬에서 읽기만 한다. 영상, 음원, 프레임, 결과물은 전송하거나 Git에 넣지 않는다. 웹 서버와 외부 영상 분석 API를 사용하지 않는다.
- 지정된 파일을 우선한다. 경로가 없으면 `input/`과 프로젝트 바로 아래에서 영상을 찾는다. 하나면 그대로 실행하고, 여러 개면 파일을 선택하도록 묻는다. 예제를 요청했을 때만 `example/sample.mp4`를 쓴다.

## 처음 한 번

프로젝트 루트에서 실행한다. 기존 환경이 작동하면 다시 설치하지 않는다. 아래 `<python>`은 macOS·Linux에서 `.venv/bin/python`, Windows에서 `.venv\Scripts\python.exe`다.

1. `uv`가 있으면 `uv venv --python 3.12 .venv`와 `uv pip install --python <python> -r requirements.txt`를 실행한다.
2. `uv` 없이 Python 3.12가 있으면 `python3.12 -m venv .venv` 또는 Windows의 `py -3.12 -m venv .venv` 뒤에 `<python> -m pip install -r requirements.txt`를 실행한다.
3. 둘 다 없으면 [uv 공식 배포본](https://github.com/astral-sh/uv/releases)에서 운영체제와 CPU에 맞는 압축 파일을 받아 체크섬을 대조하고 `.tools/`에 풀어 1번을 진행한다. 시스템 Python이나 셸 설정은 바꾸지 않는다. 설치에 네트워크 권한이 필요하면 용도를 짧게 알린다.

## 실행과 확인

- 기본은 `<python> film.py`로 전체 분석이다. 파일을 지정하면 `<python> film.py "영상 경로"`, 첫 30초는 `--duration 30`, 1분부터 30초는 `--start 01:00 --duration 30`을 붙인다. 예제는 `<python> film.py example/sample.mp4`다.
- 컷이 너무 많으면 `--threshold`를 25보다 높이고, 놓치면 낮춘다. 사용자가 경계를 정하면 `--cuts 3.5 8 12.25`처럼 원본 기준 전환 시각만 순서대로 준다. `--cuts`만 붙이면 구간 전체가 한 샷이다.
- 출력 경로와 PDF가 열리는지, 쪽 수가 샷 수보다 하나 많은지 확인한다. 수정 시 원본과 기존 결과를 보존한다. 최종 답변에는 이번 PDF 한 개만 바로 열 수 있게 연결한다. 임시 이미지나 별도 분석 문서는 전달하지 않는다.
