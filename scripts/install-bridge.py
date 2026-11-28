#!/usr/bin/env python3
"""Install the built converter for the current macOS GUI login."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LABEL = "org.rime.pinkana.mozc"
library = Path.home() / "Library"
user = library / "Rime"
support = library / "Application Support" / "PinKana"
data = support / "mozc-runtime"
agents = library / "LaunchAgents"
service = f"gui/{os.getuid()}"
plist = agents / f"{LABEL}.plist"

# Publish complete files before launchd starts (or restarts) the worker.
def install_file(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        copy = Path(temp) / target.name
        shutil.copy2(source, copy)
        os.replace(copy, target)

if not (user / "lua/pinkana_rank.lua").is_file():
    raise SystemExit("请先部署 PinKana 到当前账户")
install_file(ROOT / ".work/mozc-build/converter_main", support / "converter_main")
install_file(ROOT / "scripts/mozc_bridge.py", support / "mozc_bridge.py")
for name in ["data_manager/oss/mozc.data", "data/dictionary_oss/id.def"]:
    install_file(ROOT / "mozc-runtime" / name, data / name)
args = ["/usr/bin/python3", str(support / "mozc_bridge.py"), str(user),
        "--converter", str(support / "converter_main"), "--data-dir", str(data)]
agents.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=agents) as temp:
    config = Path(temp) / plist.name
    config.write_bytes(plistlib.dumps({
        "Label": LABEL, "ProgramArguments": args, "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False}, "ThrottleInterval": 10,
        "ProcessType": "Interactive",
        "StandardErrorPath": str(library / "Logs" / "PinKana-Mozc.log"),
    }))
    os.replace(config, plist)
if subprocess.run(["launchctl", "print", f"{service}/{LABEL}"],
                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
    subprocess.run(["launchctl", "bootout", f"{service}/{LABEL}"], check=True)
subprocess.run(["launchctl", "bootstrap", service, str(plist)], check=True)
print(plist)
