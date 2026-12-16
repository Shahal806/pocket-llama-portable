"""Build the complete portable distribution on Windows x64."""

import hashlib
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from pocket import MODEL, ROOT, application, check_model, mark

REV = "8f2a99a0e27a0d2f3bbc75c4e4802ee62e6d4d4f"
RUNTIME = "https://github.com/ggml-org/llama.cpp/releases/download/b13377/llama-b13377-bin-win-cpu-x64.zip"
RUNTIME_SHA = "c7ee71f4940a26950bfe70136f8d7a1c3c477f263d324c970a7b4f94a0d91b8f"
MODEL_URL = (
    f"https://huggingface.co/sharah/pocket-llama-qwen25-1.5b/resolve/{REV}/{MODEL}"
)
OUT = ROOT / "releases"
BUILD = ROOT / "build"
FOLDER = ROOT / "dist" / "Pocket Llama"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url, path):
    subprocess.run(
        [
            "curl.exe",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--fail",
            "--location",
            "--retry",
            "3",
            "--silent",
            "--show-error",
            "--output",
            str(path),
            url,
        ],
        check=True,
    )


def runtime(source, target):
    if digest(source) != RUNTIME_SHA:
        raise ValueError("llama.cpp checksum mismatch")
    target.mkdir(exist_ok=True)
    with zipfile.ZipFile(source) as z:
        for n in z.namelist():
            if n in ("llama-server.exe", "LICENSE-LLVM-OpenMP") or (
                n.endswith(".dll")
                and (not n.endswith("-impl.dll") or n == "llama-server-impl.dll")
            ):
                if Path(n).name != n:
                    raise ValueError("Unexpected runtime archive layout")
                z.extract(n, target)


def build():
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        raise SystemExit("Use Windows x64.")
    os.chdir(ROOT)
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = application()
    if not mark(96).save(str(BUILD / "pocket.ico")):
        raise RuntimeError("Could not save icon")
    app.processEvents()
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--windowed",
            "--name",
            "Pocket Llama",
            "--icon",
            "build/pocket.ico",
            "pocket.py",
        ],
        check=True,
    )
    fetch(RUNTIME, BUILD / "llama.zip")
    runtime(BUILD / "llama.zip", FOLDER / "runtime")
    if not (OUT / MODEL).exists():
        fetch(MODEL_URL, OUT / MODEL)
    check_model(OUT / MODEL)
    shutil.copyfile(OUT / MODEL, FOLDER / MODEL)
    shutil.copytree(ROOT / "licenses", FOLDER / "licenses")
    shutil.copyfile(
        Path(sys.base_prefix) / "LICENSE.txt", FOLDER / "licenses" / "Python.txt"
    )
    shutil.copyfile(ROOT / "licenses" / "Qwen.txt", OUT / "Qwen-LICENSE.txt")
    for file in ("README.md", "LICENSE", "docs/NOTICES.md", "docs/troubleshooting.md"):
        shutil.copy(ROOT / file, FOLDER)
    archive = OUT / "Pocket-Llama-Windows-x64.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for p in sorted(FOLDER.rglob("*")):
            if p.is_file():
                z.write(
                    p,
                    p.relative_to(FOLDER.parent),
                    compress_type=zipfile.ZIP_STORED
                    if p.suffix == ".gguf"
                    else zipfile.ZIP_DEFLATED,
                )
    extract = BUILD / "USB test"
    with zipfile.ZipFile(archive) as z:
        z.extractall(extract)
    launcher = extract / FOLDER.name / "Pocket Llama.exe"
    print("Running complete offline answer test from the extracted ZIP", flush=True)
    subprocess.run([str(launcher), "--smoke"], cwd=extract, timeout=255, check=True)
    print("Reference answer BIRCH42 received.", flush=True)
    (OUT / "SHA256SUMS.txt").write_bytes(
        "".join(
            f"{digest(OUT / n)}  {n}\n"
            for n in sorted([MODEL, archive.name, "Qwen-LICENSE.txt"])
        ).encode()
    )


if __name__ == "__main__":
    build()
