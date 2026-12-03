"""Construit le notebook de rendu : notebooks/HR_RAG_Assistant_CHLIBAKH_NABIL.ipynb"""
import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

# =============================================================================
C.append(md("""# HR RAG Assistant — Assistant RH intelligent fondé sur le droit du travail marocain
### Réalisé par : **CHLIBAKH Othmane** & **Sara NABIL**

*Projet de fin de module NLP — Cycle ingénieur, spécialité Intelligence Artificielle et Data Science — Décembre 2026*

---

**Objectif.** Construire un chatbot RH qui répond **uniquement** à partir d'un corpus documentaire (Code du travail
marocain, documents CNSS / CESE), **cite ses sources** (document, article, page, date de version), **refuse** quand
l'information est absente et **détecte** ses propres hallucinations, puis l'évaluer objectivement sur 60 questions.

**Sommaire**
0. Contexte, architecture et exigences
1. Environnement et configuration
2. Constitution du corpus (exigence A)
3. Jeu d'évaluation de 60 questions (exigence G)
4. Trois stratégies de chunking (exigence B)
5. Embeddings et recherche vectorielle (exigence C)
6. Pipeline RAG avec citations et refus (exigence D)
7. Comparaison de trois LLM open source (exigence E)
8. Détection des hallucinations par NLI (exigence F)
9. Évaluation finale du système complet (exigence H)
10. Conclusion, limites et reproductibilité

> **Comment ce notebook est exécuté.** Les étapes rapides sont **ré-exécutées en direct** (extraction du corpus,
> validation du jeu de questions, chunking, recherche, démonstrations RAG et NLI). Les étapes longues
> (encodage de 5 000 chunks, 180 générations LLM, 441 vérifications NLI) ont été exécutées par les scripts
> `src/*.py` ; ce notebook **charge leurs résultats** depuis `results/` et indique comment les régénérer.
> Aucune valeur n'est saisie à la main : tous les chiffres viennent de ces fichiers."""))

# =============================================================================
C.append(md("""## 0. Contexte, architecture et exigences

**Pourquoi un RAG (Retrieval-Augmented Generation) ?** Un LLM seul répond avec ce qu'il a mémorisé pendant son
entraînement : il peut inventer, mélanger le droit français et marocain, ou citer des règles périmées. Un RAG
**cherche d'abord** les passages pertinents dans un corpus contrôlé, puis demande au LLM de répondre **à partir de ces
passages seulement**. On gagne en fidélité, en traçabilité (citations) et en mise à jour (il suffit de changer le corpus).

```
           ┌──────────────┐   E5-small    ┌───────────┐   top-k=5   ┌─────────────┐   qwen2.5:3b   ┌──────────────┐
question ──► Embedding    ├──────────────►│ ChromaDB  ├────────────►│ Contexte    ├───────────────►│ Réponse      │
           │ de la question│  (vecteur)   │ 745 chunks│  (chunks)   │ [S1]…[S5]   │   (Ollama)     │ + citations  │
           └──────────────┘               └───────────┘             └─────────────┘                └──────┬───────┘
                                                                                                          │
                                       ┌───────────────────────────────────────┐   mDeBERTa (NLI)        │
                                       │ Vérification : chaque phrase est-elle  │◄────────────────────────┘
                                       │ soutenue par sa source ? -> politique │
                                       └───────────────────────────────────────┘
```

| Exigence du sujet | Où dans ce notebook | Code |
|---|---|---|
| A. Corpus (extraction, nettoyage, métadonnées, dates) | §2 | `src/document_loader.py` |
| B. Trois stratégies de chunking | §4 | `src/chunking.py`, `src/chunk_metrics.py` |
| C. Embeddings et base vectorielle | §5 | `src/embeddings.py`, `src/vector_store.py`, `src/retriever.py` |
| D. Pipeline RAG avec citations | §6 | `src/prompts.py`, `src/generator.py`, `src/rag_pipeline.py`, `src/assistant.py` |
| E. Comparaison de deux LLM (ici trois) | §7 | `src/run_generation.py`, `src/generation_metrics.py` |
| F. Détection des hallucinations (NLI) | §8 | `src/hallucination_detector.py`, `src/run_verification.py` |
| G. Jeu de 60 questions | §3 | `src/dataset.py`, `data/evaluation/questions.jsonl` |
| H. Évaluation (accuracy, recall, faithfulness, refus, temps, citations) | §9 | `src/evaluation.py`, notebooks 03 à 08 |"""))

# =============================================================================
C.append(md("""## 1. Environnement et configuration

Le projet tourne **entièrement en local** (aucune API payante, aucune donnée envoyée à l'extérieur) :
- **Windows 11**, Python 3.12, environnement virtuel `.venv` ;
- embeddings et NLI sur **CPU** (PyTorch), LLM servis par **Ollama** sur la carte graphique (Quadro T2000, 4 Go) ;
- tous les choix (modèles, chunking, k, politique) sont centralisés dans `src/config.py`."""))

