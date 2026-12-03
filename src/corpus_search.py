"""
Outil de recherche dans le corpus, pour RÉDIGER le jeu d'évaluation.

Il sert à trouver la page, l'article et la citation exacte (preuve) d'une
réponse attendue. Ce n'est PAS le moteur de recherche du RAG : c'est une
recherche plein texte (expression régulière), faite par un humain qui sait
ce qu'il cherche.

Utilisation (PowerShell, depuis la racine du projet) :
    # chercher une expression dans tout le corpus (insensible à la casse)
    .\\.venv\\Scripts\\python.exe -X utf8 -m src.corpus_search "congé de maternité"
    # expression régulière : plusieurs variantes
    .\\.venv\\Scripts\\python.exe -X utf8 -m src.corpus_search "préavis|délai-congé"
    # afficher un article entier du Code du travail, avec ses pages
    .\\.venv\\Scripts\\python.exe -X utf8 -m src.corpus_search --article 231
"""

from __future__ import annotations

import argparse
import re

from src import config
from src.document_loader import ARTICLE_LINE_RE, load_jsonl

CODE_DOC_ID = "code_travail_2011"


def article_index(pages: list[dict], doc_id: str = CODE_DOC_ID) -> dict[int, dict]:
    """
    Index des articles : {numéro: {"pages": [pages où il apparaît], "lines": [lignes]}}.
    Un article peut commencer sur une page et finir sur la suivante.
    """
    index: dict[int, dict] = {}
    current = None
    for p in pages:
        if p["doc_id"] != doc_id:
            continue
        for line in p["text"].splitlines():
            m = ARTICLE_LINE_RE.match(line)
            if m:
                current = 1 if m.group(1) == "premier" else int(m.group(1))
                index[current] = {"pages": [p["page"]], "lines": []}
            elif current is not None:
                if p["page"] not in index[current]["pages"]:
                    index[current]["pages"].append(p["page"])
                index[current]["lines"].append(line)
    return index


def article_at(index: dict[int, dict], page: int, snippet: str) -> int | None:
    """Numéro de l'article du Code qui contient `snippet` sur la page donnée (sinon None)."""
    for num, art in index.items():
        if page in art["pages"] and snippet in " ".join(art["lines"]):
            return num
    return None


def search(pattern: str, pages: list[dict], context: int = 100) -> list[dict]:
    """Toutes les occurrences de `pattern` avec doc, page, article (si Code) et contexte."""
    rx = re.compile(pattern, re.IGNORECASE)
    index = article_index(pages)
    hits = []
    for p in pages:
        for m in rx.finditer(p["text"]):
            article = article_at(index, p["page"], m.group(0)) if p["doc_id"] == CODE_DOC_ID else None
            start, end = max(0, m.start() - context), min(len(p["text"]), m.end() + context)
            hits.append({
                "doc_id": p["doc_id"], "page": p["page"], "article": article,
                "match": m.group(0),
                "context": p["text"][start:end].replace("\n", " "),
            })
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(description="Recherche dans le corpus (rédaction du jeu d'évaluation)")
    parser.add_argument("pattern", nargs="?", help="expression régulière à chercher")
    parser.add_argument("--article", type=int, help="afficher un article du Code du travail")
    args = parser.parse_args()
    pages = load_jsonl(config.PAGES_JSONL)

    if args.article is not None:
        art = article_index(pages).get(args.article)
        if art is None:
            print(f"Article {args.article} introuvable.")
            return
        print(f"=== Article {args.article} — {CODE_DOC_ID}, page(s) {art['pages']} ===")
        print("\n".join(art["lines"]))
        return
    if not args.pattern:
        parser.error("donnez une expression à chercher ou --article N")

    hits = search(args.pattern, pages)
    print(f"{len(hits)} occurrence(s) de « {args.pattern} »\n")
    for h in hits:
        where = f"{h['doc_id']}, p. {h['page']}" + (f", art. {h['article']}" if h["article"] else "")
        print(f"[{where}]\n   …{h['context']}…\n")


if __name__ == "__main__":
    main()
