"""
Jeu d'évaluation : chargement et validation.

Pourquoi un jeu d'évaluation AVANT de construire le RAG ?
    Pour comparer objectivement des choix (stratégies de chunking, modèles
    d'embeddings, LLM), il faut une "vérité terrain" fixée À L'AVANCE :
    pour chaque question, on sait quelle réponse est attendue et OÙ elle se
    trouve dans le corpus. Sans cela, on jugerait les résultats "à l'œil",
    et on risquerait d'ajuster le système aux exemples qu'on regarde.

Format (data/evaluation/questions.jsonl, une question par ligne) :
    id, question, category, expected_behavior, should_refuse, expected_answer,
    sources[{doc_id, page, article, evidence}], distractors, notes, status

La "preuve" (evidence) est une citation EXACTE de la page. Elle sert à :
    1. empêcher toute réponse attendue inventée (vérifiée automatiquement ici) ;
    2. évaluer la recherche indépendamment du chunking : un chunk est pertinent
       s'il contient la preuve, quelle que soit la manière dont on a découpé.

Utilisation :  .\\.venv\\Scripts\\python.exe -m src.dataset
"""

from __future__ import annotations

import collections
import json
import re
from pathlib import Path

from src import config
from src.corpus_search import article_index
from src.document_loader import load_jsonl

CATEGORIES = ("simple", "multi_passages", "sans_reponse", "ambigue")
BEHAVIORS = ("repondre", "refuser", "clarifier_ou_couvrir_les_cas")
# Répartition visée pour les 60 questions finales.
TARGET_COUNTS = {"simple": 30, "multi_passages": 10, "sans_reponse": 10, "ambigue": 10}
REQUIRED_FIELDS = ("id", "question", "category", "expected_behavior", "should_refuse",
                   "expected_answer", "sources", "distractors", "notes", "status")


AUTHORS = {"Q": "jeu_principal", "E": "etudiant"}   # préfixe de l'identifiant -> auteur
ID_RE = re.compile(r"^[QE]\d{2}$")


def load_questions(paths: list[Path] | None = None) -> list[dict]:
    """
    Charge et fusionne les fichiers de questions (un par auteur).
    Un fichier absent est ignoré. Une ligne JSON invalide lève une erreur
    qui indique le fichier et le numéro de ligne (aide à corriger une saisie).
    """
    questions = []
    for path in paths or config.EVAL_FILES:
        if not Path(path).exists():
            continue
        with open(path, encoding="utf-8") as f:
            for lineno, line in enumerate(f, start=1):
                if not line.strip():
                    continue
                try:
                    questions.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise ValueError(f"{Path(path).name}, ligne {lineno} : JSON invalide ({e.msg}, "
                                     f"colonne {e.colno})") from e
    return questions


def _norm(text: str) -> str:
    """Comparaison tolérante aux espaces et retours à la ligne (pas au contenu)."""
    return re.sub(r"\s+", " ", text).strip()


def article_texts(pages: list[dict]) -> dict[int, str]:
    """Texte normalisé de chaque article du Code (concaténé sur plusieurs pages si besoin)."""
    return {n: _norm(" ".join(a["lines"])) for n, a in article_index(pages).items()}


def validate(questions: list[dict], pages: list[dict]) -> list[str]:
    """
    Renvoie la liste des erreurs (vide = jeu valide). Contrôles :
    - structure : champs obligatoires, identifiants uniques, catégories connues ;
    - cohérence catégorie / comportement attendu / nombre de sources ;
    - TRAÇABILITÉ : chaque preuve existe mot pour mot sur la page citée,
      et dans l'article cité le cas échéant.
    """
    errors: list[str] = []
    page_text = {(p["doc_id"], p["page"]): _norm(p["text"]) for p in pages}
    arts = article_texts(pages)

    ids = [q.get("id") for q in questions]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"identifiant en double : {dup}")

    for q in questions:
        qid = q.get("id", "?")
        missing = [f for f in REQUIRED_FIELDS if f not in q]
        if missing:
            errors.append(f"{qid} : champs manquants {missing}")
            continue
        if not ID_RE.match(str(qid)):
            errors.append(f"{qid} : identifiant invalide (attendu Q01..Q99 ou E01..E99)")
        cat, srcs = q["category"], q["sources"]
        if cat not in CATEGORIES:
            errors.append(f"{qid} : catégorie inconnue {cat!r}")
        if q["expected_behavior"] not in BEHAVIORS:
            errors.append(f"{qid} : comportement inconnu {q['expected_behavior']!r}")

        if cat == "sans_reponse":
            if not q["should_refuse"] or q["expected_answer"] is not None or srcs:
                errors.append(f"{qid} : une question sans réponse doit avoir should_refuse=True, "
                              "expected_answer=None et aucune source")
        else:
            if q["should_refuse"] or not q["expected_answer"]:
                errors.append(f"{qid} : réponse attendue manquante ou refus incohérent")
            min_sources = 1 if cat == "simple" else 2
            if len(srcs) < min_sources:
                errors.append(f"{qid} : {cat} exige au moins {min_sources} source(s)")

        for s in srcs:
            key = (s["doc_id"], s["page"])
            ev = _norm(s["evidence"])
            if key not in page_text:
                errors.append(f"{qid} : page inexistante {key}")
            elif ev not in page_text[key]:
                errors.append(f"{qid} : preuve introuvable sur {key} : « {s['evidence'][:60]}… »")
            if s.get("article") is not None and ev not in arts.get(s["article"], ""):
                errors.append(f"{qid} : preuve absente de l'article {s['article']}")
        # Faits clés (exactitude des réponses, étape 6) : obligatoires pour une question avec
        # réponse, et chaque fait doit être ANCRÉ dans la réponse attendue ou une preuve.
        if srcs:
            from src.generation_metrics import fact_present, normalize
            facts = q.get("key_facts") or []
            if not facts:
                errors.append(f"{qid} : key_facts manquants")
            gold = normalize((q["expected_answer"] or "") + " " + " ".join(s["evidence"] for s in srcs))
            for f in facts:
                if not fact_present(gold, f):
                    errors.append(f"{qid} : fait clé non ancré dans la vérité terrain {f}")
        for d in q["distractors"]:
            if (d["doc_id"], d["page"]) not in page_text:
                errors.append(f"{qid} : page de distracteur inexistante {d}")
    return errors


def summary(questions: list[dict]) -> dict:
    """Répartition par catégorie et progression vers les 60 questions."""
    counts = collections.Counter(q["category"] for q in questions)
    return {
        "total": len(questions),
        "par_categorie": {c: f"{counts.get(c, 0)}/{TARGET_COUNTS[c]}" for c in CATEGORIES},
        "par_auteur": dict(collections.Counter(AUTHORS.get(str(q["id"])[:1], "?") for q in questions)),
        "par_document": dict(collections.Counter(s["doc_id"] for q in questions for s in q["sources"])),
        "statut": dict(collections.Counter(q["status"] for q in questions)),
    }


if __name__ == "__main__":
    qs = load_questions()
    errs = validate(qs, load_jsonl(config.PAGES_JSONL))
    print(json.dumps(summary(qs), ensure_ascii=False, indent=2))
    print(f"\n{len(errs)} erreur(s)")
    for e in errs:
        print("  -", e)
