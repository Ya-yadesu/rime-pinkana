#!/usr/bin/env python3
"""Serve PinKana's KANA requests using a persistent macOS Mozc converter."""
import argparse
from contextlib import closing, contextmanager
import fcntl
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "mozc-runtime"
KANA = re.compile(r"[ぁ-ゖァ-ヺー]{1,128}")
CANDIDATE = re.compile(r"  \d+/\d+ (.+)")
REQUEST = re.compile(r"request-([a-zA-Z0-9-]{1,100})\.tsv")

@contextmanager
def converter(user, executable, data):
    profile = user / "pinkana_mozc_profile"
    profile.mkdir(mode=0o700, exist_ok=True)
    command = [
        str(executable),
        f"--engine_data_path={data / 'data_manager/oss/mozc.data'}",
        f"--id_def={data / 'data/dictionary_oss/id.def'}",
        f"--user_profile_dir={profile}", "--max_candidates_to_show=6",
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8") as child:
        try:
            for _ in range(4):
                if not child.stdout.readline():
                    raise RuntimeError("Mozc 启动失败")
            yield child
        finally:
            child.terminate()

def conversion(child, reading):
    if not KANA.fullmatch(reading):
        return []
    child.stdin.write(f"start {reading}\n")
    child.stdin.flush()
    segments = []
    for line in child.stdout:
        line = line.rstrip("\r\n")
        if not line or line == "ExecCommand() return false":
            break
        if line.startswith("---------- Segment "):
            key = child.stdout.readline().rstrip("\r\n")
            segments.append((key, []))
        elif match := CANDIDATE.fullmatch(line):
            word = match[1]
            if segments and all(c.isprintable() for c in word):
                segments[-1][1].append(word)
    else:
        raise RuntimeError("Mozc 已退出")
    if "".join(key for key, _ in segments) != reading or any(not words for _, words in segments):
        return []
    return segments

def surfaces(segments):
    if not segments:
        return []
    first = [words[0] for _, words in segments]
    values = ["".join(first)]
    # Offer one native segment substitution per alternative; all other segments stay fixed.
    for rank in range(1, 6):
        for index, (_, words) in enumerate(segments):
            if rank < len(words):
                values.append("".join([*first[:index], words[rank], *first[index+1:]]))
    return list(dict.fromkeys(values))[:48]

def publish(path, content):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, path)

@contextmanager
def mailbox_events(mailbox):
    directory = os.open(mailbox, os.O_RDONLY)
    try:
        with closing(select.kqueue()) as queue:
            event = select.kevent(directory, filter=select.KQ_FILTER_VNODE,
                                  flags=select.KQ_EV_ADD | select.KQ_EV_CLEAR,
                                  fflags=select.KQ_NOTE_WRITE)
            queue.control([event], 0, 0)
            yield queue
    finally:
        os.close(directory)

def serve(user, executable, data):
    mailbox = user / "mozc_v2_mailbox"
    mailbox.mkdir(mode=0o700, exist_ok=True)
    with (mailbox / "bridge.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ready = mailbox / "bridge.ready"
        try:
            with converter(user, executable, data) as child, mailbox_events(mailbox) as events:
                if not conversion(child, "かな"):
                    raise RuntimeError("Mozc 预热失败")
                next_pulse = 0
                while True:
                    if child.poll() is not None:
                        raise RuntimeError("Mozc 已退出")
                    if time.monotonic() >= next_pulse:
                        publish(ready, str(int(time.time())))
                        next_pulse = time.monotonic() + 1
                        for old in mailbox.glob("response-*.tsv"):
                            try:
                                if time.time() - old.stat().st_mtime > 5:
                                    old.unlink(missing_ok=True)
                            except FileNotFoundError:
                                pass
                    for path in mailbox.glob("request-*.tsv"):
                        match = REQUEST.fullmatch(path.name)
                        if not match:
                            continue
                        try:
                            lines = path.read_text(encoding="utf-8").splitlines()
                        except FileNotFoundError:
                            continue
                        ident = match[1]
                        values = []
                        if len(lines) == 2 and lines[0] == ident and lines[1].startswith("KANA:"):
                            values = surfaces(conversion(child, lines[1][5:]))
                        if path.exists():
                            publish(mailbox / f"response-{ident}.tsv",
                                    "\t".join([ident, "OK" if values else "ERR", *values]) + "\n")
                        path.unlink(missing_ok=True)
                    events.control(None, 1, max(0, next_pulse - time.monotonic()))
        finally:
            ready.unlink(missing_ok=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("user", type=Path, help="已部署的 PinKana 用户目录")
    parser.add_argument("--query", help="仅输出指定假名的分段和候选")
    parser.add_argument("--converter", type=Path, default=ROOT / ".work/mozc-build/converter_main")
    parser.add_argument("--data-dir", type=Path, default=DATA)
    args = parser.parse_args()
    if not args.user.is_dir():
        parser.error("用户目录不存在")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if args.query:
            with converter(args.user, args.converter, args.data_dir) as child:
                for key, words in conversion(child, args.query):
                    print(key, *words, sep="\t")
        else:
            serve(args.user, args.converter, args.data_dir)
    except KeyboardInterrupt:
        pass
