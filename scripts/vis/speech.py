"""Timestamped captions and local whisper.cpp recognition."""

import html
import math
import re
from itertools import pairwise

from .common import Failure, execute, ffinput

TIME = r"((?:\d+:)?\d\d:\d\d[.,]\d{3})"
CUE = re.compile(r"^" + TIME + r"\s+-->\s+" + TIME + r".*$", re.MULTILINE)


def seconds(s):
    result = 0
    for field in s.replace(",", ".").split(":"):
        result = result * 60 + float(field)
    return result


def captions(path, duration):
    if path.stat().st_size > 32 * 1024 * 1024:
        return []
    lines = path.read_text(encoding="utf-8-sig", errors="replace")
    result = []
    for block in re.split(r"\n[ \t]*\n", lines):
        match = CUE.search(block)
        if not match:
            continue
        start, end = map(seconds, match.groups())
        raw = block[match.end() :].strip()
        voice = re.match(r"<v(?:\.[^ >]+)? ([^>]+)>", raw)
        text = " ".join(html.unescape(re.sub(r"<[^>]*>", "", raw)).split())
        if text and start < min(end, duration):
            result.append(
                dict(
                    start=start,
                    end=min(end, duration),
                    text=text,
                    speaker=voice[1] if voice else None,
                    confidence=None,
                    low="�" in text,
                )
            )
    return sorted(result, key=lambda r: r["start"])


def choose_caption(paths, cfg, duration, remote):
    if cfg["speech"] in ("off", "whisper"):
        return None, []
    # Do not silently choose between multiple possible translations.
    if remote and cfg["language"] != "auto":
        paths = [p for p in paths if p.name.split(".")[1].split("-")[0] == cfg["language"]]
    if remote and len(paths) > 1:
        paths = []
    for path in paths:
        rows = captions(path, duration)
        if rows:
            if cfg["speech"] == "auto" and (
                rows[0]["start"] > 30
                or duration - max(r["end"] for r in rows) > max(5, duration * 0.1)
                or any(b["start"] - a["end"] > 60 for a, b in pairwise(rows))
            ):
                continue
            return path, rows
    if cfg["speech"] == "captions":
        raise Failure("没有唯一可用的 VTT/SRT 字幕。指定字幕语言、提供同名字幕或启用 Whisper。")
    return None, []


def channel_hint(pcm, start, end):
    import numpy as np

    if pcm.shape[1] != 2:
        return None
    region = pcm[round(start * 16000) : round(end * 16000)]
    if not len(region):
        return None
    left, right = np.mean(np.abs(region), axis=0)
    if max(left, right) > max(0.001, 3 * min(left, right)):
        return "左声道?" if left > right else "右声道?"
    return None


def windows(samples):
    """Re-detect language at sustained pauses. Use 50 ms energy bins."""
    import numpy as np

    rate = 16000
    step = rate // 20
    bins = len(samples) // step
    if bins < 120:
        yield 0, len(samples)
        return
    levels = np.mean(np.abs(samples[: bins * step].reshape(-1, step)), axis=1)
    quiet = levels < max(0.0008, min(0.008, float(np.percentile(levels, 80)) * 0.06))
    changes = np.diff(np.r_[False, quiet, False].astype(int))
    pauses = [
        (a + b) // 2
        for a, b in zip(np.where(changes == 1)[0], np.where(changes == -1)[0], strict=True)
        if b - a >= 14
    ]
    cursor = 0
    while bins - cursor >= 180:
        pause = next(
            (x for x in pauses if cursor + 100 <= x <= min(bins - 80, cursor + 560)), None
        )
        if pause is None:
            if bins - cursor <= 600:
                break
            lo = cursor + 420
            pause = lo + int(np.argmin(levels[lo : cursor + 520]))
        yield int(cursor * step), int(pause * step)
        cursor = pause
    yield int(cursor * step), len(samples)


class Whisper:
    def __init__(self, cfg):
        self.cfg = cfg
        self.model = None

    def transcribe(self, path, start, length, channels):
        import numpy as np
        from pywhispercpp.model import Model

        cfg = self.cfg
        n = 2 if channels == 2 else 1
        data = execute(
            ffinput(cfg, path, start, length)
            + ["-map", "0:a:0", "-ac", str(n), "-ar", "16000", "-f", "s16le", "pipe:1"],
            "音轨解码失败，请重封装为 WAV 或检查 FFmpeg。",
        ).stdout
        pcm = np.frombuffer(data, dtype="<i2").reshape(-1, n).astype("float32") / 32768
        samples = pcm.mean(axis=1)

        def gap(label, at, span):
            return [
                dict(
                    start=round(at, 3),
                    end=round(at + span, 3),
                    text=label,
                    confidence=None,
                    low=True,
                    speaker=None,
                )
            ]

        if not samples.size or np.max(np.abs(samples)) < 0.0005:
            return gap("[静音或无音频样本]", start, length), []
        lang = cfg["language"]
        if lang != "auto" and lang not in Model.available_languages():
            raise Failure("Whisper 语言代码无效，请用 auto、zh、en、ja 或 fr 等代码。")
        if self.model is None:
            if not cfg["model"].is_file():
                raise Failure("缺少本地 Whisper 模型，请运行安装脚本或指定 --model。")
            self.model = Model(
                str(cfg["model"]),
                n_threads=cfg["threads"],
                print_progress=False,
                print_realtime=False,
                print_timestamps=False,
                no_context=True,
                redirect_whispercpp_logs_to=None,
                context_params={"use_gpu": False},
            )
        spans = windows(samples) if lang == "auto" else [(0, len(samples))]
        result = []
        languages = set()
        for left, right in spans:
            at = start + left / 16000
            span = min((right - left) / 16000, length - left / 16000)
            if span <= 0:
                break
            if np.max(np.abs(samples[left:right])) < 0.0005:
                result.extend(gap("[静音或无音频样本]", at, span))
                continue
            # Whisper often timestamps the first word at the beginning of leading silence.
            # Retain 150 ms of context while excluding near-digital silence.
            active = np.flatnonzero(np.abs(samples[left:right]) >= 0.0005)
            trim = max(0, int(active[0]) - 2400)
            left += trim
            at += trim / 16000
            span -= trim / 16000
            if span <= 0:
                continue
            rows, detected = self.decode(samples[left:right], pcm[left:right], at, span)
            if rows:
                result.extend(rows)
                languages.add(detected)
            else:
                result.extend(gap("[无法辨认或没有语音]", at, span))
        return result, sorted(languages)

    def decode(self, samples, pcm, start, length):
        import _pywhispercpp as binding
        from pywhispercpp.utils import redirect_stderr

        cfg = self.cfg
        lang = cfg["language"]

        with redirect_stderr(None):
            segs = self.model.transcribe(samples, language=lang, extract_probability=True)
        detected = binding.whisper_lang_str(binding.whisper_full_lang_id(self.model._ctx))
        rows = []
        for seg in segs:
            a, b = max(0, seg.t0 / 100), min(length, seg.t1 / 100)
            if a >= b or not seg.text.strip():
                continue
            p = round(seg.probability, 4) if math.isfinite(seg.probability) else None
            rows.append(
                dict(
                    start=round(start + a, 3),
                    end=round(start + b, 3),
                    text=seg.text,
                    language=detected,
                    speaker=channel_hint(pcm, a, b),
                    confidence=p,
                    low=p is None or p < cfg["confidence"],
                )
            )
        return rows, detected
