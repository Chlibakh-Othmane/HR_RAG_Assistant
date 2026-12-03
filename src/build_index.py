"""
Construction des index vectoriels : encodage des chunks + collections ChromaDB.

Pourquoi un script séparé du notebook ?
    L'encodage est l'opération la plus coûteuse du projet (≈ 5 000 chunks × 3 modèles
    sur CPU). Une première exécution dans le notebook a été interrompue au bout de
    50 minutes. Ce script :
      - met en CACHE les vecteurs de chaque couple (stratégie, modèle) sur disque
        (vector_db/embeddings_cache/*.npy) ;
      - est REPRENABLE : un couple déjà calculé, avec les mêmes chunks, est sauté ;
      - affiche sa progression et mesure le débit (chunks/seconde).
    Le notebook 04 ne fait ensuite que charger ces vecteurs (quelques secondes).

Utilisation :
    .\\.venv\\Scripts\\python.exe -X utf8 -u -m src.build_index
    .\\.venv\\Scripts\\python.exe -X utf8 -u -m src.build_index --models e5-small --strategies structural
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time

import numpy as np

from src import config, vector_store
from src.chunking import STRATEGIES, chunks_path
from src.document_loader import load_jsonl

CACHE_DIR = config.VECTOR_DB_DIR / "embeddings_cache"


def _cache_paths(strategy: str, model_key: str):
    base = CACHE_DIR / vector_store.collection_name(strategy, model_key)
    return base.with_suffix(".npy"), base.with_suffix(".json")


def _fingerprint(chunks: list[dict]) -> str:
    """Empreinte des chunks : si le chunking change, le cache est invalidé automatiquement."""
    h = hashlib.sha256()
    for c in chunks:
        h.update(c["chunk_id"].encode()); h.update(c["text"].encode())
    return h.hexdigest()


def load_cached(strategy: str, model_key: str, chunks: list[dict]):
    """Vecteurs + métadonnées d'encodage si le cache existe et correspond aux chunks, sinon None."""
    npy, meta_path = _cache_paths(strategy, model_key)
    if not (npy.exists() and meta_path.exists()):
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta["fingerprint"] != _fingerprint(chunks):
        return None
    return np.load(npy), meta


def encode_and_cache(embedder, strategy: str, chunks: list[dict], batch: int = 64) -> tuple[np.ndarray, dict]:
    """Encode par paquets en affichant la progression ; sauvegarde vecteurs + temps mesuré."""
    texts = [c["text"] for c in chunks]
    parts, t0 = [], time.perf_counter()
    for i in range(0, len(texts), batch):
        parts.append(embedder.embed_passages(texts[i:i + batch]))
        done = min(i + batch, len(texts))
        el = time.perf_counter() - t0
        print(f"      {done:5d}/{len(texts)}  {el:6.0f}s  ({done / el:.1f} chunks/s)", flush=True)
    vectors = np.vstack(parts)
    meta = {"strategy": strategy, "model": embedder.key, "n": len(chunks), "dim": int(vectors.shape[1]),
            "encode_seconds": round(time.perf_counter() - t0, 1), "fingerprint": _fingerprint(chunks),
            "max_tokens": embedder.max_tokens}
    meta["chunks_per_second"] = round(len(chunks) / meta["encode_seconds"], 2)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    npy, meta_path = _cache_paths(strategy, embedder.key)
    np.save(npy, vectors)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return vectors, meta


def build_all(models=None, strategies=STRATEGIES) -> list[dict]:
    from src.embeddings import Embedder
    client = vector_store.get_client()
    chunks = {s: load_jsonl(chunks_path(s)) for s in strategies}
    report = []
    for model_key in models or list(config.EMBEDDING_MODELS):
        todo = [s for s in strategies if load_cached(s, model_key, chunks[s]) is None]
        embedder = Embedder(model_key) if todo else None      # on ne charge le modèle que si besoin
        for s in strategies:
            cached = load_cached(s, model_key, chunks[s])
            if cached is None:
                print(f"[{model_key} | {s}] encodage de {len(chunks[s])} chunks…", flush=True)
                vectors, meta = encode_and_cache(embedder, s, chunks[s])
            else:
                vectors, meta = cached
                print(f"[{model_key} | {s}] cache valide ({meta['encode_seconds']}s mesurées à l'encodage)", flush=True)
            vector_store.build_collection(client, vector_store.collection_name(s, model_key), chunks[s], vectors)
            report.append(meta)
        del embedder
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=None)
    ap.add_argument("--strategies", nargs="*", default=list(STRATEGIES))
    args = ap.parse_args()
    for m in build_all(args.models, args.strategies):
        print(f"{m['model']:11s} {m['strategy']:11s} n={m['n']:4d} dim={m['dim']} "
              f"{m['encode_seconds']:7.1f}s  {m['chunks_per_second']} chunks/s")
