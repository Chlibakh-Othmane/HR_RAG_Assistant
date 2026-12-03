"""
Mesures intrinsèques d'un découpage (sans embeddings ni LLM).

Elles répondent à : "qu'est-ce que ce découpage préserve, et qu'est-ce qu'il casse ?"
    - taille des chunks en caractères ET en tokens (risque de troncature) ;
    - preuves intactes : part des preuves du jeu d'évaluation contenues EN ENTIER
      dans au moins un chunk. Une preuve coupée en deux ne pourra jamais être
      renvoyée complète par le retriever, quel que soit le modèle d'embeddings ;
    - articles coupés et mélangés (Code du travail) : un chunk qui contient la fin
      d'un article et le début d'un autre brouille le vecteur ET la citation ;
    - redondance : volume indexé / volume du corpus (coût du recouvrement).

L'impact final sur la RECHERCHE (Recall@k...) sera mesuré à l'étape 4, quand les
chunks seront vectorisés.
"""

from __future__ import annotations

import re

import numpy as np

from src.chunking import CODE_DOC_ID, DocText, _line_spans
from src.document_loader import ARTICLE_LINE_RE, HEADING_RE

MIN_OVERLAP_CHARS = 30   # en dessous, un chevauchement d'article est négligeable (quelques mots)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def size_stats(chunks: list[dict], tokenizer=None, limits: tuple[int, ...] = (128, 512)) -> dict:
    """Distribution des tailles ; part des chunks qui dépassent la limite de chaque modèle."""
    chars = np.array([c["n_chars"] for c in chunks])
    out = {
        "n_chunks": len(chunks),
        "car_moyenne": round(float(chars.mean())),
        "car_mediane": int(np.median(chars)),
        "car_p95": int(np.percentile(chars, 95)),
        "car_max": int(chars.max()),
    }
    if tokenizer is not None:
        toks = np.array([len(tokenizer(c["text"], add_special_tokens=True)["input_ids"]) for c in chunks])
        out["tokens_mediane"] = int(np.median(toks))
        out["tokens_max"] = int(toks.max())
        for lim in limits:
            out[f"pct_tronques_{lim}"] = round(100 * float((toks > lim).mean()), 1)
    return out


def evidence_coverage(chunks: list[dict], questions: list[dict]) -> dict:
    """
    Pour chaque preuve (doc, page, citation) : existe-t-il un chunk du même document,
    couvrant cette page, qui contient la citation ENTIÈRE ?
    """
    by_doc: dict[str, list[tuple[set, str]]] = {}
    for c in chunks:
        by_doc.setdefault(c["doc_id"], []).append((set(c["pages"]), _norm(c["text"])))
    total, broken = 0, []
    for q in questions:
        for s in q["sources"]:
            total += 1
            ev = _norm(s["evidence"])
            ok = any(s["page"] in pages and ev in text for pages, text in by_doc.get(s["doc_id"], []))
            if not ok:
                broken.append({"id": q["id"], "doc_id": s["doc_id"], "page": s["page"],
                               "article": s.get("article"), "evidence": s["evidence"]})
    return {"preuves": total, "preuves_intactes": total - len(broken),
            "pct_preuves_intactes": round(100 * (total - len(broken)) / total, 1) if total else None,
            "preuves_coupees": broken}


def article_spans(doc: DocText) -> dict[int, tuple[int, int]]:
    """Positions du CORPS de chaque article (après la ligne "Article N", jusqu'au titre suivant)."""
    spans, current, start = {}, None, None
    for s, e, line in _line_spans(doc.text):
        m = ARTICLE_LINE_RE.match(line)
        if m or HEADING_RE.match(line):
            if current is not None:
                spans[current] = (start, s - 1)
            current = (1 if m.group(1) == "premier" else int(m.group(1))) if m else None
            start = e + 1
    if current is not None:
        spans[current] = (start, len(doc.text))
    return spans


def article_integrity(chunks: list[dict], doc: DocText) -> dict:
    """
    Code du travail uniquement :
    - articles_coupes : % d'articles dont le corps n'est contenu entier dans AUCUN chunk ;
    - articles_par_chunk : nombre moyen d'articles différents touchés par un chunk
      (1 = chunk "pur", > 1 = chunk qui mélange plusieurs règles).
    """
    spans = article_spans(doc)
    code_chunks = [c for c in chunks if c["doc_id"] == CODE_DOC_ID]
    cut = sum(1 for a, (s, e) in spans.items()
              if not any(c["start"] <= s and e <= c["end"] for c in code_chunks))
    per_chunk = [
        sum(1 for s, e in spans.values() if min(c["end"], e) - max(c["start"], s) >= MIN_OVERLAP_CHARS)
        for c in code_chunks
    ]
    return {
        "articles": len(spans),
        "pct_articles_coupes": round(100 * cut / len(spans), 1),
        "articles_par_chunk": round(float(np.mean(per_chunk)), 2),
        "pct_chunks_multi_articles": round(100 * float(np.mean([n > 1 for n in per_chunk])), 1),
    }


def redundancy(chunks: list[dict], docs: dict[str, DocText]) -> float:
    """Volume indexé (positions couvertes, avec doublons) / volume du corpus. 1,0 = aucun doublon."""
    covered = sum(c["end"] - c["start"] for c in chunks)
    return round(covered / sum(len(d.text) for d in docs.values()), 2)