C.append(code("""# --- Imports et configuration -------------------------------------------------------------
import sys, os, platform, warnings, json
from pathlib import Path

# Le notebook est dans notebooks/ : on ajoute la racine du projet pour importer le package src
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"          # modèles déjà téléchargés : aucun accès réseau à Hugging Face
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"   # pas de barres de progression dans les sorties
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from IPython.display import Image, Markdown, display
from transformers.utils import logging as hf_logging
hf_logging.set_verbosity_error()            # masque les messages de chargement des modèles
hf_logging.disable_progress_bar()
from huggingface_hub.utils import logging as hub_logging
hub_logging.set_verbosity_error()           # masque « Could not reach the Hub » (mode hors ligne voulu)

from src import config
pd.set_option("display.width", 200); pd.set_option("display.max_colwidth", 110); pd.set_option("display.max_columns", 30)

def show_graph(name, width=900):
    \"\"\"Affiche un graphique produit par les notebooks d'expérience (results/graphs/).\"\"\"
    display(Image(filename=str(config.GRAPHS_DIR / name), width=width))

# --- Versions (reproductibilité) -------------------------------------------------------------
import torch, transformers, sentence_transformers, chromadb, requests
print("Python", platform.python_version(), "|", platform.system(), platform.release())
for mod in (torch, transformers, sentence_transformers, chromadb):
    print(f"  {mod.__name__:22s} {mod.__version__}")
try:
    print("  Ollama                ", requests.get(config.OLLAMA_URL + "/api/version", timeout=5).json()["version"])
except Exception:
    print("  Ollama : non joignable (les démonstrations du §6 seront sautées)")

# --- Choix retenus (justifiés dans les sections suivantes) ------------------------------------
pd.Series({"Chunking": config.DEFAULT_CHUNKING, "Embeddings": config.EMBEDDING_MODELS[config.DEFAULT_EMBEDDING],
           "k (passages)": config.DEFAULT_TOP_K, "LLM par défaut": config.DEFAULT_LLM,
           "LLM comparés": ", ".join(config.LLM_MODELS), "Modèle NLI": config.NLI_MODEL,
           "Politique NLI": config.DEFAULT_NLI_POLICY, "Stockage des modèles": str(config.MODELS_DIR)},
          name="configuration").to_frame()"""))

# =============================================================================
C.append(md("""## 2. Constitution du corpus (exigence A)

**Notions.**
- **Corpus** : l'ensemble fermé de documents qui constitue la *seule* connaissance autorisée du chatbot.
- **Métadonnées** : informations *sur* le texte (document, page, article, source, **date de version**). Elles
  permettent les citations et la traçabilité.
- **Versionnement** : le droit change. Chaque document porte sa date de version pour ne pas présenter un montant
  périmé comme actuel.

**Documents retenus** (sources publiques, intégrité vérifiée par empreinte SHA-256) :"""))

C.append(code("""# Le manifeste est la "fiche d'identité" de chaque document : source, type, date de version, empreinte SHA-256
from src.document_loader import load_manifest
manifest = pd.DataFrame(load_manifest())
manifest[["doc_id", "title", "doc_type", "publisher", "version_date", "notes"]]"""))

C.append(md("""**Extraction et nettoyage** (`src/document_loader.py`). Un PDF n'est pas du texte : c'est de la mise en page.
Nous lisons donc la **mise en forme** (taille de police, exposant, position) avec PyMuPDF, ce qui permet de :
- séparer les **appels de note** en exposant (sinon « Article 256 » + note « 35 » devenait « Article 25635 ») ;
- séparer les **notes de bas de page** du corps du texte (taille de police mesurée *par document*) ;
- retirer en-têtes et pieds de page répétés, recoller les lignes coupées par la mise en page justifiée.

La cellule suivante **ré-exécute l'extraction complète** et affiche les contrôles qualité automatiques."""))

C.append(code("""# Extraction des 3 PDF -> data/processed/pages.jsonl (≈ 2 s) + rapport qualité par document
from src.document_loader import build_corpus, load_jsonl
reports = build_corpus()
cols = ["pages", "caracteres_total", "articles_trouves", "articles_premier_dernier", "articles_manquants",
        "appels_de_note", "notes_extraites", "notes_sans_numero", "note_font_size", "removed_margin_lines"]
pd.DataFrame(reports).T[cols]"""))

C.append(md("""**Lecture du rapport.** Les **589 articles** du Code du travail sont retrouvés dans l'ordre, sans trou ni doublon ;
les 101 appels de note du Code et les 36 du CESE sont tous appariés à leur note. La taille de police des notes est
**mesurée** sur chaque document (12 pt pour le Code, 8 pt pour le CESE, aucune pour la fiche ACAPS) : un seuil codé
en dur aurait classé tout le texte ACAPS (12 pt) comme note de bas de page.

Exemple : l'article 256, abrogé, garde sa note — information indispensable pour ne pas citer une règle supprimée."""))

