"""
Génération des réponses des LLM comparés sur les 60 questions (étape 6).

Protocole (comparaison équitable)
    - la recherche est faite UNE fois par question (structurel + E5-small, k = 5) :
      tous les LLM reçoivent exactement les mêmes sources et le même prompt ;
    - même température (0), même graine, même fenêtre de contexte ;
    - un modèle à la fois (boucle externe sur les modèles) : la carte graphique (4 Go)
      ne contient qu'un modèle, alterner les modèles imposerait un rechargement à chaque question.

Robustesse
    Chaque réponse est ajoutée immédiatement à results/generations/<modèle>.jsonl ;
    une question déjà présente est sautée : le script peut être relancé après une
    interruption sans tout refaire.

Ressources
    Après chaque réponse : mémoire du modèle (taille totale et part en mémoire GPU,
    via /api/ps d'Ollama) et mémoire vive des processus Ollama (psutil).

Utilisation :
    .\\.venv\\Scripts\\python.exe -X utf8 -u -m src.run_generation
    .\\.venv\\Scripts\\python.exe -X utf8 -u -m src.run_generation --models qwen2.5:3b
"""

from __future__ import annotations

import argparse
import json
import os
import time

import psutil
import requests

from src import config
from src.dataset import load_questions

GEN_DIR = config.RESULTS_DIR / "generations"


def output_path(model: str):
    return GEN_DIR / f"{model.replace(':', '_')}.jsonl"


def done_ids(model: str) -> set[str]:
    p = output_path(model)
    if not p.exists():
        return set()
    return {json.loads(l)["id"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()}


def resource_snapshot(model: str) -> dict:
    """Mémoire du modèle chargé (Ollama /api/ps) + RAM des processus Ollama."""
    snap = {"model_mem_mb": None, "gpu_share": None}
    try:
        for m in requests.get(f"{config.OLLAMA_URL}/api/ps", timeout=5).json().get("models", []):
            if m["name"] == model:
                snap["model_mem_mb"] = round(m["size"] / 2**20)
                snap["gpu_share"] = round(m["size_vram"] / m["size"], 2) if m["size"] else None
    except requests.RequestException:
        pass
    rss = sum(p.info["memory_info"].rss for p in psutil.process_iter(["name", "memory_info"])
              if p.info["name"] and p.info["name"].lower().startswith("ollama") and p.info["memory_info"])
    snap["ollama_ram_mb"] = round(rss / 2**20)
    return snap


def retrieve_all(questions: list[dict]) -> dict[str, tuple[list[dict], float]]:
    """Recherche faite une seule fois, partagée par tous les modèles."""
    from src import vector_store
    from src.embeddings import Embedder
    from src.retriever import DenseRetriever
    col = vector_store.get_collection(vector_store.get_client(), vector_store.collection_name(
        config.DEFAULT_CHUNKING, config.DEFAULT_EMBEDDING))
    retriever = DenseRetriever(Embedder(config.DEFAULT_EMBEDDING), col)
    out = {}
    for q in questions:
        t = time.perf_counter()
        hits = retriever.search(q["question"], config.DEFAULT_TOP_K)
        out[q["id"]] = (hits, (time.perf_counter() - t) * 1000)
    return out


def run(models: list[str]) -> None:
    from src.generator import OllamaGenerator
    from src.rag_pipeline import RAGPipeline

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    questions = load_questions()
    retrieved = retrieve_all(questions)
    print(f"recherche faite pour {len(retrieved)} questions", flush=True)

    for model in models:
        gen = OllamaGenerator(model)
        if not gen.available():
            print(f"[{model}] INDISPONIBLE dans Ollama : ignoré", flush=True)
            continue
        rag = RAGPipeline(retriever=None, generator=gen)
        todo = [q for q in questions if q["id"] not in done_ids(model)]
        print(f"[{model}] {len(todo)} question(s) à traiter", flush=True)
        t0 = time.perf_counter()
        with open(output_path(model), "a", encoding="utf-8") as f:
            for i, q in enumerate(todo, start=1):
                hits, retrieval_ms = retrieved[q["id"]]
                res = rag.answer_with_hits(q["question"], hits, retrieval_ms)
                res.pop("hits")
                res.update(id=q["id"], category=q["category"], **resource_snapshot(model))
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
                f.flush()
                print(f"[{model}] {i}/{len(todo)} {q['id']} {res['refusal_type']:13s} "
                      f"{res['total_s']:6.1f}s  ({time.perf_counter() - t0:.0f}s écoulées)", flush=True)
        print(f"[{model}] TERMINÉ", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=config.LLM_MODELS)
    run(ap.parse_args().models)
