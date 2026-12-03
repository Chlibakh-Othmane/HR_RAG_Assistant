"""
Évaluation de la recherche (retrieval).

Pertinence d'un chunk pour une question
    Un chunk est pertinent s'il contient ENTIÈREMENT au moins une preuve
    (evidence) de la question, dans le même document et sur une page couverte.
    Cette définition est indépendante du découpage : on peut comparer
    équitablement les trois stratégies de chunking.

Métriques (calculées sur les questions qui ont des sources : simple,
multi_passages, ambigue ; les questions sans réponse n'ont rien à retrouver)
    - Hit@k      : 1 si au moins une preuve est dans les k premiers chunks.
    - Recall@k   : part des preuves de la question retrouvées dans les k premiers.
                   Pour une question multi-passages à 3 preuves, en retrouver 2 = 0,67.
    - Precision@k: part des k chunks qui sont pertinents. Plafonnée par nature :
                   avec 1 preuve et k = 5, le maximum est souvent 0,2.
    - MRR        : moyenne de 1/rang du premier chunk pertinent (1 = premier,
                   0,5 = deuxième...). Mesure si le bon passage arrive EN TÊTE.

Questions sans réponse
    On garde le score du meilleur chunk (top-1). Si ce score est aussi élevé que
    pour les questions avec réponse, un simple seuil ne suffira pas à refuser :
    information utile pour l'étape de génération.
"""

from __future__ import annotations

import re
import time

import numpy as np

K_VALUES = (1, 3, 5, 10)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def evidence_found(hit: dict, source: dict) -> bool:
    return (hit["doc_id"] == source["doc_id"] and source["page"] in hit["pages"]
            and _norm(source["evidence"]) in _norm(hit["text"]))


def evaluate_question(question: dict, hits: list[dict], k_values=K_VALUES) -> dict:
    """Métriques d'une question à partir de sa liste de hits (déjà triée par score)."""
    srcs = question["sources"]
    relevant = [any(evidence_found(h, s) for s in srcs) for h in hits]
    row = {"id": question["id"], "category": question["category"],
           "top1_score": hits[0]["score"] if hits else None}
    if not srcs:                                  # question sans réponse
        return row
    first = next((i for i, r in enumerate(relevant) if r), None)
    row["rr"] = 0.0 if first is None else 1.0 / (first + 1)
    row["rang_premier_pertinent"] = None if first is None else first + 1
    for k in k_values:
        found = [any(evidence_found(h, s) for h in hits[:k]) for s in srcs]
        row[f"recall@{k}"] = sum(found) / len(srcs)
        row[f"hit@{k}"] = float(any(found))
        row[f"precision@{k}"] = sum(relevant[:k]) / k
    return row


def run_retrieval(retriever, questions: list[dict], k_max: int = max(K_VALUES)) -> list[dict]:
    """Interroge le retriever pour chaque question ; mesure aussi le temps de recherche."""
    rows = []
    for q in questions:
        t = time.perf_counter()
        hits = retriever.search(q["question"], k_max)
        row = evaluate_question(q, hits)
        row["latence_ms"] = (time.perf_counter() - t) * 1000
        row["top_chunks"] = [h["chunk_id"] for h in hits[:3]]
        rows.append(row)
    return rows


def bootstrap_ci(values, n_boot: int = 2000, alpha: float = 0.05, seed: int = 42) -> tuple[float, float]:
    """
    Intervalle de confiance (95 % par défaut) de la MOYENNE par bootstrap :
    on rééchantillonne les questions avec remise n_boot fois et on prend les
    quantiles 2,5 % et 97,5 % des moyennes obtenues. Avec 50 questions, une
    question vaut 0,02 de Hit@k : sans intervalle, on sur-interpréterait des écarts
    dus au hasard du choix des questions.
    """
    vals = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(vals, size=(n_boot, len(vals)), replace=True).mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return round(float(lo), 3), round(float(hi), 3)


def paired_bootstrap_pvalue(a, b, n_boot: int = 5000, seed: int = 42) -> float:
    """
    Comparaison APPARIÉE de deux configurations sur les mêmes questions :
    proportion de rééchantillonnages où la différence moyenne (a - b) change de signe.
    Petit (< 0,05) = l'écart est robuste au choix des questions.
    """
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(d, size=(n_boot, len(d)), replace=True).mean(axis=1)
    observed = d.mean()
    if observed == 0:
        return 1.0
    return round(float(np.mean(means <= 0) if observed > 0 else np.mean(means >= 0)) * 2, 4)


def summarize(rows: list[dict], k_values=K_VALUES) -> dict:
    """Moyennes sur les questions avec réponse + scores top-1 (avec vs sans réponse)."""
    ans = [r for r in rows if "rr" in r]
    out = {f"{m}@{k}": round(float(np.mean([r[f"{m}@{k}"] for r in ans])), 3)
           for m in ("recall", "hit", "precision") for k in k_values}
    out["mrr"] = round(float(np.mean([r["rr"] for r in ans])), 3)
    out["latence_ms_moy"] = round(float(np.mean([r["latence_ms"] for r in rows])), 1)
    unans = [r["top1_score"] for r in rows if "rr" not in r]
    out["top1_avec_reponse"] = round(float(np.mean([r["top1_score"] for r in ans])), 3)
    out["top1_sans_reponse"] = round(float(np.mean(unans)), 3) if unans else None
    return out
