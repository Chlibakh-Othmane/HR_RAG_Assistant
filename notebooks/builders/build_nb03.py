"""Construit notebooks/03_chunking_comparison.ipynb (le code métier reste dans src/)."""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# 03 — Comparaison de trois stratégies de chunking

**Objectif** : mesurer ce que chaque découpage *préserve* et ce qu'il *casse*, sur notre corpus RH
(Code du travail 2011, fiche CNSS ACAPS, avis CESE sur l'IPE).

| Stratégie | Principe |
|---|---|
| `fixed` | fenêtres de N caractères avec recouvrement, sans regarder le texte |
| `recursive` | coupe d'abord aux retours à la ligne, puis aux phrases, puis aux mots |
| `structural` | Code : **un chunk par article** + contexte (Livre > Titre > Chapitre) ; autres documents : paragraphes entiers |

**Mesures** (toutes calculées, aucune estimée à la main) :
- taille en caractères et en **tokens** → risque de troncature (E5 : 512 tokens, MiniLM : 128) ;
- **preuves intactes** : part des 78 preuves du jeu d'évaluation contenues entières dans au moins un chunk ;
- **articles coupés** et **chunks multi-articles** (Code du travail) ;
- **redondance** due au recouvrement.

L'effet sur la *recherche* (Recall@k) sera mesuré au notebook 04, avec les embeddings.

Le code des stratégies est dans `src/chunking.py`, celui des mesures dans `src/chunk_metrics.py` :
ce notebook ne fait que les appeler et présenter les résultats."""))

C.append(code("""import sys, warnings, os
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"          # modèles déjà téléchargés : aucun accès réseau
warnings.filterwarnings("ignore")

import pandas as pd
import matplotlib.pyplot as plt
from transformers import AutoTokenizer
from transformers.utils import logging as hf_logging
hf_logging.set_verbosity_error()

from src import config
from src.document_loader import load_jsonl, save_jsonl
from src.dataset import load_questions
from src.chunking import STRATEGIES, build_doc_texts, chunk_corpus, chunks_path
from src.chunk_metrics import size_stats, evidence_coverage, article_integrity, redundancy

pages = load_jsonl(config.PAGES_JSONL)
questions = load_questions()
docs = build_doc_texts(pages)
code_doc = docs["code_travail_2011"]
tokenizer = AutoTokenizer.from_pretrained(config.EMBEDDING_MODELS["e5-small"], cache_dir=str(config.HF_CACHE_DIR))
pd.set_option("display.width", 200)
print(len(pages), "pages |", len(questions), "questions |", sum(len(q["sources"]) for q in questions), "preuves")"""))

C.append(md("""## 1. Comparaison principale (même budget : 1 000 caractères, recouvrement 200)

Pourquoi 1 000 caractères ? Mesuré sur le corpus : 4,21 caractères/token E5 → ≈ 240 tokens,
sous la limite de 512 d'E5 ; un article médian fait 408 caractères et 90 % des articles font moins de 842."""))

C.append(code("""def evaluate(strategy, max_chars, overlap):
    chunks = chunk_corpus(pages, strategy, max_chars=max_chars, overlap=overlap)
    ev = evidence_coverage(chunks, questions)
    row = {"strategie": strategy, "max_car": max_chars, "overlap": overlap,
           **size_stats(chunks, tokenizer),
           "pct_preuves_intactes": ev["pct_preuves_intactes"],
           **article_integrity(chunks, code_doc),
           "redondance": redundancy(chunks, docs)}
    return row, chunks, ev

rows = []
for s in STRATEGIES:
    row, chunks, ev = evaluate(s, 1000, 200)
    rows.append(row)
    save_jsonl(chunks, chunks_path(s))          # chunks réutilisés au notebook 04
main = pd.DataFrame(rows).set_index("strategie")
config.RESULTS_DIR.mkdir(exist_ok=True)
main.to_csv(config.RESULTS_DIR / "chunking_comparison.csv")
main[["n_chunks", "car_mediane", "car_max", "tokens_mediane", "tokens_max", "pct_tronques_128", "pct_tronques_512",
      "pct_preuves_intactes", "pct_articles_coupes", "articles_par_chunk", "pct_chunks_multi_articles", "redondance"]]"""))

C.append(md("""## 2. Le rôle du recouvrement (overlap)

Hypothèse à vérifier : les preuves restent intactes **grâce** au recouvrement de 200 caractères.
Test : même taille, recouvrement 0."""))

C.append(code("""ov = []
for s in ("fixed", "recursive"):
    for overlap in (0, 100, 200):
        row, _, ev = evaluate(s, 1000, overlap)
        ov.append({"strategie": s, "overlap": overlap, "n_chunks": row["n_chunks"],
                   "pct_preuves_intactes": row["pct_preuves_intactes"], "redondance": row["redondance"],
                   "preuves_coupees": ", ".join(sorted({b["id"] for b in ev["preuves_coupees"]}))})
overlap_df = pd.DataFrame(ov)
overlap_df.to_csv(config.RESULTS_DIR / "chunking_overlap.csv", index=False)
overlap_df"""))

C.append(md("""## 3. Comment choisir la taille ? Balayage 300 → 1 500 caractères

Recouvrement fixé à 20 % de la taille. On observe le compromis :
petits chunks = plus précis mais coupent davantage les articles ; grands chunks = articles entiers mais
mélangés, et risque de troncature."""))

C.append(code("""sweep = []
for size in (300, 500, 1000, 1500):
    for s in STRATEGIES:
        row, _, _ = evaluate(s, size, size // 5)
        sweep.append(row)
sweep_df = pd.DataFrame(sweep)
sweep_df.to_csv(config.RESULTS_DIR / "chunking_size_sweep.csv", index=False)
sweep_df.pivot(index="max_car", columns="strategie",
               values=["n_chunks", "pct_preuves_intactes", "pct_articles_coupes", "pct_chunks_multi_articles", "pct_tronques_128", "pct_tronques_512"])"""))

C.append(md("## 4. Graphiques"))

C.append(code("""# Palette catégorielle validée (ordre fixe : une couleur = une stratégie, dans tous les graphiques)
COLORS = {"fixed": "#2a78d6", "recursive": "#eb6834", "structural": "#1baf7a"}
LABELS = {"fixed": "Taille fixe", "recursive": "Récursif", "structural": "Structurel"}
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})

def bar_panel(ax, metric, title, fmt="{:.1f} %"):
    vals = [main.loc[s, metric] for s in STRATEGIES]
    bars = ax.bar([LABELS[s] for s in STRATEGIES], vals, width=0.55,
                  color=[COLORS[s] for s in STRATEGIES], edgecolor=SURFACE, linewidth=2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v),
                ha="center", va="bottom", fontsize=10, color=INK)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.set_ylim(0, max(max(vals) * 1.18, 1))
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)

fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
bar_panel(axes[0], "pct_articles_coupes", "Articles coupés (%)")
bar_panel(axes[1], "pct_chunks_multi_articles", "Chunks mélangeant plusieurs articles (%)")
bar_panel(axes[2], "pct_tronques_128", "Chunks tronqués par MiniLM (> 128 tokens, %)")
fig.suptitle("Chunking à budget égal (1 000 caractères, recouvrement 200)", x=0.01, ha="left", fontsize=12)
fig.tight_layout()
fig.savefig(config.GRAPHS_DIR / "chunking_comparaison.png", dpi=150)
plt.show()"""))

C.append(code("""fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), sharex=True)
for ax, metric, title in ((axes[0], "pct_articles_coupes", "Articles coupés (%)"),
                          (axes[1], "pct_chunks_multi_articles", "Chunks multi-articles (%)")):
    ends = []
    for s in STRATEGIES:
        d = sweep_df[sweep_df.strategie == s]
        ax.plot(d.max_car, d[metric], color=COLORS[s], linewidth=2, marker="o", markersize=7,
                markeredgecolor=SURFACE, markeredgewidth=2, label=LABELS[s])
        ends.append([d.iloc[-1][metric], s])
    # Étiquettes de fin de courbe, écartées d'au moins 6 points pour éviter les collisions
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 6)
    for y, s in ends:
        ax.annotate(LABELS[s], (1500, y), xytext=(8, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK2)
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel("Taille maximale du chunk (caractères)")
    ax.set_xticks([300, 500, 1000, 1500]); ax.set_xlim(250, 1750)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)
axes[0].legend(frameon=False, loc="upper right")
fig.suptitle("Effet de la taille des chunks (recouvrement = 20 %)", x=0.01, ha="left", fontsize=12)
fig.tight_layout()
fig.savefig(config.GRAPHS_DIR / "chunking_taille.png", dpi=150)
plt.show()"""))

C.append(code("""fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), sharey=True)
for ax, s in zip(axes, STRATEGIES):
    sizes = [len(tokenizer(c["text"])["input_ids"]) for c in load_jsonl(chunks_path(s))]
    ax.hist(sizes, bins=30, color=COLORS[s], edgecolor=SURFACE, linewidth=1)
    for lim, lab in ((128, "MiniLM 128"), (512, "E5 512")):
        ax.axvline(lim, color=INK2, linewidth=1, linestyle="--")
        ax.text(lim, ax.get_ylim()[1] * 0.92, f" {lab}", fontsize=8, color=INK2)
    ax.set_title(LABELS[s], loc="left", fontsize=11)
    ax.set_xlabel("Tokens E5 par chunk")
axes[0].set_ylabel("Nombre de chunks")
fig.suptitle("Distribution de la taille des chunks (1 000 caractères max.)", x=0.01, ha="left", fontsize=12)
fig.tight_layout()
fig.savefig(config.GRAPHS_DIR / "chunking_tokens.png", dpi=150)
plt.show()"""))

C.append(md("""## 5. Exemple concret : où tombe l'article 14 (période d'essai) ?"""))

C.append(code("""for s in STRATEGIES:
    hits = [c for c in load_jsonl(chunks_path(s))
            if c["doc_id"] == "code_travail_2011" and "trois mois pour les cadres" in c["text"]]
    c = hits[0]
    print(f"===== {LABELS[s]} — {c['chunk_id']} — pages {c['pages']} =====")
    print(c["text"][:600], "…\\n")"""))

C.append(md("""## 6. Interprétation (chiffres des cellules ci-dessus)

**À budget égal (1 000 caractères, recouvrement 200)**
- Les trois stratégies gardent **100 % des preuves intactes** : cette mesure ne les départage pas ici.
- La différence est dans la **cohérence des chunks** : le découpage structurel ne coupe que 5,6 % des articles
  (uniquement les 33 articles plus longs que 1 000 caractères) et **aucun** chunk ne mélange deux articles,
  contre 87,9 % (fixe) et 80 % (récursif). Un chunk qui mêle la fin de l'article 12 et le début de l'article 13
  produit un vecteur « moyen » et une citation ambiguë.

**Le recouvrement protège les preuves… pour la taille fixe seulement**
- Sans recouvrement, la taille fixe tombe à 89,7 % de preuves intactes (7 questions touchées) ; 94,9 % avec 100 ;
  100 % avec 200. Le recouvrement a un coût : 25 % de texte indexé en double (redondance 1,25).
- Le récursif reste à 100 % même **sans** recouvrement : il coupe aux fins de ligne et de phrase, et nos preuves
  sont des fragments de phrase. Couper aux bonnes frontières rend le recouvrement presque inutile.

**Choisir la taille : un compromis mesuré**
- Petits chunks (300) : tout le monde coupe la majorité des articles (65 à 82 %) et des preuves se perdent.
- Grands chunks (1 500) : moins d'articles coupés, mais 89 à 93 % des chunks fixes/récursifs mélangent plusieurs articles
  et 4 à 6 % dépassent 512 tokens (troncature E5).
- Le structurel est **stable** : son nombre de chunks et leur taille médiane (≈ 185 tokens) varient peu au-delà de
  1 000, car l'unité naturelle (l'article) fait 408 caractères en médiane.

**Alerte pour l'étape 4 : MiniLM (128 tokens)**
- À 1 000 caractères, 76 % (structurel) à 99,8 % (fixe) des chunks dépassent 128 tokens : MiniLM n'en lira qu'une partie.
- L'en-tête de contexte du structurel (mesuré : 55 tokens en médiane, 41 à 67 pour 80 % des chunks) aggrave ce point pour les petits chunks (52,5 % tronqués dès 500).

**Limites**
- Le gain structurel concerne le Code du travail (81 % des preuves) ; pour ACAPS et CESE, la stratégie « structurelle »
  se réduit à regrouper des paragraphes entiers (titres du CESE mal isolés à l'extraction).
- Ces mesures sont *intrinsèques* : l'effet réel sur la recherche (Recall@k, MRR) se mesure au notebook 04."""))

nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\notebooks\03_chunking_comparison.ipynb")
nbf.write(nb, out)
print("écrit :", out)
