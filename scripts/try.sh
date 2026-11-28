#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
work="$root/.work"
app=${SQUIRREL_APP:-"/Library/Input Methods/Squirrel.app"}
if [[ ! -d "$app" && -z "${SQUIRREL_APP:-}" ]]; then app="$work/Squirrel.app"; fi
contents="$app/Contents"
if [[ ! -x "$contents/MacOS/rime_deployer" ]]; then
    echo "请设置 SQUIRREL_APP 指向 Squirrel.app，或按 README 准备隔离运行库。" >&2
    exit 1
fi
user="$work/Rime"
if [[ ! -d "$user" ]]; then python3 scripts/prepare.py "$user"; fi
# Refresh the mixed schema and Mac overlay inside the development profile.
rsync -a "$root/rime_ice_japanese.schema.yaml" "$user/"
rsync -a "$root/lua/japanese_input_table.lua" "$user/lua/"
rsync -a "$root/lua/mozc_v2_translator.lua" "$user/lua/"
rsync -a "$root/rime/" "$user/"
"$contents/MacOS/rime_deployer" --build "$user" "$contents/SharedSupport" "$user/build"
frameworks="$contents/Frameworks"
cc -Wall -Wextra -I squirrel/librime/src scripts/probe.c "$frameworks/librime.1.dylib" \
    -Wl,-rpath,"$frameworks" -o "$work/pinkana-probe"
if [[ -x "$work/mozc-build/converter_main" && "${PINKANA_BASE_ONLY:-0}" != 1 ]]; then
    python3 scripts/mozc_bridge.py "$user" >"$work/bridge.log" 2>&1 &
    bridge=$!
    trap 'kill "$bridge" 2>/dev/null || true; wait "$bridge" 2>/dev/null || true' EXIT
    for ((i=0;i<100;i++)); do
        [[ -f "$user/mozc_v2_mailbox/bridge.ready" ]] && break
        kill -0 "$bridge" 2>/dev/null || { cat "$work/bridge.log" >&2; exit 1; }
        sleep 0.05
    done
    [[ -f "$user/mozc_v2_mailbox/bridge.ready" ]] || { echo "Mozc 启动超时" >&2; exit 1; }
fi
"$work/pinkana-probe" "$contents/SharedSupport" "$user" "$frameworks/rime-plugins/librime-lua.dylib" "$@"
