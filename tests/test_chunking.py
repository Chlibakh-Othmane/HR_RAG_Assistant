"""Tests des stratégies de chunking et des mesures, sur un mini-Code fictif."""

import pytest

from src import config
from src.chunk_metrics import article_integrity, evidence_coverage
from src.chunking import (STRATEGIES, build_doc_texts, chunk_corpus, chunk_fixed,
                          chunk_recursive, chunk_structural)
from src.document_loader import load_jsonl

META = {"doc_id": "code_travail_2011", "title": "Code", "doc_type": "officiel",
        "publisher": "X", "source_url": "u", "version_date": "2011-10-26"}

LONG = "Phrase longue de l'article trois. " * 12           # ≈ 400 caractères


def page(n, text, footnotes=(), is_toc=False):
    return {**META, "page": n, "is_toc": is_toc, "text": text,
            "footnotes": [{"num": k, "text": v} for k, v in footnotes]}


PAGES = [
    page(1, "Livre premier : Des conventions\nChapitre premier : De l'essai\n"
            "Article 1\nLe premier article dit une chose.\nArticle 2[^7]"),
    page(2, "Article 3\n" + LONG + "\nChapitre II : De la formation\nArticle 4\nDernier article court.",
         footnotes=[(7, "Abrogé par la loi X.")]),
    page(3, "Sommaire ........ 1\n........ 2", is_toc=True),
]


@pytest.fixture
def doc():
    return build_doc_texts(PAGES)["code_travail_2011"]


def test_pages_exclues_et_correspondance_position_page(doc):
    assert doc.page_numbers == [1, 2]                      # la page de sommaire est exclue
    pos = doc.text.index("Article 3")
    assert doc.pages_for_span(pos, pos + 5) == [2]
    assert doc.pages_for_span(0, len(doc.text)) == [1, 2]


def test_fixed_respecte_la_taille_et_couvre_tout(doc):
    chunks = chunk_fixed(doc, max_chars=100, overlap=20)
    assert all(c["end"] - c["start"] <= 100 for c in chunks)
    assert chunks[0]["start"] == 0 and chunks[-1]["end"] == len(doc.text)
    # fenêtres successives décalées de 80 = 100 - 20
    assert [c["start"] for c in chunks[:3]] == [0, 80, 160]


def test_fixed_refuse_un_overlap_trop_grand(doc):
    with pytest.raises(ValueError):
        chunk_fixed(doc, max_chars=100, overlap=100)


def test_recursive_ne_depasse_pas_la_taille(doc):
    chunks = chunk_recursive(doc, max_chars=120, overlap=0)
    assert all(c["end"] - c["start"] <= 120 for c in chunks)


def test_structural_un_chunk_par_article_avec_contexte(doc):
    chunks = chunk_structural(doc, max_chars=1000, overlap=0)
    assert [c["article"] for c in chunks] == [1, 2, 3, 4]
    c1 = chunks[0]
    assert "Chapitre premier : De l'essai" in c1["text"] and c1["text"].endswith("une chose.")
    # un nouveau Chapitre remplace le précédent dans le contexte de l'article 4
    assert "Chapitre II : De la formation" in chunks[3]["section"]
    assert "Chapitre premier" not in chunks[3]["section"]


def test_structural_ajoute_la_note_de_bas_de_page(doc):
    art2 = [c for c in chunk_structural(doc, 1000, 0) if c["article"] == 2][0]
    assert "Article 2[^7]" in art2["text"] and "Abrogé par la loi X." in art2["text"]


def test_structural_sous_decoupe_un_article_trop_long(doc):
    parts = [c for c in chunk_structural(doc, max_chars=150, overlap=0) if c["article"] == 3]
    assert len(parts) > 1
    assert "(suite)" in parts[1]["text"] and "(suite)" not in parts[0]["text"]


def test_mesure_articles_coupes_et_melanges(doc):
    structural = article_integrity(chunk_structural(doc, 1000, 0), doc)
    assert structural["pct_articles_coupes"] == 0 and structural["pct_chunks_multi_articles"] == 0
    fixed = article_integrity(chunk_fixed(doc, 100, 0), doc)
    assert fixed["pct_articles_coupes"] > 0


def test_preuve_coupee_detectee(doc):
    q = [{"id": "Q01", "sources": [{"doc_id": "code_travail_2011", "page": 2, "article": 3,
                                    "evidence": "Phrase longue de l'article trois. Phrase longue"}]}]
    assert evidence_coverage(chunk_structural(doc, 1000, 0), q)["pct_preuves_intactes"] == 100.0
    # fenêtres de 20 caractères sans recouvrement : la preuve (48 car.) ne peut pas tenir entière
    assert evidence_coverage(chunk_fixed(doc, 20, 0), q)["pct_preuves_intactes"] == 0.0


def test_corpus_reel_identifiants_uniques():
    if not config.PAGES_JSONL.exists():
        pytest.skip("corpus absent")
    pages = load_jsonl(config.PAGES_JSONL)
    for s in STRATEGIES:
        ids = [c["chunk_id"] for c in chunk_corpus(pages, s)]
        assert len(ids) == len(set(ids))
