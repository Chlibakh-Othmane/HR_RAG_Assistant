"""Construit notebooks/07_hallucination_detection.ipynb."""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md("""# 07 — Détection des hallucinations par NLI

Chaque réponse des 3 LLM (étape 6) est découpée en **affirmations** ; chacune est confrontée par le modèle NLI
(mDeBERTa-v3-base XNLI multilingue) aux sources qu'elle cite (ou à toutes les sources si elle n'en cite aucune) :
**entailment** → soutenue, **contradiction** → contredite, **neutral** → non justifiée.
Décision : *acceptée* (tout est soutenu), *corrigée* (on retire le non soutenu), *refusée* (rien n'est soutenu).

Code : `src/hallucination_detector.py`, `src/run_verification.py` → `results/verification/*.jsonl`.

Trois questions :
1. **Fidélité** : quelle part des affirmations de chaque LLM est soutenue par ses sources ?
2. **Le détecteur est-il fiable ?** (comparaison à des cas dont on connaît la réponse, puis à une annotation manuelle)
3. **La correction automatique améliore-t-elle les réponses ?**"""))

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
from src.run_verification import verification_path
from src.generation_metrics import evaluate_record, summarize_model
from src.rag_pipeline import refusal_type, CITATION_RE
from src.evaluation import bootstrap_ci, paired_bootstrap_pvalue

MODELS = config.LLM_MODELS
questions = {q["id"]: q for q in load_questions()}
chunk_text = {c["chunk_id"]: c["text"] for c in load_jsonl(chunks_path(config.DEFAULT_CHUNKING))}
gen = {m: {r["id"]: r for r in load_jsonl(output_path(m))} for m in MODELS}
ver = {m: {r["id"]: r for r in load_jsonl(verification_path(m))} for m in MODELS}
assert all(len(ver[m]) == len(questions) for m in MODELS), "vérification incomplète"
perq = pd.read_csv(config.RESULTS_DIR / "llm_per_question.csv")
V = pd.DataFrame([{k: v for k, v in r.items() if k not in ("claims", "corrected_answer")} for m in MODELS for r in ver[m].values()])
claims = pd.DataFrame([{"model": m, "id": r["id"], "category": r["category"], **{k: c[k] for k in ("text", "verdict")},
                        "cite": bool(c["cited"]), **{f"p_{k}": v for k, v in c["scores"].items()}}
                       for m in MODELS for r in ver[m].values() for c in r["claims"]])
pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 120)
print(len(V), "réponses vérifiées |", len(claims), "affirmations |", f"{V.nli_s.sum():.0f} s de calcul NLI")"""))

C.append(md("## 1. Fidélité des trois LLM"))
C.append(code("""answered = V[V.n_claims > 0]
fid = pd.DataFrame({
    "affirmations": claims.groupby("model").size(),
    "soutenues": claims[claims.verdict == "soutenue"].groupby("model").size(),
    "non_justifiees": claims[claims.verdict == "non_justifiee"].groupby("model").size(),
    "contredites": claims[claims.verdict == "contredite"].groupby("model").size(),
}).reindex(MODELS).fillna(0).astype(int)
fid["faithfulness (affirmations)"] = (fid.soutenues / fid.affirmations).round(3)
fid["faithfulness moyenne (réponses)"] = answered.groupby("model").faithfulness.mean().reindex(MODELS).round(3)
fid["IC95"] = [bootstrap_ci(answered[answered.model == m].faithfulness) for m in MODELS]
fid["réponses avec hallucination"] = answered.groupby("model").hallucination.mean().reindex(MODELS).round(3)
fid["affirmations citées soutenues"] = [round(claims[(claims.model == m) & claims.cite].verdict.eq("soutenue").mean(), 3) for m in MODELS]
fid["affirmations NON citées soutenues"] = [round(claims[(claims.model == m) & ~claims.cite].verdict.eq("soutenue").mean(), 3) for m in MODELS]
fid.to_csv(config.RESULTS_DIR / "hallucination_fidelite.csv")
display(fid.T)
dec = pd.crosstab(V.model, V.decision).reindex(MODELS)
dec"""))

C.append(code("""tests = []
for i, a in enumerate(MODELS):
    for b in MODELS[i + 1:]:
        ids = sorted(set(answered[answered.model == a].id) & set(answered[answered.model == b].id))
        va = answered[answered.model == a].set_index("id").loc[ids].faithfulness.values
        vb = answered[answered.model == b].set_index("id").loc[ids].faithfulness.values
        tests.append({"A": a, "B": b, "questions communes": len(ids), "faithfulness A - B": round(va.mean() - vb.mean(), 3),
                      "p (apparié)": paired_bootstrap_pvalue(va, vb)})
