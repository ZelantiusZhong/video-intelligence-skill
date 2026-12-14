"""Shared cache, process and configuration primitives."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

HOME = (
    Path(os.environ.get("VIS_HOME", "~/.local/share/video-intelligence-skill"))
    .expanduser()
    .absolute()
)
MODES = (
    "quick",
    "deep",
    "academic",
    "critical",
    "financial",
    "language",
    "synthesis",
    "transcript",
)
DEFAULTS = dict(
    output="~/Videos/VIS",
    model=str(HOME / "models/ggml-base.bin"),
    language="auto",
    mode="quick",
    speech="auto",
    chunk=180,
    threads=3,
    confidence=0.70,
    interval=30,
    scene=0.32,
    width=1280,
    ocr=True,
    frames=True,
    max_mb=4096,
    ffmpeg="ffmpeg",
    ffprobe="ffprobe",
    downloader="yt-dlp",
)


class Failure(Exception):
    """Safe, actionable error text. Never echo private input or tool output."""


def configure(file, overrides):
    cfg = DEFAULTS.copy()
    if file:
        params = json.loads(Path(file).expanduser().read_text(encoding="utf-8"))
        if not isinstance(params, dict) or set(params) - set(cfg):
            raise ValueError("未知配置项")
        cfg.update(params)
    cfg.update({k: v for k, v in overrides.items() if k in cfg and v is not None})
    for k, v in cfg.items():
        t = type(DEFAULTS[k])
        if t is float and type(v) in (float, int):
            continue
        if type(v) is not t or (t is str and not v.strip()):
            raise ValueError("配置类型错误 " + k)
    for k, low, high in [
        ("threads", 1, 16),
        ("chunk", 5, 900),
        ("interval", 1, 3600),
        ("scene", 0, 1),
        ("confidence", 0, 1),
        ("width", 320, 3840),
        ("max_mb", 1, 100000),
    ]:
        if not low <= cfg[k] <= high:
            raise ValueError("配置超出范围 " + k)
    if cfg["mode"] not in MODES or cfg["speech"] not in (
        "auto",
        "whisper",
        "off",
        "captions",
    ):
        raise ValueError("不支持的模式或语音来源")
    for key in ("model", "output"):
        cfg[key] = Path(cfg[key]).expanduser().resolve()
    return cfg


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()[
        :24
    ]


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def stamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


def save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        data
        if isinstance(data, str)
        else json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def read(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def execute(cmd, error, *, timeout=600, cwd=None, classify=None):
    try:
        proc = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            cwd=cwd,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise Failure(error + "（超时，可重试）") from None
    except OSError:
        raise Failure(error + "（请检查工具安装及权限）") from None
    if proc.returncode:
        raise Failure(classify(proc.stderr) if classify else error)
    return proc


def ffinput(cfg, path, start, length):
    return [
        cfg["ffmpeg"],
        "-hide_banner",
        "-nostdin",
        "-y",
        "-threads",
        "2",
        "-protocol_whitelist",
        "file",
        "-ss",
        str(start),
        "-t",
        str(length),
        "-i",
        str(path),
    ]
