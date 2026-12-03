"""
Configuration centrale du projet.

Pourquoi un fichier de configuration unique ?
- Tous les chemins et paramètres sont définis à UN seul endroit.
- Les notebooks et les modules importent ces valeurs au lieu de les recopier,
  ce qui évite les incohérences (ex. : un notebook qui lit un autre dossier que le module).
- Pour une expérience (ex. : changer la taille des chunks), on modifie une seule ligne.

Les paramètres propres à chaque étape (chunking, embeddings, LLM, NLI)
seront ajoutés au fur et à mesure, lorsque nous les aurons choisis et justifiés.
"""

import os
from pathlib import Path

# Racine du projet : le dossier parent de src/.
# On utilise Path(__file__) pour que les chemins fonctionnent quel que soit
# le dossier depuis lequel on lance Python (terminal, notebook, Streamlit).
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# --- Données ---
DATA_DIR = PROJECT_ROOT / "data"
RAW_DOCS_DIR = DATA_DIR / "raw_documents"      # documents sources, jamais modifiés
PROCESSED_DIR = DATA_DIR / "processed"         # texte extrait et nettoyé, chunks
CORPUS_MANIFEST = DATA_DIR / "corpus_manifest.csv"  # fiche d'identité de chaque document

PAGES_JSONL = PROCESSED_DIR / "pages.jsonl"    # sortie de document_loader

# --- Jeu d'évaluation ---
EVAL_DIR = DATA_DIR / "evaluation"
EVAL_DATASET = EVAL_DIR / "questions.jsonl"    # questions rédigées par Claude (IDs Q01, Q02...)
EVAL_DATASET_STUDENT = EVAL_DIR / "questions_etudiant.jsonl"  # questions rédigées par l'étudiant (E01...)
EVAL_FILES = [EVAL_DATASET, EVAL_DATASET_STUDENT]

# --- Résultats et index ---
VECTOR_DB_DIR = PROJECT_ROOT / "vector_db"     # base ChromaDB persistante
RESULTS_DIR = PROJECT_ROOT / "results"
GRAPHS_DIR = RESULTS_DIR / "graphs"

# --- Modèles (stockés HORS du projet, sur D: : C: était plein à 98 %) ---
# Modifiable sans toucher au code via la variable d'environnement HR_RAG_MODELS_DIR.
MODELS_DIR = Path(os.environ.get("HR_RAG_MODELS_DIR", r"D:\HR_RAG_models"))
HF_CACHE_DIR = MODELS_DIR / "huggingface"      # embeddings + NLI (Hugging Face)
# Les LLM sont gérés par Ollama, dont le stockage est fixé par la variable
# d'environnement utilisateur OLLAMA_MODELS = D:\HR_RAG_models\ollama.

# Modèles d'embeddings comparés (tous multilingues, compatibles avec le français)
EMBEDDING_MODELS = {
    "e5-small": "intfloat/multilingual-e5-small",                           # 118 M param., 384 dim.
    "e5-base": "intfloat/multilingual-e5-base",                             # 278 M param., 768 dim.
    "minilm-l12": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",  # 118 M param., 384 dim.
}

# Configuration retenue pour le pipeline RAG (décision du 30/11/2026, notebook 04) :
# - structurel : recherche statistiquement équivalente aux autres stratégies, mais aucun chunk
#   ne mélange deux articles et chaque chunk porte son numéro d'article (citations précises) ;
# - E5-small : aucun gain démontré d'E5-base (p = 0,53) pour un encodage 3 fois plus lent.
DEFAULT_CHUNKING = "structural"
DEFAULT_EMBEDDING = "e5-small"
DEFAULT_TOP_K = 5

# Modèle NLI (entailment / neutral / contradiction), entraîné sur des données multilingues
NLI_MODEL = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"

# LLM génératifs servis localement par Ollama (quantifiés Q4)
OLLAMA_URL = "http://localhost:11434"
LLM_MODELS = ["llama3.2:3b", "qwen2.5:3b", "mistral:7b"]
# Modèle par défaut de l'application (décision du 01/12/2026, notebook 08) : le plus prudent
# (80 % de refus justifiés, faithfulness 0,87) et le plus rapide (12 s médian, 100 % GPU).
# Accuracy non significativement différente des deux autres.
DEFAULT_LLM = "qwen2.5:3b"
# Politique d'utilisation du NLI (notebook 07) : refus si rien n'est soutenu, sinon avertissement.
DEFAULT_NLI_POLICY = "prudente"

# Graine aléatoire commune : rend les expériences reproductibles.
RANDOM_SEED = 42
