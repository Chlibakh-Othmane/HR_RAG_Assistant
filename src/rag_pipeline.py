"""
Pipeline RAG complet.

    question ──► retriever (E5 + ChromaDB, k chunks)
             ──► contexte numéroté [S1]…[Sk] (prompts.build_context)
             ──► LLM (Ollama, consignes de grounding)
             ──► analyse de la réponse :
                   - refus détecté ? (phrase fixe)
                   - citations [S#] extraites et VÉRIFIÉES (un [S7] avec 5 sources = citation inventée)
                   - réponse non refusée sans aucune citation = signal d'alerte
             ──► citations lisibles : "Code du travail ..., article 152, p. 64 (version du 2011-10-26)"

La vérification sémantique (chaque affirmation est-elle soutenue par la source citée ?)
est l'objet du détecteur d'hallucinations NLI (étape 7).

Utilisation :
    .\\.venv\\Scripts\\python.exe -X utf8 -m src.rag_pipeline "Combien de jours pour la naissance de mon enfant ?"
"""

from __future__ import annotations

import re
import sys
import time
import unicodedata

from src import config, prompts

CITATION_RE = re.compile(r"\[S(\d+)\]")


def _simplify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("’", "'")


REFUSAL_KEY = "je ne trouve pas cette information"
MAX_REFUSAL_EXTRA_CHARS = 80   # au-delà, la réponse contient du contenu en plus du refus


def refusal_type(answer: str) -> str:
    """
    - "refus"         : la phrase fixe seule (ou presque), ou une réponse vide ;
    - "refus_partiel" : la phrase fixe + des affirmations (cas observé avec llama3.2 sur Q14 :
                        un calcul faux, puis « Je ne trouve pas cette information… ») ;
    - "reponse"       : pas de phrase de refus.
    Un refus partiel n'est PAS un refus : ses affirmations doivent être vérifiées (NLI).
    """
    simple = _simplify(answer).strip()
    if not simple:
        return "refus"
    if REFUSAL_KEY not in simple:
        return "reponse"
    rest = re.sub(r"je ne trouve pas cette information dans les documents fournis\.?", "", simple)
    return "refus" if len(re.sub(r"[\s«»\"'.]", "", rest)) <= MAX_REFUSAL_EXTRA_CHARS else "refus_partiel"


def is_refusal(answer: str) -> bool:
    """Vrai uniquement pour un refus franc (tolérance : accents, casse, guillemets)."""
    return refusal_type(answer) == "refus"


def extract_citations(answer: str, n_sources: int) -> tuple[list[int], list[int]]:
    """Numéros cités, séparés en valides (1..n_sources) et inventés (hors plage)."""
    cited = sorted({int(n) for n in CITATION_RE.findall(answer)})
    return [n for n in cited if 1 <= n <= n_sources], [n for n in cited if not 1 <= n <= n_sources]


def format_citation(hit: dict) -> str:
    meta = hit["metadata"]
    art = f", article {hit['article']}" if hit.get("article") else ""
    return f"{meta['title']}{art}, {prompts.page_label(hit['pages'])} (version du {meta['version_date']})"


class RAGPipeline:
    def __init__(self, retriever, generator, k: int = config.DEFAULT_TOP_K):
        self.retriever = retriever
        self.generator = generator
        self.k = k

    @classmethod
    def from_config(cls, llm_model: str = "llama3.2:3b", **gen_kwargs) -> "RAGPipeline":
        """Pipeline avec la configuration retenue (structurel + E5-small, k = 5)."""
        from src import vector_store
        from src.embeddings import Embedder
        from src.generator import OllamaGenerator
        from src.retriever import DenseRetriever
        col = vector_store.get_collection(
            vector_store.get_client(),
            vector_store.collection_name(config.DEFAULT_CHUNKING, config.DEFAULT_EMBEDDING))
        retriever = DenseRetriever(Embedder(config.DEFAULT_EMBEDDING), col)
        return cls(retriever, OllamaGenerator(llm_model, **gen_kwargs))

    def answer(self, question: str) -> dict:
        t = time.perf_counter()
        hits = self.retriever.search(question, self.k)
        return self.answer_with_hits(question, hits, (time.perf_counter() - t) * 1000)

    def answer_with_hits(self, question: str, hits: list[dict], retrieval_ms: float = 0.0) -> dict:
        """
        Génère à partir de chunks DÉJÀ récupérés. Sert à la comparaison des LLM :
        tous les modèles reçoivent exactement les mêmes sources (comparaison équitable).
        """
        gen = self.generator.generate(prompts.SYSTEM_PROMPT, prompts.build_user_prompt(question, hits))
        text = gen["text"]
        rtype = refusal_type(text)
        refused = rtype == "refus"
        valid, invented = extract_citations(text, len(hits))
        return {
            "question": question,
            "answer": text,
            "refused": refused,
            "refusal_type": rtype,
            "citations": [{"source": f"S{n}", "chunk_id": hits[n - 1]["chunk_id"],
                           "reference": format_citation(hits[n - 1])} for n in valid],
            "invented_citations": [f"S{n}" for n in invented],
            "uncited_answer": not refused and not valid,      # affirme sans citer : suspect
            "retrieved": [{"source": f"S{i}", "chunk_id": h["chunk_id"], "score": round(h["score"], 4),
                           "reference": format_citation(h)} for i, h in enumerate(hits, start=1)],
            "hits": hits,                                       # textes complets, pour la vérification NLI
            "model": getattr(self.generator, "model", None),
            "prompt_version": prompts.PROMPT_VERSION,
            "retrieval_ms": round(retrieval_ms, 1),
            **{k: v for k, v in gen.items() if k != "text"},
        }


def print_result(res: dict) -> None:
    print(f"\nQuestion : {res['question']}\n")
    print(res["answer"])
    print("\nSources citées :" if res["citations"] else "\n(aucune source citée)")
    for c in res["citations"]:
        print(f"  [{c['source']}] {c['reference']}")
    if res["invented_citations"]:
        print(f"  ⚠ citations inventées : {res['invented_citations']}")
    print(f"\n{res['model']} | refus={res['refused']} | recherche {res['retrieval_ms']} ms | "
          f"génération {res['total_s']} s | {res['prompt_tokens']} tokens lus")


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Combien de jours de congé pour la naissance de mon enfant ?"
    print_result(RAGPipeline.from_config().answer(question))