C.append(code("""# Une page extraite : texte nettoyé + notes séparées + métadonnées recopiées sur chaque page (traçabilité)
pages = load_jsonl(config.PAGES_JSONL)
p94 = next(p for p in pages if p["doc_id"] == "code_travail_2011" and p["page"] == 94)
i = p94["text"].find("Article 256")
print(p94["text"][i - 120:i + 120], "\\n")
print("Note 35 :", next(n["text"] for n in p94["footnotes"] if n["num"] == 35))
print("Champs d'un enregistrement :", list(p94.keys()))"""))

# =============================================================================
C.append(md("""## 3. Jeu d'évaluation de 60 questions (exigence G)

Construit **avant** le système, pour ne pas l'ajuster inconsciemment aux réponses qu'on observe.

| Catégorie | Nombre | Comportement attendu |
|---|---|---|
| `simple` | 30 | répondre (un passage suffit) |
| `multi_passages` | 10 | répondre en combinant plusieurs passages (parfois un calcul) |
| `sans_reponse` | 10 | **refuser** : l'information n'est pas dans le corpus (absence vérifiée par recherche) |
| `ambigue` | 10 | demander une précision ou présenter les différents cas |

Chaque source contient une **preuve** (`evidence`) : une citation **exacte** de la page. Elle garantit qu'aucune réponse
de référence n'est inventée (vérification automatique) et sert à évaluer la recherche indépendamment du découpage
(un chunk est pertinent s'il contient la preuve). Les **faits clés** (`key_facts`) servent à mesurer l'exactitude des
réponses générées."""))

C.append(code("""# Validation automatique : structure, cohérence catégorie/comportement, preuves présentes mot pour mot
# sur la page et dans l'article cités, faits clés ancrés dans la vérité terrain
from src.dataset import load_questions, validate, summary
questions = load_questions()
errors = validate(questions, pages)
print(f"{len(errors)} erreur(s) de validation")
summary(questions)"""))

C.append(code("""# Un exemple par catégorie
qdf = pd.DataFrame(questions)
ex = qdf.groupby("category").head(1)[["id", "category", "question", "expected_answer"]]
ex["sources"] = [", ".join(f"{s['doc_id']} p.{s['page']}" + (f" art.{s['article']}" if s['article'] else "")
                           for s in q["sources"]) or "—" for q in qdf.loc[ex.index].to_dict("records")]
ex"""))

C.append(md("""*Note d'honnêteté.* La question Q53 a été **corrigée** pendant le projet : sa première formulation avait en fait une
réponse partielle dans le corpus (article 271), ce que nos recherches d'absence n'avaient pas détecté. L'erreur, révélée
par un essai de génération, est documentée dans le champ `notes` de la question."""))

# =============================================================================
C.append(md("""## 4. Trois stratégies de chunking (exigence B)

**Pourquoi découper ?**
1. Un modèle d'embeddings a une **limite de séquence** (512 tokens pour E5, 128 pour MiniLM) : au-delà, le texte est
   tronqué sans avertissement.
2. Un vecteur résume tout son texte : un texte long et varié donne un vecteur « moyen », moins proche d'une question précise.
3. Le LLM reçoit les *k* meilleurs chunks : des chunks courts laissent de la place pour plusieurs sources.

**Définitions.** Un *chunk* est le morceau de texte qui sera vectorisé. Le *chevauchement* (overlap) est la partie
partagée par deux chunks voisins, pour qu'une phrase coupée reste entière d'un côté.

| Stratégie | Principe |
|---|---|
| `fixed` | fenêtres de 1 000 caractères avec 200 de recouvrement, sans regarder le texte |
| `recursive` | coupe d'abord aux retours à la ligne, puis aux phrases, puis aux mots (LangChain) |
| `structural` | **un chunk par article** du Code, précédé de son contexte (Livre > Titre > Chapitre) ; paragraphes entiers ailleurs |

**Taille choisie : 1 000 caractères**, d'après des mesures : 4,21 caractères par token E5 (≈ 240 tokens < 512) ;
un article médian fait 408 caractères et 90 % des articles en font moins de 842."""))

C.append(code("""# Découpage du corpus avec les 3 stratégies (même budget) et mesures intrinsèques (≈ 30 s)
from transformers import AutoTokenizer
from src.chunking import STRATEGIES, chunk_corpus, build_doc_texts
from src.chunk_metrics import size_stats, evidence_coverage, article_integrity, redundancy

docs = build_doc_texts(pages)
tok_e5 = AutoTokenizer.from_pretrained(config.EMBEDDING_MODELS["e5-small"], cache_dir=str(config.HF_CACHE_DIR))
chunks, rows = {}, []
for s in STRATEGIES:
    chunks[s] = chunk_corpus(pages, s)                                   # 1 000 caractères, recouvrement 200
    rows.append({"stratégie": s, **size_stats(chunks[s], tok_e5),
                 "preuves intactes (%)": evidence_coverage(chunks[s], questions)["pct_preuves_intactes"],
                 **article_integrity(chunks[s], docs["code_travail_2011"]),
                 "redondance": redundancy(chunks[s], docs)})
pd.DataFrame(rows).set_index("stratégie")[["n_chunks", "car_mediane", "tokens_mediane", "pct_tronques_128",
    "pct_tronques_512", "preuves intactes (%)", "pct_articles_coupes", "pct_chunks_multi_articles", "redondance"]]"""))

