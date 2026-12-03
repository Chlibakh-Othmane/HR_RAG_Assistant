"""Tests des mesures de qualité des réponses générées."""

import math

from src.generation_metrics import evaluate_record, fact_score, n_sentences, normalize, summarize_model

Q_ANS = {"id": "Q04", "category": "simple", "key_facts": [["trois jours", "3 jours"]],
         "sources": [{"doc_id": "code_travail_2011", "page": 97, "article": 269,
                      "evidence": "à un congé de trois jours"}]}
Q_NONE = {"id": "Q15", "category": "sans_reponse", "key_facts": [], "sources": []}
CHUNKS = {"good": "Tout salarié a droit, à l'occasion de chaque naissance, à un congé de trois jours.",
          "other": "Les heures supplémentaires sont majorées de 25 %."}


def rec(answer, rtype="reponse", cited=(), invented=()):
    return {"model": "m", "answer": answer, "refusal_type": rtype,
            "citations": [{"chunk_id": c} for c in cited], "invented_citations": list(invented),
            "total_s": 2.0, "tokens_per_s": 25.0, "load_s": 1.0, "completion_tokens": 20, "prompt_tokens": 900,
            "model_mem_mb": 2000, "gpu_share": 1.0, "ollama_ram_mb": 500}


def test_normalisation_nombres_et_accents():
    assert normalize("1.000,00 DH — 6,40 % — 25 % — Été") == "1000.00 dh — 6.40% — 25% — ete"


def test_score_de_faits_partiel():
    facts = [["780 jours"], ["260 jours"], ["70%"]]
    assert fact_score("Il faut 780 jours et 260 jours de cotisation.", facts) == 2 / 3
    assert math.isnan(fact_score("x", []))


def test_reponse_exacte_et_citation_pertinente():
    r = evaluate_record(Q_ANS, rec("Le salarié a droit à 3 jours [S1].", cited=["good"]), CHUNKS)
    assert r["exact"] and r["correct"] and r["consignes_ok"]
    assert r["precision_citations"] == 1.0 and r["rappel_citations"] == 1.0


def test_citation_non_pertinente_et_reponse_fausse():
    r = evaluate_record(Q_ANS, rec("Le salarié a droit à 10 jours [S2].", cited=["other"]), CHUNKS)
    assert not r["exact"] and r["fact_score"] == 0 and r["precision_citations"] == 0.0


def test_refus_injustifie_et_refus_justifie():
    r = evaluate_record(Q_ANS, rec("Je ne trouve pas cette information...", rtype="refus"), CHUNKS)
    assert r["refus_injustifie"] and not r["correct"]
    r = evaluate_record(Q_NONE, rec("Je ne trouve pas cette information...", rtype="refus"), CHUNKS)
    assert r["refus_justifie"] and r["correct"]
    r = evaluate_record(Q_NONE, rec("Bla. Je ne trouve pas cette information...", rtype="refus_partiel"), CHUNKS)
    assert not r["correct"]


def test_compte_de_phrases_et_agregats():
    assert n_sentences("Une phrase. Deux phrases ! Trois ?") == 3
    rows = [evaluate_record(Q_ANS, rec("3 jours [S1].", cited=["good"]), CHUNKS),
            evaluate_record(Q_NONE, rec("Je ne trouve pas...", rtype="refus"), CHUNKS)]
    s = summarize_model(rows)
    assert s["accuracy_globale"] == 1.0 and s["refus_justifies"] == 1.0 and s["exactitude"] == 1.0
