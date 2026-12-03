"""
Tests du validateur du jeu d'évaluation.

Idée clé : on teste que le validateur DÉTECTE les erreurs (preuve inventée,
mauvaise page, mauvais article...). Un validateur qui ne signale jamais rien
ne prouverait rien.
"""

import copy

import pytest

from src import config
from src.dataset import load_questions, summary, validate
from src.document_loader import load_jsonl

# Mini-corpus fictif de deux pages, au format de pages.jsonl
PAGES = [
    {"doc_id": "code_travail_2011", "page": 1,
     "text": "Article 1\nLe congé dure trois jours.\nArticle 2\nLe préavis est de huit jours."},
    {"doc_id": "code_travail_2011", "page": 2, "text": "Article 3\nAutre disposition."},
]

GOOD = {
    "id": "Q01", "question": "Durée du congé ?", "category": "simple",
    "expected_behavior": "repondre", "should_refuse": False,
    "expected_answer": "Trois jours.",
    "sources": [{"doc_id": "code_travail_2011", "page": 1, "article": 1,
                 "evidence": "Le congé dure trois jours."}],
    "distractors": [], "notes": "", "status": "brouillon", "key_facts": [["trois jours"]],
}


def variant(**changes):
    q = copy.deepcopy(GOOD)
    q.update(changes)
    return q


def test_question_correcte_acceptee():
    assert validate([GOOD], PAGES) == []


def test_preuve_inventee_detectee():
    bad_src = [{**GOOD["sources"][0], "evidence": "Le congé dure dix jours."}]
    errors = validate([variant(sources=bad_src)], PAGES)
    assert any("preuve introuvable" in e for e in errors)


def test_mauvaise_page_detectee():
    bad_src = [{**GOOD["sources"][0], "page": 2}]
    assert any("preuve introuvable" in e for e in validate([variant(sources=bad_src)], PAGES))


def test_mauvais_article_detecte():
    bad_src = [{**GOOD["sources"][0], "article": 2}]
    assert any("article 2" in e for e in validate([variant(sources=bad_src)], PAGES))


def test_sans_reponse_ne_doit_pas_avoir_de_reponse():
    q = variant(category="sans_reponse", expected_behavior="refuser",
                should_refuse=True, expected_answer="Quelque chose", sources=[])
    assert any("sans réponse" in e for e in validate([q], PAGES))


def test_multi_passages_exige_deux_sources():
    q = variant(category="multi_passages")
    assert any("au moins 2" in e for e in validate([q], PAGES))


def test_identifiant_en_double_detecte():
    assert any("double" in e for e in validate([GOOD, GOOD], PAGES))


# ----------------------- jeu réel (intégration) ------------------------

def test_jeu_reel_valide():
    if not config.EVAL_DATASET.exists() or not config.PAGES_JSONL.exists():
        pytest.skip("jeu d'évaluation ou corpus absent")
    questions = load_questions()
    assert validate(questions, load_jsonl(config.PAGES_JSONL)) == []
    assert summary(questions)["total"] == len(questions)


def test_identifiant_mal_forme_detecte():
    assert any("identifiant invalide" in e for e in validate([variant(id="X1")], PAGES))


def test_json_invalide_indique_fichier_et_ligne(tmp_path):
    f = tmp_path / "questions_etudiant.jsonl"
    f.write_text('{"id": "E01", "question": "a",}\n', encoding="utf-8")   # virgule finale interdite
    with pytest.raises(ValueError, match="ligne 1"):
        load_questions([f])


def test_exemple_du_guide_est_valide():
    """L'exemple E01 donné dans GUIDE_REDACTION.md doit passer le validateur."""
    if not config.PAGES_JSONL.exists():
        pytest.skip("corpus absent")
    import json
    import re
    guide = (config.EVAL_DIR / "GUIDE_REDACTION.md").read_text(encoding="utf-8")
    example = json.loads(re.search(r'^\{"id": "E01".*\}$', guide, re.M).group(0))
    assert validate([example], load_jsonl(config.PAGES_JSONL)) == []


def test_recherche_corpus_trouve_page_et_article():
    if not config.PAGES_JSONL.exists():
        pytest.skip("corpus absent")
    from src.corpus_search import search
    hits = search("congé de maternité de quatorze semaines", load_jsonl(config.PAGES_JSONL))
    assert [(h["doc_id"], h["page"], h["article"]) for h in hits] == [("code_travail_2011", 64, 152)]


def test_jeu_reel_respecte_la_repartition_cible():
    """60 questions : 30 simples, 10 multi-passages, 10 sans réponse, 10 ambiguës."""
    if not config.EVAL_DATASET.exists():
        pytest.skip("jeu d'évaluation absent")
    import collections
    from src.dataset import TARGET_COUNTS
    counts = collections.Counter(q["category"] for q in load_questions())
    assert dict(counts) == TARGET_COUNTS
