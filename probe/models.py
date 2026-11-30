"""List Hub models that may translate Ga (gaa) to or from English."""
import json
from pathlib import Path
from huggingface_hub import HfApi

api = HfApi()
seen = {}
queries = ["gaa", "ga-en", "gaa-en", "en-gaa", "ga_en", "english-ga", "ga-english", "ghanaian", "ghana", "ghananlp", "ghanaopenai", "akan", "kasa", "khaya"]
for q in queries:
    for m in api.list_models(search=q, limit=200, full=True):
        seen[m.id] = m
for lang in ["gaa"]:
    for m in api.list_models(language=lang, limit=500, full=True):
        seen[m.id] = m
for author in ["ghananlp", "GhanaNLP", "ghanaopenai", "Ghana-NLP", "masakhane", "facebook"]:
    try:
        for m in api.list_models(author=author, limit=500, full=True):
            if author != "facebook" or "nllb" in m.id.lower():
                seen[m.id] = m
    except Exception as e:
        print(author, e)
rows = []
for mid, m in seen.items():
    tags = list(m.tags or [])
    rows.append({"id": mid, "pipeline": m.pipeline_tag, "downloads": m.downloads, "likes": m.likes,
                 "modified": str(m.last_modified), "gaa_tag": "gaa" in tags or "language:gaa" in tags, "tags": tags[:40]})
rows.sort(key=lambda r: (not r["gaa_tag"], -(r["downloads"] or 0)))
out = Path("probe/out"); out.mkdir(parents=True, exist_ok=True)
(out / "ga_models.json").write_text(json.dumps(rows, indent=1))
cards = {}
for r in rows:
    if r["gaa_tag"] or "ga" in r["id"].lower().replace("ghana", ""):
        try:
            p = api.hf_hub_download(r["id"], "README.md")
            cards[r["id"]] = Path(p).read_text(errors="ignore")[:4000]
        except Exception as e:
            cards[r["id"]] = f"ERR {e}"
(out / "ga_cards.json").write_text(json.dumps(cards, indent=1))
print(len(rows), sum(r["gaa_tag"] for r in rows))
