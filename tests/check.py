#!/usr/bin/env python3
"""Exercise the actual shipped engine with a fresh learning profile for each run."""
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work"
APP = Path(os.environ.get("SQUIRREL_APP", WORK / "Squirrel.app")) / "Contents"

def punctuation_cases():
    # US keyboard punctuation in PinKana's default Chinese half-shape mode.
    # A bare expected word denotes the first item in a symbol menu.
    keys = [
        ("grave", "=·"), ("asciitilde", "~"), ("exclam", "=！"), ("at", "=@"),
        ("numbersign", "=#"), ("dollar", "￥"), ("percent", "%"), ("asciicircum", "=……"),
        ("ampersand", "=&"), ("asterisk", "*"), ("parenleft", "=（"), ("parenright", "=）"),
        ("minus", "=-"), ("underscore", "=——"), ("equal", "=="), ("plus", "=+"),
        ("bracketleft", "「"), ("braceleft", "『"), ("bracketright", "」"), ("braceright", "』"),
        ("backslash", "=、"), ("bar", "・"), ("semicolon", "=；"), ("colon", "=："),
        ("apostrophe", "=‘"), ("quotedbl", "=“"), ("comma", "=，"), ("less", "《"),
        ("period", "=。"), ("greater", "》"), ("slash", "、"), ("question", "=？"),
    ]
    unshifted = {"grave", "minus", "equal", "bracketleft", "bracketright", "backslash",
                 "semicolon", "apostrophe", "comma", "period", "slash"}
    for name, expected in keys:
        sequence = ("{" + name + "}" if name in unshifted else
                    "{Shift+Shift_L}{Shift+" + name + "}{Release+Shift_L}")
        yield "Keys=" + sequence, expected
        yield "Clear", ""

def romaji_cases():
    for spelling, expected in [
        ("tu", "|图,土,つ,ツ"), ("tsu", "つ"),
        ("tsuki", "月|つき"), ("tuki", "月|つき"),
        ("matsuri", "|祭り,まつり"), ("maturi", "|祭り,まつり"),
        ("natsu", "夏|なつ"), ("natu", "夏|なつ"),
        ("tsutsumu", "包む"), ("tutumu", "包む"), ("tsutumu", "包む"), ("tutsumu", "包む"),
        ("kixyabetu", "キャベツ|きゃべつ"), ("kilyabetsu", "キャベツ|きゃべつ"),
        ("texisshu", "ティッシュ"), ("telisshu", "ティッシュ"),
        ("maltucha", "抹茶"), ("uxisukiq", "ウィスキー"), ("toxudei", "トゥデイ"),
        ("ltultu", "|っっ,ッッ"), ("nnxtu", "|んっ"), ("honnyakultu", "|ほんやくっ"),
        ("xi", "洗|ぃ"), ("la", "啦|ぁ"), ("xue", "学"), ("lian", "连"),
        ("tudi", "土地"), ("tushu", "图书"), ("tuan", "团"),
    ]:
        yield spelling, expected
        yield "Clear", ""
    for prefix in ("x", "l"):
        for suffix, kana in [
            ("a", "ぁァ"), ("i", "ぃィ"), ("u", "ぅゥ"), ("e", "ぇェ"), ("o", "ぉォ"),
            ("ya", "ゃャ"), ("yu", "ゅュ"), ("yo", "ょョ"), ("wa", "ゎヮ"),
            ("yi", "ぃィ"), ("ye", "ぇェ"), ("ka", "ゕヵ"), ("ke", "ゖヶ"),
            ("tu", "っッ"), ("tsu", "っッ"),
        ]:
            yield prefix + suffix, "|" + ",".join(kana)
            yield "Clear", ""
        for suffix in ("tu", "tsu"):
            yield "ki" + prefix + suffix + "te", "切手|きって"
            yield "Space", "=切手"
    yield from [
        ("kiltsute", "切手"), ("PickAny=き", "|って"), ("Pick=って", "=きって"),
        ("ltute", "|って"), ("PickAny=っ", "|て"), ("Pick=て", "=って"),
        ("kiltu", "|きっ"), ("BackSpace", "@kilt"), ("u", "|きっ"), ("te", "切手"),
        ("Space", "=切手"), ("natu", "夏"), ("Space", "=夏"),
    ]


