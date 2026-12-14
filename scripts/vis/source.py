"""Acquire only user-selected, finite media. Never store source strings in reports."""

import ipaddress
import json
import math
import socket
from pathlib import Path
from urllib.parse import urlsplit

from .common import Failure, execute, read, save


def validate_url(url):
    try:
        u = urlsplit(url)
        if (
            u.scheme not in ("http", "https")
            or not u.hostname
            or u.username is not None
            or "\\" in url
            or any(ord(c) < 33 for c in url)
        ):
            raise Failure("仅支持不含账号信息的公开 HTTP(S) 链接，或本地文件。")
        addresses = socket.getaddrinfo(u.hostname, u.port or 443, type=socket.SOCK_STREAM)
        # Some desktop DNS proxies map public domain names to synthetic addresses.
        synthetic = ipaddress.ip_network("198.18.0.0/15")

        def permitted(ip):
            proxy_name = (
                ip in synthetic
                and u.hostname != str(ip)
                and any(c.isalpha() for c in u.hostname)
                and "." in u.hostname
            )
            return (ip.is_global and not ip.is_multicast) or proxy_name

        if not addresses or any(
            not permitted(ipaddress.ip_address(a[4][0])) for a in addresses
        ):
            raise Failure("不接受内网或回环地址，请直接提供本地文件。")
    except (ValueError, OSError, UnicodeError):
        raise Failure("链接无效或域名无法解析，请检查网络或提供本地文件。") from None


def acquire(raw, folder, cfg, refresh=False):
    if "://" not in raw:
        path = Path(raw).expanduser().resolve()
        if not path.is_file():
            raise Failure("本地文件不存在，请检查路径和读取权限。")
        return (
            path,
            [
                path.with_suffix(ext)
                for ext in (".vtt", ".srt")
                if path.with_suffix(ext).is_file()
            ],
            False,
        )

    selection = folder / "download.json"
    current = read(selection, {})
    if not refresh and current.get("file"):
        path = folder / current["file"]
        if path.parent == folder and path.is_file() and path.stat().st_size == current["size"]:
            return (
                path,
                sorted(folder.glob("media.*.vtt")) + sorted(folder.glob("media.*.srt")),
                True,
            )
    validate_url(raw)
    # Keep old completed downloads intact if a refresh fails.
    gen = current.get("generation", 0) + 1
    staging = folder / f"fetch-{gen}"
    staging.mkdir(exist_ok=True)
    cmd = [
        cfg["downloader"],
        "--ignore-config",
        "--no-plugin-dirs",
        "--no-remote-components",
        "--no-cache-dir",
        "--no-playlist",
        "--playlist-items",
        "1",
        "--continue",
        "--no-progress",
        "--retries",
        "2",
        "--fragment-retries",
        "2",
        "--abort-on-unavailable-fragments",
        "--socket-timeout",
        "25",
        "--match-filter",
        "!is_live & !is_upcoming",
        "--max-filesize",
        f"{cfg['max_mb']}M",
        "-f",
        "bv*[height<=1080]+ba/b[height<=1080]/ba/b",
        "--no-write-info-json",
        "-o",
        "media.%(ext)s",
        "--print",
        "after_move:filepath",
    ]
    error = "下载失败。请检查访问权限、大小上限、网络及 yt-dlp 版本，或提供获授权的本地副本。"
    sub = [
        "--write-subs",
        "--sub-langs",
        "en.*,zh.*,ja.*,fr.*",
        "--sub-format",
        "vtt/srt",
    ]

    def classify(stderr):
        message = stderr.lower()
        if b"subtitle" in message:
            return "字幕下载失败"
        if any(
            key in message
            for key in (
                b"sign in",
                b"login",
                b"private video",
                b"403",
                b"drm",
                b"not available in your country",
            )
        ):
            return "平台限制访问或内容受保护。请提供有权使用的本地副本。"
        if b"429" in message:
            return "平台限流。请稍后再试或提供本地副本。"
        if b"unsupported url" in message:
            return "下载器不支持此链接，请提供单条视频直链或本地文件。"
        if b"404" in message:
            return "媒体未找到，请检查链接或提供本地文件。"
        return error

    try:
        execute(cmd + sub + ["--", raw], error, cwd=staging, timeout=7200, classify=classify)
    except Failure as exc:
        if str(exc) != "字幕下载失败":
            raise
        execute(cmd + ["--", raw], error, cwd=staging, timeout=7200, classify=classify)
    files = [
        p
        for p in staging.glob("media.*")
        if p.name.count(".") == 1
        and p.suffix.lower()
        in {
            ".mp4",
            ".m4a",
            ".webm",
            ".mov",
            ".mp3",
            ".mkv",
            ".aac",
            ".flac",
            ".wav",
            ".ogg",
            ".opus",
            ".avi",
            ".m4v",
            ".ts",
            ".flv",
            ".ogv",
        }
    ]
    if len(files) != 1 or not 0 < files[0].stat().st_size <= cfg["max_mb"] * 1024**2:
        raise Failure(error)
    probe(files[0], cfg)
    path = folder / ("media" + files[0].suffix)
    files[0].replace(path)
    for p in [*folder.glob("media.*.srt"), *folder.glob("media.*.vtt")]:
        p.unlink()
    for p in [*staging.glob("media.*.srt"), *staging.glob("media.*.vtt")]:
        p.replace(folder / p.name)
    save(selection, dict(file=path.name, size=path.stat().st_size, generation=gen))
    return (
        path,
        sorted(folder.glob("media.*.vtt")) + sorted(folder.glob("media.*.srt")),
        False,
    )


def probe(path, cfg):
    error = "媒体无法解析。请检查 FFprobe，或提供完整、未加密且时长明确的音视频文件。"
    proc = execute(
        [
            cfg["ffprobe"],
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-show_entries",
            "format=duration:stream=index,codec_name,codec_type,channels:stream_disposition=attached_pic",
            "-of",
            "json",
            str(path),
        ],
        error,
    )
    try:
        data = json.loads(proc.stdout)
        duration = float(data["format"]["duration"])
        audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), {})
        video = any(
            s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
            for s in data["streams"]
        )
        if not math.isfinite(duration) or duration <= 0 or not (audio or video):
            raise Failure(error)
        text_tracks = [
            s["index"]
            for s in data["streams"]
            if s.get("codec_name") in {"mov_text", "webvtt", "subrip", "ass", "ssa", "text"}
            and s["codec_type"] == "subtitle"
        ]
        return dict(
            duration=duration,
            video=video,
            channels=audio.get("channels", 0),
            text_tracks=text_tracks,
        )
    except (KeyError, ValueError, TypeError):
        raise Failure(error) from None


def embedded(media, job, media_hash, cfg, tracks):
    """Use a unique text track only. Ambiguous subtitle languages require ASR."""
    if len(tracks) != 1 or cfg["speech"] in ("off", "whisper"):
        return []
    path = job / f"embedded-{media_hash[:24]}.vtt"
    if not path.is_file():
        tmp = path.with_suffix(".tmp")
        try:
            execute(
                [
                    cfg["ffmpeg"],
                    "-nostdin",
                    "-v",
                    "error",
                    "-y",
                    "-protocol_whitelist",
                    "file",
                    "-i",
                    str(media),
                    "-map",
                    f"0:{tracks[0]}",
                    "-f",
                    "webvtt",
                    str(tmp),
                ],
                "内嵌字幕不可读",
            )
            tmp.replace(path)
        except Failure:
            return []
    return [path]
