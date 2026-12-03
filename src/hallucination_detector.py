"""
Détection des hallucinations par inférence en langage naturel (NLI).

Principe
    1. La réponse est découpée en AFFIRMATIONS (une phrase ou un élément de liste),
       en retenant les sources [S#] que chacune cite.
    2. Pour chaque affirmation (hypothèse) et chaque source pertinente (prémisse),
       le modèle NLI estime trois probabilités :
         - entailment     : la prémisse IMPLIQUE l'affirmation (elle la soutient) ;
         - contradiction  : la prémisse CONTREDIT l'affirmation ;
         - neutral        : la prémisse ne permet ni de l'affirmer ni de la nier.
    3. Verdict par affirmation :
         - "soutenue"      si au moins une prémisse l'implique ;
         - "contredite"    sinon, si au moins une prémisse la contredit ;
         - "non_justifiee" sinon (rien dans les sources ne la soutient).
       Prémisses utilisées : les sources CITÉES par l'affirmation ; si elle n'en cite
       aucune, toutes les sources récupérées (on cherche si elle est soutenue quelque part).
    4. Verdict par réponse et action :
         - "acceptee" : toutes les affirmations sont soutenues ;
         - "corrigee" : on retire les affirmations non soutenues et on garde le reste ;
         - "refusee"  : aucune affirmation soutenue -> phrase de refus.

Modèle : mDeBERTa-v3-base entraîné sur XNLI + MNLI multilingue (2,7 M paires, 27 langues).

Limites (à connaître pour la soutenance)
    - Le modèle juge UNE phrase contre UN passage : un raisonnement qui combine deux
      sources (ex. calcul 5 × 96 + 2 × 144) est rarement reconnu comme "impliqué".
    - Il a été entraîné sur des textes généraux (souvent traduits), pas juridiques.
    - Les prémisses longues sont tronquées à 512 tokens.
    - Une phrase d'introduction ("Selon le Code du travail…") peut être jugée
      "non justifiée" sans être fausse : le verdict doit être lu comme un signal.
"""

from __future__ import annotations

import os
import re

from src import config
from src.prompts import REFUSAL_SENTENCE

CITATION_RE = re.compile(r"\[S(\d+)\]")
LABELS = ("entailment", "neutral", "contradiction")      # ordre de sortie du modèle (id2label)
MIN_WORDS = 2


def split_claims(answer: str) -> list[dict]:
    """
    Découpe une réponse en affirmations vérifiables.
    - un élément de liste ("- ", "* ", "1. ") = une affirmation ;
    - sinon découpage en phrases ;
    - on retire : la phrase de refus, les lignes d'introduction terminées par ":",
      les fragments de moins de 2 mots.
    Chaque affirmation garde les numéros de sources qu'elle cite.
    """
    claims = []
    for line in answer.replace("\r", "").split("\n"):
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip()
        if not line:
            continue
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-ZÉÈÀÂÎÔÛÇ«\"(])", line):
            cites = sorted({int(n) for n in CITATION_RE.findall(sent)})
            text = CITATION_RE.sub("", sent).strip(" .;")
            if (not text or text.endswith(":") or len(text.split()) < MIN_WORDS
                    or "je ne trouve pas cette information" in text.lower()):
                continue
            claims.append({"text": text, "cited": cites})
    return claims


class NLIVerifier:
    """Charge le modèle NLI une fois et évalue des paires (prémisse, hypothèse) par lots."""

    def __init__(self, batch_size: int = 8, max_length: int = 512):
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(config.NLI_MODEL, cache_dir=str(config.HF_CACHE_DIR))
        # dtype=float32 OBLIGATOIRE sur CPU : par défaut, transformers 5 charge le modèle dans la
        # précision du fichier (float16). Un CPU n'a pas d'instructions natives float16 :
        # mesuré ici, 10,9 s par paire de 512 tokens en float16 contre 0,65 s en float32 (×17).
        self.model = AutoModelForSequenceClassification.from_pretrained(
            config.NLI_MODEL, cache_dir=str(config.HF_CACHE_DIR), dtype=torch.float32).eval()
        assert [self.model.config.id2label[i] for i in range(3)] == list(LABELS)
        self.batch_size, self.max_length = batch_size, max_length

    def predict(self, pairs: list[tuple[str, str]]) -> list[dict]:
        """Probabilités (entailment, neutral, contradiction) pour chaque paire (prémisse, hypothèse)."""
        # On trie les paires par longueur : un lot est complété (padding) jusqu'à sa plus longue
        # paire ; regrouper des paires de longueur voisine évite de calculer des tokens inutiles.
        order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][0]) + len(pairs[i][1]))
        out: list[dict | None] = [None] * len(pairs)
        with self.torch.inference_mode():
            for s in range(0, len(order), self.batch_size):
                idx = order[s:s + self.batch_size]
                # truncation="only_first" : on ne coupe jamais l'affirmation, seulement la prémisse
                x = self.tok([pairs[i][0] for i in idx], [pairs[i][1] for i in idx], return_tensors="pt",
                             truncation="only_first", max_length=self.max_length, padding=True)
                probs = self.torch.softmax(self.model(**x).logits, dim=-1).tolist()
                for i, p in zip(idx, probs):
                    out[i] = dict(zip(LABELS, p))
        return out


