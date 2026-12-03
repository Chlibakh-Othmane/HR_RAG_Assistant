"""Tests de l'assistant complet avec recherche, LLM et NLI simulés."""

import pytest

from src.assistant import HRAssistant
from src.prompts import REFUSAL_SENTENCE

META = {"title": "Code du travail", "doc_type": "officiel", "version_date": "2011-10-26",
        "source_url": "u", "section": None}
HITS = [{"chunk_id": "c1", "score": 0.9, "text": "Tout salarié a droit à un congé de trois jours pour chaque naissance.",
         "doc_id": "code_travail_2011", "pages": [97], "article": 269, "metadata": META}]


class FakeRetriever:
    def search(self, q, k):
        return HITS[:k]


def fake_generator_factory(answer):
    class Gen:
        def __init__(self, model):
            self.model = model

        def generate(self, system, user):
            return {"text": answer, "prompt_tokens": 50, "completion_tokens": 10, "context_saturated": False,
                    "load_s": 0, "prompt_eval_s": 0, "generation_s": 1.0, "total_s": 1.0,
                    "tokens_per_s": 10.0, "truncated_answer": False}
    return Gen


class FakeNLI:
    def predict(self, pairs):
        return [{"entailment": 0.9, "neutral": 0.05, "contradiction": 0.05} if h.lower() in p.lower()
                else {"entailment": 0.05, "neutral": 0.9, "contradiction": 0.05} for p, h in pairs]


def assistant(answer, nli=True):
    return HRAssistant(FakeRetriever(), FakeNLI() if nli else None, fake_generator_factory(answer))


def test_reponse_soutenue_acceptee():
    r = assistant("un congé de trois jours [S1].").ask("Naissance ?", model="m")
    assert r["verification"]["decision"] == "acceptee" and not r["nli_warning"] and not r["refused"]
    assert r["citations"][0]["reference"].startswith("Code du travail, article 269")
    assert r["total_s"] == pytest.approx(r["retrieval_ms"] / 1000 + r["llm_s"] + r["nli_s"], abs=0.01)


def test_reponse_partiellement_soutenue_avertissement():
    r = assistant("un congé de trois jours [S1]. Il est payé par la CNSS [S1].").ask("?", model="m")
    assert r["nli_warning"] and r["answer"] == r["raw_answer"]          # politique prudente


def test_rien_de_soutenu_refus():
    r = assistant("Le télétravail est encadré par l'article 352.").ask("?", model="m")
    assert r["refused"] and r["answer"] == REFUSAL_SENTENCE and r["citations"] == []
    assert r["raw_answer"].startswith("Le télétravail")                  # la réponse brute reste consultable


def test_sans_verification():
    r = assistant("Payé par la CNSS.", nli=False).ask("?", model="m", verify=True)
    assert r["verification"] is None and r["policy"] == "prudente"
    r = assistant("Payé par la CNSS.").ask("?", model="m", verify=False)
    assert r["verification"] is None and r["policy"] == "aucune" and r["answer"] == "Payé par la CNSS."


def test_question_vide_refusee():
    with pytest.raises(ValueError):
        assistant("x").ask("   ")
