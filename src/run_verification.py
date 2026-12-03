"""
Vérification NLI des réponses générées à l'étape 6 (180 réponses : 3 LLM × 60 questions).

Pour chaque réponse : on retrouve le texte des 5 sources [S1]…[S5] qu'avait reçues
le LLM (mêmes chunk_id), on vérifie chaque affirmation et on enregistre la décision
(acceptée / corrigée / refusée) dans results/verification/<modèle>.jsonl.
Reprenable : une réponse déjà vérifiée est sautée.

Utilisation :
    .\\.venv\\Scripts\\python.exe -X utf8 -u -m src.run_verification
"""

from __future__ import annotations

import argparse
import json
import time

from src import config
from src.chunking import chunks_path
from src.document_loader import load_jsonl
from src.hallucination_detector import NLIVerifier, verify_answer
from src.run_generation import output_path

VERIF_DIR = config.RESULTS_DIR / "verification"


def verification_path(model: str):
    return VERIF_DIR / f"{model.replace(':', '_')}.jsonl"


def run(models: list[str]) -> None:
    VERIF_DIR.mkdir(parents=True, exist_ok=True)
    chunk_text = {c["chunk_id"]: c["text"] for c in load_jsonl(chunks_path(config.DEFAULT_CHUNKING))}
    verifier = NLIVerifier()
    for model in models:
        out = verification_path(model)
        done = {json.loads(l)["id"] for l in out.read_text(encoding="utf-8").splitlines()} if out.exists() else set()
        records = [r for r in load_jsonl(output_path(model)) if r["id"] not in done]
        print(f"[{model}] {len(records)} réponse(s) à vérifier", flush=True)
        t0 = time.perf_counter()
        with open(out, "a", encoding="utf-8") as f:
            for i, rec in enumerate(records, start=1):
                sources = [chunk_text[s["chunk_id"]] for s in rec["retrieved"]]
                t = time.perf_counter()
                res = verify_answer(rec["answer"], sources, verifier)
                res.update(id=rec["id"], category=rec["category"], model=model,
                           refusal_type=rec["refusal_type"], nli_s=round(time.perf_counter() - t, 2))
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
                f.flush()
                print(f"[{model}] {i}/{len(records)} {rec['id']} {res['decision']:16s} "
                      f"{res['n_claims']} affirmation(s) {res['nli_s']:5.1f}s "
                      f"({time.perf_counter() - t0:.0f}s écoulées)", flush=True)
        print(f"[{model}] TERMINÉ", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=config.LLM_MODELS)
    run(ap.parse_args().models)