def claim_verdict(results: list[dict]) -> tuple[str, dict]:
    """Verdict d'une affirmation à partir des résultats NLI contre ses prémisses."""
    best_ent = max(results, key=lambda r: r["entailment"])
    if any(max(r, key=r.get) == "entailment" for r in results):
        return "soutenue", best_ent
    best_con = max(results, key=lambda r: r["contradiction"])
    if any(max(r, key=r.get) == "contradiction" for r in results):
        return "contredite", best_con
    return "non_justifiee", best_ent


def verify_answer(answer: str, sources: list[str], verifier: NLIVerifier) -> dict:
    """
    Vérifie une réponse contre ses sources (sources[i-1] = texte de [Si]).
    Renvoie les affirmations annotées, la fidélité et la réponse corrigée.
    """
    claims = split_claims(answer)
    pairs, index = [], []
    for ci, c in enumerate(claims):
        cited = [n for n in c["cited"] if 1 <= n <= len(sources)]
        premises = cited or list(range(1, len(sources) + 1))
        c["premises"] = [f"S{n}" for n in premises]
        for n in premises:
            pairs.append((sources[n - 1], c["text"]))
            index.append(ci)
    preds = verifier.predict(pairs) if pairs else []
    for ci, c in enumerate(claims):
        res = [p for p, i in zip(preds, index) if i == ci]
        c["verdict"], best = claim_verdict(res)
        c["scores"] = {k: round(v, 3) for k, v in best.items()}

    supported = [c for c in claims if c["verdict"] == "soutenue"]
    n = len(claims)
    if not n:
        decision, corrected = "sans_affirmation", answer
    elif len(supported) == n:
        decision, corrected = "acceptee", answer
    elif supported:
        decision = "corrigee"
        corrected = " ".join(c["text"] + "".join(f" [S{k}]" for k in c["cited"]) + "." for c in supported)
    else:
        decision, corrected = "refusee", REFUSAL_SENTENCE
    return {
        "claims": claims, "n_claims": n,
        "n_soutenues": len(supported),
        "n_contredites": sum(c["verdict"] == "contredite" for c in claims),
        "n_non_justifiees": sum(c["verdict"] == "non_justifiee" for c in claims),
        "faithfulness": round(len(supported) / n, 3) if n else None,
        "hallucination": n > 0 and len(supported) < n,
        "decision": decision, "corrected_answer": corrected,
    }


# ---------------------------------------------------------------------------
# Politiques d'utilisation du verdict (évaluées au notebook 07)
# ---------------------------------------------------------------------------

POLICIES = ("aucune", "prudente", "stricte")


def apply_policy(answer: str, verification: dict, policy: str = "prudente") -> tuple[str, bool]:
    """
    Applique la décision du détecteur à une réponse. Renvoie (réponse finale, avertissement).
    - "aucune"   : réponse inchangée (le verdict n'est qu'affiché) ;
    - "prudente" : refus si AUCUNE affirmation n'est soutenue, sinon réponse inchangée avec un
                   avertissement si certaines affirmations ne sont pas soutenues (choix retenu :
                   neutre sur l'accuracy, +20 points de refus justifiés, notebook 07) ;
    - "stricte"  : on retire les affirmations non soutenues (dégrade l'accuracy : faux positifs du NLI).
    """
    if policy not in POLICIES:
        raise ValueError(f"politique inconnue : {policy!r}")
    decision = verification["decision"]
    if policy == "aucune" or decision in ("acceptee", "sans_affirmation"):
        return answer, False
    if decision == "refusee":
        return REFUSAL_SENTENCE, False
    if policy == "stricte":
        return verification["corrected_answer"], False
    return answer, True                     # prudente + "corrigee" : on garde, avec avertissement


def policy_record(gen_record: dict, verification: dict, policy: str = "prudente") -> dict:
    """
    Copie d'une réponse générée (results/generations/*.jsonl) après application d'une politique,
    au format attendu par generation_metrics.evaluate_record : sert à évaluer le système FINAL.
    """
    from src.rag_pipeline import CITATION_RE, refusal_type
    answer, warning = apply_policy(gen_record["answer"], verification, policy)
    rec = dict(gen_record, answer=answer, nli_warning=warning)
    if answer != gen_record["answer"]:
        rec["refusal_type"] = refusal_type(answer)
        kept = {f"S{n}" for n in CITATION_RE.findall(answer)}
        rec["citations"] = [c for c in gen_record["citations"] if c["source"] in kept]
        rec["invented_citations"] = []
    return rec
