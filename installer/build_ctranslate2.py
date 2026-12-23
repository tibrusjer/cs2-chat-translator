"""Replaces PyPI's Intel-MKL build of ctranslate2 in the active venv with an MKL-free build (oneDNN, Apache-2.0)."""
import importlib.metadata as metadata
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
ONEDNN_TAG = "v3.1.1"
PYBIND11_TAG = "v2.13.6"

EXT_CMAKE = """cmake_minimum_required(VERSION 3.24)
project(ct2_ext LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)

set(PYBIND11_FINDPYTHON ON)
find_package(Python3 COMPONENTS Interpreter Development.Module REQUIRED)
add_subdirectory("${PYBIND11_SRC}" pybind11 EXCLUDE_FROM_ALL)

file(GLOB PY_SOURCES "${CT2_SRC}/python/cpp/*.cc")
pybind11_add_module(_ext MODULE ${PY_SOURCES})

if(MINGW)
  file(GLOB_RECURSE CT2_ARCHIVES "${CT2_BUILD}/*.a")
  target_compile_definitions(_ext PRIVATE CTRANSLATE2_STATIC_DEFINE)
  target_include_directories(_ext PRIVATE "${CT2_SRC}/include" "${CT2_BUILD}")
  target_compile_options(_ext PRIVATE -fopenmp -Wa,-muse-unaligned-vector-move)
  target_link_libraries(_ext PRIVATE "-Wl,--start-group" ${CT2_ARCHIVES} "${DNNL_LIB}" "-Wl,--end-group" advapi32)
  target_link_options(_ext PRIVATE -fopenmp -static -s)
else()
  target_compile_options(_ext PRIVATE /d2FH4-)
  target_include_directories(_ext PRIVATE "${CT2_INSTALL}/include")
  target_link_libraries(_ext PRIVATE "${CT2_INSTALL}/lib/ctranslate2.lib" advapi32)
endif()
"""


def run(*cmd, env=None):
    subprocess.run([str(c) for c in cmd], check=True, env=env)


def package_dir():
    spec = importlib.util.find_spec("ctranslate2")
    if not spec or not spec.origin:
        raise SystemExit("ctranslate2 is not installed in " + sys.executable)
    return Path(spec.origin).parent


def is_mkl_free(pkg):
    if any(k in p.name.lower() for p in pkg.glob("*.dll") for k in ("iomp", "mkl", "cudnn")):
        return False
    probe = "import ctranslate2; t = ctranslate2.get_supported_compute_types('cpu'); raise SystemExit(0 if 'int8' in t and 'int16' not in t else 1)"
    return subprocess.run([sys.executable, "-c", probe], env={**os.environ, "CT2_USE_MKL": "1"}).returncode == 0


def clone(url, tag, dest, submodules=()):
    if not (dest / "CMakeLists.txt").is_file():
        shutil.rmtree(dest, ignore_errors=True)
        run("git", "clone", "--depth", "1", "--branch", tag, url, dest)
    if submodules:
        missing = [s for s in submodules if not (dest / s / "CMakeLists.txt").is_file()]
        if missing:
            run("git", "-C", dest, "submodule", "update", "--init", "--depth", "1", *missing)


def put_in_place(ready, pkg):
    for old in [*pkg.glob("*.dll"), *pkg.glob("_ext*.pyd")]:
        old.unlink()
    for file in ready.iterdir():
        shutil.copy2(file, pkg / file.name)
    if not is_mkl_free(pkg):
        raise SystemExit("MKL-free ctranslate2 verification failed")


