"""Construit notebooks/06_llm_comparison.ipynb."""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# 06 — Comparaison de trois LLM open source

**Protocole** : même recherche (structurel + E5-small, k = 5), mêmes sources, même prompt (`src/prompts.py`, v1),
température 0, graine 42, fenêtre de 4096 tokens. Réponses générées par `python -m src.run_generation`
(`results/generations/*.jsonl`).

| Modèle | Paramètres | Quantification | Taille |
|---|---|---|---|
| llama3.2:3b (Meta) | 3,2 B | Q4_K_M | 2,0 Go |
| qwen2.5:3b (Alibaba) | 3,1 B | Q4_K_M | 1,9 Go |
| mistral:7b (Mistral AI) | 7,2 B | Q4_K_M | 4,4 Go |

Quantification identique (Q4_K_M, vérifiée via `ollama show`) : la comparaison porte sur le modèle, pas sur la compression.

**Mesures** (`src/generation_metrics.py`) :
- *accuracy globale* : bon comportement sur les 60 questions (réponse exacte, ou refus franc si la réponse est absente) ;
- *exactitude* : réponse contenant **tous** les faits clés (50 questions avec réponse) ;
- refus justifiés / injustifiés / partiels ; qualité des citations ; respect des consignes ;
- temps de réponse, débit, mémoire.

La **fidélité** (chaque affirmation est-elle soutenue par la source ?) est mesurée à l'étape 7 (NLI)."""))

C.append(code("""import sys, json, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT)); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from src import config
from src.dataset import load_questions
from src.document_loader import load_jsonl
from src.chunking import chunks_path
from src.run_generation import output_path
from src.generation_metrics import evaluate_record, summarize_model
from src.evaluation import bootstrap_ci, paired_bootstrap_pvalue

questions = {q["id"]: q for q in load_questions()}
chunk_text = {c["chunk_id"]: c["text"] for c in load_jsonl(chunks_path(config.DEFAULT_CHUNKING))}
MODELS = config.LLM_MODELS
records = {m: load_jsonl(output_path(m)) for m in MODELS}
print({m: len(r) for m, r in records.items()})
assert all(len(r) == len(questions) for r in records.values()), "génération incomplète"
rows = {m: [evaluate_record(questions[r["id"]], r, chunk_text) for r in records[m]] for m in MODELS}
per_q = pd.DataFrame([x for m in MODELS for x in rows[m]])
per_q.to_csv(config.RESULTS_DIR / "llm_per_question.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)"""))

C.append(md("## 1. Tableau comparatif"))
C.append(code("""summary = pd.DataFrame([summarize_model(rows[m]) for m in MODELS]).set_index("model")
summary.to_csv(config.RESULTS_DIR / "llm_comparison.csv")
summary.T"""))

C.append(md("""## 2. Les écarts sont-ils significatifs ?

Intervalles de confiance à 95 % (bootstrap sur les questions) et tests appariés (mêmes questions pour les 3 modèles)."""))
C.append(code("""def vec(m, col, cats=None):
    d = per_q[per_q.model == m].sort_values("id")
    if cats: d = d[d.category.isin(cats)]
    return d[col].astype(float).values

ci = pd.DataFrame([{"model": m,
                    "accuracy_globale": round(vec(m, "correct").mean(), 3), "IC95 accuracy": bootstrap_ci(vec(m, "correct")),
                    "respect_consignes": round(vec(m, "consignes_ok").mean(), 3), "IC95 consignes": bootstrap_ci(vec(m, "consignes_ok"))}
                   for m in MODELS]).set_index("model")
ci.to_csv(config.RESULTS_DIR / "llm_ic95.csv")
display(ci)
tests = []
for i, a in enumerate(MODELS):
    for b in MODELS[i + 1:]:
        for col in ("correct", "consignes_ok"):
            va, vb = vec(a, col), vec(b, col)
            tests.append({"A": a, "B": b, "mesure": col, "A - B": round(va.mean() - vb.mean(), 3),
                          "p (apparié)": paired_bootstrap_pvalue(va, vb)})
pd.DataFrame(tests)"""))

C.append(md("## 3. Par catégorie de question (part de bons comportements)"))
C.append(code("""cat = per_q.pivot_table(index="category", columns="model", values="correct", aggfunc="mean").round(3)[MODELS]
cat.to_csv(config.RESULTS_DIR / "llm_par_categorie.csv")
cat"""))

C.append(md("## 4. Graphiques"))
C.append(code("""COLORS = dict(zip(MODELS, ["#2a78d6", "#eb6834", "#1baf7a"]))
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
METRICS = [("accuracy_globale", "Accuracy globale"), ("exactitude", "Exactitude\\n(50 avec réponse)"),
           ("refus_justifies", "Refus justifiés\\n(10 sans réponse)"), ("reponses_citees", "Réponses citées"),
           ("respect_consignes", "Respect des consignes")]
fig, ax = plt.subplots(figsize=(13, 4.4))
w = 0.26
for j, m in enumerate(MODELS):
    xs = np.arange(len(METRICS)) + (j - 1) * w
    vals = [summary.loc[m, k] for k, _ in METRICS]
    ax.bar(xs, vals, width=w, color=COLORS[m], edgecolor=SURFACE, linewidth=2, label=m)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.01, f"{v:.2f}", ha="center", va="bottom", fontsize=8, color=INK)
ax.set_xticks(range(len(METRICS)), [l for _, l in METRICS]); ax.set_ylim(0, 1.1)
ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.12))
ax.set_title("Qualité des réponses (60 questions, mêmes sources pour les 3 modèles)", loc="left", fontsize=11, pad=28)
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "llm_qualite.png", dpi=150); plt.show()"""))

C.append(code("""fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, (col, title, fmt) in zip(axes, [("temps_median_s", "Temps de réponse médian (s)", "{:.1f}"),
                                         ("tokens_par_s", "Débit de génération (tokens/s)", "{:.1f}"),
                                         ("memoire_modele_mo", "Mémoire du modèle chargé (Mo)", "{:.0f}")]):
    vals = [summary.loc[m, col] for m in MODELS]
    bars = ax.bar(MODELS, vals, width=0.55, color=[COLORS[m] for m in MODELS], edgecolor=SURFACE, linewidth=2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=9)
    ax.set_title(title, loc="left", fontsize=11); ax.set_ylim(0, max(vals) * 1.2)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
fig.suptitle("Coût sur cette machine (Quadro T2000 4 Go, i9-10885H)", x=0.01, ha="left", fontsize=12)
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "llm_cout.png", dpi=150); plt.show()"""))

C.append(md("## 5. Réponses côte à côte sur des cas révélateurs"))
C.append(code("""for qid in ["Q14", "Q16", "Q53", "Q19", "Q46"]:
    q = questions[qid]
    print(f"\\n{'=' * 100}\\n{qid} [{q['category']}] {q['question']}\\nATTENDU : {q['expected_answer']}")
    for m in MODELS:
        r = next(x for x in records[m] if x["id"] == qid)
        e = next(x for x in rows[m] if x["id"] == qid)
        print(f"\\n--- {m} | {r['refusal_type']} | correct={e['correct']} | citations={[c['source'] for c in r['citations']]}")
        print(r["answer"][:700])"""))

nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\notebooks\06_llm_comparison.ipynb")
nbf.write(nb, out)
print("écrit :", out)
