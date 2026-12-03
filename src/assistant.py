"""
L'assistant RH complet, tel qu'utilisé par l'interface : recherche -> LLM -> vérification NLI -> politique.

Séparé de l'interface Streamlit pour pouvoir être TESTÉ (avec des composants simulés)
et réutilisé ailleurs (ligne de commande, notebook).

Utilisation :
    .\\.venv\\Scripts\\python.exe -X utf8 -m src.assistant "Combien de jours pour la naissance de mon enfant ?"
"""

from __future__ import annotations

import sys
import time

from src import config
from src.hallucination_detector import apply_policy, verify_answer
from src.rag_pipeline import RAGPipeline, refusal_type


class HRAssistant:
    def __init__(self, retriever, verifier=None, generator_factory=None):
        """
        retriever         : objet avec search(question, k) (DenseRetriever en production) ;
        verifier          : NLIVerifier (None = pas de vérification) ;
        generator_factory : fonction nom_de_modèle -> générateur (OllamaGenerator par défaut).
        """
        self.retriever = retriever
        self.verifier = verifier
        if generator_factory is None:
            from src.generator import OllamaGenerator
            generator_factory = OllamaGenerator
        self.generator_factory = generator_factory
        self._generators: dict[str, object] = {}

    @classmethod
    def from_config(cls, with_nli: bool = True) -> "HRAssistant":
        from src import vector_store
        from src.embeddings import Embedder
        from src.retriever import DenseRetriever
        col = vector_store.get_collection(vector_store.get_client(), vector_store.collection_name(
            config.DEFAULT_CHUNKING, config.DEFAULT_EMBEDDING))
        verifier = None
        if with_nli:
            from src.hallucination_detector import NLIVerifier
            verifier = NLIVerifier()
        return cls(DenseRetriever(Embedder(config.DEFAULT_EMBEDDING), col), verifier)

    def generator(self, model: str):
        if model not in self._generators:
            self._generators[model] = self.generator_factory(model)
        return self._generators[model]

    def ask(self, question: str, model: str = config.DEFAULT_LLM, k: int = config.DEFAULT_TOP_K,
            verify: bool = True, policy: str = config.DEFAULT_NLI_POLICY) -> dict:
        """Réponse finale + tout ce qu'il faut pour l'expliquer (sources, verdicts, temps)."""
        if not question.strip():
            raise ValueError("question vide")
        t = time.perf_counter()
        hits = self.retriever.search(question, k)
        retrieval_ms = (time.perf_counter() - t) * 1000

        res = RAGPipeline(None, self.generator(model), k).answer_with_hits(question, hits, retrieval_ms)
        res["raw_answer"] = res["answer"]
        res["verification"], res["nli_s"], res["nli_warning"] = None, 0.0, False
        if verify and self.verifier is not None and res["refusal_type"] != "refus":
            t = time.perf_counter()
            ver = verify_answer(res["answer"], [h["text"] for h in hits], self.verifier)
            res["nli_s"] = round(time.perf_counter() - t, 2)
            final, warning = apply_policy(res["answer"], ver, policy)
            res.update(verification=ver, nli_warning=warning, answer=final)
            if final != res["raw_answer"]:
                res["refusal_type"] = refusal_type(final)
                res["refused"] = res["refusal_type"] == "refus"
                if res["refused"]:
                    res["citations"] = []
        res["policy"] = policy if verify else "aucune"
        res["llm_s"] = res["total_s"]                       # temps de génération seul
        res["total_s"] = round(res["retrieval_ms"] / 1000 + res["llm_s"] + res["nli_s"], 2)
        return res


if __name__ == "__main__":
    from src.rag_pipeline import print_result
    r = HRAssistant.from_config().ask(" ".join(sys.argv[1:]) or "Combien de jours pour la naissance de mon enfant ?")
    print_result(r)
    if r["verification"]:
        print(f"\nVérification NLI ({r['nli_s']} s) : {r['verification']['decision']}")
        for c in r["verification"]["claims"]:
            print(f"  [{c['verdict']:13s}] {c['text'][:100]}")
