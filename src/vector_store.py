"""
Base vectorielle ChromaDB.

Rôle
    Stocker, pour chaque chunk : son vecteur, son texte et ses métadonnées
    (document, pages, article, date de version...), puis retrouver les k vecteurs
    les plus proches d'une question.

Pourquoi ChromaDB (et pas FAISS) ?
    - FAISS est une bibliothèque de recherche de vecteurs pure : il faut gérer
      soi-même le stockage du texte et des métadonnées. Son installation a échoué
      sous Windows sur cette machine.
    - Chroma est une base complète : persistance sur disque, métadonnées,
      filtres, index HNSW (graphe de voisinage approché, recherche en ~log n).

Nous calculons les embeddings NOUS-MÊMES (embedding_function=None) : on contrôle
le modèle, les préfixes E5 et la normalisation, et on compare plusieurs modèles.

Une collection par couple (stratégie de chunking, modèle) : "structural__e5-small".
"""

from __future__ import annotations

import chromadb
import numpy as np

from src import config

BATCH = 1000   # Chroma limite la taille d'un ajout ; on insère par paquets


def get_client(path=config.VECTOR_DB_DIR) -> chromadb.ClientAPI:
    path.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(path))


def collection_name(strategy: str, model_key: str) -> str:
    return f"{strategy}__{model_key}"


def _metadata(chunk: dict) -> dict:
    """
    Chroma n'accepte que str / int / float / bool comme valeurs de métadonnées
    (pas de liste, pas de None) : on convertit les pages en "17,18" et on omet
    les champs vides.
    """
    meta = {
        "doc_id": chunk["doc_id"], "title": chunk["title"], "doc_type": chunk["doc_type"],
        "version_date": chunk["version_date"], "source_url": chunk["source_url"],
        "strategy": chunk["strategy"], "pages": ",".join(map(str, chunk["pages"])),
        "page_start": chunk["page_start"], "page_end": chunk["page_end"],
    }
    if chunk.get("article") is not None:
        meta["article"] = int(chunk["article"])
    if chunk.get("section"):
        meta["section"] = chunk["section"]
    return meta


def build_collection(client, name: str, chunks: list[dict], embeddings: np.ndarray):
    """(Re)crée la collection : supprime l'ancienne pour garantir la reproductibilité."""
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)
    col = client.create_collection(name, embedding_function=None,
                                   configuration={"hnsw": {"space": "cosine"}})
    for i in range(0, len(chunks), BATCH):
        part = chunks[i:i + BATCH]
        col.add(ids=[c["chunk_id"] for c in part],
                embeddings=embeddings[i:i + BATCH].tolist(),
                documents=[c["text"] for c in part],
                metadatas=[_metadata(c) for c in part])
    return col


def get_collection(client, name: str):
    return client.get_collection(name, embedding_function=None)


def query(col, query_embedding: np.ndarray, k: int) -> list[dict]:
    """
    Les k chunks les plus proches. Chroma renvoie une DISTANCE cosinus (1 - cos) ;
    on la convertit en score de similarité (cos) : plus grand = plus proche.
    """
    res = col.query(query_embeddings=[query_embedding.tolist()], n_results=k,
                    include=["documents", "metadatas", "distances"])
    return [{"chunk_id": cid, "score": 1.0 - dist, "text": doc, "metadata": meta}
            for cid, dist, doc, meta in zip(res["ids"][0], res["distances"][0],
                                            res["documents"][0], res["metadatas"][0])]
