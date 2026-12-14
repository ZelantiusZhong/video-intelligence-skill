"""Periodic and scene-change sampling with optional on-device OCR."""

import json
import re

from .common import HOME, Failure, execute, ffinput


def frames(path, cfg, folder, start, length):
    folder.mkdir(exist_ok=True)
    # Limit to one frame every two seconds during cuts, also cover static shots.
    filt = (
        f"fps=2:round=up,scale='min(iw,{cfg['width']})':-2,"
        f"select='isnan(prev_selected_t)+gte(t-prev_selected_t,{cfg['interval']})"
        f"+gte(t-prev_selected_t,2)*gt(scene,{cfg['scene']})',showinfo"
    )
    cmd = ffinput(cfg, path, start, length) + [
        "-map",
        "0:V:0",
        "-vf",
        filt,
        "-fps_mode",
        "vfr",
        "-q:v",
        "3",
        "-threads",
        "2",
        "%06d.jpg",
    ]
    result = execute(cmd, "画面解码失败，请检查 FFmpeg 或尝试 --no-frames。", cwd=folder)
    times = re.findall(
        rb"Parsed_showinfo_[^\n]*?\bn:\s*\d+[^\n]*?pts_time:\s*([0-9.e+-]+)",
        result.stderr,
    )
    records = []
    for idx, t in enumerate(times, 1):
        p = folder / f"{idx:06}.jpg"
        if p.is_file() and float(t) < length:
            records.append(
                dict(
                    time=round(start + float(t), 3),
                    image=f"{folder.name}/{p.name}",
                    ocr=None,
                )
            )
    if not records:
        return [], ["此段没有提取到画面"]
    warnings = []
    if cfg["ocr"]:
        if not (HOME / "ocr").is_file():
            warnings.append("未安装 Apple Vision OCR，请直接查看图片")
        else:
            for i in range(0, len(records), 10):
                batch = records[i : i + 10]
                try:
                    output = execute(
                        [
                            str(HOME / "ocr"),
                            *[str(folder.parent / r["image"]) for r in batch],
                        ],
                        "OCR 失败",
                    ).stdout
                    for row, line in zip(batch, output.splitlines(), strict=True):
                        row["ocr"] = json.loads(line)
                except (ValueError, Failure):
                    pass
            if any(r["ocr"] is None for r in records):
                warnings.append("部分 OCR 失败，请直接查看图片")
    return records, warnings
