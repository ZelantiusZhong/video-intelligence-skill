"""Resume independent speech and visual checkpoints, then export evidence."""

import fcntl
import math
from pathlib import Path

from . import VERSION
from .common import HOME, Failure, checksum, digest, read, save, stamp
from .source import acquire, embedded, probe
from .speech import choose_caption
from .vision import frames


def render(row):
    return (
        ("[待核] " if row["low"] else "")
        + (f"{row['speaker']} · " if row["speaker"] else "")
        + row["text"]
    )


def export(folder, manifest):
    rows = manifest["segments"]
    lines = [f"[{stamp(r['start'])} – {stamp(r['end'])}] {render(r)}\n" for r in rows]
    save(folder / "transcript.txt", "".join(lines))
    save(
        folder / "transcript.srt",
        "\n".join(
            f"{i}\n{stamp(r['start']).replace('.', ',')} --> {stamp(r['end']).replace('.', ',')}\n{render(r)}\n"
            for i, r in enumerate(rows, 1)
        ),
    )
    save(folder / "frames.json", manifest["frames"])
    save(folder / "evidence.json", manifest)


def process(raw, cfg, engine, refresh=False):
    job = cfg["output"] / digest(raw if "://" in raw else str(Path(raw).expanduser().resolve()))
    job.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (job / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Failure("该任务正在运行，请稍后重试。") from None
        media, sidecars, reused = acquire(raw, job, cfg, refresh)
        return prepare(media, sidecars, "://" in raw, job, cfg, engine, reused)


def prepare(media, sidecars, remote, job, cfg, engine, reused):
    meta = probe(media, cfg)
    duration = meta["duration"]
    media_hash = checksum(media)
    if not sidecars:
        sidecars = embedded(media, job, media_hash, cfg, meta["text_tracks"])
        remote = False
    caption, rows = choose_caption(sidecars, cfg, duration, remote)
    visual = cfg["frames"] and meta["video"]
    use_asr = meta["channels"] and not rows and cfg["speech"] != "off"
    if not (visual or use_asr or rows):
        raise Failure("没有可用证据。请启用音轨转录或画面提取，或提供字幕。")
    if use_asr and not cfg["model"].is_file():
        raise Failure("找不到模型，请运行安装脚本或设置 --model。")
    identity = [VERSION, media_hash, cfg["chunk"], cfg["ffmpeg"]]
    speech_id = digest(
        [
            identity,
            checksum(cfg["model"]) if use_asr else None,
            "pause-v2",
            cfg["language"],
            cfg["confidence"],
            cfg["threads"],
        ]
    )
    video_id = digest(
        [
            identity,
            cfg["width"],
            cfg["scene"],
            cfg["interval"],
            cfg["ocr"],
            checksum(HOME / "ocr") if cfg["ocr"] and (HOME / "ocr").is_file() else None,
        ]
    )
    speech_dir = job / ("audio-" + speech_id)
    frame_dir = job / ("video-" + video_id)
    if use_asr:
        speech_dir.mkdir(exist_ok=True)
    if visual:
        frame_dir.mkdir(exist_ok=True)
    source = (
        "captions" if rows else "whisper" if use_asr else "off" if meta["channels"] else "none"
    )
    folder = job / (
        "result-"
        + digest(
            [
                speech_id if use_asr else identity,
                video_id if visual else None,
                source,
                checksum(caption) if caption else None,
            ]
        )
    )
    folder.mkdir(exist_ok=True)
    info = dict(
        version=VERSION,
        **meta,
        source=source,
        segments=rows,
        frames=[],
        chunks=[],
        warnings=[],
    )
    if rows:
        info["warnings"].append("字幕语言、完整性及翻译准确性未经音轨核对")
    if source == "off":
        info["warnings"].append("已跳过音轨")
    if not meta["channels"]:
        info["warnings"].append("无音轨")
    if meta["video"] and not visual:
        info["warnings"].append("已跳过画面")
    hits = {"download": reused, "speech": 0, "visual": 0}
    for i, start in enumerate(range(0, max(1, math.ceil(duration - 0.05)), cfg["chunk"])):
        length = duration - start if duration - start <= cfg["chunk"] + 0.05 else cfg["chunk"]
        chunk = dict(start=start, end=start + length, languages=[])
        if use_asr:
            f = speech_dir / f"{i:05}.json"
            data = read(f)
            if not isinstance(data, dict) or not data.get("segments"):
                segments, lang = engine.transcribe(media, start, length, meta["channels"])
                data = dict(segments=segments, languages=lang)
                save(f, data)
            else:
                hits["speech"] += 1
            rows.extend(data["segments"])
            chunk["languages"] = data["languages"]
        if visual:
            f = frame_dir / f"{i:05}.json"
            data = read(f)
            if (
                not data
                or not data["frames"]
                or not all((frame_dir / r["image"]).is_file() for r in data["frames"])
            ):
                try:
                    images, warnings = frames(media, cfg, frame_dir / f"{i:05}", start, length)
                except Failure as error:
                    images, warnings = [], [str(error)]
                data = dict(frames=images, warnings=warnings)
                if images:
                    save(f, data)
            else:
                hits["visual"] += 1
            info["frames"].extend(
                {**r, "image": f"../{frame_dir.name}/{r['image']}"} for r in data["frames"]
            )
            info["warnings"].extend(f"{stamp(start)} {w}" for w in data["warnings"])
        info["chunks"].append(chunk)
    if not (rows or info["frames"]):
        raise Failure("没有提取到任何帧或语音，请检查媒体和 FFmpeg。")
    export(folder, info)
    return dict(
        status="ok",
        folder=str(folder),
        duration=duration,
        source=source,
        segments=len(rows),
        frames=len(info["frames"]),
        warnings=info["warnings"],
        languages=sorted({lang for c in info["chunks"] for lang in c["languages"]}),
        cache=hits,
    )
