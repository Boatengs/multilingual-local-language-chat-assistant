"""Ga experiments: can anything beat OPUS-MT on Ga to English?

prep       Training pairs from GhanaNLP's Ga file, with every pair that shares its English or its Ga
           side with the 500 test pairs (data/mt/ghananlp.parquet) removed. 300 pairs held out as dev.
finetune   Fine-tune Helsinki-NLP/opus-mt-gaa-en (or en-gaa) on the training pairs, keeping the
           epoch with the best dev chrF++.
translate  Translate the 500 Ga test pairs and the 20 checked Ga questions with one system and write
           predictions in the bench_mt format.

Systems: opus (the current model), opus_ft (the fine-tuned one, from a local folder) and
qwen14b_fewshot (Qwen2.5 14B through llama-server, shown 8 training pairs as examples).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import time
from pathlib import Path

import pandas as pd

GA_REPO, GA_FILE = "Ghana-NLP/GA_ENGLISH_PARALLEL_TEXT", "Public- GA_70.csv"
HUB = {"gaa>en": "Helsinki-NLP/opus-mt-gaa-en", "en>gaa": "Helsinki-NLP/opus-mt-en-gaa"}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def prep(data: Path, out: Path, n_dev: int = 300, seed: int = 7) -> None:
    from huggingface_hub import hf_hub_download

    test = pd.read_parquet(data / "ghananlp.parquet")
    test = test[test.lang == "gaa"]
    test_en, test_ga = set(map(norm, test.en)), set(map(norm, test.local))
    df = pd.read_csv(hf_hub_download(GA_REPO, GA_FILE, repo_type="dataset")).dropna(subset=["text", "label"])
    seen, pairs, dropped_test = set(), [], 0
    for r in df.itertuples():
        en, ga = str(r.text).strip(), str(r.label).strip()
        if not en or not ga:
            continue
        if norm(en) in test_en or norm(ga) in test_ga:
            dropped_test += 1
            continue
        key = (norm(en), norm(ga))
        if key in seen:
            continue
        seen.add(key)
        pairs.append({"en": en, "gaa": ga})
    random.Random(seed).shuffle(pairs)
    dev, train = pairs[:n_dev], pairs[n_dev:]
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in [("train", train), ("dev", dev)]:
        with open(out / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for p in rows:
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
    log = {"file_rows": len(df), "dropped_overlap_with_test": dropped_test, "train": len(train), "dev": len(dev), "test": len(test)}
    (out / "prep_log.json").write_text(json.dumps(log, indent=1))
    print(log)


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _marian_translate(tok, model, texts, beams=4, bs=16):
    import torch

    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    res = [""] * len(texts)
    for k in range(0, len(order), bs):
        idx = order[k : k + bs]
        enc = tok([texts[i] for i in idx], return_tensors="pt", padding=True, truncation=True, max_length=256)
        with torch.inference_mode():
            gen = model.generate(**enc, num_beams=beams, max_new_tokens=256)
        for i, t in zip(idx, tok.batch_decode(gen, skip_special_tokens=True), strict=True):
            res[i] = t
    return res


def finetune(split: Path, direction: str, out: Path, epochs: int = 4, lr: float = 5e-5, bs: int = 16, seed: int = 42) -> None:
    import torch
    from sacrebleu.metrics import CHRF
    from transformers import MarianMTModel, MarianTokenizer

    torch.manual_seed(seed)
    torch.set_num_threads(4)
    src, tgt = direction.split(">")
    train, dev = read_jsonl(split / "train.jsonl"), read_jsonl(split / "dev.jsonl")
    tok = MarianTokenizer.from_pretrained(HUB[direction])
    model = MarianMTModel.from_pretrained(HUB[direction])
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = epochs * ((len(train) + bs - 1) // bs)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 200) * max(0.0, 1 - s / steps))
    chrf = CHRF(word_order=2)

    def dev_score():
        model.eval()
        hyp = _marian_translate(tok, model, [d[src] for d in dev], beams=1, bs=32)
        return chrf.corpus_score(hyp, [[d[tgt] for d in dev]]).score

    log = [{"epoch": 0, "dev_chrf": dev_score()}]
    print(log[-1], flush=True)
    best = log[0]["dev_chrf"]
    model.save_pretrained(out)
    tok.save_pretrained(out)
    rng = random.Random(seed)
    for ep in range(1, epochs + 1):
        model.train()
        rng.shuffle(train)
        t0, total = time.time(), 0.0
        for k in range(0, len(train), bs):
            b = train[k : k + bs]
            enc = tok([x[src] for x in b], text_target=[x[tgt] for x in b], return_tensors="pt", padding=True, truncation=True, max_length=128)
            enc["labels"][enc["labels"] == tok.pad_token_id] = -100
            loss = model(**enc).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            total += loss.item() * len(b)
        s = dev_score()
        log.append({"epoch": ep, "train_loss": total / len(train), "dev_chrf": s, "minutes": (time.time() - t0) / 60})
        print(log[-1], flush=True)
        if s > best:
            best = s
            model.save_pretrained(out)
            tok.save_pretrained(out)
    (out / "train_log.json").write_text(json.dumps({"direction": direction, "epochs": epochs, "lr": lr, "batch": bs, "log": log, "best_dev_chrf": best}, indent=1))


QWEN_PROMPT = """You translate Ga (the language of the Ga people of Accra, Ghana) into English.
Translate the last Ga sentence. Reply with the English translation only.