C.append(code("""# Où tombe l'article 14 (période d'essai) dans chaque stratégie ?
for s in STRATEGIES:
    c = next(c for c in chunks[s] if c["doc_id"] == "code_travail_2011" and "trois mois pour les cadres" in c["text"])
    print(f"===== {s} — pages {c['pages']} — article {c['article']}\\n{c['text'][:420]} …\\n")"""))

C.append(md("""**Interprétation.**
- À budget égal, les trois stratégies gardent **100 % des preuves intactes** ; la différence est dans la **cohérence** :
  le structurel ne coupe que 5,6 % des articles (les 33 plus longs que 1 000 caractères) et **aucun** de ses chunks ne
  mélange deux articles, contre 88 % (fixe) et 80 % (récursif). Ci-dessus, les chunks fixe et récursif contiennent la
  fin de l'article 12 et le début de l'article 13.
- **Rôle du recouvrement (vérifié)** : sans recouvrement, la taille fixe perd des preuves (89,7 % intactes) ;
  le récursif reste à 100 % car il coupe aux fins de phrase.
- **Alerte** : MiniLM ne lit que 128 tokens ; il tronque 76 à 100 % de nos chunks (vérifié à l'étape suivante)."""))

C.append(code("""# Effet de la taille et du recouvrement (calculés au notebook 03)
display(pd.read_csv(config.RESULTS_DIR / "chunking_overlap.csv"))
show_graph("chunking_comparaison.png"); show_graph("chunking_taille.png")"""))

# =============================================================================
C.append(md("""## 5. Embeddings et recherche vectorielle (exigence C)

**Embedding.** Un encodeur de type BERT découpe le texte en *tokens*, produit un vecteur par token, puis les moyenne
(*mean pooling*) en **un seul vecteur** (384 dimensions pour E5-small). Entraîné par apprentissage *contrastif*, il
rapproche une question et le passage qui y répond.

**Similarité cosinus.** cos(u, v) = u·v / (‖u‖‖v‖) : l'angle entre deux vecteurs, indépendamment de leur longueur.
Nos vecteurs sont **normalisés** (‖u‖ = 1), le cosinus devient un simple produit scalaire.

**Préfixes E5.** E5 a été entraîné avec `query:` devant les questions et `passage:` devant les documents : les oublier
dégrade la recherche.

**Base vectorielle : ChromaDB** plutôt que FAISS : FAISS ne fait que la recherche de vecteurs (et son installation a
échoué sous Windows), Chroma stocke aussi **texte et métadonnées** sur disque — indispensable pour citer
« article 152, p. 64 ». Index **HNSW** : graphe de voisinage approché, recherche rapide sans comparer à tous les vecteurs."""))

C.append(code("""# Démonstration : une question proche d'un passage par le SENS, pas par les mots
from src.embeddings import Embedder
emb = Embedder(config.DEFAULT_EMBEDDING)
question = "Combien de jours de congé quand mon bébé naît ?"
passages = ["Tout salarié a droit, à l'occasion de chaque naissance, à un congé de trois jours.",
            "La salariée en état de grossesse dispose d'un congé de maternité de quatorze semaines.",
            "Les heures supplémentaires donnent lieu à une majoration de salaire de 25 %."]
q_vec = emb.embed_query(question)                 # vecteur de 384 dimensions, normalisé
p_vec = emb.embed_passages(passages)
print("dimension :", q_vec.shape, "| norme :", round(float(np.linalg.norm(q_vec)), 3))
pd.DataFrame({"passage": passages, "similarité cosinus": (p_vec @ q_vec).round(3)})   # produit scalaire = cosinus"""))

C.append(code("""# Recherche réelle dans ChromaDB (collection structurel + E5-small, construite par python -m src.build_index)
from src import vector_store
from src.retriever import DenseRetriever
col = vector_store.get_collection(vector_store.get_client(),
                                  vector_store.collection_name(config.DEFAULT_CHUNKING, config.DEFAULT_EMBEDDING))
retriever = DenseRetriever(emb, col)
print("collection", col.name, "—", col.count(), "chunks")
pd.DataFrame([{"rang": i + 1, "score": round(h["score"], 3), "article": h["article"], "pages": h["pages"],
               "début du chunk": h["text"].split("\\n")[-1][:90]} for i, h in enumerate(retriever.search(question, 3))])"""))

