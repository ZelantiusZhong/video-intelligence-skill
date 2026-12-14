"""Explicit installation only. Check model integrity before activation."""

import os
import subprocess
import sys

from vis.common import HOME, checksum, save

HASHES = {
    "tiny": "be07e048e1e599ad46341c8d2a135645097a538221678b7acdd1b1919c6e1b21",
    "base": "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe",
    "small": "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b",
}


def install(name):
    if name not in HASHES:
        sys.exit("Choose tiny, base or small.")
    path = HOME / "models" / f"ggml-{name}.bin"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or checksum(path) != HASHES[name]:
        tmp = path.with_suffix(".part")
        subprocess.run(
            [
                "curl",
                "--disable",
                "-fsSL",
                "--proto",
                "=https",
                "--retry",
                "2",
                "--max-time",
                "1200",
                "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/" + path.name,
                "-o",
                str(tmp),
            ],
            check=True,
        )
        if checksum(tmp) != HASHES[name]:
            tmp.unlink()
            sys.exit("Unexpected model digest. Refusing installation.")
        tmp.replace(path)
    config = HOME / "config.json"
    if name != "base" and not config.exists():
        save(config, dict(model=str(path)))


if __name__ == "__main__":
    os.umask(0o077)
    install(sys.argv[1])
