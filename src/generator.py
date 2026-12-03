"""
Génération : appel d'un LLM local servi par Ollama.

Paramètres de génération (et pourquoi)
    - temperature = 0 : le modèle choisit toujours le token le plus probable.
      Les réponses deviennent (quasi) reproductibles, indispensable pour évaluer.
    - seed fixe : ce qui reste d'aléatoire est rejoué à l'identique.
    - num_ctx : taille de la FENÊTRE DE CONTEXTE en tokens (prompt + réponse).
      Ollama la fixe à 4096 par défaut et TRONQUE le début du prompt si elle est
      dépassée, sans erreur : on la fixe explicitement et on vérifie le nombre de
      tokens réellement lus (prompt_tokens).
    - num_predict : longueur maximale de la réponse (évite les réponses sans fin).

L'API /api/chat sépare le message "system" (consignes) du message "user"
(sources + question) : les modèles instruits sont entraînés sur ce format.
"""

from __future__ import annotations

import time

import requests

from src import config


class OllamaGenerator:
    def __init__(self, model: str, num_ctx: int = 4096, temperature: float = 0.0,
                 seed: int = config.RANDOM_SEED, num_predict: int = 400, timeout: int = 600):
        self.model = model
        self.options = {"num_ctx": num_ctx, "temperature": temperature, "seed": seed,
                        "num_predict": num_predict}
        self.timeout = timeout
        self.url = config.OLLAMA_URL

    def available(self) -> bool:
        """Vrai si le serveur Ollama répond et connaît ce modèle."""
        try:
            tags = requests.get(f"{self.url}/api/tags", timeout=5).json()
        except requests.RequestException:
            return False
        return any(m["name"] == self.model for m in tags.get("models", []))

    def generate(self, system: str, user: str) -> dict:
        t = time.perf_counter()
        r = requests.post(f"{self.url}/api/chat", timeout=self.timeout, json={
            "model": self.model, "stream": False, "options": self.options,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        })
        r.raise_for_status()
        d = r.json()
        prompt_tokens = d.get("prompt_eval_count", 0)
        out_tokens = d.get("eval_count", 0)
        eval_s = d.get("eval_duration", 0) / 1e9
        return {
            "text": d["message"]["content"].strip(),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": out_tokens,
            # Si le prompt remplit la fenêtre, Ollama a pu en tronquer le début : à signaler.
            "context_saturated": prompt_tokens >= self.options["num_ctx"] - 8,
            "load_s": round(d.get("load_duration", 0) / 1e9, 2),
            "prompt_eval_s": round(d.get("prompt_eval_duration", 0) / 1e9, 2),
            "generation_s": round(eval_s, 2),
            "total_s": round(time.perf_counter() - t, 2),
            "tokens_per_s": round(out_tokens / eval_s, 1) if eval_s else None,
            "truncated_answer": d.get("done_reason") == "length",
        }