pd.DataFrame(tests)"""))

C.append(md("""## 2. Le détecteur est-il fiable ? (1) Cas dont la réponse est connue

- **Réponses à une question SANS réponse dans le corpus** (non refusées) : tout leur contenu est par définition
  non soutenu → le détecteur devrait les signaler.
- **Questions avec réponse** : les réponses *exactes* (faits clés présents) devraient être plus souvent acceptées
  que les réponses *inexactes*."""))
C.append(code("""V2 = V.merge(perq[["model", "id", "exact"]], on=["model", "id"], how="left")
sans = V2[(V2.category == "sans_reponse") & (V2.n_claims > 0)]
print(f"Réponses à des questions sans réponse (non refusées) : {len(sans)} ; signalées par le détecteur : "
      f"{sans.hallucination.sum()} ({sans.hallucination.mean():.0%}) ; refusées après correction : {(sans.decision == 'refusee').sum()}")
display(sans[["model", "id", "decision", "n_claims", "n_soutenues", "faithfulness"]])
ans = V2[(V2.category != "sans_reponse") & (V2.n_claims > 0)]
tab = ans.groupby("exact").agg(reponses=("id", "size"), faithfulness=("faithfulness", "mean"),
                                signalees=("hallucination", "mean"), refusees=("decision", lambda d: (d == "refusee").mean())).round(3)
tab.index = tab.index.map({True: "exacte", False: "inexacte"})
tab"""))

C.append(md("""## 3. Le détecteur est-il fiable ? (2) Annotation manuelle d'un échantillon d'affirmations

Échantillon stratifié (graine 42) : affirmations jugées *soutenues*, *non justifiées* et *contredites*.
Chacune a été lue avec ses sources et annotée **correcte** (soutenue par les sources) ou **non soutenue**
(fichier `data/evaluation/claims_annotation.csv`, annotateur indiqué dans le fichier)."""))
C.append(code("""ann_path = config.EVAL_DIR / "claims_annotation.csv"
if ann_path.exists():
    ann = pd.read_csv(ann_path)
    ann = ann[ann.gold.isin(["correcte", "non_soutenue"])]
    y_true = ann.gold.eq("non_soutenue"); y_pred = ann.verdict.ne("soutenue")
    tp, fp = (y_true & y_pred).sum(), (~y_true & y_pred).sum()
    fn, tn = (y_true & ~y_pred).sum(), (~y_true & ~y_pred).sum()
    print(f"{len(ann)} affirmations annotées")
    print(f"Matrice : signalées & vraiment non soutenues = {tp} | signalées à tort = {fp} | "
          f"ratées = {fn} | correctement acceptées = {tn}")
    print(f"Précision du signalement = {tp / (tp + fp):.2f} | Rappel (hallucinations attrapées) = {tp / (tp + fn):.2f} | "
          f"Exactitude = {(tp + tn) / len(ann):.2f}")
    display(pd.crosstab(ann.verdict, ann.gold, margins=True))
else:
    print("Annotation absente : lancer d'abord la préparation de l'échantillon.")"""))

C.append(md("""## 4. La correction automatique améliore-t-elle les réponses ?

On applique la décision du détecteur (réponse corrigée ou refus) puis on recalcule les mesures de l'étape 6
avec **les mêmes faits clés**."""))
C.append(code("""from src.hallucination_detector import policy_record

after = {m: [evaluate_record(questions[q], policy_record(gen[m][q], ver[m][q], "stricte"), chunk_text) for q in questions] for m in MODELS}
before = {m: [evaluate_record(questions[q], gen[m][q], chunk_text) for q in questions] for m in MODELS}
cols = ["accuracy_globale", "exactitude", "refus_justifies", "refus_injustifies", "respect_consignes"]
cmp = pd.concat({"avant": pd.DataFrame([summarize_model(before[m]) for m in MODELS]).set_index("model")[cols],
                 "après correction NLI": pd.DataFrame([summarize_model(after[m]) for m in MODELS]).set_index("model")[cols]}, axis=1)
