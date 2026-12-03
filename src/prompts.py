"""
Prompt engineering : les consignes données au LLM et la mise en forme du contexte.

Pourquoi un module à part ?
    Le prompt est un paramètre expérimental au même titre que le modèle : il doit
    être versionné, lisible et identique pour tous les LLM comparés (étape 6).

Principes appliqués
    1. GROUNDING : le modèle ne doit utiliser QUE les sources fournies (pas sa
       mémoire d'entraînement, qui contient par exemple le droit français).
    2. CITATIONS VÉRIFIABLES : sources numérotées [S1]…[Sk] ; le modèle cite le
       numéro, le programme le traduit en "Code du travail, art. 152, p. 64".
       Demander au modèle d'écrire lui-même "article 152, page 64" provoquerait
       des erreurs de recopie ; un numéro court est plus fiable et vérifiable.
    3. REFUS DÉTECTABLE : une phrase de refus FIXE, facile à repérer automatiquement
       (mesure du taux de refus à l'étape 6).
    4. MÉTADONNÉES DANS LE CONTEXTE : type et date de chaque source, pour que le
       modèle signale un montant daté ou une simple recommandation du CESE.
"""

from __future__ import annotations

PROMPT_VERSION = "v1"

REFUSAL_SENTENCE = "Je ne trouve pas cette information dans les documents fournis."

SYSTEM_PROMPT = f"""Tu es un assistant RH spécialisé dans le droit du travail marocain.
Tu réponds UNIQUEMENT à partir des sources numérotées fournies dans le message ([S1], [S2], ...).

Règles obligatoires :
1. N'utilise aucune connaissance extérieure aux sources, même si tu crois connaître la réponse.
2. Termine chaque phrase factuelle par la ou les sources qui la justifient, par exemple [S1] ou [S2][S3].
3. Si les sources ne permettent pas de répondre à la question, réponds exactement :
   « {REFUSAL_SENTENCE} » et n'ajoute rien d'autre.
4. Si la question est ambiguë ou dépend de la situation, présente brièvement chaque cas prévu par les sources,
   ou demande une précision.
5. Pour un montant, un taux ou un délai, mentionne la date de version de la source.
6. Une source de type « avis consultatif » contient des recommandations : présente-les comme telles,
   jamais comme une obligation légale.
7. Réponds en français, de façon claire et concise (6 phrases au maximum)."""

DOC_TYPE_LABELS = {
    "officiel": "texte de loi",
    "institutionnel": "fiche de synthèse institutionnelle",
    "avis": "avis consultatif (contient des recommandations, pas des règles)",
}


def page_label(pages: list[int]) -> str:
    return f"p. {pages[0]}" if len(pages) == 1 else f"p. {pages[0]}-{pages[-1]}"


def source_header(i: int, hit: dict) -> str:
    """En-tête d'une source : numéro, document, article, pages, type, date de version."""
    meta = hit["metadata"]
    parts = [f"[S{i}] {meta['title']}"]
    if hit.get("article"):
        parts.append(f"article {hit['article']}")
    parts.append(page_label(hit["pages"]))
    parts.append(DOC_TYPE_LABELS.get(meta.get("doc_type"), meta.get("doc_type", "")))
    parts.append(f"version du {meta['version_date']}")
    return " — ".join(parts)


def build_context(hits: list[dict]) -> str:
    """Contexte numéroté envoyé au LLM : en-tête + texte de chaque chunk récupéré."""
    return "\n\n".join(f"{source_header(i, h)}\n{h['text']}" for i, h in enumerate(hits, start=1))


def build_user_prompt(question: str, hits: list[dict]) -> str:
    return (f"Sources :\n\n{build_context(hits)}\n\n"
            f"Question : {question}\n\n"
            f"Réponse (en citant les sources [S1], [S2]...) :")
