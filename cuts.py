"""Detect shot boundaries, then save three time-based samples per shot."""

import itertools
from array import array
from bisect import bisect_left, bisect_right
from collections import defaultdict
from contextlib import contextmanager
from math import isfinite
from pathlib import Path

import cv2
from scenedetect import ContentDetector, FrameTimecode


@contextmanager
def _video(source):
    video = cv2.VideoCapture(str(source))
    try:
        if not video.isOpened():
            raise ValueError(f"영상을 열 수 없습니다. {source}")
        video.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)
        yield video
    finally:
        video.release()


def _resize(image, limit):
    height, width = image.shape[:2]
    scale = limit / max(height, width)
    if scale >= 1:
        return image
    size = max(1, round(width * scale)), max(1, round(height * scale))
    return cv2.resize(image, size, interpolation=cv2.INTER_AREA)


def _new_shot(previous, current, delta):
    # Near-grey noise can flip HSV hue. Lightning can change brightness while
    # preserving the spatial pattern of the shot. Check only candidate cuts.
    if delta < 8:
        return False
    before, after = (cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in (previous, current))
    if abs(before.mean() - after.mean()) > 20 and min(before.std(), after.std()) > 3:
        similarity = cv2.matchTemplate(before, after, cv2.TM_CCOEFF_NORMED).item()
        return similarity < 0.5
    return True


def _scan(source, threshold, start, end, manual):
    """Use presentation times from the first frame, even if the input has a time offset."""
    detector = ContentDetector(threshold=threshold, min_scene_len=1)
    automatic, times, deltas = [], array("d"), array("d")
    previous = None
    with _video(source) as video:
        fps = video.get(cv2.CAP_PROP_FPS)
        if not isfinite(fps) or fps <= 0:
            raise ValueError("영상의 프레임률을 읽을 수 없습니다.")
        base = FrameTimecode(0, fps=fps)
        while video.grab():
            pts = video.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if not times:
                origin = pts if isfinite(pts) else 0.0
            t = pts - origin
            if not isfinite(t) or (times and t <= times[-1]):
                t = times[-1] + 1 / fps if times else 0.0
            index = len(times)
            times.append(t)
            if t + 1e-7 < start:
                continue
            if t + 1e-7 >= end:
                break
            ok, image = video.retrieve()
            if not ok:
                raise OSError(f"{index}번 프레임을 읽을 수 없습니다.")
            frame = _resize(image, 320)
            if previous is None:
                first = index
            candidate = manual is None and detector.process_frame(base + index, frame)
            delta = 0
            if previous is not None:
                delta = sum(cv2.mean(cv2.absdiff(frame, previous))[:3]) / 3
                if candidate and _new_shot(previous, frame, delta):
                    automatic.append(index)
            deltas.append(delta)
            previous = frame
    if previous is None:
        raise ValueError(
            "선택한 구간에 읽을 수 있는 프레임이 없습니다. 영상 길이와 시작 시각을 확인하세요."
        )
    last = first + len(deltas)
    if last == len(times):
        # Last-frame duration is not exposed by OpenCV.
        interval = times[-1] - times[-2] if len(times) > 1 else 1 / fps
        times.append(times[-1] + interval)
    if manual is not None:
        automatic = []
        for t in manual:
            if not isfinite(t) or not times[first] < t < times[last]:
                raise ValueError("지정한 컷 시각은 분석 구간 안에 있어야 합니다.")
            i = bisect_left(times, t)
            if t - times[i - 1] < times[i] - t:
                i -= 1
            if i <= (automatic[-1] if automatic else first) or i >= last:
                raise ValueError("컷 시각은 서로 다른 프레임으로 오름차순 지정하세요.")
            automatic.append(i)
    return [first, *automatic, last], times, deltas


def extract(
    source: Path, frames: Path, threshold=25.0, start=0.0, duration=None, cuts=None
) -> list[dict]:
    if not isfinite(threshold) or threshold <= 0:
        raise ValueError("컷 감지 기준은 0보다 큰 수여야 합니다.")
    if (
        not isfinite(start)
        or start < 0
        or (duration is not None and (not isfinite(duration) or duration <= 0))
    ):
        raise ValueError("시작 시각은 0 이상, 분석 길이는 0보다 큰 수여야 합니다.")
    stop = start + duration if duration is not None else float("inf")
    boundaries, times, deltas = _scan(source, threshold, start, stop, cuts)
    first = boundaries[0]
    shots, targets = [], defaultdict(list)
    for number, (a, b) in enumerate(itertools.pairwise(boundaries), 1):
        t0, t1 = times[a], times[b]
        names = [f"{number:04d}{suffix}.jpg" for suffix in "abc"]
        amount = sum(deltas[a - first + 1 : b - first]) / (b - a - 1) / 2.55 if b - a > 1 else None
        sample_times = []
        pad = int(b - a >= 5)
        for name, fraction in zip(names, (0.2, 0.5, 0.8)):
            t = t0 + fraction * (t1 - t0)
            index = bisect_right(times, t + 1e-9, a, b) - 1
            index = max(a + pad, min(index, b - pad - 1))
            targets[index].append(name)
            sample_times.append(round(times[index], 6))
        shots.append(
            {
                "id": number,
                "start": round(t0, 6),
                "end": round(t1, 6),
                "frames": names,
                "samples": sample_times,
                "change": amount,
                "frame_count": b - a,
            }
        )

    # Sequential decoding avoids inaccurate seeks and keeps only one image at a time.
    with _video(source) as video:
        for index in range(max(targets) + 1):
            if not video.grab():
                raise OSError(f"{index}번 프레임에서 영상이 예기치 않게 끝났습니다.")
            if index not in targets:
                continue
            ok, image = video.retrieve()
            if not ok:
                raise OSError(f"{index}번 프레임을 추출할 수 없습니다.")
            image = _resize(image, 1440 if any(n.endswith("b.jpg") for n in targets[index]) else 800)
            for name in targets[index]:
                ok, blob = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 94])
                if not ok:
                    raise OSError(f"프레임을 저장할 수 없습니다. {name}")
                (frames / name).write_bytes(blob.tobytes())
    return shots
