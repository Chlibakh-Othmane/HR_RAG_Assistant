"""Construit notebooks/08_evaluation_finale.ipynb."""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# 08 — Évaluation finale du système complet

Ce notebook **ne relance aucun modèle** : il rassemble les résultats déjà calculés (étapes 4 à 7) et évalue le
**système complet** tel qu'il sera déployé :

```
question → E5-small + ChromaDB (chunking structurel, k = 5) → LLM (Ollama, prompt v1, T = 0)
         → vérification NLI (mDeBERTa) → politique « prudente » → réponse + citations (ou refus)
```

Politique prudente (notebook 07) : refus si **aucune** affirmation n'est soutenue par les sources ; sinon la réponse
est conservée, avec un avertissement si certaines affirmations ne sont pas soutenues.

Toutes les valeurs proviennent des fichiers de `results/` et `data/` ; les intervalles de confiance sont des
bootstraps à 95 % sur les questions."""))

C.append(code("""import sys, platform, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT)); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from src import config
from src.dataset import load_questions
from src.document_loader import load_jsonl
from src.chunking import chunks_path
from src.run_generation import output_path
from src.run_verification import verification_path
from src.generation_metrics import evaluate_record, summarize_model
from src.hallucination_detector import policy_record
from src.evaluation import bootstrap_ci

MODELS, POLICY = config.LLM_MODELS, "prudente"
questions = {q["id"]: q for q in load_questions()}
chunk_text = {c["chunk_id"]: c["text"] for c in load_jsonl(chunks_path(config.DEFAULT_CHUNKING))}
gen = {m: {r["id"]: r for r in load_jsonl(output_path(m))} for m in MODELS}
ver = {m: {r["id"]: r for r in load_jsonl(verification_path(m))} for m in MODELS}
final = {m: {q: policy_record(gen[m][q], ver[m][q], POLICY) for q in questions} for m in MODELS}
rows = {m: [dict(evaluate_record(questions[q], final[m][q], chunk_text),
                 nli_s=ver[m][q]["nli_s"], retrieval_ms=gen[m][q]["retrieval_ms"],
                 faithfulness=ver[m][q]["faithfulness"], hallucination_nli=ver[m][q]["hallucination"],
                 avertissement=final[m][q]["nli_warning"]) for q in questions] for m in MODELS}
