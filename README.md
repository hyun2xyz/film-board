# Film Board

Turn a video on your computer into **one A4 storyboard PDF**. The first page shows the sequence at a glance. Select a frame to see that shot’s timing, stills and color palette on its own page.

[View the sample PDF](example/sample.pdf) · [Download the project ZIP](https://github.com/hyun2xyz/film-board/archive/refs/heads/main.zip)

[![A six-shot overview beside the detail page for shot 2, with three sailboat stills and five color swatches](example/preview.png)](example/sample.pdf)

## First time using Codex?

1. Install the [ChatGPT desktop app](https://chatgpt.com/download/), sign in and select **Codex**. See the [official quickstart](https://developers.openai.com/codex/quickstart/) if you need help.
2. Create a folder on your computer. Put **one video** in it, or leave it empty to try the sample.
3. Open that folder in Codex. Copy and send this message.

```text
Download https://github.com/hyun2xyz/film-board into a new subfolder named film-board.
Read AGENTS.md and A4.md there and set up the required tools.
Run film.py locally on the first 30 seconds of the video in the folder I opened.
If that folder has no video, use example/sample.mp4 from the project.
Keep the original unchanged. Do not upload the video or frames.
Give me one clickable link to the finished PDF.
```

Codex may ask for permission to download the project and its dependencies. Film Board processes the video locally. You can use it without typing terminal commands or setting up a separate analysis API key.

**Open your PDF** from the link in the reply or find it in `film-board/output/pdf/`. The 12-second sample produces **6 shots and 7 pages**. Repeat runs keep earlier PDFs and add a suffix such as `-02` to the new filename.

If Codex cannot download the project, [download the ZIP](https://github.com/hyun2xyz/film-board/archive/refs/heads/main.zip) and unzip it. Open the folder containing `AGENTS.md` in Codex and ask it to run the sample.

## Analyze another video

Open the project folder in Codex, put your video in `input/` and ask for the section you want. If there are several videos, include the filename.

- “Analyze the entire video.”
- “Make a PDF for 30 seconds starting at 01:10.”
- “The report shows too many cuts. Lower the detection sensitivity and run it again.”

If the video won’t open, try an MP4 encoded with H.264.

## What stays the same across videos?

Every report uses the same portrait A4 template and bundled Nanum Myeongjo fonts. The frames keep their original proportions, so the layout adapts to the video’s aspect ratio. The PDF uses short Korean labels, numbers and color codes, with no commentary.

- **Page 1** shows up to 24 thumbnails, or 20 when the width-to-height ratio is below 0.85. The color strip covers every shot. Wider sections mean longer shots.
- **Each shot gets a full page**, even when the overview skips its thumbnail. It shows three stills, timestamps, frame count, brightness, saturation and frame-to-frame change. Up to five colors from the middle frame appear with HEX, RGB and percentage of the frame.
- **Navigation** works in PDF readers that support internal links. Select a thumbnail or a section of the color strip to open a shot. Select `← 01` to return to the overview.

[Codex instructions](AGENTS.md) · [A4 layout and measurement rules](A4.md) · [Silent sample video](example/sample.mp4)

<details>
<summary>Run from a terminal</summary>

Use Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/). Run these commands from the project folder.

**macOS and Linux**

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python film.py example/sample.mp4
```

**Windows PowerShell**

```powershell
uv venv --python 3.12 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe film.py example/sample.mp4
```

Replace `example/sample.mp4` with your file path. Append `--start 01:10 --duration 30` for a 30-second excerpt. Omit both options for the full video.

Use the same Python executable with `film.py --help` to see all options or `-m unittest discover -s tests` to run the tests.

</details>

[PySceneDetect](https://github.com/Breakthrough/PySceneDetect) · [OpenCV](https://github.com/opencv/opencv-python) · [color-analysis-tool](https://github.com/MichailSemoglou/color-analysis-tool) · [Pillow](https://python-pillow.org/) · [ReportLab](https://www.reportlab.com/) · [Nanum Myeongjo](https://github.com/google/fonts/tree/main/ofl/nanummyeongjo) ([font license](fonts/OFL.txt))
