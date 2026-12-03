"""Construit notebooks/04_retrieval_comparison.ipynb (le code métier reste dans src/)."""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# 04 — Embeddings, ChromaDB et qualité de la recherche

**Question** : quelle combinaison *stratégie de chunking × méthode de recherche* retrouve le mieux
les passages qui contiennent les réponses ?

- 3 stratégies de chunking (notebook 03) : `fixed`, `recursive`, `structural` (1 000 caractères max.) ;
- 4 retrievers : 3 modèles d'embeddings multilingues (`e5-small`, `e5-base`, `minilm-l12`) + **BM25** (lexical, référence) ;
- 50 questions avec sources (les 10 sans réponse servent à étudier les scores de refus).

Un chunk est **pertinent** s'il contient entièrement une preuve de la question (même document, page couverte).

Code : `src/embeddings.py`, `src/vector_store.py`, `src/retriever.py`, `src/evaluation.py`."""))

C.append(code("""import sys, os, time, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"
warnings.filterwarnings("ignore")
from transformers.utils import logging as hf_logging
hf_logging.set_verbosity_error()

import numpy as np, pandas as pd, matplotlib.pyplot as plt
from src import config, vector_store
from src.document_loader import load_jsonl
from src.dataset import load_questions
from src.chunking import STRATEGIES, ABLATIONS, chunks_path
ALL = (*STRATEGIES, *ABLATIONS)
from src.embeddings import Embedder
from src.retriever import BM25Retriever, DenseRetriever
from src.evaluation import run_retrieval, summarize

questions = load_questions()
chunks = {s: load_jsonl(chunks_path(s)) for s in ALL}
client = vector_store.get_client()
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
print({s: len(c) for s, c in chunks.items()}, "| questions avec sources :", sum(bool(q["sources"]) for q in questions))"""))

C.append(md("""## 1. Indexation et recherche (toutes les combinaisons)

L'encodage des chunks (l'étape coûteuse) est fait **une fois** par `src/build_index.py`, qui met les vecteurs
en cache sur disque (`vector_db/embeddings_cache/`) et mesure le temps d'encodage. Ici on charge ces vecteurs,
on (re)crée la collection Chroma `stratégie__modèle`, puis on interroge avec les 60 questions (k = 10).
Le modèle n'est chargé que pour encoder les **questions**.

Les temps sont mesurés sur cette machine (CPU i9-10885H ; les embeddings tournent sur CPU)."""))

C.append(code("""summary_rows, per_question = [], []

def record(strategy, retriever_name, rows, extra):
    summary_rows.append({"strategie": strategy, "retriever": retriever_name, **summarize(rows), **extra})
    for r in rows:
        per_question.append({"strategie": strategy, "retriever": retriever_name,
                             **{k: v for k, v in r.items() if k != "top_chunks"},
                             "top3": " | ".join(r["top_chunks"])})

from src.build_index import load_cached

for model_key in config.EMBEDDING_MODELS:
    emb = Embedder(model_key)                     # pour encoder les questions
    print(f"{model_key}: dim={emb.dim}, max_tokens={emb.max_tokens}, chargement {emb.load_seconds:.1f}s")
    for s in ALL:
        cached = load_cached(s, model_key, chunks[s])
        assert cached is not None, f"cache absent pour {s}/{model_key} : lancer python -m src.build_index"
        vectors, meta = cached
        col = vector_store.build_collection(client, vector_store.collection_name(s, model_key), chunks[s], vectors)
        rows = run_retrieval(DenseRetriever(emb, col), questions)
        record(s, model_key, rows, {"dim": meta["dim"], "max_tokens": meta["max_tokens"],
                                    "indexation_s": meta["encode_seconds"],
                                    "chunks_par_s": meta["chunks_per_second"]})
        print(f"   {s:11s} {meta['n']} chunks (encodés en {meta['encode_seconds']}s)")
    del emb

for s in ALL:
    bm = BM25Retriever(chunks[s])
    record(s, "bm25", run_retrieval(bm, questions), {"dim": None, "max_tokens": None,
                                                     "indexation_s": round(bm.index_seconds, 2),
                                                     "chunks_par_s": None})