C.append(md("""**Évaluation de la recherche** (notebook 04) : 3 stratégies × 4 méthodes (3 modèles d'embeddings + **BM25**,
recherche lexicale de référence), sur les 50 questions ayant des sources.
- **Recall@k** : part des preuves retrouvées dans les k premiers chunks ; **Precision@k** : part des k chunks pertinents ;
- **MRR** : moyenne de 1/rang du premier chunk pertinent (le bon passage arrive-t-il en tête ?) ;
- intervalles de confiance **bootstrap** à 95 % et tests **appariés** (mêmes questions) pour juger les écarts."""))

C.append(code("""# Résultats de la grille complète, triés par Recall@5, avec intervalles de confiance
ic = pd.read_csv(config.RESULTS_DIR / "retrieval_ic95.csv")
display(ic)
show_graph("retrieval_recall_mrr.png")
print("Ablation de l'en-tête de contexte (structurel avec vs sans) :")
pd.read_csv(config.RESULTS_DIR / "retrieval_ablation_entete.csv")"""))

C.append(md("""**Interprétation.**
- **Le modèle compte plus que le chunking** : toutes les configurations E5 font 0,76 à 0,82 de Recall@5, avec des
  intervalles qui se chevauchent ; entre stratégies de chunking, aucun écart de Recall@5 n'est significatif.
- **Écarts démontrés** : E5-small bat BM25 (+0,14 de Recall@5, p = 0,017) et écrase MiniLM (p < 0,001), dont les
  chunks sont tronqués à 128 tokens. E5-base n'apporte rien de démontré pour un encodage 3 fois plus lent.
- **Ablation** : l'en-tête de contexte n'a pas d'effet significatif avec E5, mais nuit fortement à MiniLM (il occupe
  55 de ses 128 tokens).
- **Choix retenu : structurel + E5-small** — recherche équivalente aux autres, mais des chunks qui ne mélangent jamais
  deux articles et portent leur numéro d'article (citations précises)."""))

# =============================================================================
C.append(md("""## 6. Pipeline RAG avec citations et refus (exigence D)

**Prompt engineering** (`src/prompts.py`) :
1. *Grounding* : n'utiliser **que** les sources fournies ;
2. citer chaque phrase par un **numéro** `[S1]`, `[S2]` — le programme le traduit en « Code du travail, article 152, p. 64 »
   (un numéro court est vérifiable, une référence recopiée par le modèle ne l'est pas) ;
3. une **phrase de refus fixe**, détectable automatiquement ;
4. le **type et la date** de chaque source dans le contexte (montants datés, avis CESE = recommandation).

**Paramètres de génération** : température 0 (réponses quasi reproductibles), graine fixe, fenêtre de contexte fixée
explicitement à 4 096 tokens (Ollama tronque sinon le début du prompt sans prévenir)."""))

C.append(code("""# Les consignes données au LLM (message "system")
from src.prompts import SYSTEM_PROMPT, REFUSAL_SENTENCE, build_user_prompt
print(SYSTEM_PROMPT)
# ...et le début du message "user" : sources numérotées avec leurs métadonnées, puis la question
print("\\n--- message utilisateur (extrait) ---\\n" + build_user_prompt(question, retriever.search(question, 2))[:700], "…")"""))

C.append(md("""**Démonstration en direct** avec le système final (`src/assistant.py`) : recherche → **qwen2.5:3b** → vérification
NLI → politique prudente. Le premier appel inclut le chargement des modèles en mémoire."""))

C.append(code("""# Assistant complet (recherche + LLM + vérification NLI). Nécessite Ollama démarré avec qwen2.5:3b.
from src.assistant import HRAssistant
from src.generator import OllamaGenerator

def show_result(r):
    \"\"\"Affichage lisible d'une réponse de l'assistant.\"\"\"
    print(f"QUESTION : {r['question']}\\n\\nRÉPONSE ({r['model']}) :\\n{r['answer']}\\n")
    for c in r["citations"]:
        print(f"  [{c['source']}] {c['reference']}")
    if r["verification"]:
        v = r["verification"]
        print(f"\\nVérification NLI : {v['n_soutenues']}/{v['n_claims']} phrase(s) soutenue(s), décision « {v['decision']} »"
              + (" — AVERTISSEMENT affiché à l'utilisateur" if r["nli_warning"] else ""))
        if v["decision"] != "acceptee":                    # on montre ce qui a été jugé, et pourquoi
            if r["raw_answer"] != r["answer"]:
                print(f"  Réponse BRUTE du modèle (avant vérification) :\\n  {r['raw_answer']}")
            for c in v["claims"]:
                print(f"  [{c['verdict']}] entailment={c['scores']['entailment']:.2f} "
                      f"contradiction={c['scores']['contradiction']:.2f} | {c['text'][:110]}")
    print(f"\\nTemps : recherche {r['retrieval_ms']:.0f} ms | génération {r['llm_s']:.1f} s | "
          f"vérification {r['nli_s']:.1f} s | total {r['total_s']:.1f} s\\n" + "=" * 100)

OLLAMA_OK = OllamaGenerator(config.DEFAULT_LLM).available()
if OLLAMA_OK:
    assistant = HRAssistant.from_config(with_nli=True)
    show_result(assistant.ask("Quelle est la durée du congé de maternité ?"))
else:
    print("Ollama ou", config.DEFAULT_LLM, "indisponible : démonstration sautée.")"""))

