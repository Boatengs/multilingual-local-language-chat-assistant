"""Keep protected names (glossary terms marked keep) unchanged when a question is translated into English.

Each protected term in the question is swapped for a placeholder before translation and put back after.
Which placeholder a translation model leaves alone is an empirical question, so `experiment` tries
several styles on the test questions and counts, for each, how many protected terms reach the English.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

STYLES = {
    "none": None,
    "x_number": lambda i: f"X{i + 1}",
    "angle": lambda i: f"<{i + 1}>",
    "names": lambda i: ["Kofi", "Ama", "Yaw", "Akosua", "Kwesi", "Abena"][i],
    "caps_code": lambda i: f"ZQX{i + 1}",
}


def protect(text: str, terms: list[str], style: str) -> tuple[str, dict[str, str]]:
    make = STYLES[style]
    if make is None:
        return text, {}
    mapping = {}
    # longest first, so "National Health Insurance Scheme" is masked before "NHIS" could match inside it
    for t in sorted(terms, key=len, reverse=True):
        pat = re.compile(rf"(?<!\w){re.escape(t)}(?!\w)", re.I)
        if pat.search(text) and len(mapping) < 6:
            ph = make(len(mapping))
            mapping[ph] = t
            text = pat.sub(ph, text)
    return text, mapping


def restore(text: str, mapping: dict[str, str]) -> str:
    for ph, t in mapping.items():
        text = re.sub(rf"(?<!\w){re.escape(ph)}(?!\w)", t, text, flags=re.I) if ph[0].isalnum() else text.replace(ph, t)
    return text


def found(term: str, text: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.I) is not None


def experiment(question_files: list[Path], out: Path) -> None:
    from .assistant import ROUTES, load_glossary
    from .mt import load

    terms = [t.en for t in load_glossary() if t.keep]
    rows = []
    for f in question_files:
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["lang"] in ("twi", "ewe", "hau", "gaa"):
                rows.append(r)
    models, results, detail = {}, {}, []
    for style in STYLES:
        hit = tot = 0
        for r in rows:
            lang = r["lang"]
            present = [t for t in terms if found(t, r["question"])]
            if not present:
                continue
            name = ROUTES[(lang, "en")]
            if name not in models:
                models[name] = load(name)
            masked, mapping = protect(r["question"], present, style)
            en = restore(models[name].translate([masked], lang, "en")[0], mapping)
            ok = [t for t in present if found(t, en)]
            hit += len(ok)
            tot += len(present)
            detail.append({"style": style, "id": r["id"], "lang": lang, "source": r["source"], "masked": masked, "english": en, "terms": present, "kept": ok})
        results[style] = {"kept": hit, "total": tot, "share": round(hit / tot, 3) if tot else None}
        print(style, results[style], flush=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / "protect_scores.json").write_text(json.dumps(results, indent=1))
    with open(out / "protect_detail.jsonl", "w", encoding="utf-8") as fh:
        for d in detail:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", type=Path, nargs="+", default=[Path("data/qa/questions_gpt.csv"), Path("data/qa/questions_revised.csv")])
    ap.add_argument("--out", type=Path, default=Path("results/protect"))
    a = ap.parse_args()
    experiment(a.questions, a.out)


if __name__ == "__main__":
    main()
