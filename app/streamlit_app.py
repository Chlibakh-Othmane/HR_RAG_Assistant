"""
Interface Streamlit de l'assistant RH.

Lancement (PowerShell, depuis la racine du projet, Ollama démarré) :
    .\\.venv\\Scripts\\python.exe -m streamlit run app/streamlit_app.py

Toute la logique est dans src/assistant.py (testée) ; ce fichier ne fait que l'affichage.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:            # Streamlit lance le script depuis app/ : on ajoute la racine
    sys.path.insert(0, str(ROOT))

from src import config  # noqa: E402
from src.document_loader import load_manifest  # noqa: E402
from src.prompts import DOC_TYPE_LABELS, page_label  # noqa: E402

st.set_page_config(page_title="Assistant RH", page_icon="⚖️", layout="wide")

VERDICT_ICON = {"soutenue": "✅ soutenue", "non_justifiee": "⚠️ non justifiée", "contredite": "❌ contredite"}
MODEL_NOTES = {"qwen2.5:3b": "par défaut · prudent · ≈ 12 s",
               "llama3.2:3b": "≈ 17 s · refuse peu",
               "mistral:7b": "citations les plus complètes · ≈ 40 s"}
EXAMPLES = ["Combien de jours de congé quand mon enfant naît ?",
            "Quelle est la durée de la période d'essai ?",
            "Mon employeur peut-il me licencier parce que je suis enceinte ?",
            "Mon entreprise doit-elle m'affilier à la CIMR ?"]


# ---------------------------------------------------------------------------
# Ressources (chargées une seule fois par session serveur)
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner="Chargement des modèles (E5 pour la recherche, mDeBERTa pour la vérification)…")
def load_assistant():
    from src.assistant import HRAssistant
    return HRAssistant.from_config(with_nli=True)


@st.cache_data(ttl=30, show_spinner=False)
def ollama_models() -> list[str] | None:
    import requests
    try:
        return [m["name"] for m in requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=3).json()["models"]]
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Barre latérale : réglages et contexte
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Réglages")
    available = ollama_models()
    if available is None:
        st.error("Ollama ne répond pas. Lance l'application Ollama puis recharge la page.")
    model = st.selectbox("Modèle de langage", config.LLM_MODELS, index=config.LLM_MODELS.index(config.DEFAULT_LLM),
                         format_func=lambda m: f"{m} — {MODEL_NOTES.get(m, '')}")
    if available is not None and model not in available:
        st.warning(f"{model} n'est pas installé dans Ollama.")
    k = st.slider("Nombre de passages récupérés (k)", 3, 8, config.DEFAULT_TOP_K,
                  help="Valeur évaluée : k = 5 (notebook 04).")
    verify = st.toggle("Vérifier la réponse (NLI)", value=True,
                       help="Chaque phrase est confrontée aux sources par un modèle d'inférence (mDeBERTa).")
    policy = st.radio("Si une phrase n'est pas soutenue", ["prudente", "stricte", "aucune"], disabled=not verify,
                      captions=["refus seulement si rien n'est soutenu, sinon avertissement (recommandé)",
                                "retirer les phrases non soutenues",
                                "afficher le verdict sans rien modifier"])
    st.divider()
    st.subheader("Corpus")
    for doc in load_manifest():
        st.caption(f"**{doc['title']}** — {DOC_TYPE_LABELS.get(doc['doc_type'], doc['doc_type'])}, "
                   f"version du {doc['version_date']}")
    st.caption("⚠️ Les textes datent de 2011 à 2021 : montants et taux actuels non garantis. "
               "Cet assistant n'est pas un conseil juridique.")


# ---------------------------------------------------------------------------
# Zone principale
# ---------------------------------------------------------------------------

st.title("⚖️ Assistant RH — droit du travail marocain")
st.write("Réponses fondées **uniquement** sur les documents du corpus, avec leurs sources. "
         "Si l'information n'y est pas, l'assistant le dit.")

if "question" not in st.session_state:
    st.session_state.question = ""
st.caption("Exemples :")
cols = st.columns(2)                     # 2 colonnes : les questions restent lisibles sur un écran étroit
for i, ex in enumerate(EXAMPLES):
    if cols[i % 2].button(ex, use_container_width=True):
        st.session_state.question = ex

with st.form("ask"):
    question = st.text_area("Ta question", key="question", height=80,
                            placeholder="Ex. : Quelle est la durée du congé de maternité ?")
    submitted = st.form_submit_button("Demander", type="primary")


def highlight(text: str) -> str:
    return re.sub(r"\[S(\d+)\]", r"**[S\1]**", text)


def render(res: dict) -> None:
    hits = {f"S{i}": h for i, h in enumerate(res.get("hits_full", []), start=1)}
    st.subheader("Réponse")
    if res["refused"]:
        st.info(res["answer"])
        if res["raw_answer"] != res["answer"]:
            with st.expander("Réponse initiale du modèle, rejetée par la vérification"):
                st.write(res["raw_answer"])
    else:
        st.markdown(highlight(res["answer"]))
        if res["nli_warning"]:
            st.warning("Certaines phrases de cette réponse ne sont pas soutenues par les sources : "
                       "vérifie-les dans les passages ci-dessous (détail dans « Vérification »).")
        if res["refusal_type"] == "refus_partiel":
            st.warning("Le modèle indique aussi que l'information est incomplète dans les documents.")

    if res["citations"]:
        st.markdown("**Sources citées**")
        for c in res["citations"]:
            h = hits.get(c["source"])
            url = h["metadata"].get("source_url") if h else None
            line = f"**[{c['source']}]** {c['reference']}"
            if h and h["metadata"].get("doc_type") == "avis":
                line += " — *avis consultatif : recommandation, pas une règle*"
            st.markdown(line + (f" · [document]({url})" if url else ""))
    elif not res["refused"]:
        st.caption("⚠️ La réponse ne cite aucune source.")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Recherche", f"{res['retrieval_ms']:.0f} ms")
    m2.metric("Génération", f"{res['llm_s']:.1f} s")
    m3.metric("Vérification", f"{res['nli_s']:.1f} s" if res["verification"] else "—")
    m4.metric("Total", f"{res['total_s']:.1f} s")

    if res["verification"]:
        v = res["verification"]
        with st.expander(f"Vérification NLI : {v['n_soutenues']}/{v['n_claims']} phrase(s) soutenue(s) "
                         f"— décision « {v['decision']} »"):
            st.dataframe([{"Verdict": VERDICT_ICON.get(c["verdict"], c["verdict"]), "Phrase": c["text"],
                           "Sources examinées": ", ".join(c["premises"]),
                           "P(implication)": c["scores"]["entailment"],
                           "P(contradiction)": c["scores"]["contradiction"]} for c in v["claims"]],
                         use_container_width=True, hide_index=True)
            st.caption("Le modèle NLI juge chaque phrase contre un passage. Évalué sur 32 phrases annotées : "
                       "précision 0,50, rappel 0,77 — c'est un signal, pas une preuve.")

    with st.expander(f"Passages récupérés ({len(hits)})"):
        for sid, h in hits.items():
            meta = h["metadata"]
            art = f", article {h['article']}" if h.get("article") else ""
            st.markdown(f"**[{sid}]** {meta['title']}{art}, {page_label(h['pages'])} — "
                        f"version du {meta['version_date']} — similarité {h['score']:.3f}")
            st.text(h["text"][:1500])


if submitted and question.strip():
    if available is None:
        st.error("Impossible de générer une réponse : Ollama ne répond pas.")
    else:
        assistant = load_assistant()
        with st.spinner(f"Recherche des passages, génération avec {model}"
                        f"{' et vérification NLI' if verify else ''}…"):
            try:
                res = assistant.ask(question, model=model, k=k, verify=verify, policy=policy)
                res["hits_full"] = res.pop("hits")
            except Exception as e:                     # erreur réseau Ollama, modèle absent…
                st.error(f"Erreur : {e}")
                res = None
        if res:
            st.session_state.setdefault("history", []).insert(0, res)

history = st.session_state.get("history", [])
if history:
    render(history[0])
    if len(history) > 1:
        st.divider()
        with st.expander(f"Questions précédentes ({len(history) - 1})"):
            for r in history[1:]:
                st.markdown(f"**Q :** {r['question']}  \n**R :** {highlight(r['answer'])[:400]}  \n"
                            f"*{r['model']} · {r['total_s']:.1f} s*")
