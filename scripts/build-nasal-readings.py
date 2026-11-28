"""Extract kana spellings that lose the nasal boundary in the romaji dictionary."""
from collections import defaultdict
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
source = root / ".work/mozc-cmake/mozc/src/data/dictionary_oss"
entries = defaultdict(dict)
for i in range(10):
    for row in (source / f"dictionary{i:02}.txt").read_text().splitlines():
        reading, _, _, cost, word, *_ = row.split("\t")
        if re.search("ん[あいうえおやゆよ]", reading):
            words = entries[reading]
            words[word] = min(int(cost), words.get(word, int(cost)))

with (root / "rime/pinkana_nasal_readings.tsv").open("w") as output:
    output.write("# Mozc OSS dictionary, pinned by scripts/build-mozc.sh. See mozc-runtime/licenses/.\n")
    for reading, words in sorted(entries.items()):
        ordered = sorted(words, key=lambda word: (words[word], word))
        print(reading, *ordered, sep="\t", file=output)