cmp.to_csv(config.RESULTS_DIR / "hallucination_correction.csv")
display(cmp.T)
for m in MODELS:
    a, b = np.array([r["correct"] for r in before[m]], float), np.array([r["correct"] for r in after[m]], float)
    print(f"{m}: accuracy {a.mean():.3f} -> {b.mean():.3f} (p apparié = {paired_bootstrap_pvalue(b, a)})")"""))


C.append(md("""### 4 b. Politique prudente : refuser seulement si RIEN n'est soutenu

La correction stricte retire aussi des affirmations correctes (faux positifs du NLI). Variante : la réponse n'est
remplacée par un refus que si **aucune** affirmation n'est soutenue ; sinon elle est conservée telle quelle
(avec un avertissement affiché à l'utilisateur dans l'application)."""))
C.append(code("""prudent = {m: [evaluate_record(questions[q], policy_record(gen[m][q], ver[m][q], "prudente"), chunk_text) for q in questions] for m in MODELS}
cmp3 = pd.concat({"avant": pd.DataFrame([summarize_model(before[m]) for m in MODELS]).set_index("model")[cols],
                  "correction stricte": pd.DataFrame([summarize_model(after[m]) for m in MODELS]).set_index("model")[cols],
                  "politique prudente": pd.DataFrame([summarize_model(prudent[m]) for m in MODELS]).set_index("model")[cols]}, axis=1)
cmp3.to_csv(config.RESULTS_DIR / "hallucination_politiques.csv")
display(cmp3.T)
for m in MODELS:
    a, b = np.array([r["correct"] for r in before[m]], float), np.array([r["correct"] for r in prudent[m]], float)
    print(f"{m}: accuracy {a.mean():.3f} -> {b.mean():.3f} (p apparié = {paired_bootstrap_pvalue(b, a)})")"""))

C.append(md("## 5. Graphiques"))
C.append(code("""COLORS = {"soutenue": "#1baf7a", "non_justifiee": "#eda100", "contredite": "#e34948"}
LAB = {"soutenue": "Soutenue (entailment)", "non_justifiee": "Non justifiée (neutral)", "contredite": "Contredite (contradiction)"}
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
share = pd.crosstab(claims.model, claims.verdict, normalize="index").reindex(MODELS)[list(COLORS)]
fig, ax = plt.subplots(figsize=(11, 3.2))
left = np.zeros(len(MODELS))
for v in COLORS:
    ax.barh(MODELS, share[v], left=left, color=COLORS[v], edgecolor=SURFACE, linewidth=2, label=LAB[v], height=0.55)
    for y, (l, w) in enumerate(zip(left, share[v])):
        if w > 0.04:
            ax.text(l + w / 2, y, f"{w:.0%}", ha="center", va="center", fontsize=9, color=INK)
    left += share[v].values
ax.invert_yaxis(); ax.set_xlim(0, 1); ax.set_xlabel("Part des affirmations")
ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.25))
ax.set_title("Verdict NLI des affirmations générées", loc="left", fontsize=11, pad=30)
fig.tight_layout(); fig.savefig(config.GRAPHS_DIR / "hallucination_verdicts.png", dpi=150); plt.show()"""))

C.append(md("## 6. Exemples"))
C.append(code("""def show(m, qid):
    v, q = ver[m][qid], questions[qid]
    print(f"\\n{'=' * 100}\\n{m} — {qid} [{q['category']}] {q['question']}\\nDÉCISION : {v['decision']} (fidélité {v['faithfulness']})")
    for c in v["claims"]:
        print(f"  [{c['verdict']:13s}] e={c['scores']['entailment']:.2f} c={c['scores']['contradiction']:.2f}  {c['text'][:110]}")
    if v["decision"] != "acceptee":
        print("  RÉPONSE CORRIGÉE :", v["corrected_answer"][:300])
for m, q in [("llama3.2:3b", "Q16"), ("llama3.2:3b", "Q14"), ("mistral:7b", "Q04"), ("qwen2.5:3b", "Q19")]:
    show(m, q)"""))

nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\notebooks\07_hallucination_detection.ipynb")
nbf.write(nb, out)
print("écrit :", out)
