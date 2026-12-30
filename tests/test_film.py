"""Run with python -m unittest discover -s tests from the project root."""

import argparse
import re
import shutil
import unittest
from contextlib import chdir, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from cuts import extract
from film import deliver, find_video, measure, seconds
from report import percentages, stamp

EXAMPLE = Path(__file__).resolve().parents[1] / "example" / "sample.mp4"


class FilmTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.frames = self.folder / "frames"
        self.frames.mkdir()

    def test_automatic_cuts(self):
        shots = extract(EXAMPLE, self.frames)
        self.assertEqual([s["frame_count"] for s in shots], [48, 60, 36, 42, 54, 48])
        self.assertEqual([s["start"] for s in shots], [0, 2, 4.5, 6, 7.75, 10])
        self.assertEqual(shots[-1]["end"], 12)
        for s in shots:
            self.assertEqual(len(s["samples"]), 3)
            self.assertTrue(all(s["start"] <= t < s["end"] for t in s["samples"]))
            self.assertTrue(all((self.frames / name).is_file() for name in s["frames"]))

    def test_clip_and_manual_cuts_use_source_time(self):
        span = {"start": 1, "duration": 2}
        auto = extract(EXAMPLE, self.frames, **span)
        self.assertEqual([(s["start"], s["end"]) for s in auto], [(1, 2), (2, 3)])
        manual = extract(EXAMPLE, self.frames, cuts=[1.5, 2.5], **span)
        self.assertEqual([s["frame_count"] for s in manual], [12, 24, 12])
        self.assertEqual(len(extract(EXAMPLE, self.frames, cuts=[], **span)), 1)
        for cuts in ([0], [1.5, 1.501], [2.5, 1.5], [3]):
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                extract(EXAMPLE, self.frames, cuts=cuts, **span)

    def test_times(self):
        self.assertEqual(seconds("1:02:03.25"), 3723.25)
        self.assertEqual(seconds("75.25"), seconds("01:15.25"))
        self.assertEqual(stamp(59.9999), "01:00.000")
        for bad in ["-1", "00:60", "nan", ""]:
            with self.assertRaises(argparse.ArgumentTypeError):
                seconds(bad)
        for args in [{"duration": 0}, {"start": 13}, {"threshold": float("nan")}]:
            with self.assertRaises(ValueError):
                extract(EXAMPLE, self.frames, **args)

    def test_colors(self):
        path = self.folder / "red.png"
        Image.new("RGB", (48, 100), "#FF0000").save(path)
        info = measure(path)
        self.assertEqual(info["palette"], [("#FF0000", 1.0)])
        self.assertAlmostEqual(info["brightness"], 21.26)
        self.assertAlmostEqual(info["saturation"], 100)
        self.assertEqual(percentages([("x", 1 / 3)] * 3), ["33.4%", "33.3%", "33.3%"])

    def test_only_one_input(self):
        with chdir(self.folder):
            Path("input").mkdir()
            with self.assertRaises(ValueError):
                find_video()
            movie = Path("input/바다 풍경.MP4")
            shutil.copyfile(EXAMPLE, movie)
            self.assertEqual(find_video(), movie)
            Path("other.mov").touch()
            with self.assertRaises(ValueError):
                find_video()

    def test_one_frame_and_non_destructive_pdf(self):
        shots = extract(EXAMPLE, self.frames, duration=0.01)
        self.assertIsNone(shots[0]["change"])
        shots[0].update(measure(self.frames / shots[0]["frames"][1]))
        out = self.folder / "out"
        with redirect_stdout(StringIO()):
            first = deliver(out, self.folder, "바다 풍경", shots)
            data = first.read_bytes()
            self.assertTrue(data.startswith(b"%PDF-"))
            self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", data)), 2)
            self.assertEqual(list(out.iterdir()), [first])
            second = deliver(out, self.folder, "바다 풍경", shots)
            self.assertEqual(second.name, "바다 풍경-02.pdf")
            self.assertEqual(data, first.read_bytes())