P = pd.DataFrame([r for m in MODELS for r in rows[m]])
P.to_csv(config.RESULTS_DIR / "final_per_question.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 90)
print(f"{len(questions)} questions × {len(MODELS)} LLM = {len(P)} réponses évaluées")"""))

C.append(md("## 1. Récupération (commune aux trois LLM) — structurel + E5-small, k = 5"))
C.append(code("""R = pd.read_csv(config.RESULTS_DIR / "retrieval_per_question.csv")
R = R[(R.strategie == config.DEFAULT_CHUNKING) & (R.retriever == config.DEFAULT_EMBEDDING) & R["rr"].notna()]
retr = pd.DataFrame([{"mesure": k, "valeur": round(R[c].mean(), 3), "IC95": bootstrap_ci(R[c])}
                     for k, c in [("Hit@1", "hit@1"), ("Recall@1", "recall@1"), ("Recall@5", "recall@5"),
                                  ("Recall@10", "recall@10"), ("Precision@5", "precision@5"), ("MRR", "rr")]]).set_index("mesure")
retr.loc["Latence de recherche (ms, médiane)"] = [round(R.latence_ms.median(), 1), None]
retr.to_csv(config.RESULTS_DIR / "final_retrieval.csv")
display(retr)
R.groupby("category")[["recall@5", "rr"]].mean().round(3).rename(columns={"rr": "MRR"})"""))

C.append(md("""## 2. Tableau final par LLM (système complet, politique prudente)

- **Accuracy globale** : bon comportement sur les 60 questions (réponse avec tous les faits clés, ou refus franc si la
  réponse est absente du corpus).
- **Faithfulness** : part des affirmations soutenues par les sources (NLI), sur les réponses conservées.
- **Réponses hallucinées (NLI)** : réponses finales non refusées contenant au moins une affirmation non soutenue
  (signal du détecteur : précision estimée 0,50, rappel 0,77, notebook 07).
- **Hallucinations certaines** : questions SANS réponse auxquelles le système répond quand même."""))
C.append(code("""def final_table(m):
    d = P[P.model == m]
    s = summarize_model(rows[m])
    kept = d[(d.refusal_type != "refus") & d.faithfulness.notna()]
    unans = d[d.category == "sans_reponse"]
    return {
        "Accuracy globale": s["accuracy_globale"], "IC95 accuracy": bootstrap_ci(d.correct.astype(float)),
        "Exactitude (50 avec réponse)": s["exactitude"], "Score de faits": s["score_faits"],
        "Refus justifiés (10 sans réponse)": s["refus_justifies"], "Refus injustifiés": s["refus_injustifies"],
        "Faithfulness (réponses conservées)": round(kept.faithfulness.mean(), 3),
        "Réponses hallucinées (NLI)": round(kept.hallucination_nli.mean(), 3),
        "Hallucinations certaines (sans réponse non refusées)": round((unans.refusal_type != "refus").mean(), 3),
        "Réponses citées": s["reponses_citees"], "Précision des citations": s["precision_citations"],
        "Rappel des citations": s["rappel_citations"], "Citations inventées": s["citations_inventees"],
        "Respect des consignes": s["respect_consignes"],
        "Recherche (ms, médiane)": round(d.retrieval_ms.median(), 1),
        "Génération (s, médiane)": s["temps_median_s"], "Vérification NLI (s, médiane)": round(d.nli_s.median(), 1),
        "Total (s, médiane)": round((d.retrieval_ms / 1000 + d.total_s + d.nli_s).median(), 1),
        "Total (s, p90)": round(np.percentile(d.retrieval_ms / 1000 + d.total_s + d.nli_s, 90), 1),
        "Mémoire du LLM (Mo)": s["memoire_modele_mo"], "Part GPU": s["part_gpu"],
    }
T = pd.DataFrame({m: final_table(m) for m in MODELS})
T.to_csv(config.RESULTS_DIR / "final_table.csv")
T"""))

C.append(md("## 3. Effet de la vérification NLI (rappel du notebook 07)"))
C.append(code("""pol = pd.read_csv(config.RESULTS_DIR / "hallucination_politiques.csv", header=[0, 1], index_col=0)
pol.T"""))

C.append(md("## 4. Par catégorie de question (système complet)"))
C.append(code("""cat = P.pivot_table(index="category", columns="model", values="correct", aggfunc="mean").round(3)[MODELS]
cat["n"] = P[P.model == MODELS[0]].category.value_counts()
cat.to_csv(config.RESULTS_DIR / "final_par_categorie.csv")
cat"""))

C.append(md("## 5. Questions difficiles : ratées par les trois LLM"))
C.append(code("""fails = P.pivot_table(index="id", columns="model", values="correct", aggfunc="first")
hard = fails[(fails[MODELS] == False).all(axis=1)].index.tolist()
H = pd.DataFrame([{"id": q, "catégorie": questions[q]["category"], "question": questions[q]["question"],
                   "recall@5 recherche": R.set_index("id")["recall@5"].get(q)} for q in hard])
H.to_csv(config.RESULTS_DIR / "final_questions_difficiles.csv", index=False)
print(f"{len(hard)} questions ratées par les 3 modèles ; dont recherche défaillante (recall@5 < 1) : "
      f"{int((H['recall@5 recherche'] < 1).sum())}")
H"""))

C.append(md("## 6. Tableau de bord"))
C.append(code("""COLORS = dict(zip(MODELS, ["#2a78d6", "#eb6834", "#1baf7a"]))
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
PANELS = [("Accuracy globale", "Accuracy globale"), ("Refus justifiés (10 sans réponse)", "Refus justifiés"),
          ("Faithfulness (réponses conservées)", "Faithfulness (NLI)"), ("Rappel des citations", "Rappel des citations"),
          ("Refus injustifiés", "Refus injustifiés (plus bas = mieux)"), ("Total (s, médiane)", "Temps total médian (s)")]
fig, axes = plt.subplots(2, 3, figsize=(13, 6.4))
for ax, (key, title) in zip(axes.flat, PANELS):
    vals = [T.loc[key, m] for m in MODELS]
    bars = ax.bar([m.split(":")[0] for m in MODELS], vals, width=0.55, color=[COLORS[m] for m in MODELS],
                  edgecolor=SURFACE, linewidth=2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}" if v < 5 else f"{v:.1f}", ha="center", va="bottom", fontsize=9)
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_ylim(0, 1.1 if max(vals) <= 1 else max(vals) * 1.2)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
fig.suptitle(f"Système complet (recherche + LLM + NLI, politique {POLICY}) — 60 questions", x=0.01, ha="left", fontsize=12)
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "final_tableau_de_bord.png", dpi=150); plt.show()"""))

C.append(code("""parts = pd.DataFrame({m: {"Recherche": P[P.model == m].retrieval_ms.median() / 1000,
                          "Génération (LLM)": P[P.model == m].total_s.median(),
                          "Vérification (NLI)": P[P.model == m].nli_s.median()} for m in MODELS}).T
