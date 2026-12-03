"""
Évaluation des réponses générées (étape 6).

Exactitude par "faits clés"
    Pour chaque question avec réponse, le jeu d'évaluation liste les faits
    INDISPENSABLES (un délai, un taux, une condition), chacun avec ses variantes
    acceptées : [["trois jours", "3 jours"]]. Une réponse est EXACTE si elle n'est
    pas un refus et contient tous ses faits clés (après normalisation : minuscules,
    accents retirés, "1.000" = "1000", "6,40" = "6.40", "25 %" = "25%").
    Mesure objective et reproductible, mais aveugle aux affirmations fausses
    AJOUTÉES : c'est la fidélité (faithfulness), mesurée par NLI à l'étape 7.

Autres mesures
    - refus justifié (question sans réponse -> refus franc) / refus injustifié ;
    - citations : réponse citée, citations inventées, précision (les chunks cités
      contiennent-ils une preuve ?) et rappel (les preuves sont-elles citées ?) ;
    - respect des consignes : citation présente, aucune inventée, <= 6 phrases ;
      pour une question sans réponse : refus franc (la phrase fixe seule) ;
    - temps et ressources.
"""

from __future__ import annotations

import re
import unicodedata

import numpy as np

MAX_SENTENCES = 6


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("’", "'").replace(" ", " ").replace(" ", " ")
    text = re.sub(r"(?<=\d)[ .](?=\d{3}\b)", "", text)     # 1 000 / 1.000 -> 1000
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)            # 6,40 -> 6.40
    text = re.sub(r"\s+%", "%", text)                       # 25 % -> 25%
    return re.sub(r"\s+", " ", text).strip()


def fact_present(answer_norm: str, variants: list[str]) -> bool:
    return any(normalize(v) in answer_norm for v in variants)


def fact_score(answer: str, facts: list[list[str]]) -> float:
    if not facts:
        return float("nan")
    a = normalize(answer)
    return sum(fact_present(a, f) for f in facts) / len(facts)


def n_sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if len(s) > 2])


def _evidence_in(text: str, source: dict) -> bool:
    return re.sub(r"\s+", " ", source["evidence"]).strip() in re.sub(r"\s+", " ", text)


def evaluate_record(question: dict, rec: dict, chunk_text: dict[str, str]) -> dict:
    """Mesures d'UNE réponse (rec = ligne de results/generations/<modèle>.jsonl)."""
    answerable = bool(question["sources"])
    rtype = rec["refusal_type"]
    cited_ids = [c["chunk_id"] for c in rec["citations"]]
    row = {
        "id": question["id"], "category": question["category"], "model": rec["model"],
        "refusal_type": rtype,
        "n_mots": len(rec["answer"].split()), "n_phrases": n_sentences(rec["answer"]),
        "total_s": rec["total_s"], "tokens_per_s": rec["tokens_per_s"], "load_s": rec["load_s"],
        "completion_tokens": rec["completion_tokens"], "prompt_tokens": rec["prompt_tokens"],
        "model_mem_mb": rec.get("model_mem_mb"), "gpu_share": rec.get("gpu_share"),
        "ollama_ram_mb": rec.get("ollama_ram_mb"),
        "citation_inventee": bool(rec["invented_citations"]),
    }
    if answerable:
        fs = fact_score(rec["answer"], question["key_facts"])
        row["fact_score"] = 0.0 if rtype == "refus" else fs
        row["exact"] = rtype != "refus" and fs == 1.0
        row["refus_injustifie"] = rtype == "refus"
        row["citee"] = bool(cited_ids)
        relevant = [any(_evidence_in(chunk_text[c], s) for s in question["sources"]) for c in cited_ids]
        row["precision_citations"] = float(np.mean(relevant)) if cited_ids else np.nan
        row["rappel_citations"] = float(np.mean([any(_evidence_in(chunk_text[c], s) for c in cited_ids)
                                                 for s in question["sources"]]))
        row["consignes_ok"] = (rtype == "reponse" and row["citee"] and not row["citation_inventee"]
                               and row["n_phrases"] <= MAX_SENTENCES)
        row["correct"] = row["exact"]
    else:
        row["refus_justifie"] = rtype == "refus"
        row["consignes_ok"] = rtype == "refus"            # la phrase fixe, sans rien d'autre
        row["correct"] = row["refus_justifie"]
    return row


def summarize_model(rows: list[dict]) -> dict:
    """Agrégats d'un modèle sur les 60 questions."""
    ans = [r for r in rows if "exact" in r]
    una = [r for r in rows if "refus_justifie" in r]
    answered = [r for r in ans if r["refusal_type"] != "refus"]

    def mean(key, rs):
        vals = [r[key] for r in rs if r.get(key) is not None and not (isinstance(r[key], float) and np.isnan(r[key]))]
        return round(float(np.mean(vals)), 3) if vals else None

    times = [r["total_s"] for r in rows]
    return {
        "model": rows[0]["model"],
        "accuracy_globale": mean("correct", rows),                 # bon comportement sur les 60
        "exactitude": mean("exact", ans),                          # 50 questions avec réponse
        "score_faits": mean("fact_score", ans),
        "refus_justifies": mean("refus_justifie", una),            # 10 questions sans réponse
        "refus_injustifies": mean("refus_injustifie", ans),
        "refus_partiels": round(float(np.mean([r["refusal_type"] == "refus_partiel" for r in rows])), 3),
        "reponses_citees": mean("citee", answered),
        "citations_inventees": round(float(np.mean([r["citation_inventee"] for r in rows])), 3),
        "precision_citations": mean("precision_citations", answered),
        "rappel_citations": mean("rappel_citations", answered),
        "respect_consignes": mean("consignes_ok", rows),
        "mots_median": int(np.median([r["n_mots"] for r in rows])),
        "temps_median_s": round(float(np.median(times)), 1),
        "temps_p90_s": round(float(np.percentile(times, 90)), 1),
        "tokens_par_s": round(float(np.median([r["tokens_per_s"] for r in rows if r["tokens_per_s"]])), 1),
        "chargement_s": round(max(r["load_s"] for r in rows), 1),
        "memoire_modele_mo": max((r["model_mem_mb"] or 0) for r in rows),
        "part_gpu": min((r["gpu_share"] for r in rows if r["gpu_share"] is not None), default=None),
        "ram_ollama_mo": max((r["ollama_ram_mb"] or 0) for r in rows),
    }
