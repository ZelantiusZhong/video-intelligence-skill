"""VIS batch command. Only sanitized diagnostics are emitted on failure."""

import argparse
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

from vis import VERSION
from vis.common import HOME, MODES, Failure, configure, execute, save
from vis.pipeline import process
from vis.speech import Whisper


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(
        description="Prepare timestamped evidence for an Agent Skill."
    )
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--speech", choices=("auto", "whisper", "captions", "off"))
    for name in ("output", "model", "language"):
        parser.add_argument("--" + name)
    for name in ("chunk", "threads", "interval", "width", "max-mb"):
        parser.add_argument("--" + name, type=int)
    for name in ("scene", "confidence"):
        parser.add_argument("--" + name, type=float)
    for name in ("frames", "ocr"):
        parser.add_argument("--" + name, action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--refresh", action="store_true", help="Reacquire remote media")
    parser.add_argument("inputs", nargs="*")
    args = parser.parse_args()
    default_file = HOME / "config.json"
    try:
        cfg = configure(
            args.config or (default_file if default_file.exists() else None), vars(args)
        )
    except (ValueError, OSError, TypeError):
        parser.error("配置文件、类型或参数范围无效，请检查 examples/config.example.json。")
    if args.doctor:
        import importlib.util

        check = {k: bool(shutil.which(cfg[k])) for k in ("ffmpeg", "ffprobe", "downloader")}
        try:
            help_text = execute(
                [cfg["ffmpeg"], "-hide_banner", "-h", "full"], "FFmpeg", timeout=20
            )
            check["fps_mode"] = b"-fps_mode" in help_text.stdout + help_text.stderr
        except Failure:
            check["fps_mode"] = False
        check.update(
            model=cfg["model"].is_file(),
            whisper=bool(importlib.util.find_spec("_pywhispercpp")),
        )
        print(
            json.dumps(
                dict(
                    version=VERSION,
                    required=check,
                    deno=bool(shutil.which("deno")),
                    ocr=(HOME / "ocr").is_file(),
                )
            )
        )
        return int(not all(check.values()))
    if not args.inputs:
        parser.error("Provide at least one URL or file.")
    engine = Whisper(cfg)
    results = []
    for index, raw in enumerate(args.inputs, 1):
        try:
            result = process(raw, cfg, engine, args.refresh)
        except Failure as error:
            result = dict(status="error", reason=str(error))
        except Exception as error:
            result = dict(
                status="error",
                reason=type(error).__name__
                + "，请检查磁盘、权限、模型和依赖，运行 --doctor 后重试。",
            )
        results.append(dict(index=index, **result))
    batch = dict(mode=cfg["mode"], items=results)
    file = cfg["output"] / ("batch-" + uuid.uuid4().hex[:12] + ".json")
    try:
        file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        save(file, batch)
    except OSError:
        print("无法保存批次，请检查输出目录权限。", file=sys.stderr)
        return 2
    print(json.dumps(dict(batch=str(file), **batch), ensure_ascii=False))
    return int(any(r["status"] == "error" for r in results))


if __name__ == "__main__":
    sys.exit(main())
