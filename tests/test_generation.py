"""
Tests de la génération et du pipeline avec un LLM SIMULÉ.

Pourquoi simuler le LLM ? Un vrai LLM est lent et ses réponses peuvent varier :
on teste ici NOTRE logique (contexte, refus, citations) de façon rapide et
déterministe. Un test d'intégration réel (sauté si Ollama est éteint) complète.
"""

import pytest

from src import prompts
from src.rag_pipeline import RAGPipeline, extract_citations, format_citation, is_refusal

META = {"title": "Code du travail", "doc_type": "officiel", "version_date": "2011-10-26",
        "source_url": "u", "section": None}
HITS = [
    {"chunk_id": "c1", "score": 0.89, "text": "Article 269\nCongé de trois jours pour chaque naissance.",
     "doc_id": "code_travail_2011", "pages": [97, 98], "article": 269, "metadata": META},
    {"chunk_id": "c2", "score": 0.80, "text": "Le CESE préconise une réforme.",
     "doc_id": "cese_ipe_2021", "pages": [34], "article": None,
     "metadata": {**META, "title": "Avis CESE", "doc_type": "avis", "version_date": "2021-06-30"}},
]


class FakeRetriever:
    def search(self, question, k):
        return HITS[:k]


class FakeGenerator:
    model = "fake"

    def __init__(self, text):
        self.text, self.last_user = text, None

    def generate(self, system, user):
        self.last_user = user
        return {"text": self.text, "prompt_tokens": 100, "completion_tokens": 10, "context_saturated": False,
                "load_s": 0, "prompt_eval_s": 0, "generation_s": 0, "total_s": 0, "tokens_per_s": None,
                "truncated_answer": False}


def test_contexte_numerote_avec_metadonnees():
    ctx = prompts.build_context(HITS)
    assert "[S1] Code du travail — article 269 — p. 97-98 — texte de loi — version du 2011-10-26" in ctx
    assert "[S2] Avis CESE — p. 34 — avis consultatif" in ctx


@pytest.mark.parametrize("answer, expected", [
    (prompts.REFUSAL_SENTENCE, True),
    ("« Je ne trouve pas cette information dans les documents fournis. »", True),
    ("JE NE TROUVE PAS CETTE INFORMATION.", True),
    ("", True),
    ("Le congé est de trois jours [S1].", False),
])
def test_detection_du_refus(answer, expected):
    assert is_refusal(answer) is expected


def test_refus_partiel_n_est_pas_un_refus():
    # Cas réel (llama3.2, Q14) : affirmations puis phrase de refus en conclusion
    answer = ("Puisque le salarié a travaillé 7 ans, l'indemnité est de 240 heures de salaire, "
              "calculée sur les 52 dernières semaines.\n\n" + prompts.REFUSAL_SENTENCE)
    from src.rag_pipeline import refusal_type
    assert refusal_type(answer) == "refus_partiel" and not is_refusal(answer)
    assert refusal_type(prompts.REFUSAL_SENTENCE) == "refus"
    assert refusal_type("Trois jours [S1].") == "reponse"


def test_citations_valides_et_inventees():
    assert extract_citations("Trois jours [S1][S2]. Voir aussi [S7].", 2) == ([1, 2], [7])


def test_reference_lisible():
    assert format_citation(HITS[0]) == "Code du travail, article 269, p. 97-98 (version du 2011-10-26)"


def test_pipeline_reponse_citee():
    gen = FakeGenerator("Le salarié a droit à trois jours [S1].")
    res = RAGPipeline(FakeRetriever(), gen, k=2).answer("Congé naissance ?")
    assert not res["refused"] and not res["uncited_answer"]
    assert res["citations"][0]["reference"].startswith("Code du travail, article 269")
    assert "Question : Congé naissance ?" in gen.last_user        # la question est bien transmise


def test_pipeline_signale_reponse_sans_citation_et_citation_inventee():
    res = RAGPipeline(FakeRetriever(), FakeGenerator("Trois jours, selon le Code [S9]."), k=2).answer("?")
    assert res["uncited_answer"] and res["invented_citations"] == ["S9"]


def test_pipeline_refus():
    res = RAGPipeline(FakeRetriever(), FakeGenerator(prompts.REFUSAL_SENTENCE), k=2).answer("CIMR ?")
    assert res["refused"] and res["citations"] == [] and not res["uncited_answer"]


def test_ollama_reel_repond():
    from src.generator import OllamaGenerator
    gen = OllamaGenerator("llama3.2:3b", num_predict=30)
    if not gen.available():
        pytest.skip("Ollama ou llama3.2:3b indisponible")
    out = gen.generate("Réponds en un mot.", "Quelle est la capitale du Maroc ?")
    assert out["text"] and out["prompt_tokens"] > 0 and not out["context_saturated"]
