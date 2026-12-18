#!/usr/bin/env python3
"""Build the Windows Intel Arc (SYCL) engine package of the Qwen3.8-Flash-Next engine (quasar.exe, entry quasar-engine).  Local only: nothing is uploaded.

    python tools/packaging/build_sycl_windows.py --oneapi C:/oneapi --vcvars "C:/.../VC/Auxiliary/Build/vcvars64.bat" --out out-engine-sycl-win
    python tools/packaging/build_sycl_windows.py --oneapi ... --vcvars ... --exe C:/path/quasar.exe --out ...      # package a quasar.exe that is already built

Without --exe it configures and builds engine/sycl (icx 2026.x under the Visual Studio environment of --vcvars, AOT for --aot, default bmg-g31 = Arc Pro B70)
with `-DQUASAR_SYCL_PARITY=OFF` and no oneMKL (the Windows build uses the engine's own XMX dense GEMM), at most --jobs compile jobs (default 8: the AOT device
code is memory hungry; start with 20 GB of RAM free).  Then it stages quasar.exe + BUILD.json + licences, copies the Unified Runtime adapters (ur_*.dll,
umf*.dll: loaded by name at run time), lets package_engine.py bundle everything quasar.exe imports (sycl9.dll and its friends from the oneAPI runtime, the
Visual C++ runtime), and checks the result with package_engine.py --verify and binary_deps.py.  The Level Zero loader (ze_loader.dll) and the compute runtime stay the
PC's own (the Intel graphics driver).  The package runs with a minimal PATH and no ONEAPI_ROOT: `--smoke` does that (quasar.exe --help under `cmd /c` with PATH=System32 only).

Symbols (owner decision 2026-11-25, as every engine package): the build is configured with -DQUASAR_KEEP_SYMBOLS=ON (engine/cmake/quasar_symbols.cmake: host-pass CodeView line tables, the
MSVC linker options, no change to the device code or to any optimisation flag) and `keep_symbols.py pe --require` copies quasar.pdb to ${SYMBOLS_DIR:-<repo>/symbols}/<package name>/ (never into
the package).  QUASAR_KEEP_SYMBOLS=0 builds without (a test build); --exe with an exe that has no PDB beside it (or --pdb-dir) stops unless QUASAR_KEEP_SYMBOLS=0.

    SHAPE=q4_lite python tools/packaging/build_sycl_windows.py ...    # the engine of a model shape, its own component quasar-q4-lite (as build_cuda_windows.py and shape_build.sh do)

With SHAPE=<geometry> the engine is configured with -DQUASAR_GEOMETRY=<SHAPE> (unless --extra-cmake already names a -DQUASAR_GEOMETRY...), `quasar.exe --geometry` must print SHAPE, and
package_engine.py gets `--shape <SHAPE>` (component quasar-q4-lite, installed next to the Quasar engine, never in place of it).  With SHAPE=q4_lite the package also holds the CPU picture reader
quasar-vision.exe (vision_cpu.py; --no-reader leaves it out, --reader-exe packages one that is built), and package_engine.py declares the capability word `quasar_vision` for it: the main route reads pictures on Intel Arc.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PACK = REPO / "tools" / "packaging"
sys.path.insert(0, str(PACK))
import vision_cpu  # noqa: E402  (the CPU picture reader of a q4_lite package)
import kqp_fix  # noqa: E402  (the "kqp_fix" mark of BUILD.json)


def engine_version() -> str:
    text = (REPO / "engine" / "CMakeLists.txt").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^\s*project\s*\([^)]*VERSION\s+([0-9][0-9.]*)", text, re.M)
    if not m:
        raise SystemExit("build_sycl_windows.py: no project VERSION in engine/CMakeLists.txt")
    return m.group(1)


def keep_symbols() -> bool:
    """The release keeps a PDB per exe (owner decision 2026-11-25, as build_cuda_windows.py); QUASAR_KEEP_SYMBOLS=0 builds without (a test build)."""
    return os.environ.get("QUASAR_KEEP_SYMBOLS", "1") != "0"


def window_rows(extra: list[str]) -> int | None:
    """The verify / batch window rows a configure line names (-DQUASAR_WINDOW_MAX_T=128 -> 128); None for the default 8.
    BUILD.json records it as "verify_max_t": the Control turns batched KQP on only for a package that says so."""
    rows = None
    for x in extra:
        m = re.fullmatch(r"-DQUASAR_WINDOW_MAX_T(?::STRING)?=(\d+)", x)
        if m:
            rows = int(m.group(1))
        elif re.fullmatch(r"-DQUASAR_WINDOW_MAX_T(?::STRING)?=\S*", x):
            rows = None
    return rows


def configure_flags(aot: str, extra: list[str], symbols: bool) -> list[str]:
    """The release's engine configure flags (CMake defaults for everything not named).  `symbols` adds -DQUASAR_KEEP_SYMBOLS=ON as the LAST flag of the release line: engine/cmake/quasar_symbols.cmake
    then gives the host compile `/clang:-Xarch_host /clang:-g1` and the linker /DEBUG /OPT:REF /OPT:ICF /INCREMENTAL:NO /PDBALTPATH:%_PDB%; no optimisation level, no define, no device flag."""
    cfg = ["-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_COMPILER=icx", "-DCMAKE_CXX_COMPILER=icx", "-DQUASAR_SYCL_PARITY=OFF", f"-DQUASAR_SYCL_AOT={aot}"]
    if symbols:
        cfg.append("-DQUASAR_KEEP_SYMBOLS=ON")
    return cfg + extra


def symbols_dir(shape: str, ver: str) -> Path:
    """Where the symbol files of this package go: ${SYMBOLS_DIR:-<repo>/symbols}/<package name>/, the names build_sycl_linux.sh uses (never inside the package)."""
    base = ("quasar-" + shape.replace("_", "-")) if shape else "quasar-engine"
    return Path(os.environ.get("SYMBOLS_DIR") or REPO / "symbols") / f"{base}-{ver}-windows-x86_64-sycl"


def run(cmd: list[str], vcvars: str | None, setvars: str | None, cwd: Path | None = None) -> None:
    if vcvars:
        line = 'call "{}" >nul && '.format(vcvars.replace("/", "\\"))
        if setvars:
            line += 'call "{}" --force >nul && '.format(setvars.replace("/", "\\"))
        line += subprocess.list2cmdline(cmd)
        print("+", line, flush=True)
        subprocess.run('cmd /d /s /c "' + line + '"', check=True, cwd=cwd)
    else:
        print("+", subprocess.list2cmdline(cmd), flush=True)
        subprocess.run(cmd, check=True, cwd=cwd)


def vc_redist_dirs(vcvars: str) -> list[str]:
    """.../VC/Redist/MSVC/<newest>/x64/Microsoft.VC14x.CRT of the Visual Studio of `vcvars` (msvcp140, vcruntime140, vcruntime140_1)."""
    if not vcvars:
        return []
    vc = Path(vcvars).resolve().parents[2]
    found = sorted((vc / "Redist" / "MSVC").glob("*/x64/Microsoft.VC*.CRT"))
    return [str(found[-1])] if found else []


def geometry_of(exe: Path, vcvars: str, setvars: str) -> str:
    """The first line of `quasar.exe --geometry`, run under the same Visual Studio + oneAPI environment as the build (the exe imports the oneAPI runtime)."""
    line = 'call "{}" >nul && call "{}" --force >nul && "{}" --geometry'.format(vcvars.replace("/", "\\"), setvars.replace("/", "\\"), str(exe).replace("/", "\\"))
    r = subprocess.run('cmd /d /s /c "' + line + '"', capture_output=True, text=True, errors="replace", timeout=300)
    out = (r.stdout or "").splitlines()
    return out[0].strip() if out else ""


def smoke(folder: Path, exe_name: str) -> int:
    """quasar.exe --help with a minimal PATH (System32 only) and ONEAPI_ROOT empty: every DLL must come from the package (or the OS / driver)."""
    env = {"SystemRoot": os.environ.get("SystemRoot", r"C:\Windows"), "PATH": os.environ.get("SystemRoot", r"C:\Windows") + r"\System32", "ONEAPI_ROOT": ""}
    r = subprocess.run([str(folder / exe_name), "--help"], capture_output=True, text=True, timeout=120, env=env, cwd=str(folder))
    first = (r.stdout or r.stderr).strip().splitlines()[:1]
    print("smoke:", exe_name, "--help with PATH=System32 and ONEAPI_ROOT empty ->", r.returncode, first)
    return 0 if first and "quasar generate" in first[0] else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--oneapi", required=True, help="the Intel oneAPI folder (setvars.bat, compiler/latest/bin; DPC++ icx 2026.x)")
    ap.add_argument("--vcvars", required=True, help="vcvars64.bat of Visual Studio")
    ap.add_argument("--aot", default="bmg-g31", help="the AOT device list of the GPU code, e.g. bmg-g31 (Arc Pro B70); the Windows package has no SPIR-V fallback")
    ap.add_argument("--exe", type=Path, default=None, help="package this quasar.exe instead of building (its build must be the Windows no-oneMKL one)")
    ap.add_argument("--build-dir", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--extra-cmake", default="")
    ap.add_argument("--pdb-dir", type=Path, default=None, help="where quasar.pdb is (default: beside the exe); QUASAR_KEEP_SYMBOLS=0 in the environment builds and packages without symbols (SYMBOLS_DIR says where they go, default <repo>/symbols)")
    ap.add_argument("--smoke", action="store_true", help="after packaging, run the minimal-PATH check")
    ap.add_argument("--reader-exe", type=Path, default=None, help="SHAPE=q4_lite only: package this quasar-vision.exe (the CPU picture reader, vision_cpu.py) instead of building it")
    ap.add_argument("--no-reader", action="store_true", help="SHAPE=q4_lite only: no picture reader in the package (the main route then reads no pictures on Intel Arc)")
    a = ap.parse_args(argv)

    ver = engine_version()
    setvars = str(Path(a.oneapi) / "setvars.bat")
    if not Path(setvars).is_file():
        ap.error(f"no setvars.bat in {a.oneapi}")
    out = a.out or REPO / "out-engine-sycl-win"
    build = a.build_dir or REPO / "engine" / "build-sycl-win"
    exe = a.exe
    shape = os.environ.get("SHAPE", "")        # the engine of a model shape (SHAPE=q4_lite): its own component, as build_cuda_windows.py and shape_build.sh do
    extra = a.extra_cmake.split()
    if shape:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", shape):
            ap.error("SHAPE=%s is not a geometry name (lower case, digits and _, like q4_lite)" % shape)
        if not any(x.startswith("-DQUASAR_GEOMETRY") for x in extra):
            if not (REPO / "engine" / "include" / "quasar" / "core" / "geometries" / (shape + ".hpp")).is_file():
                ap.error("no header engine/include/quasar/core/geometries/%s.hpp; name the model's header with --extra-cmake=-DQUASAR_GEOMETRY_FILE=<abs path>" % shape)
            extra.append("-DQUASAR_GEOMETRY=" + shape)
    if exe is None:
        cfg = configure_flags(a.aot, extra, keep_symbols())
        run(["cmake", "-G", "Ninja", "-S", str(REPO / "engine" / "sycl"), "-B", str(build), *cfg], a.vcvars, setvars)
        run(["cmake", "--build", str(build), "--target", "quasar", "--", "-j", str(a.jobs)], a.vcvars, setvars)
        exe = build / "quasar.exe"
    if not exe.is_file():
        print(f"build_sycl_windows.py: {exe} does not exist", file=sys.stderr)
        return 1
    if shape:
        named = geometry_of(Path(exe), a.vcvars, setvars)
        if named != shape:
            print(f"build_sycl_windows.py: the engine says --geometry {named!r}, not {shape!r} (the header's kGeometryName must be the shape's name)", file=sys.stderr)
            return 1
        print(f"the engine is built for {shape} (quasar.exe --geometry)", flush=True)
    reader_exe = None
    if shape == "q4_lite" and not a.no_reader:        # the engine of the Qwen4 shape carries the CPU picture reader: its main route reads pictures on Intel Arc (vision_cpu.py)
        reader_exe = a.reader_exe or vision_cpu.build(build.parent / (build.name + "-vision"), vcvars=a.vcvars, jobs=a.jobs, symbols=keep_symbols())
        if not Path(reader_exe).is_file():
            print(f"build_sycl_windows.py: {reader_exe} does not exist", file=sys.stderr)
            return 1
    if keep_symbols():
        # the PDB of the exe this package ships, copied out of the build folder before anything cleans it (never into the package); --require stops the build when the exe has no CodeView record
        sym = symbols_dir(shape, ver)
        pdb_dir = Path(a.pdb_dir) if a.pdb_dir else Path(exe).parent
        subprocess.run([a.python, str(PACK / "keep_symbols.py"), "pe", "--out", str(sym), "--pdb-dir", str(pdb_dir), "--require", str(exe)], check=True)
        if reader_exe is not None:
            subprocess.run([a.python, str(PACK / "keep_symbols.py"), "pe", "--out", str(sym), "--pdb-dir", str(Path(reader_exe).parent), "--require", str(reader_exe)], check=True)
        print("symbols:", sym, flush=True)

    stage = Path(tempfile.mkdtemp(prefix="quasar-sycl-win-stage-"))
    try:
        shutil.copy2(exe, stage / "quasar.exe")
        if reader_exe is not None:
            shutil.copy2(reader_exe, stage / "quasar-vision.exe")
        (stage / "BUILD.json").write_text(
            '{"version": "%s", "source": "tools/packaging/build_sycl_windows.py", "backend": "sycl", "sycl": "oneAPI DPC++ (AOT %s)", "portable": false%s%s%s}\n'
            % (ver, a.aot, ', "vision": "cpu", "vision_cpu": "quasar-vision"' if reader_exe is not None else "",
               ', "verify_max_t": %d' % window_rows(extra) if window_rows(extra) is not None else "",
               ', "%s": %d' % (kqp_fix.KEY, kqp_fix.level("sycl", REPO)) if kqp_fix.level("sycl", REPO) is not None else ""),
            encoding="utf-8")
        (stage / "licenses").mkdir()
        lic = REPO / "LICENSE"
        if lic.is_file():
            shutil.copy2(lic, stage / "licenses" / "LICENSE-quasar.txt")
        sbin = Path(a.oneapi) / "compiler" / "latest" / "bin"
        # the Unified Runtime loads its Level Zero adapter by name at run time (not an import of the exe): copy it, and the memory-framework pieces it needs
        for pattern in ("ur_*.dll", "umf*.dll"):
            for dll in sorted(sbin.glob(pattern)):
                if dll.stem.lower().endswith("d"):          # the debug builds need the debug C runtime: never shipped
                    continue
                shutil.copy2(dll, stage / dll.name)
        search = ["--search", str(sbin), "--search", str(Path(a.oneapi) / "tcm" / "latest" / "bin")]
        for d in vc_redist_dirs(a.vcvars):
            search += ["--search", d]
        archs = [x.strip() for x in a.aot.replace(";", ",").split(",") if x.strip()]
        arch_args = [item for x in archs for item in ("--arch", x)]
        out.mkdir(parents=True, exist_ok=True)
        cmd = [a.python, str(PACK / "package_engine.py"), "--src", str(stage), "--backend", "sycl", "--version", ver, "--out", str(out), *arch_args,
               "--platform", "windows-x86_64", "--build-id", f"release-{ver}-sycl-win", "--entrypoint", "quasar.exe", "--include", "licenses/*", *search]
        if shape:
            cmd += ["--shape", shape]
            if os.environ.get("MIN_RUNTIME"):          # release 0.2.32 (one engine): the oldest Control that may install this shape package (shape_build.sh does the same on Linux)
                cmd += ["--min-runtime", os.environ["MIN_RUNTIME"]]
        if reader_exe is not None:
            cmd += ["--include", "quasar-vision.exe"]
        print("+", subprocess.list2cmdline(cmd), flush=True)
        subprocess.run(cmd, check=True)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    folders = sorted(p for p in out.iterdir() if p.is_dir() and not p.name.startswith("."))
    for folder in folders:
        subprocess.run([a.python, str(PACK / "package_engine.py"), "--verify", str(folder)], check=True)
        subprocess.run([a.python, str(PACK / "binary_deps.py"), str(folder)], check=True)
        if a.smoke and smoke(folder, "quasar.exe") != 0:
            return 1
    print("built:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
