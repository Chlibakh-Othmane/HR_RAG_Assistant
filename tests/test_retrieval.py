"""Tests : tokenisation BM25, métriques de recherche, ChromaDB, recherche dense réelle."""

import numpy as np
import pytest

from src import config, vector_store
from src.evaluation import evaluate_question, summarize
from src.retriever import BM25Retriever, DenseRetriever, tokenize_fr


def chunk(cid, text, page=1, doc="code_travail_2011", article=None):
    return {"chunk_id": cid, "text": text, "doc_id": doc, "pages": [page], "page_start": page,
            "page_end": page, "article": article, "title": "Code", "doc_type": "officiel",
            "version_date": "2011-10-26", "source_url": "u", "section": None, "strategy": "test"}


CHUNKS = [
    chunk("c1", "Tout salarié a droit, à l'occasion de chaque naissance, à un congé de trois jours.", 97, article=269),
    chunk("c2", "La salariée en état de grossesse dispose d'un congé de maternité de quatorze semaines.", 64, article=152),
    chunk("c3", "Les heures supplémentaires donnent lieu à une majoration de salaire de 25 %.", 79, article=201),
]


def hit(c, score=1.0):
    return {"chunk_id": c["chunk_id"], "score": score, "text": c["text"], "doc_id": c["doc_id"],
            "pages": c["pages"], "article": c["article"], "metadata": {}}


Q_NAISSANCE = {"id": "Q01", "category": "simple", "sources": [
    {"doc_id": "code_travail_2011", "page": 97, "article": 269, "evidence": "congé de trois jours"}]}


def test_tokenisation_francaise():
    assert tokenize_fr("Le congé de l'Été") == ["conge", "ete"]


def test_metriques_premier_pertinent_au_rang_2():
    row = evaluate_question(Q_NAISSANCE, [hit(CHUNKS[1]), hit(CHUNKS[0]), hit(CHUNKS[2])])
    assert row["rr"] == 0.5 and row["rang_premier_pertinent"] == 2
    assert row["recall@1"] == 0 and row["recall@3"] == 1
    assert row["precision@3"] == pytest.approx(1 / 3)


def test_recall_partiel_multi_passages():
    q = {"id": "Q02", "category": "multi_passages", "sources": Q_NAISSANCE["sources"] + [
        {"doc_id": "code_travail_2011", "page": 64, "article": 152, "evidence": "quatorze semaines"}]}
    row = evaluate_question(q, [hit(CHUNKS[0]), hit(CHUNKS[2])])
    assert row["recall@3"] == 0.5           # 1 preuve sur 2 retrouvée


def test_mauvaise_page_non_pertinente():
    wrong_page = {**CHUNKS[0], "pages": [12]}
    assert evaluate_question(Q_NAISSANCE, [hit(wrong_page)])["rr"] == 0.0


def test_sans_reponse_exclue_des_moyennes():
    q_none = {"id": "Q03", "category": "sans_reponse", "sources": []}
    rows = [evaluate_question(Q_NAISSANCE, [hit(CHUNKS[0], 0.9)]),
            evaluate_question(q_none, [hit(CHUNKS[2], 0.4)])]
    for r in rows:
        r["latence_ms"] = 1.0
    s = summarize(rows)
    assert s["mrr"] == 1.0 and s["top1_avec_reponse"] == 0.9 and s["top1_sans_reponse"] == 0.4


def test_bm25_trouve_le_mot_rare():
    hits = BM25Retriever(CHUNKS).search("majoration des heures supplémentaires", k=3)
    assert hits[0]["chunk_id"] == "c3"


def test_chroma_aller_retour(tmp_path):
    client = vector_store.get_client(tmp_path / "db")
    emb = np.eye(3, dtype=float)                          # 3 vecteurs orthogonaux
    col = vector_store.build_collection(client, "test__unit", CHUNKS, emb)
    res = vector_store.query(col, np.array([0.9, 0.1, 0.0]), k=2)
    assert res[0]["chunk_id"] == "c1" and res[0]["score"] > res[1]["score"]
    assert res[0]["metadata"]["pages"] == "97" and res[0]["metadata"]["article"] == 269
    # reconstruire la collection la remplace (pas de doublons)
    col = vector_store.build_collection(client, "test__unit", CHUNKS, emb)
    assert col.count() == 3


def test_recherche_dense_reelle_e5(tmp_path):
    if not config.HF_CACHE_DIR.exists():
        pytest.skip("modèles absents")
    from src.embeddings import Embedder
    emb = Embedder("e5-small")
    client = vector_store.get_client(tmp_path / "db")
    col = vector_store.build_collection(client, "test__e5", CHUNKS,
                                        emb.embed_passages([c["text"] for c in CHUNKS]))
    hits = DenseRetriever(emb, col).search("Combien de jours de congé quand mon bébé naît ?", k=3)
    assert hits[0]["chunk_id"] == "c1"           # reformulation : "bébé naît" ~ "naissance"
    assert hits[0]["pages"] == [97]


def test_bootstrap_intervalle_contient_la_moyenne():
    from src.evaluation import bootstrap_ci
    vals = [1] * 40 + [0] * 10                  # moyenne 0,8
    lo, hi = bootstrap_ci(vals)
    assert lo < 0.8 < hi and hi - lo < 0.3
    assert bootstrap_ci([1] * 50) == (1.0, 1.0)  # aucune variabilité -> intervalle nul


def test_bootstrap_apparie_detecte_un_vrai_ecart():
    from src.evaluation import paired_bootstrap_pvalue
    a = [1] * 45 + [0] * 5
    assert paired_bootstrap_pvalue(a, [0] * 50) < 0.01      # écart massif
    assert paired_bootstrap_pvalue(a, a) == 1.0              # aucun écart
