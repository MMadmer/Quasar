"""Builds the archive of a Quasar release for Windows: the engine, the server with its Python, and the licences in one folder that starts
without an installation. The server comes from the last commit, never from changed files.

    python tools/quasar/make_release.py --engine <folder> --python <folder> --out <folder>

--engine holds quasar.exe, quasar-vision.exe and the libraries in LIBRARIES; --python holds Python 3.12 with the packages of
tools/packaging/locks/runtime-windows-x86_64-cp312.txt."""

from __future__ import annotations

import argparse
import hashlib
import io
import re
import subprocess
import tarfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROGRAMS = ("quasar.exe", "quasar-vision.exe")
LIBRARIES = ("cublas64_13.dll", "cublasLt64_13.dll", "MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll")
NOTICES = ("nvidia-cuda-runtime.txt", "microsoft-vc-runtime.txt", "quasar-static-components.txt")
LAUNCHER = '@echo off\r\ncall "%~dp0terminal\\bin\\quasar.cmd" %*\r\nexit /b %errorlevel%\r\n'
README = """Quasar {version} for Windows x64 and NVIDIA RTX 30 cards

Needs the NVIDIA driver 580 or newer and 64 GB of RAM.

Start your Qwen4-35B-A3B GGUF (the folder holds the model, its n-gram table and, for pictures, the mmproj file):

    quasar launch --model-path <model folder> --context 256k

Stop it:

    quasar launch --stop

Without arguments, quasar launch opens a menu.

Documentation, settings and source code: https://github.com/MMadmer/Quasar
"""


def engine_version(program: Path) -> str:
    out = subprocess.run([str(program), "--version"], capture_output=True, text=True, check=True).stdout
    return re.search(r"quasar (\d+(?:\.\d+)+)", out).group(1)


def committed(*paths: str) -> list[tuple[str, bytes]]:
    data = subprocess.run(["git", "-C", str(REPO), "-c", "core.autocrlf=false", "archive", "HEAD", *paths], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        return [(m.name, tar.extractfile(m).read()) for m in tar.getmembers() if m.isfile()]


def python_files(folder: Path) -> list[Path]:
    skipped = {"__pycache__", "libs"}
    return [p for p in sorted(folder.rglob("*")) if p.is_file() and p.suffix not in (".pdb", ".pyc") and not skipped & set(p.relative_to(folder).parts)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("engine", "python", "out"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    a = ap.parse_args()
    version = re.search(r"project\(quasar VERSION ([\d.]+)", (REPO / "engine" / "CMakeLists.txt").read_text(encoding="utf-8")).group(1)
    found = engine_version(a.engine / "quasar.exe")
    if found != version:
        raise SystemExit(f"quasar.exe is version {found}, the source is {version}: build the engine again")
    root = f"Quasar-{version}"
    a.out.mkdir(parents=True, exist_ok=True)
    archive = a.out / f"{root}-windows-x64-rtx30.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(f"{root}/quasar.cmd", LAUNCHER)
        z.writestr(f"{root}/README.txt", README.format(version=version).replace("\n", "\r\n"))
        for name, data in committed("LICENSE", "notices", "terminal"):
            z.writestr(f"{root}/{name}", data)
        for name in NOTICES:
            z.writestr(f"{root}/notices/{name}", committed(f"tools/packaging/notices/{name}")[0][1])
        for name in (*PROGRAMS, *LIBRARIES):
            z.write(a.engine / name, f"{root}/engine/{name}")
        for path in python_files(a.python):
            z.write(path, f"{root}/terminal/python/{path.relative_to(a.python).as_posix()}")
    with open(archive, "rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    (a.out / f"{archive.name}.sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii", newline="\n")
    print(f"{archive}  {archive.stat().st_size:,} bytes  {digest}")


if __name__ == "__main__":
    main()
