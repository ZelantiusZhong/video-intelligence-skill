"""Offline integration tests. All media is generated in temporary directories."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from vis.common import MODES, Failure, configure, stamp
from vis.common import execute as original
from vis.pipeline import process
from vis.source import validate_url
from vis.speech import Whisper, captions, channel_hint, choose_caption, windows


class LocalTest(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory()
        self.addCleanup(box.cleanup)
        self.root = Path(box.name)
        self.audio = self.root / "sample '$&.wav"
        with wave.open(str(self.audio), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", ""))
            f.writeframes(bytes(16000 * 2 * 11))
        self.cfg = configure(
            None,
            dict(
                output=str(self.root / "jobs"),
                model=str(self.audio),
                chunk=5,
                ocr=False,
            ),
        )
        self.engine = Whisper(self.cfg)

    def run_job(self, path=None):
        return process(str(path or self.audio), self.cfg, self.engine)

    def test_config(self):
        cfg = configure(ROOT / "examples/config.example.json", dict(threads=2))
        self.assertEqual(cfg["threads"], 2)
        for key, value in [
            ("chunk", 0),
            ("scene", float("nan")),
            ("threads", True),
            ("speech", "cloud"),
        ]:
            with self.assertRaises(ValueError):
                configure(None, {key: value})
        for mode in MODES:
            self.assertEqual(configure(None, dict(mode=mode))["mode"], mode)

    def test_pause_windows(self):
        signal = np.ones(40 * 16000, dtype=np.float32)
        signal[8 * 16000 : 10 * 16000] = 0
        spans = list(windows(signal))
        self.assertEqual(spans[0], (0, 9 * 16000))
        self.assertEqual(sum(end - start for start, end in spans), len(signal))
        self.assertTrue(all(end > start and end - start <= 30 * 16000 for start, end in spans))

    def test_clock(self):
        self.assertEqual(stamp(3599.9999), "01:00:00.000")
        self.assertEqual(stamp(360000.25), "100:00:00.250")

    def test_vtt(self):
        vtt = self.audio.with_suffix(".vtt")
        vtt.write_text(
            "WEBVTT\n\n1\n00:00.200 --> 00:09.740 align:start\n<v Amy>Hello &amp; <b>thanks</b>\nagain\n"
        )
        result = self.run_job()
        row = json.loads((Path(result["folder"]) / "evidence.json").read_text())["segments"][0]
        self.assertEqual(row["speaker"], "Amy")
        self.assertEqual(row["text"], "Hello & thanks again")
        self.assertEqual(result["source"], "captions")
        self.assertIsNone(row["confidence"])

    def test_srt(self):
        p = self.audio.with_suffix(".srt")
        p.write_text(
            "1\n00:00:02,500 --> 00:00:20,000\n今天\n\n2\n00:01:00,000 --> 00:01:02,000\nbad"
        )
        rows = captions(p, 11)
        self.assertEqual([(r["start"], r["end"]) for r in rows], [(2.5, 11)])
        self.assertIn(
            "00:00:02,500 --> 00:00:11,000",
            (Path(self.run_job()["folder"]) / "transcript.srt").read_text(),
        )

    def test_incomplete_caption_falls_back(self):
        p = self.audio.with_suffix(".srt")
        p.write_text("1\n00:00:00,000 --> 00:00:02,000\none")
        self.assertEqual(choose_caption([p], self.cfg, 99, False), (None, []))
        self.cfg["speech"] = "captions"
        self.assertEqual(choose_caption([p], self.cfg, 99, False)[0], p)
        self.assertRaises(Failure, choose_caption, [], self.cfg, 99, False)

    def test_direction(self):
        stereo = np.ones((1000, 2))
        self.assertIsNone(channel_hint(stereo, 0, 1))
        stereo[:, 0] = 0
        self.assertEqual(channel_hint(stereo, 0, 1), "右声道?")
        self.assertIsNone(channel_hint(stereo[:, :1], 0, 1))

    def test_silence_resume(self):
        first = self.run_job()
        folder = Path(first["folder"])
        self.assertEqual(first["segments"], 3)
        data = json.loads((folder / "evidence.json").read_text())
        self.assertTrue(all(r["low"] for r in data["segments"]))
        self.assertEqual(data["segments"][-1]["end"], 11)
        self.cfg["mode"] = "financial"
        self.assertEqual(self.run_job()["cache"]["speech"], 3)
        next(folder.parent.glob("audio-*/00001.json")).write_text("{")
        self.assertEqual(self.run_job()["cache"]["speech"], 2)
        self.cfg["language"] = "fr"
        self.assertEqual(self.run_job()["cache"]["speech"], 0)

    def test_interruption(self):
        original = self.engine.transcribe

        def crash(path, start, *rest):
            if start == 5:
                raise KeyboardInterrupt()
            return original(path, start, *rest)

        with patch.object(self.engine, "transcribe", side_effect=crash):
            self.assertRaises(KeyboardInterrupt, self.run_job)
        self.assertEqual(self.run_job()["cache"]["speech"], 1)

    def test_corrupt_input(self):
        self.audio.write_bytes(b"not media")
        self.assertRaises(Failure, self.run_job)

    def test_batch_redaction_and_failure(self):
        args = [
            sys.executable,
            str(ROOT / "scripts/main.py"),
            "--model",
            str(self.audio),
            "--output",
            str(self.root / "jobs"),
            "--",
            "file:///invalid?private-test-value",
            str(self.audio),
        ]
        proc = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            env={**os.environ, "VIS_HOME": str(self.root)},
        )
        self.assertEqual(proc.returncode, 1)
        result = json.loads(proc.stdout)
        self.assertEqual([v["status"] for v in result["items"]], ["error", "ok"])
        self.assertNotIn(
            "private-test-value",
            proc.stdout + proc.stderr + Path(result["batch"]).read_text(),
        )

    def test_platform_routing_without_network(self):
        from yt_dlp.extractor import gen_extractor_classes

        extractors = {
            extractor.ie_key().lower(): extractor for extractor in gen_extractor_classes()
        }
        self.assertTrue(
            extractors["youtube"].suitable("https://www.youtube.com/watch?v=abcdefghijk")
        )
        self.assertTrue(
            extractors["bilibili"].suitable("https://www.bilibili.com/video/BV1xx411c7mD")
        )

    def test_unsafe_sources(self):
        for url in [
            "ftp://example.org",
            "https://guest@localhost",
            "http://127.0.0.1",
            "http://[::1]/",
            "http://10.0.0.1",
            "https://198.18.0.9",
            "https://example.org\nanother",
        ]:
            self.assertRaises(Failure, validate_url, url)

    def test_remote_reuse(self):
        def fetch(cmd, *args, cwd, **kwargs):
            self.assertIn("--ignore-config", cmd)
            self.assertIn("--no-plugin-dirs", cmd)
            self.assertIn("--continue", cmd)
            self.assertEqual(cmd[-2], "--")
            shutil.copyfile(self.audio, cwd / "media.wav")

        with (
            patch("vis.source.validate_url"),
            patch("vis.source.execute") as execute,
        ):

            def dispatch(cmd, *args, **kwargs):
                return (fetch if cmd[0] == "yt-dlp" else original)(cmd, *args, **kwargs)

            execute.side_effect = dispatch
            url = "https://example.org/media.wav"
            self.assertFalse(self.run_job(url)["cache"]["download"])
            self.assertTrue(self.run_job(url)["cache"]["download"])
            self.assertFalse(process(url, self.cfg, self.engine, True)["cache"]["download"])
            self.assertEqual(
                sum(call.args[0][0] == "yt-dlp" for call in execute.call_args_list), 2
            )

    def test_embedded_subtitle(self):
        src = self.root / "track.srt"
        src.write_text("1\n00:00:00,000 --> 00:00:11,000\nHello")
        video = self.root / "clip.mkv"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(self.audio),
                "-i",
                str(src),
                "-map",
                "0:a",
                "-map",
                "1:s",
                "-c",
                "copy",
                str(video),
            ],
            check=True,
        )
        result = self.run_job(video)
        self.assertEqual(result["source"], "captions")
        self.assertIn("Hello", (Path(result["folder"]) / "transcript.txt").read_text())

    def test_no_video_no_speech(self):
        self.cfg["speech"] = "off"
        self.assertRaises(Failure, self.run_job)

    def test_video_only_and_sampling(self):
        video = self.root / "two.mkv"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=black:s=320x240:d=3",
                "-f",
                "lavfi",
                "-i",
                "color=white:s=320x240:d=3",
                "-filter_complex",
                "[0:v][1:v]concat=n=2:v=1:a=0",
                "-c:v",
                "mpeg4",
                str(video),
            ],
            check=True,
        )
        self.cfg["chunk"] = 60
        item = self.run_job(video)
        result = Path(item["folder"])
        frames = json.loads((result / "frames.json").read_text())
        self.assertEqual(item["source"], "none")
        self.assertGreaterEqual(len(frames), 2)
        self.assertAlmostEqual(frames[1]["time"], 3, delta=0.5)
        self.assertTrue(all((result / r["image"]).is_file() for r in frames))
        self.assertEqual(self.run_job(video)["cache"]["visual"], 1)
        (result / frames[0]["image"]).unlink()
        self.assertEqual(self.run_job(video)["cache"]["visual"], 0)

    def test_uninstall_preserves_other_link(self):
        skill = self.root / "skills/video-intelligence-skill"
        skill.parent.mkdir()
        skill.symlink_to(self.root)
        subprocess.run(
            [str(ROOT / "uninstall.sh")],
            check=True,
            env={**os.environ, "CODEX_HOME": str(self.root)},
            capture_output=True,
        )
        self.assertTrue(skill.is_symlink())


if __name__ == "__main__":
    unittest.main()
