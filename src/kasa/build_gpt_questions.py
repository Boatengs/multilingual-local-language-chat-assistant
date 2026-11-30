"""Turn ChatGPT's raw reply (data/qa/raw/chatgpt_2026-11-23.txt) into data/qa/questions_gpt.csv.

From health_3 on, ChatGPT ran the Ga, Ewe and Hausa columns together with spaces instead of tabs,
so a short row is split again after each question mark.
"""

import csv
import re
from pathlib import Path

RAW = Path("data/qa/raw/chatgpt_2026-11-23.txt")
LANGS = ["twi", "gaa", "ewe", "hau"]


def main() -> None:
    raw = RAW.read_text(encoding="utf-8").strip().splitlines()[1:]
    with open("data/qa/questions_en.csv", encoding="utf-8") as fh:
        en = {r["id"]: r for r in csv.DictReader(fh)}
    out, bad = [], []
    for line in raw:
        qid, *parts = line.split("\t")
        if len(parts) < 4:
            parts = parts[:-1] + re.split(r"(?<=\?) (?=\S)", parts[-1])
        if len(parts) != 4:
            bad.append((qid, len(parts)))
            continue
        for lang, q in zip(LANGS, parts, strict=True):
            e = en[qid]
            out.append({"id": qid, "topic": e["topic"], "lang": lang, "question": q.strip(), "answer": e["answer"], "source": "chatgpt"})
    print("bad", bad, "rows", len(out), "ids", len({r["id"] for r in out}))
    with open("data/qa/questions_gpt.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
