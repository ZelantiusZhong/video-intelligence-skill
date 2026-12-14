"""Optional real-model smoke test using only synthetic speech, color cards and a temporary directory."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("VIS_HOME", "~/.local/share/video-intelligence-skill")).expanduser()
os.environ["PATH"] = str(HOME / "ffmpeg/bin") + os.pathsep + os.environ["PATH"]

SAMPLES = [
    (
        "Samantha",
        "black",
        "The number of apples increased from ten to twenty. This is a one hundred percent increase.",
    ),
    (
        "Tingting",
        "white",
        "第二周的苹果数量从十个增加到二十个，但是样本太小，还不能预测下周的结果。",
    ),
    ("Kyoko", "black", "これは小さな実験です。次の週の結果は、まだわかりません。"),
    (
        "Thomas",
        "white",
        "Les pommes sont dans le panier. Il faut encore observer les résultats de la semaine prochaine.",
    ),
]


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def smoke(tmp):
    for i, (voice, color, text) in enumerate(SAMPLES):
        audio = tmp / f"{i}.aiff"
        run("say", "-v", voice, "-r", "170", "-o", audio, text)
        run(
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color={color}:s=640x360:r=5",
            "-i",
            audio,
            "-af",
            "apad",
            "-ar",
            "24000",
            "-c:v",
            "mpeg4",
            "-c:a",
            "pcm_s16le",
            "-t",
            "10",
            tmp / f"{i}.mkv",
        )
    listing = tmp / "list.txt"
    listing.write_text("".join(f"file '{i}.mkv'\n" for i in range(len(SAMPLES))))
    media = tmp / "lesson.mp4"
    run(
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "concat",
        "-i",
        listing,
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        media,
    )
    cfg = tmp / "config.json"
    cfg.write_text("{}")
    args = [
        ROOT / "scripts/vis.sh",
        "--config",
        cfg,
        "--output",
        tmp / "results",
        "--no-ocr",
        "--",
        media,
    ]
    result = json.loads(run(*args))["items"][0]
    print(result["languages"], result["frames"], "frames")
    assert set(result["languages"]) == {"en", "fr", "ja", "zh"}
    assert result["frames"] >= 4
    rows = json.loads((Path(result["folder"]) / "evidence.json").read_text())["segments"]
    assert "apple" in rows[0]["text"].lower()
    assert json.loads(run(*args))["items"][0]["cache"]["speech"] == 1
    print("Speech, visuals and resume passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        smoke(Path(temp))
