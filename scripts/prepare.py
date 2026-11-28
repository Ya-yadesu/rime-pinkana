#!/usr/bin/env python3
"""Assemble a new PinKana user directory from the two local source trees."""
import argparse
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def prepare(destination):
    if destination.exists() or destination.is_symlink():
        raise SystemExit(f"目标已存在，请指定新目录：{destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "Rime"
        stage.mkdir()
        for folder in ("cn_dicts", "en_dicts", "lua", "opencc"):
            shutil.copytree(ROOT / folder, stage / folder)
        for pattern in (
            "rime.lua", "default.yaml", "symbols*.yaml", "rime_ice.dict.yaml",
            "rime_ice_japanese.schema.yaml", "rime_ice_japanese_japanese_exact.schema.yaml",
            "japanese*.dict.yaml", "japanese.schema.yaml", "japanese_fuzzy*.schema.yaml",
            "radical_pinyin.*.yaml", "melt_eng.*.yaml", "builtin_shortcuts.txt",
            "*.tsv",
        ):
            files = list(ROOT.glob(pattern))
            if not files:
                raise SystemExit(f"上游缺少 {pattern}")
            for file in files:
                shutil.copy2(file, stage / file.name)
        # Upstream's Windows diagnostic writes the entire preedit on each key.
        # Leave phrase matching and user learning active in the Mac profile.
        module = stage / "lua/common_phrase_filter.lua"
        source = module.read_text(encoding="utf-8")
        hook = "local function debug_log(code, expected_count, input_count, matched_count)\n"
        if source.count(hook) != 1:
            raise SystemExit("上游常用语日志接口已变动")
        module.write_text(source.replace(hook, hook + "  if not os.getenv('PINKANA_DEBUG') then return end\n"),
                          encoding="utf-8")
        shutil.copytree(ROOT / "rime", stage, dirs_exist_ok=True)
        stage.rename(destination)
    print(destination)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination.absolute())
