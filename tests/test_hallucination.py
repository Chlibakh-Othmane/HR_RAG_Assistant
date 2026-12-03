"""Tests du détecteur d'hallucinations : découpage, verdicts, décision (NLI simulé + réel)."""

import pytest

from src import config
from src.hallucination_detector import claim_verdict, split_claims, verify_answer
from src.prompts import REFUSAL_SENTENCE


def test_decoupage_phrases_listes_et_citations():
    answer = ("Selon le Code, le congé dure trois jours [S1]. Il est payé par l'employeur [S2][S3].\n"
              "Les cas sont les suivants :\n- mariage : quatre jours [S1] ;\n- décès : trois jours.")
    claims = split_claims(answer)
    assert [c["text"] for c in claims] == ["Selon le Code, le congé dure trois jours",
                                           "Il est payé par l'employeur", "mariage : quatre jours",
                                           "décès : trois jours"]
    assert [c["cited"] for c in claims] == [[1], [2, 3], [1], []]


def test_refus_et_fragments_ignores():
    assert split_claims(REFUSAL_SENTENCE) == []
    assert split_claims("Oui. " + REFUSAL_SENTENCE) == []          # "Oui" : 1 mot, ignoré


def test_verdicts():
    ent = {"entailment": 0.9, "neutral": 0.05, "contradiction": 0.05}
    neu = {"entailment": 0.1, "neutral": 0.8, "contradiction": 0.1}
    con = {"entailment": 0.05, "neutral": 0.1, "contradiction": 0.85}
    assert claim_verdict([neu, ent])[0] == "soutenue"              # une seule source suffit
    assert claim_verdict([neu, con])[0] == "contredite"
    assert claim_verdict([neu, neu])[0] == "non_justifiee"


class FakeNLI:
    """Implique si l'affirmation est contenue mot pour mot dans la prémisse ; sinon neutre."""
    def predict(self, pairs):
        return [{"entailment": 0.9, "neutral": 0.05, "contradiction": 0.05} if h.lower() in p.lower()
                else {"entailment": 0.05, "neutral": 0.9, "contradiction": 0.05} for p, h in pairs]


SOURCES = ["Tout salarié a droit à un congé de trois jours pour chaque naissance.",
           "Le congé de maternité dure quatorze semaines."]


def test_decision_acceptee_corrigee_refusee():
    nli = FakeNLI()
    ok = verify_answer("Un congé de trois jours [S1].", SOURCES, nli)
    assert ok["decision"] == "acceptee" and ok["faithfulness"] == 1.0 and not ok["hallucination"]
    mixed = verify_answer("Un congé de trois jours [S1]. Il est payé par la CNSS [S1].", SOURCES, nli)
    assert mixed["decision"] == "corrigee" and mixed["faithfulness"] == 0.5
    assert mixed["corrected_answer"] == "Un congé de trois jours [S1]."
    bad = verify_answer("Le télétravail est encadré par l'article 352.", SOURCES, nli)
    assert bad["decision"] == "refusee" and bad["corrected_answer"] == REFUSAL_SENTENCE


def test_affirmation_non_citee_verifiee_contre_toutes_les_sources():
    res = verify_answer("Le congé de maternité dure quatorze semaines.", SOURCES, FakeNLI())
    assert res["claims"][0]["premises"] == ["S1", "S2"] and res["decision"] == "acceptee"


@pytest.mark.slow
def test_nli_reel_trois_classes():
    if not config.HF_CACHE_DIR.exists():
        pytest.skip("modèle NLI absent")
    from src.hallucination_detector import NLIVerifier
    nli = NLIVerifier()
    p = SOURCES[0]
    labels = [max(r, key=r.get) for r in nli.predict([
        (p, "Le salarié a droit à trois jours de congé pour une naissance."),
        (p, "Le salarié a droit à dix jours de congé pour une naissance."),
        (p, "Le congé de naissance est payé par la CNSS.")])]
    assert labels == ["entailment", "contradiction", "neutral"]


def test_politiques_appliquees():
    from src.hallucination_detector import apply_policy
    ver = {"decision": "corrigee", "corrected_answer": "Un congé de trois jours [S1]."}
    original = "Un congé de trois jours [S1]. Payé par la CNSS [S1]."
    assert apply_policy(original, ver, "aucune") == (original, False)
    assert apply_policy(original, ver, "prudente") == (original, True)          # gardée + avertissement
    assert apply_policy(original, ver, "stricte") == ("Un congé de trois jours [S1].", False)
    assert apply_policy(original, {"decision": "refusee"}, "prudente") == (REFUSAL_SENTENCE, False)
    with pytest.raises(ValueError):
        apply_policy(original, ver, "inconnue")