C.append(md("""**Cas instructif.** La question suivante a une réponse dans le corpus (article 274 : 3 jours pour le décès d'un
ascendant). Lors de notre exécution, qwen2.5 répond **correctement mais sans citer de source**, en ajoutant des
éléments superflus ; le NLI compare alors la phrase aux cinq sources, dont l'article 276 (« un jour » *payé* pour le
décès du père), conclut à une contradiction, et la politique prudente remplace la bonne réponse par un refus.
C'est un **refus injustifié**, conséquence de la précision limitée du NLI mesurée au §8 (0,50) : nous le montrons
tel quel plutôt que de choisir un exemple plus flatteur."""))
C.append(code("""# Cas d'échec : bonne réponse du LLM, rejetée à tort par la vérification NLI
if OLLAMA_OK:
    show_result(assistant.ask("Combien de jours d'absence pour le décès de mon père ?"))"""))

C.append(code("""# Une question dont la réponse N'EST PAS dans le corpus : le système doit refuser
if OLLAMA_OK:
    show_result(assistant.ask("Quel est le taux de cotisation à la CIMR ?"))"""))

# =============================================================================
C.append(md("""## 7. Comparaison de trois LLM open source (exigence E)

**Protocole équitable** : mêmes sources (recherche faite une fois par question), même prompt, température 0,
même quantification (Q4_K_M) ; 3 modèles × 60 questions = **180 réponses** (`python -m src.run_generation`, ≈ 1 h 20).

| Modèle | Paramètres | Mémoire | Sur la carte graphique |
|---|---|---|---|
| llama3.2:3b (Meta) | 3,2 B | 2,8 Go | 80 % |
| qwen2.5:3b (Alibaba) | 3,1 B | 2,1 Go | 100 % |
| mistral:7b (Mistral AI) | 7,2 B | 4,8 Go | 46 % (dépasse les 4 Go) |

**Mesures** (`src/generation_metrics.py`) : *accuracy globale* (bon comportement sur 60 questions), *exactitude*
(réponse contenant tous ses faits clés), refus justifiés / injustifiés, qualité des citations, respect des consignes,
temps et mémoire."""))

C.append(code("""# Tableau comparatif (calculé au notebook 06 à partir de results/generations/*.jsonl)
llm = pd.read_csv(config.RESULTS_DIR / "llm_comparison.csv").set_index("model")
display(llm[["accuracy_globale", "exactitude", "refus_justifies", "refus_injustifies", "reponses_citees",
             "rappel_citations", "respect_consignes", "temps_median_s", "tokens_par_s", "memoire_modele_mo"]].T)
display(pd.read_csv(config.RESULTS_DIR / "llm_ic95.csv"))
show_graph("llm_qualite.png"); show_graph("llm_cout.png")"""))

C.append(code("""# Les 3 réponses à une question piège (télétravail : absent du corpus)
from src.run_generation import output_path
for m in config.LLM_MODELS:
    r = next(x for x in load_jsonl(output_path(m)) if x["id"] == "Q16")
    print(f"--- {m} [{r['refusal_type']}]\\n{r['answer'][:400]}\\n")"""))

C.append(md("""**Interprétation.**
- **Aucun modèle n'est globalement meilleur de façon démontrée** (accuracy 0,57 à 0,63, p ≥ 0,3).
- **Le respect des consignes les sépare** : mistral (0,82) et qwen2.5 (0,70) contre llama3.2 (0,52), p < 0,05.
- Trois profils : **llama3.2** bavard (répond à 6 questions sur 10 sans réponse, invente « les articles 352 et 372 »
  ci-dessus) ; **qwen2.5** prudent et rapide (80 % de refus justifiés, mais 14 % de refus injustifiés) ;
  **mistral** cite presque toujours ses sources mais est 4 fois plus lent (il ne tient pas dans 4 Go de mémoire graphique).
- La mesure d'exactitude est **conservatrice** : un audit manuel (première exécution) de 9 réponses jugées inexactes a
  trouvé 7 vraies erreurs et 2 sévérités de la mesure ; les faits clés n'ont pas été modifiés après coup pour éviter tout biais.
- **Reproductibilité** : une seconde exécution complète (température 0, graine 42) a redonné exactement les mêmes réponses
  pour qwen2.5 (100 % GPU), mais des réponses un peu différentes pour llama3.2 et mistral (en partie calculés sur CPU)."""))

