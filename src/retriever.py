"""
Retrievers : trouver les k chunks les plus pertinents pour une question.

Deux familles, même interface search(question, k) -> liste de "hits" :

- DenseRetriever (recherche SÉMANTIQUE) : question -> vecteur -> k plus proches
  voisins dans ChromaDB. Comprend les reformulations ("embaucher un jeune de 14 ans"
  ~ "âge de quinze ans révolus") mais peut rater un mot-clé rare ou un nombre.

- BM25Retriever (recherche LEXICALE, point de comparaison) : score fondé sur les
  mots communs, pondérés par leur rareté (IDF) et normalisés par la longueur du
  chunk. Excellent sur les termes exacts ("CIMR", "article 39"), aveugle aux synonymes.

Format d'un hit : {chunk_id, score, text, doc_id, pages, article, metadata}
"""

from __future__ import annotations

import re
import time
import unicodedata

import numpy as np
from rank_bm25 import BM25Okapi

from src import vector_store
from src.embeddings import Embedder

# Mots grammaticaux français très fréquents : ils n'aident pas à distinguer les chunks.
STOPWORDS = set("""
a au aux avec ce ces cet cette d dans de des du elle en est et il ils je l la le les leur
leurs lui ma mais me mes mon n ne nos notre nous on ou par pas pour qu que qui s sa se ses
son sur ta te tes ton tu un une vos votre vous y à été être est sont ont avoir fait
""".split())


def tokenize_fr(text: str) -> list[str]:
    """Minuscules, accents retirés (é = e), découpage en mots, mots vides retirés."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return [t for t in re.findall(r"\w+", text) if t not in STOPWORDS]


def _hit_from_chunk(chunk: dict, score: float) -> dict:
    return {"chunk_id": chunk["chunk_id"], "score": float(score), "text": chunk["text"],
            "doc_id": chunk["doc_id"], "pages": chunk["pages"], "article": chunk.get("article"),
            "metadata": {k: chunk[k] for k in ("title", "doc_type", "version_date", "source_url", "section")}}


class BM25Retriever:
    name = "bm25"

    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        t = time.perf_counter()
        self.bm25 = BM25Okapi([tokenize_fr(c["text"]) for c in chunks])   # k1=1.5, b=0.75 par défaut
        self.index_seconds = time.perf_counter() - t

    def search(self, question: str, k: int = 5) -> list[dict]:
        scores = self.bm25.get_scores(tokenize_fr(question))
        top = np.argsort(scores)[::-1][:k]
        return [_hit_from_chunk(self.chunks[i], scores[i]) for i in top]


class DenseRetriever:
    def __init__(self, embedder: Embedder, collection):
        self.embedder = embedder
        self.collection = collection
        self.name = embedder.key

    def search(self, question: str, k: int = 5) -> list[dict]:
        hits = vector_store.query(self.collection, self.embedder.embed_query(question), k)
        out = []
        for h in hits:
            m = h["metadata"]
            out.append({"chunk_id": h["chunk_id"], "score": h["score"], "text": h["text"],
                        "doc_id": m["doc_id"], "pages": [int(p) for p in m["pages"].split(",")],
                        "article": m.get("article"), "metadata": m})
        return out
