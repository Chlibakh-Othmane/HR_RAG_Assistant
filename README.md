# HR RAG Assistant

Assistant conversationnel RH (contexte marocain) fondé sur la *Retrieval-Augmented Generation* :
il répond uniquement à partir d'un corpus documentaire, cite ses sources (document, page),
refuse quand l'information est absente et vérifie ses réponses par NLI.

> Projet académique — module NLP, cycle ingénieur IA & Data Science.
> Ce README sera complété au fil du projet.

## Structure

```
HR_RAG_Assistant/
├── data/
│   ├── raw_documents/     # documents sources originaux (PDF, DOCX)
│   ├── processed/         # texte extrait, nettoyé, chunks
│   └── corpus_manifest.csv
├── src/                   # modules Python du pipeline
│   └── config.py          # chemins et paramètres centralisés
├── notebooks/             # expérimentations reproductibles
├── app/                   # interface Streamlit
├── results/graphs/        # métriques et graphiques
├── tests/                 # tests unitaires (pytest)
└── vector_db/             # index ChromaDB (régénérable, non versionné)
```

## Environnement

- Windows, Python 3.12, environnement virtuel `.venv`
- Base vectorielle : ChromaDB
- LLM locaux via Ollama

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Notebook de rendu

`notebooks/HR_RAG_Assistant_CHLIBAKH_NABIL.ipynb` — notebook exécuté présentant tout le projet (exigences A à H),
commenté et expliqué. Les notebooks `03` à `08` détaillent chaque expérience.

## Lancer l'assistant

Prérequis : Ollama démarré avec `qwen2.5:3b` (modèle par défaut), et l'index construit (`python -m src.build_index`).

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Puis ouvrir http://localhost:8501. En ligne de commande : `python -m src.assistant "ma question"`.

## Avancement

- [x] Audit de l'environnement
- [x] Structure du projet
- [x] Corpus documentaire (3 documents, 251 pages)
- [x] Modèles téléchargés et testés (stockés sur D:\HR_RAG_models)
- [x] Dataset d'évaluation (60 questions, statut brouillon : relecture humaine à faire)
- [x] Comparaison de 3 stratégies de chunking (notebooks/03, results/chunking_*.csv)
- [x] Embeddings et recherche vectorielle (ChromaDB ; notebooks/04 ; `python -m src.build_index`)
- [x] Génération avec citations et refus (`python -m src.rag_pipeline "ma question"`)
- [x] Comparaison de 3 LLM (notebooks/06, `python -m src.run_generation`)
- [x] Détection des hallucinations (NLI ; notebooks/07, `python -m src.run_verification`)
- [x] Évaluation complète (notebooks/08, results/RESULTATS.md)
- [x] Interface Streamlit (app/streamlit_app.py ; logique testée dans src/assistant.py)