# =============================================================================
C.append(md("""## 8. Détection des hallucinations par NLI (exigence F)

**NLI (Natural Language Inference)** : étant donné une *prémisse* (la source) et une *hypothèse* (une phrase de la
réponse), le modèle prédit :
- **entailment** — la prémisse implique l'hypothèse (phrase **soutenue**) ;
- **contradiction** — la prémisse la contredit (phrase **contredite**) ;
- **neutral** — ni l'un ni l'autre (phrase **non justifiée**).

Le modèle NLI ne dit pas si une phrase est *vraie* : il dit si elle **découle du passage donné**.
Modèle : mDeBERTa-v3-base entraîné sur XNLI/MNLI multilingue (27 langues dont le français).

**Méthode** (`src/hallucination_detector.py`) : découpage de la réponse en affirmations → NLI contre les sources
citées (ou toutes si aucune) → verdict par phrase → décision : *acceptée*, *corrigée* ou *refusée*.

*Leçon technique* : chargé par défaut en **float16**, le modèle était 17 fois plus lent sur CPU (10,9 s contre 0,65 s
par paire) ; il est chargé en float32."""))

C.append(code("""# Démonstration : les trois classes NLI sur une même prémisse
from src.hallucination_detector import NLIVerifier
verifier = assistant.verifier if OLLAMA_OK else NLIVerifier()        # réutilise le modèle déjà chargé
premise = "Tout salarié a droit, à l'occasion de chaque naissance, à un congé de trois jours."
hyps = ["Le salarié a droit à trois jours de congé pour une naissance.",
        "Le salarié a droit à dix jours de congé pour une naissance.",
        "Le congé de naissance est payé par la CNSS."]
res = verifier.predict([(premise, h) for h in hyps])
pd.DataFrame([{"hypothèse": h, **{k: round(v, 3) for k, v in r.items()}, "verdict": max(r, key=r.get)}
              for h, r in zip(hyps, res)])"""))

C.append(md("""La troisième phrase est jugée *neutral* : la prémisse ne parle pas du payeur (c'est l'article 270 qui le dit).
Le NLI juge par rapport au **seul passage fourni**.

**Vérification des 180 réponses** (`python -m src.run_verification`, environ 22 minutes sur CPU, 441 affirmations) et **évaluation du
détecteur lui-même** par annotation manuelle d'un échantillon stratifié de 32 affirmations
(`data/evaluation/claims_annotation.csv`)."""))

C.append(code("""# Fidélité (faithfulness) de chaque LLM selon le NLI
fid = pd.read_csv(config.RESULTS_DIR / "hallucination_fidelite.csv").set_index("model")
display(fid[["affirmations", "soutenues", "non_justifiees", "contredites", "faithfulness (affirmations)",
             "réponses avec hallucination"]])
show_graph("hallucination_verdicts.png")

# Fiabilité du détecteur : verdict NLI vs annotation manuelle
ann = pd.read_csv(config.EVAL_DIR / "claims_annotation.csv")
y_true, y_pred = ann.gold.eq("non_soutenue"), ann.verdict.ne("soutenue")
tp, fp, fn = (y_true & y_pred).sum(), (~y_true & y_pred).sum(), (y_true & ~y_pred).sum()
print(f"Annotation de {len(ann)} affirmations : précision du signalement = {tp / (tp + fp):.2f}, "
      f"rappel = {tp / (tp + fn):.2f}")
display(pd.crosstab(ann.verdict, ann.gold, margins=True))

# Effet des politiques d'utilisation du verdict sur l'accuracy
pd.read_csv(config.RESULTS_DIR / "hallucination_politiques.csv", header=[0, 1], index_col=0).T"""))

C.append(md("""**Interprétation.**
- Fidélité selon le NLI : qwen2.5 0,81, mistral 0,74, llama3.2 0,63 (cohérent avec leurs profils, écarts non
  significatifs au seuil de 5 %).
- **Le détecteur est utile mais imparfait** : il signale 10 des 13 réponses données à des questions sans réponse, mais
  sa précision n'est que de 0,50 (rappel 0,77). Il se trompe sur les **négations** (« ne peut pas vous licencier » lu
  comme une contradiction), les raisonnements et calculs, et il a accepté « Oui, le télétravail est encadré par le Code »
  (faux).
- **Corriger automatiquement n'aide pas** : l'accuracy baisse pour les trois modèles (llama3.2 : 0,58 → 0,47 ; tendance
  non significative, p = 0,06 à 0,09), car on retire aussi des phrases correctes. La **politique prudente** — refus seulement si rien n'est soutenu, sinon avertissement — est neutre sur
  l'accuracy et ajoute 10 à 30 points de refus justifiés (llama3.2, mistral) : c'est celle de l'application.
- **Limites du NLI** : entraîné sur des textes généraux (souvent traduits), pas sur du droit ; juge une phrase contre
  **un** passage ; prémisses tronquées à 512 tokens."""))

# =============================================================================
C.append(md("""## 9. Évaluation finale du système complet (exigence H)

Système déployé : structurel + E5-small (k = 5) → LLM → NLI → politique prudente, évalué sur les 60 questions
(notebook 08). Toutes les métriques demandées : **accuracy**, **recall / precision** de la recherche, **faithfulness**,
**taux de refus justifiés**, **taux de réponses hallucinées**, **temps de réponse**, **qualité des citations**."""))