summary = pd.DataFrame(summary_rows)
perq = pd.DataFrame(per_question)
summary.to_csv(config.RESULTS_DIR / "retrieval_comparison.csv", index=False)
perq.to_csv(config.RESULTS_DIR / "retrieval_per_question.csv", index=False)
summary[summary.strategie.isin(STRATEGIES)][["strategie", "retriever", "hit@1", "hit@5", "recall@5", "recall@10", "precision@5", "mrr",
         "latence_ms_moy", "indexation_s", "top1_avec_reponse", "top1_sans_reponse"]]"""))

C.append(md("## 2. Vue d'ensemble : Recall@5 et MRR"))

C.append(code("""RET = ["e5-small", "e5-base", "minilm-l12", "bm25"]
COLORS = {"e5-small": "#2a78d6", "e5-base": "#eb6834", "minilm-l12": "#1baf7a", "bm25": "#eda100"}
LABELS = {"e5-small": "E5-small", "e5-base": "E5-base", "minilm-l12": "MiniLM-L12", "bm25": "BM25 (lexical)"}
SLAB = {"fixed": "Taille fixe", "recursive": "Récursif", "structural": "Structurel"}
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})

def grouped(ax, metric, title):
    w = 0.19
    for j, r in enumerate(RET):
        vals = [summary[(summary.strategie == s) & (summary.retriever == r)][metric].iloc[0] for s in STRATEGIES]
        xs = np.arange(len(STRATEGIES)) + (j - 1.5) * w
        bars = ax.bar(xs, vals, width=w, color=COLORS[r], edgecolor=SURFACE, linewidth=2, label=LABELS[r])
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.01, f"{v:.2f}", ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(range(len(STRATEGIES)), [SLAB[s] for s in STRATEGIES])
    ax.set_ylim(0, 1.08); ax.set_title(title, loc="left", fontsize=11)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)

fig, axes = plt.subplots(1, 2, figsize=(14, 4.2))
grouped(axes[0], "recall@5", "Recall@5 (part des preuves dans les 5 premiers chunks)")
grouped(axes[1], "mrr", "MRR (le bon passage arrive-t-il en tête ?)")
axes[0].legend(frameon=False, ncol=4, loc="upper left", bbox_to_anchor=(0, -0.1))
fig.tight_layout()
fig.savefig(config.GRAPHS_DIR / "retrieval_recall_mrr.png", dpi=150)
plt.show()"""))

C.append(md("## 3. Recall@k selon k (stratégie structurelle)"))

C.append(code("""fig, ax = plt.subplots(figsize=(7.5, 4))
ks = [1, 3, 5, 10]
for r in RET:
    row = summary[(summary.strategie == "structural") & (summary.retriever == r)].iloc[0]
    vals = [row[f"recall@{k}"] for k in ks]
    ax.plot(ks, vals, color=COLORS[r], linewidth=2, marker="o", markersize=7,
            markeredgecolor=SURFACE, markeredgewidth=2, label=LABELS[r])
ax.set_xticks(ks); ax.set_xlabel("k (nombre de chunks récupérés)"); ax.set_ylim(0, 1.02)
ax.set_title("Recall@k — chunking structurel", loc="left", fontsize=11)
ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "retrieval_recall_k.png", dpi=150); plt.show()"""))

C.append(md("""## 4. Par catégorie de question (Recall@5, stratégie structurelle)

Les questions multi-passages exigent plusieurs preuves : leur rappel est naturellement plus bas."""))

C.append(code("""cat = (perq[(perq.strategie == "structural") & perq["recall@5"].notna()]
       .pivot_table(index="category", columns="retriever", values="recall@5", aggfunc="mean").round(3))
cat.to_csv(config.RESULTS_DIR / "retrieval_par_categorie.csv")
cat[RET]"""))

C.append(md("""## 5. Peut-on refuser avec un seuil de similarité ?

Score du meilleur chunk (top-1) : questions **avec** réponse vs **sans** réponse.
Si les deux nuages se chevauchent, un seuil seul ne suffira pas à décider de refuser."""))

C.append(code("""dense = [r for r in RET if r != "bm25"]
fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
rng = np.random.default_rng(config.RANDOM_SEED)
for ax, r in zip(axes, dense):
    d = perq[(perq.strategie == "structural") & (perq.retriever == r)]
    groups = [("Avec réponse", d[d.category != "sans_reponse"].top1_score),
              ("Sans réponse", d[d.category == "sans_reponse"].top1_score)]
    for i, (lab, vals) in enumerate(groups):
        ax.scatter(i + rng.uniform(-0.12, 0.12, len(vals)), vals, s=36, color=COLORS[r],
                   alpha=0.85 if i == 0 else 0.45, edgecolor=SURFACE, linewidth=1)
        ax.hlines(vals.mean(), i - 0.25, i + 0.25, color=INK, linewidth=2)
        ax.text(i + 0.28, vals.mean(), f"moy. {vals.mean():.3f}", va="center", fontsize=8, color=INK2)
    ax.set_xticks([0, 1], [g[0] for g in groups]); ax.set_xlim(-0.5, 1.9)
    ax.set_title(LABELS[r], loc="left", fontsize=11)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
