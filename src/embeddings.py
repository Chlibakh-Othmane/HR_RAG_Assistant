"""
Embeddings : transformer un texte en vecteur.

Idée
    Un modèle "sentence-transformer" (encodeur de type BERT) lit le texte découpé
    en tokens, produit un vecteur par token, puis les MOYENNE (mean pooling) en un
    seul vecteur de dimension fixe (384 pour E5-small et MiniLM, 768 pour E5-base).
    Il a été entraîné par apprentissage contrastif : une question et le passage qui
    y répond doivent avoir des vecteurs proches ; des textes sans rapport, éloignés.

Similarité cosinus
    cos(u, v) = u·v / (|u| |v|). On NORMALISE les vecteurs (|u| = 1) : le cosinus
    devient un simple produit scalaire, et la distance cosinus de Chroma vaut 1 - cos.

Préfixes E5
    Les modèles E5 ont été entraînés avec "query: " devant les questions et
    "passage: " devant les documents. Les oublier dégrade la recherche : ce n'est
    pas un détail. MiniLM n'utilise pas de préfixe.
"""

from __future__ import annotations

import os
import time

import numpy as np

from src import config

# Préfixes attendus par chaque famille de modèles (question, passage)
PREFIXES = {
    "e5-small": ("query: ", "passage: "),
    "e5-base": ("query: ", "passage: "),
    "minilm-l12": ("", ""),
}


class Embedder:
    """Encode questions et passages avec un modèle d'embeddings local (hors ligne)."""

    def __init__(self, model_key: str, device: str = "cpu", batch_size: int = 32):
        if model_key not in config.EMBEDDING_MODELS:
            raise ValueError(f"modèle inconnu : {model_key!r} (attendu : {list(config.EMBEDDING_MODELS)})")
        os.environ.setdefault("HF_HUB_OFFLINE", "1")     # les modèles sont déjà sur D:
        from sentence_transformers import SentenceTransformer  # import tardif : chargement lent

        self.key = model_key
        self.model_id = config.EMBEDDING_MODELS[model_key]
        self.query_prefix, self.passage_prefix = PREFIXES[model_key]
        self.batch_size = batch_size
        t = time.perf_counter()
        self.model = SentenceTransformer(self.model_id, cache_folder=str(config.HF_CACHE_DIR), device=device)
        self.load_seconds = time.perf_counter() - t

    @property
    def dim(self) -> int:
        return self.model.get_sentence_embedding_dimension()

    @property
    def max_tokens(self) -> int:
        """Au-delà, le texte est tronqué sans avertissement."""
        return self.model.max_seq_length

    def embed_passages(self, texts: list[str], show_progress: bool = False) -> np.ndarray:
        return self.model.encode([self.passage_prefix + t for t in texts], batch_size=self.batch_size,
                                 normalize_embeddings=True, show_progress_bar=show_progress,
                                 convert_to_numpy=True)

    def embed_query(self, question: str) -> np.ndarray:
        return self.model.encode(self.query_prefix + question, normalize_embeddings=True, convert_to_numpy=True)