{examples}
Ga: {text}
English:"""


def qwen_examples(split: Path, k: int = 8, seed: int = 3) -> str:
    train = [p for p in read_jsonl(split / "train.jsonl") if 5 <= len(p["en"].split()) <= 15]
    ex = random.Random(seed).sample(train, k)
    return "\n".join(f"Ga: {p['gaa']}\nEnglish: {p['en']}\n" for p in ex)


def translate(system: str, data: Path, out: Path, split: Path | None, model_dir: Path | None, questions: Path, direction: str = "gaa>en") -> None:
    test = pd.read_parquet(data / "ghananlp.parquet")
    test = test[test.lang == "gaa"].reset_index(drop=True)
    src = "local" if direction == "gaa>en" else "en"
    texts = test[src].tolist()
    qs = [r for r in csv.DictReader(open(questions, encoding="utf-8")) if r["lang"] == "gaa"] if direction == "gaa>en" else []
    qtexts = [r["question"] for r in qs]
    t0 = time.time()
    if system in ("opus", "opus_ft"):
        from transformers import MarianMTModel, MarianTokenizer

        path = str(model_dir) if system == "opus_ft" else HUB[direction]
        tok, model = MarianTokenizer.from_pretrained(path), MarianMTModel.from_pretrained(path).eval()
        hyp = _marian_translate(tok, model, texts)
        secs = time.time() - t0
        qhyp = _marian_translate(tok, model, qtexts) if qtexts else []
    elif system == "qwen14b_fewshot":
        from .llm import LlamaServer

        llm = LlamaServer("http://127.0.0.1:8081")
        llm.wait()
        ex = qwen_examples(split)

        def one(t):
            return llm.chat(QWEN_PROMPT.format(examples=ex, text=t), max_tokens=200)["text"].split("\n")[0].strip()

        hyp = [one(t) for t in texts]
        secs = time.time() - t0
        qhyp = [one(t) for t in qtexts]
    else:
        raise ValueError(system)
    name = {"opus": "opus_mt", "opus_ft": "opus_mt_ft_ghananlp", "qwen14b_fewshot": "qwen2.5_14b_fewshot"}[system]
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {"id": test["id"], "set": "ghananlp", "lang": "gaa", "direction": direction, "model": name, "hyp": hyp, "seconds_total": secs, "n": len(texts)}
    ).to_parquet(out / f"{name}.{direction.replace('>', '-')}.parquet", index=False)
    if qs:
        with open(out / f"questions_{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "ga_question", "read_as"])
            for r, h in zip(qs, qhyp, strict=True):
                w.writerow([r["id"], r["question"], h])


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("prep")
    a.add_argument("--data", type=Path, default=Path("data/mt"))
    a.add_argument("--out", type=Path, default=Path("data/ga"))
    b = sub.add_parser("finetune")
    b.add_argument("--split", type=Path, default=Path("data/ga"))
    b.add_argument("--direction", default="gaa>en")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--epochs", type=int, default=4)
    c = sub.add_parser("translate")
    c.add_argument("--system", required=True)
    c.add_argument("--data", type=Path, default=Path("data/mt"))
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--split", type=Path, default=Path("data/ga"))
    c.add_argument("--model-dir", type=Path)
    c.add_argument("--questions", type=Path, default=Path("data/qa/questions_gpt.csv"))
    c.add_argument("--direction", default="gaa>en")
    x = ap.parse_args()
    if x.cmd == "prep":
        prep(x.data, x.out)
    elif x.cmd == "finetune":
        finetune(x.split, x.direction, x.out, x.epochs)
    else:
        translate(x.system, x.data, x.out, x.split, x.model_dir, x.questions, x.direction)


if __name__ == "__main__":
    main()