PC = {"Recherche": "#2a78d6", "Génération (LLM)": "#eb6834", "Vérification (NLI)": "#1baf7a"}
fig, ax = plt.subplots(figsize=(10, 3))
left = np.zeros(len(MODELS))
for col in parts.columns:
    ax.barh(MODELS, parts[col], left=left, color=PC[col], edgecolor=SURFACE, linewidth=2, height=0.55, label=col)
    for y, (l, w) in enumerate(zip(left, parts[col])):
        if w > 1.5:
            ax.text(l + w / 2, y, f"{w:.1f} s", ha="center", va="center", fontsize=9)
    left += parts[col].values
ax.invert_yaxis(); ax.set_xlabel("Secondes (médianes par étape)")
ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.3))
ax.set_title(f"Où passe le temps ? (recherche : {parts[\"Recherche\"].median() * 1000:.0f} ms, invisible à cette échelle)", loc="left", fontsize=11, pad=32)
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "final_temps.png", dpi=150); plt.show()
parts.round(3)"""))

C.append(md("## 7. Synthèse écrite générée à partir des données : `results/RESULTATS.md`"))
C.append(code("""C3 = pd.read_csv(config.RESULTS_DIR / "chunking_comparison.csv").set_index("strategie")
lines = ["# Résultats — HR RAG Assistant", "",
         "Fichier GÉNÉRÉ par `notebooks/08_evaluation_finale.ipynb` à partir de `results/` : ne pas modifier à la main.", "",
         f"Corpus : 3 documents, {len(chunk_text)} chunks structurels. Jeu d'évaluation : {len(questions)} questions "
         f"({', '.join(f'{k} {v}' for k, v in pd.Series([q['category'] for q in questions.values()]).value_counts().items())}).", "",
         "## Chunking (1 000 caractères, recouvrement 200)", "",
         C3[["n_chunks", "pct_articles_coupes", "pct_chunks_multi_articles", "pct_preuves_intactes", "pct_tronques_128"]].to_markdown(), "",
         "## Récupération (structurel + E5-small, k = 5)", "", retr.to_markdown(), "",
         f"## Système complet (politique {POLICY})", "", T.to_markdown(), "",
         "## Par catégorie (accuracy)", "", cat.to_markdown(), "",
         f"## Questions ratées par les 3 LLM ({len(hard)})", "", H.to_markdown(index=False), ""]
(config.RESULTS_DIR / "RESULTATS.md").write_text("\\n".join(lines), encoding="utf-8")
print("écrit :", config.RESULTS_DIR / "RESULTATS.md")"""))

C.append(md("## 8. Reproductibilité"))
C.append(code("""import torch, transformers, sentence_transformers, chromadb, requests
print("Python", platform.python_version(), "|", platform.platform())
for mod in (torch, transformers, sentence_transformers, chromadb):
    print(f"{mod.__name__:22s} {mod.__version__}")
print("Ollama", requests.get(config.OLLAMA_URL + "/api/version", timeout=5).json()["version"])
print(\"\"\"
Chaîne complète (PowerShell, depuis la racine) :
  python -m src.document_loader      # PDF -> data/processed/pages.jsonl
  python -m src.dataset              # validation du jeu de 60 questions
  python -m src.chunking             # 3 stratégies (+ ablation)
  python -m src.build_index          # embeddings (cache) + collections ChromaDB
  jupyter nbconvert --execute notebooks/03_*.ipynb notebooks/04_*.ipynb
  python -m src.run_generation       # 3 LLM × 60 questions
  python -m src.run_verification     # NLI sur les 180 réponses
  jupyter nbconvert --execute notebooks/06_*.ipynb notebooks/07_*.ipynb notebooks/08_*.ipynb
  python -m pytest -q                # tests
\"\"\")"""))

nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\notebooks\08_evaluation_finale.ipynb")
nbf.write(nb, out)
print("écrit :", out)