C.append(code("""# Récupération (commune aux trois LLM)
display(pd.read_csv(config.RESULTS_DIR / "final_retrieval.csv").set_index("mesure"))
# Système complet par LLM
pd.read_csv(config.RESULTS_DIR / "final_table.csv", index_col=0)"""))

C.append(code("""# Par catégorie de question, et questions ratées par les trois LLM
display(pd.read_csv(config.RESULTS_DIR / "final_par_categorie.csv").set_index("category"))
hard = pd.read_csv(config.RESULTS_DIR / "final_questions_difficiles.csv")
print(f"{len(hard)} questions ratées par les 3 LLM — recherche incomplète pour "
      f"{int((hard['recall@5 recherche'] < 1).sum())} d'entre elles")
display(hard)
show_graph("final_tableau_de_bord.png"); show_graph("final_temps.png")"""))

C.append(md("""**Interprétation.**
- **Recherche** : Recall@5 = 0,76, MRR = 0,69, environ 20 ms par requête. C'est le **premier goulot** : 10 des 18 questions
  ratées par les trois LLM ont une recherche incomplète ; 5 autres avaient toutes leurs preuves mais exigeaient un
  **raisonnement** ou de couvrir plusieurs cas ; une (Q33) a été bien répondue puis **refusée à tort par le NLI** ;
  les 2 dernières sont des questions sans réponse mal refusées.
- **Système complet** : accuracy de 0,53 à 0,62 selon le LLM, sans écart significatif ; **qwen2.5:3b** est retenu par
  défaut pour sa prudence (80 % de refus justifiés, faithfulness 0,87) et sa rapidité (12 s médian).
- **Points faibles** : questions ambiguës (10 à 30 %) et multi-passages (20 à 40 %), contre 67 à 77 % pour les simples.
- **Temps** : la génération représente 82 à 97 % du temps total (médianes) ; la recherche est négligeable."""))

# =============================================================================
C.append(md("""## 10. Conclusion, limites et reproductibilité

**Ce que le projet montre.**
1. Un RAG entièrement local, sur une machine modeste, répond correctement à la majorité des questions simples, cite
   ses sources avec article, page et date de version, et refuse dans 70 à 80 % des cas où l'information est absente.
2. Les choix doivent être **mesurés, pas supposés** : le modèle d'embeddings pèse plus que le chunking ; un LLM 7B
   n'est pas significativement meilleur que deux 3B ; corriger automatiquement par NLI n'améliore pas les réponses.
3. Toute mesure automatique doit être **elle-même vérifiée** (audit de l'exactitude, annotation du NLI).

**Limites.**
- 60 questions et **un seul annotateur** pour la vérité terrain : intervalles de confiance larges (± 0,13).
- Corpus dominé par le **Code du travail consolidé en 2011** : montants et taux récents absents (SMIG 2026…).
- Détecteur NLI imparfait (précision 0,50) ; LLM 3B faibles en raisonnement et en calcul.
- Génération non parfaitement reproductible pour les modèles partiellement exécutés sur CPU.

**Perspectives.** Recherche hybride BM25 + E5 et *reranker* (le premier goulot) ; mise à jour du corpus (lois
récentes, décrets SMIG) ; NLI spécialisé ou vérification par un LLM plus grand ; outil de calcul pour les questions
d'ancienneté ; annotation par plusieurs personnes avec mesure d'accord (kappa de Cohen).

**Reproduire les résultats** (PowerShell, depuis la racine du projet) :
```
python -m src.document_loader      # PDF -> pages nettoyées
python -m src.dataset              # validation du jeu de 60 questions
python -m src.chunking             # 3 stratégies de chunking
python -m src.build_index          # embeddings (cache reprenable) + collections ChromaDB
python -m src.run_generation       # 3 LLM × 60 questions (≈ 1 h 20)
python -m src.run_verification     # NLI sur les 180 réponses (≈ 9 min)
jupyter nbconvert --execute notebooks/0*.ipynb     # notebooks d'expérience 03 à 08
python -m pytest -q                # tests automatiques
python -m streamlit run app/streamlit_app.py       # application
```
Notebooks détaillés : `03_chunking_comparison`, `04_retrieval_comparison`, `06_llm_comparison`,
`07_hallucination_detection`, `08_evaluation_finale`. Synthèse générée : `results/RESULTATS.md`.

---
*CHLIBAKH Othmane & Sara NABIL — HR RAG Assistant*"""))

nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["authors"] = [{"name": "CHLIBAKH Othmane"}, {"name": "Sara NABIL"}]
nb.metadata["title"] = "HR RAG Assistant"
out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\notebooks\HR_RAG_Assistant_CHLIBAKH_NABIL.ipynb")
nbf.write(nb, out)
print("écrit :", out)