def check(native):
    with tempfile.TemporaryDirectory(prefix="pinkana-check-") as tmp:
        user = Path(tmp) / "Rime"
        subprocess.run([sys.executable, ROOT / "scripts/prepare.py", user], check=True,
                       stdout=subprocess.DEVNULL)
        (user / "build").symlink_to(WORK / "Rime/build")
        bridge = None
        try:
            if native:
                bridge = subprocess.Popen([sys.executable, ROOT / "scripts/mozc_bridge.py", user],
                                          stderr=subprocess.DEVNULL)
                deadline = time.monotonic() + 5
                while not (user / "mozc_v2_mailbox/bridge.ready").exists():
                    if bridge.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("Mozc failed to start")
                    time.sleep(.02)
            cases = [
                ("kyou", "今日|きょう,可由"), ("Space", "=今日"),
                ("gyou", "業|ぎょう,共有"), ("Clear", ""),
                ("nn", "ん|牛奶"), ("Space", "=ん"), ("nnnn", "んん"), ("Clear", ""),
                ("nihonn", "日本|にほん"), ("Space", "=日本"),
                ("kannji", "|かんじ,漢字"), ("Clear", ""),
                ("konnichiha", "こんにちは"), ("Clear", ""),
                ("konnnichiha", "こんにちは"), ("Clear", ""),
                ("shinnyou", "|しんにょう"), ("Clear", ""),
                ("honnyaku", "翻訳|ほんやく"), ("Space", "=翻訳"),
                ("honnyakusha", "翻訳者|ほんやくしゃ"), ("Clear", ""),
                ("honyaku", "翻訳"), ("Clear", ""),
                ("konnyaku", "こんにゃく|婚約,こんやく"), ("Clear", ""),
                ("shinnyaku", "新薬|しんやく"), ("Clear", ""),
                ("sennenn", "|千円,せんえん"), ("Clear", ""),
                ("nnai", "|んあい"), ("Pick=んあい", "=んあい"),
                ("honnyaku", "翻訳"), ("PickAny=ホン", "@honnyaku"),
                ("Keys={Escape}", "@honn"), ("Clear", ""),
                ("nanning", "南宁"), ("Clear", ""),
                ("konnsyuu", "今週|こんしゅう"), ("Space", "=今週"),
                ("konnsyu", "|こんしゅ,今週"), ("Pick=今週", "=今週"),
                ("konnsyuu", "今週"), ("PickAny=コン", "|しゅう,週"), ("Pick=しゅう", "=コンしゅう"),
                ("konnsyu", "@konnsyu"), ("PickAny=コン", "|しゅ"), ("Pick=しゅ", "=コンしゅ"),
                ("konnsy", "@konnsy"), ("PickAny=コン", "@konnsy"), ("u", "|しゅ"),
                ("Pick=しゅ", "=コンしゅ"), ("konsyuu", "今週"), ("Clear", ""),
                ("nn", "ん"), ("BackSpace", "@n"), ("ihao", "你好"), ("Clear", ""),
                ("nihao", "你好"), ("Space", "=你好"), ("soudayo", "そうだよ"),
                ("Space", "=そうだよ"), ("nihao", "你好"), ("Space", "=你好"),
                ("yasashii", "優しい|やさしい"), ("2", "=やさしい"),
                ("haha", "哈哈|母,はは"), ("Clear", ""), ("chanpin", "产品"), ("Clear", ""),
                ("soudayo", "そうだよ"), ("BackSpace", "@souday"), ("o", "そうだよ"),
                ("Clear", ""), ("sh", "@sh"), ("i", "@shi"), ("Clear", ""),
                ("honninno", "本人の"), ("Clear", ""), ("koredayo", "これだよ"), ("Clear", ""),
                ("niqueding", "你确定"), ("Clear", ""), ("xianzaishuru", "现在输入"),
                ("Clear", ""), ("wozhengzaixiepingyu", "我正在写评语"), ("Clear", ""),
            ]
            cases.extend(romaji_cases())
            # Switch once and alternate languages in the same Rime session.
            cases += [
                ("Keys={F4}", ""), ("4", ""),
                ("xuesheng", "學生"), ("Space", "=學生"),
                ("gakusei", "学生"), ("Space", "=学生"),
                ("kokusai", "国際|国債"), ("Space", "=国際"),
                ("guoji", "國際"), ("Space", "=國際"),
                ("toufa", "頭髮"), ("Space", "=頭髮"),
                ("facai", "發財"), ("Space", "=發財"),
                ("chufa", "出發"), ("Space", "=出發"),
                ("fa", "|發,髮"), ("Pick=髮", "=髮"),
                ("Keys={F4}", ""), ("4", ""),
                ("guojia", "国家"), ("Space", "=国家"),
            ]
            if native:
                cases += [
                    ("honwoyondeimasu", "本を読んでいます"), ("Clear", ""),
                    ("kyouhaamegafutteimasu", "今日は雨が降っています"), ("Clear", ""),
                    ("yamadasanhakaerimashita", "山田さんは帰りました|山田さんは返りました"),
                    ("Space", "=山田さんは帰りました"),
                    ("nihao", "你好"), ("Space", "=你好"),
                    ("tanakasanhakinoukyoutoniitta", "|田中さんは昨日京都に行った"),
                    ("Pick=田中さんは昨日京都に行った", "=田中さんは昨日京都に行った"),
                ]
            cases += [
                ("yasashii", "@yasashii"), ("Tab", "@yasashii"), ("Space", "=#2"),
                ("nihao", "@nihao"), ("]", "@nihao"), ("Space", "=#2"),
                ("nihao", "@nihao"), ("]]]]]]", "@nihao"), ("Highlight=7", "@nihao"),
                ("[", "@nihao"), ("Highlight=6", "@nihao"), ("Clear", ""),
                ("nihao", "@nihao"), ("[", "@nihao"), ("Shift+6", "=你好……"),
                ("Shift+6", "=……"),
                ("Control+period", ""), ("Shift+6", "=^"), ("Control+period", ""),
                ("nihonn", "@nihonn"), ("Return", "=nihonn"),
                ("yasashii", "@yasashii"), ("Tab", "@yasashii"), ("Return", "=#2"),
                ("hi", "@hi"), ("Tab", "@hi"), ("[", "@hi"), ("Return", "=hi"),
                ("yasashii", "@yasashii"), ("]", "@yasashii"), ("KP_Enter", "=#2"),
                ("nihao", "你好"), ("KP_Enter", "=nihao"), ("Return", ""), ("KP_Enter", ""),
                (";", "=；"), ("nihao", "你好"), (";", "=你好；"),
                ("nihao", "你好"), ("Keys={Shift+Shift_L}{Shift+underscore}{Release+Shift_L}", "=你好——"),
                ("AsciiMode=0", ""), ("Keys={Shift+Shift_R}{Shift+asciicircum}{Release+Shift_R}", "=……"),
                ("AsciiMode=0", ""), ("Control+period", ""), (";", "=;"),
                ("Keys={Shift+Shift_R}{Shift+underscore}{Release+Shift_R}", "=_"), ("AsciiMode=0", ""),
                ("Control+period", ""), ("Keys={Shift+Shift_L}{Release+Shift_L}", ""), ("AsciiMode=1", ""),
                ("Keys={Shift+Shift_R}{Shift+underscore}{Release+Shift_R}", ""), ("AsciiMode=1", ""),
                ("Keys={Shift+Shift_R}{Release+Shift_R}", ""), ("AsciiMode=0", ""),
            ]
            cases.extend(punctuation_cases())
            cases += [
                ("nihao", "你好"), ("\\", "=你好、"),
                ("nihao", "你好"), ("Keys={grave}", "=你好·"),
                ("'", "=’"), ('"', "=”"),
                ("Control+period", ""), ("\\", "=\\"), ("?", "=?"), ("Keys={grave}", "=`"),
                ("Control+period", ""), ("Keys={Shift+space}", ""), ("\\", "=、"),
                ("Keys={grave}", "=·"), ("Keys={Shift+space}", ""),
            ]
            result = subprocess.run([
                WORK / "pinkana-probe", APP / "SharedSupport", user,
                APP / "Frameworks/rime-plugins/librime-lua.dylib",
                *(step for step, _ in cases),
            ], text=True, capture_output=True, check=True, timeout=90,
                env={**os.environ, "PINKANA_TIMING": "1"})
            rows = result.stdout.splitlines()
            if len(rows) != len(cases):
                raise AssertionError(result.stdout)
            for (step, expected), line in zip(cases, rows):
                key, raw, committed, *words = line.split("\t")
                assert step == key, line
                if expected.startswith("=#") and expected[2:].isdigit():
                    assert committed == words_at_start[int(expected[2:]) - 1] and not raw, line
                elif expected.startswith("="):
                    assert committed == expected[1:] and not raw, line
                elif expected.startswith("@"):
                    assert raw == expected[1:], line
                elif expected:
                    first, _, others = expected.partition("|")
                    assert raw and words and (not first or words[0] == first), line
                    assert all(word in words for word in others.split(",") if word), line
                else:
                    assert not raw and not committed, line
                if step == raw and words:
                    words_at_start = words
            assert not (user / "common_phrase_debug.log").exists()
            assert "\nE20" not in result.stderr, result.stderr
            samples = sorted(float(line.split()[1]) for line in result.stderr.splitlines()
                             if line.startswith("key_ms "))
            print(f"{'Mozc' if native else 'Base'}: {len(cases)} steps, {len(samples)} keys, "
                  f"p50 {statistics.median(samples):.1f} ms, "
                  f"p95 {samples[math.ceil(.95 * len(samples))-1]:.1f} ms, max {max(samples):.1f} ms", flush=True)
        finally:
            if bridge is not None:
                bridge.terminate()
                bridge.wait(timeout=5)

if __name__ == "__main__":
    check(False)
    if "--base-only" not in sys.argv:
        check(True)
