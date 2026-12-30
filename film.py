"""Local video to a single, navigable storyboard PDF."""

import argparse
import math
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import normalize

import cv2
from color_analysis_tool.extractors.clustering import extract_palette
from PIL import Image, ImageStat

from cuts import extract
from report import build


def measure(path):
    """Sample the middle still, keeping palette weights as fractions for drawing."""
    with Image.open(path) as frame:
        frame.thumbnail((320, 320))
        counts = {rgb: n for n, rgb in frame.getcolors(320 * 320)}
        colors = extract_palette(counts, k=5)
        total = sum(c.weight for c in colors)
        palette = [("#{:02X}{:02X}{:02X}".format(*c.rgb), c.weight / total) for c in colors]
        r, g, b = ImageStat.Stat(frame).mean
        brightness = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 2.55
        saturation = ImageStat.Stat(frame.convert("HSV")).mean[1] / 2.55
    return {"palette": palette, "brightness": brightness, "saturation": saturation}


def seconds(text):
    if not re.fullmatch(r"(?:\d+:){0,2}\d+(?:\.\d+)?", text):
        raise argparse.ArgumentTypeError("초 또는 분:초 형식으로 입력하세요.")
    parts = [float(x) for x in text.split(":")]
    if any(x >= 60 for x in parts[1:]) or not all(map(math.isfinite, parts)):
        raise argparse.ArgumentTypeError("유효하지 않은 시각입니다.")
    return sum(x * 60**i for i, x in enumerate(reversed(parts)))


EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".mxf", ".mts"}


def find_video():
    files = [
        p
        for d in (Path("input"), Path("."))
        if d.is_dir()
        for p in d.iterdir()
        if p.is_file() and p.suffix.lower() in EXTENSIONS and not p.name.startswith(".")
    ]
    if not files:
        raise ValueError("input 폴더에 영상 한 편을 넣거나 파일 경로를 지정하세요.")
    if len(files) > 1:
        raise ValueError("영상이 여러 편입니다. 분석할 영상의 경로를 지정하세요.")
    return files[0]


def analyze(source, work, args):
    if not source.is_file():
        raise ValueError(f"로컬 영상을 찾을 수 없습니다. {source}")
    if source.suffix.lower() not in EXTENSIONS:
        raise ValueError("로컬 동영상 파일을 지정하세요. H.264 MP4를 권장합니다.")
    frames = work / "frames"
    frames.mkdir()
    shots = extract(source.resolve(), frames, args.threshold, args.start, args.duration, args.cuts)
    for shot in shots:
        shot.update(measure(frames / shot["frames"][1]))
    name = normalize("NFC", " ".join((args.title or source.stem).split())).strip()
    return name or "Film Board", shots


def deliver(out, work, title, shots):
    out.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", title)[:64].strip(" .") or "Film Board"
    with TemporaryDirectory(dir=out, prefix=".build-") as tmp:
        pdf = Path(tmp) / "board.pdf"
        build(pdf, title, shots, work / "frames")
        # Reserve a new name atomically. Never overwrite an earlier report.
        number = 1
        while True:
            dest = out / (safe + ("" if number == 1 else f"-{number:02}") + ".pdf")
            try:
                dest.touch(exist_ok=False)
                break
            except FileExistsError:
                number += 1
        try:
            os.replace(pdf, dest)
        except OSError:
            dest.unlink(missing_ok=True)
            raise
    print(f"{len(shots)}샷 · {len(shots) + 1}쪽  {dest.resolve()}")
    return dest


def main():
    parser = argparse.ArgumentParser(
        description="영상 한 편을 한눈에 보는 첫 장과 샷별 팔레트 PDF로 만듭니다."
    )
    parser.add_argument("video", nargs="?", type=Path)
    parser.add_argument("--start", type=seconds, default=0.0, help="원본 시작 시각. 예: 01:15.5")
    parser.add_argument("--duration", type=seconds, help="분석 길이(초). 생략하면 끝까지")
    parser.add_argument("--threshold", type=float, default=25, help="컷 감지 기준. 낮을수록 민감합니다.")
    parser.add_argument(
        "--cuts", type=seconds, nargs="*", help="자동 검출 대신 사용할 원본 전환 시각 목록"
    )
    parser.add_argument("-o", "--out", type=Path, default=Path("output/pdf"), help="PDF를 저장할 폴더")
    parser.add_argument("--title", help="PDF 제목과 파일명. 기본값은 영상 이름")
    args = parser.parse_args()
    try:
        source = args.video or find_video()
        with TemporaryDirectory(prefix="film-board-") as tmp:
            work = Path(tmp)
            title, shots = analyze(source, work, args)
            deliver(args.out, work, title, shots)
    except (ValueError, OSError, cv2.error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
