#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
src="$root/.work/mozc-cmake"
build="$root/.work/mozc-build"
revision=4a075e40ce1f777e7dfa09c9de4b5227664e0f80
mkdir -p "$build/fcitx/data_manager/oss"
if [[ ! -d "$src/.git" ]]; then
    git clone --no-checkout https://github.com/fcitx-contrib/fcitx5-mozc.git "$src"
    git -C "$src" checkout --detach "$revision"
fi
[[ "$(git -C "$src" rev-parse HEAD)" = "$revision" ]] || { echo "Mozc CMake 版本不匹配" >&2; exit 1; }
git -C "$src" submodule update --init --recursive --depth 1
if ! git -C "$src/protobuf" apply --reverse --check "$src/patches/protobuf.patch" 2>/dev/null; then
    git -C "$src/protobuf" apply "$src/patches/protobuf.patch"
fi
venv="$root/.work/build-tools"
if [[ ! -x "$venv/bin/python" ]]; then python3 -m venv "$venv"; fi
export PATH="$venv/bin:$PATH"
if [[ ! -x "$venv/bin/cmake" || ! -x "$venv/bin/ninja" ]]; then
    python -m pip install --only-binary=:all: cmake==3.31.6 ninja==1.11.1.4
fi
data="$root/mozc-runtime/data_manager/oss/mozc.data"
inc="$build/fcitx/data_manager/oss/mozc_data.inc"
if [[ ! -f "$inc" || "$data" -nt "$inc" ]]; then
    python "$src/mozc/src/build_tools/embed_file.py" --input "$data" --name kOssMozcDataSet --output "$inc"
fi
cmake -S native -B "$build" -G Ninja -DMOZC_CMAKE="$src" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build" --target converter_main --parallel 8