def main():
    pkg = package_dir()
    if is_mkl_free(pkg):
        return

    ct2_version = metadata.version("ctranslate2")
    ready = BUILD / "ct2-ready" / f"{ct2_version}-{sys.implementation.cache_tag}"  # the finished files; GitHub keeps this folder between builds
    if any(ready.glob("_ext*.pyd")):
        put_in_place(ready, pkg)
        print(f"Reused MKL-free ctranslate2 {ct2_version} from {ready}")
        return
    msvc = bool(shutil.which("cl"))
    mingw = not msvc and bool(shutil.which("g++"))
    if not (msvc or mingw):
        raise SystemExit("Need either MSVC (cl.exe) or MinGW-w64 (g++.exe) plus cmake and ninja on PATH")

    jobs = str((os.cpu_count() or 4) if os.environ.get("CI") else min(6, max(2, (os.cpu_count() or 4) // 2)))
    BUILD.mkdir(parents=True, exist_ok=True)

    ct2_src = BUILD / "ctranslate2-src"
    onednn_src = BUILD / "onednn-src"
    pybind_src = BUILD / "pybind11-src"
    clone("https://github.com/OpenNMT/CTranslate2.git", f"v{ct2_version}", ct2_src, ("third_party/spdlog", "third_party/cpu_features"))
    clone("https://github.com/oneapi-src/oneDNN.git", ONEDNN_TAG, onednn_src)
    clone("https://github.com/pybind/pybind11.git", PYBIND11_TAG, pybind_src)

    tag = "msvc" if msvc else "mingw"
    onednn_install = BUILD / ("onednn-install" if mingw else f"onednn-install-{tag}")
    dnnl_lib = onednn_install / "lib" / ("dnnl.lib" if msvc else "libdnnl.a")
    mingw_flags = ["-DCMAKE_C_FLAGS=-Wa,-muse-unaligned-vector-move", "-DCMAKE_CXX_FLAGS=-Wa,-muse-unaligned-vector-move"] if mingw else []

    if not dnnl_lib.is_file():
        onednn_build = BUILD / ("onednn-build" if mingw else f"onednn-build-{tag}")
        run("cmake", "-S", onednn_src, "-B", onednn_build, "-G", "Ninja",
            "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_INSTALL_PREFIX={onednn_install.as_posix()}",
            "-DDNNL_LIBRARY_TYPE=STATIC", "-DDNNL_BUILD_EXAMPLES=OFF", "-DDNNL_BUILD_TESTS=OFF", "-DDNNL_GPU_RUNTIME=NONE",
            "-DDNNL_ENABLE_WORKLOAD=INFERENCE", "-DDNNL_ENABLE_PRIMITIVE=CONVOLUTION;REORDER",
            "-DONEDNN_BUILD_GRAPH=OFF", "-DDNNL_ENABLE_JIT_PROFILING=OFF", "-DDNNL_ENABLE_ITT_TASKS=OFF",
            *mingw_flags)
        run("cmake", "--build", onednn_build, "--target", "install", "--parallel", jobs)

    ct2_build = BUILD / f"ct2-dnnl-{tag}"
    ct2_install = BUILD / f"ct2-install-{tag}"
    ct2_args = [
        "cmake", "-S", ct2_src, "-B", ct2_build, "-G", "Ninja",
        "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", "-DCMAKE_BUILD_TYPE=Release",
        "-DWITH_MKL=OFF", "-DWITH_CUDA=OFF", "-DWITH_CUDNN=OFF", "-DWITH_RUY=OFF", "-DWITH_DNNL=ON",
        "-DOPENMP_RUNTIME=COMP", "-DBUILD_CLI=OFF", "-DBUILD_TESTS=OFF",
        f"-DDNNL_INCLUDE_DIR={(onednn_install / 'include').as_posix()}",
        f"-DDNNL_LIBRARY={dnnl_lib.as_posix()}",
        f"-DBUILD_SHARED_LIBS={'ON' if msvc else 'OFF'}",
        f"-DCMAKE_INSTALL_PREFIX={ct2_install.as_posix()}",
        *mingw_flags,
    ]
    run(*ct2_args)
    run("cmake", "--build", ct2_build, *(["--target", "install"] if msvc else []), "--parallel", jobs)

    ext_src = BUILD / "ct2-ext-src"
    ext_src.mkdir(parents=True, exist_ok=True)
    (ext_src / "CMakeLists.txt").write_text(EXT_CMAKE, "utf-8")
    ext_build = BUILD / f"ct2-dnnl-ext-{tag}"
    shutil.rmtree(ext_build, ignore_errors=True)
    run("cmake", "-S", ext_src, "-B", ext_build, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
        f"-DPython3_EXECUTABLE={Path(sys.executable).as_posix()}",
        f"-DPYBIND11_SRC={pybind_src.as_posix()}",
        f"-DCT2_SRC={ct2_src.as_posix()}",
        f"-DCT2_BUILD={ct2_build.as_posix()}",
        f"-DCT2_INSTALL={ct2_install.as_posix()}",
        f"-DDNNL_LIB={dnnl_lib.as_posix()}")
    run("cmake", "--build", ext_build, "--parallel", jobs)

    done = [next(ext_build.glob("_ext*.pyd"))] + ([ct2_install / "bin" / "ctranslate2.dll"] if msvc else [])
    shutil.rmtree(ready, ignore_errors=True)
    ready.mkdir(parents=True)
    for file in done:
        shutil.copy2(file, ready / file.name)
    try:
        put_in_place(ready, pkg)
    except SystemExit:
        shutil.rmtree(ready, ignore_errors=True)  # never reuse files that do not work
        raise
    print(f"Built MKL-free ctranslate2 {ct2_version} ({tag}, oneDNN {ONEDNN_TAG}) -> {pkg}")


if __name__ == "__main__":
    main()
