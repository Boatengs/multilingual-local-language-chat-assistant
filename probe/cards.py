import json, sys
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download
api = HfApi()
ids = ["ghanaopenai/gemma-3-1b-ghana-mt", "ghanaopenai/gloss-mt-translategemma-4b", "ghanaopenai/gloss-mt-nllb-3.3b",
       "ghananlpcommunity/opani-translate_1b-merged-16bit", "ghananlpcommunity/gloss-mt", "google/translategemma-4b-it",
       "google/translategemma-12b-it", "WindyTranslate/translate-gaa-en", "ghanaopenai/ghana-llm-base"]
out = {}
for i in ids:
    try:
        info = api.model_info(i, files_metadata=False)
        files = [s.rfilename for s in info.siblings][:60]
        card = Path(hf_hub_download(i, "README.md")).read_text(errors="ignore")
        out[i] = {"files": files, "card": card[:9000], "gated": getattr(info, "gated", None)}
    except Exception as e:
        out[i] = {"error": repr(e)[:300]}
Path("probe/out/cards2.json").write_text(json.dumps(out, indent=1))