axes[0].set_ylabel("Similarité cosinus du top-1")
fig.suptitle("Score du meilleur chunk (chunking structurel)", x=0.01, ha="left", fontsize=12)
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "retrieval_scores_refus.png", dpi=150); plt.show()

def separability(r):
    d = perq[(perq.strategie == "structural") & (perq.retriever == r)]
    pos = d[d.category != "sans_reponse"].top1_score.values
    neg = d[d.category == "sans_reponse"].top1_score.values
    # AUC = probabilité qu'une question avec réponse ait un meilleur score qu'une sans réponse
    return round(float(np.mean([p > n for p in pos for n in neg])), 3)
pd.Series({r: separability(r) for r in RET}, name="AUC top-1 (avec vs sans réponse)")"""))

C.append(md("## 6. Analyse d'erreurs : questions ratées par la meilleure configuration"))

C.append(code("""best = summary[summary.strategie.isin(STRATEGIES)].sort_values(["recall@5", "mrr"], ascending=False).iloc[0]
print("Meilleure configuration :", best.strategie, "+", best.retriever,
      f"(Recall@5 = {best['recall@5']}, MRR = {best['mrr']})")
qtext = {q["id"]: q["question"] for q in questions}
miss = perq[(perq.strategie == best.strategie) & (perq.retriever == best.retriever) & (perq["recall@5"] < 1)]
miss = miss.assign(question=miss.id.map(qtext))[["id", "category", "recall@5", "rang_premier_pertinent", "question", "top3"]]
miss"""))


C.append(md("""## 7. Les écarts sont-ils significatifs ? (bootstrap, 2 000 rééchantillonnages)

Avec 50 questions, une question = 0,02 de Hit@k. On calcule l'intervalle de confiance à 95 % de chaque moyenne,
puis un test **apparié** (mêmes questions) entre les configurations à comparer."""))

C.append(code("""from src.evaluation import bootstrap_ci, paired_bootstrap_pvalue

def values(strategy, retriever, metric):
    d = perq[(perq.strategie == strategy) & (perq.retriever == retriever) & perq[metric].notna()].sort_values("id")
    return d[metric].values

ci_rows = []
for s in STRATEGIES:
    for r in RET:
        rec, rr = values(s, r, "recall@5"), values(s, r, "rr")
        ci_rows.append({"strategie": s, "retriever": r,
                        "recall@5": round(rec.mean(), 3), "IC95_recall@5": bootstrap_ci(rec),
                        "mrr": round(rr.mean(), 3), "IC95_mrr": bootstrap_ci(rr)})
ci = pd.DataFrame(ci_rows).sort_values("recall@5", ascending=False)
ci.to_csv(config.RESULTS_DIR / "retrieval_ic95.csv", index=False)
ci"""))

C.append(code("""pairs = [(("fixed", "e5-small"), ("structural", "e5-small")),
         (("recursive", "e5-small"), ("fixed", "e5-small")),
         (("structural", "e5-base"), ("structural", "e5-small")),
         (("fixed", "e5-small"), ("fixed", "bm25")),
         (("structural", "e5-small"), ("structural", "minilm-l12"))]
tests = []
for a, b in pairs:
    for metric in ("recall@5", "rr"):
        va, vb = values(*a, metric), values(*b, metric)
        tests.append({"A": " + ".join(a), "B": " + ".join(b), "metrique": "MRR" if metric == "rr" else metric,
                      "A - B": round(va.mean() - vb.mean(), 3), "p (bootstrap apparié)": paired_bootstrap_pvalue(va, vb)})
pd.DataFrame(tests)"""))

C.append(md("""## 8. Ablation : l'en-tête de contexte aide-t-il ou nuit-il ?

`structural_nohead` = même découpage par article, mais **sans** la ligne `[Code du travail > Livre > Titre > Chapitre]`
en tête du chunk (la hiérarchie reste en métadonnée pour la citation). Seul cet élément change."""))

C.append(code("""abl = []
for r in RET:
    for metric in ("recall@5", "rr"):
        with_h, without_h = values("structural", r, metric), values("structural_nohead", r, metric)
        abl.append({"retriever": r, "metrique": "MRR" if metric == "rr" else metric,
                    "avec en-tête": round(with_h.mean(), 3), "sans en-tête": round(without_h.mean(), 3),
                    "écart (sans - avec)": round(without_h.mean() - with_h.mean(), 3),
                    "p (apparié)": paired_bootstrap_pvalue(without_h, with_h)})
ablation = pd.DataFrame(abl)
ablation.to_csv(config.RESULTS_DIR / "retrieval_ablation_entete.csv", index=False)
ablation"""))

nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\notebooks\04_retrieval_comparison.ipynb")
nbf.write(nb, out)
print("écrit :", out)
