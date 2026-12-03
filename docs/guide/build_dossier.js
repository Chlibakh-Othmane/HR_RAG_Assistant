// Dossier « fichiers, prétraitement, notions, code et interface » — HR RAG Assistant — CHLIBAKH Othmane & Sara NABIL
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, WidthType, BorderStyle, ShadingType, LevelFormat, Footer, PageNumber, PageBreak,
  VerticalAlign, TableLayoutType,
} = require("docx");

const ROOT = "C:/Users/User/Documents/HR_RAG_Assistant";
const OUT = path.join(ROOT, "docs/guide/Dossier_fichiers_code_interface_CHLIBAKH_NABIL.docx");
const GREEN = "1E7B34", GREY = "555555", LIGHT = "EAF4EC", NOTE = "FFF6E0", CODEBG = "F2F2F2";
const FONT = "Calibri", BODY = 22, SMALL = 18;

function runs(text, opts = {}) {
  const out = []; const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g; let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...opts }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...opts }));
    else if (t.startsWith("`")) out.push(new TextRun({ text: t.slice(1, -1), font: "Consolas", ...opts, size: (opts.size || BODY) - 2, color: "8B1A1A" }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...opts }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...opts }));
  return out;
}
const P = (t, o = {}) => new Paragraph({ children: runs(t, o.run || {}), alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { after: o.after ?? 100, before: o.before ?? 0, line: 264 }, keepNext: o.keepNext });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const B = (t) => new Paragraph({ numbering: { reference: "puces", level: 0 }, children: runs(t),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 50, line: 252 } });
const N = (t, ref = "num") => new Paragraph({ numbering: { reference: ref, level: 0 }, children: runs(t),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 60, line: 252 } });
const W = 9638;
const border = { style: BorderStyle.SINGLE, size: 4, color: "BBBBBB" };
const borders = { top: border, bottom: border, left: border, right: border };

function box(lines, fill = LIGHT, title = null) {
  const children = [];
  if (title) children.push(new Paragraph({ children: [new TextRun({ text: title, bold: true, color: GREEN })], spacing: { after: 60 } }));
  for (const l of lines) children.push(new Paragraph({ children: runs(l), spacing: { after: 50, line: 252 }, alignment: AlignmentType.LEFT }));
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ cantSplit: true, children: [
    new TableCell({ width: { size: W, type: WidthType.DXA }, borders: { top: border, bottom: border, left: { style: BorderStyle.SINGLE, size: 18, color: GREEN }, right: border },
      shading: { fill, type: ShadingType.CLEAR, color: "auto" }, margins: { top: 100, bottom: 100, left: 160, right: 160 }, children })] })] }),
    new Paragraph({ spacing: { after: 80 }, children: [] })];
}
function code(lines) {
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ cantSplit: true, children: [
    new TableCell({ width: { size: W, type: WidthType.DXA }, borders, shading: { fill: CODEBG, type: ShadingType.CLEAR, color: "auto" },
      margins: { top: 80, bottom: 80, left: 140, right: 140 },
      children: lines.map((l) => new Paragraph({ children: [new TextRun({ text: l, font: "Consolas", size: 17 })] })) })] })] }),
    new Paragraph({ spacing: { after: 80 }, children: [] })];
}
function table(header, rows, widths, opts = {}) {
  const tot = widths.reduce((a, b) => a + b, 0);
  const w = widths.map((x) => Math.round((x / tot) * W)); w[w.length - 1] += W - w.reduce((a, b) => a + b, 0);
  const cell = (txt, i, head) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: head ? { fill: GREEN, type: ShadingType.CLEAR, color: "auto" } : (opts.shadeFirst && i === 0 ? { fill: LIGHT, type: ShadingType.CLEAR, color: "auto" } : undefined),
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: String(txt).split("\n").map((part) => new Paragraph({ keepLines: true,
      alignment: AlignmentType.LEFT, children: runs(part, { size: SMALL, bold: head, color: head ? "FFFFFF" : undefined }) })),
  });
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: w, layout: TableLayoutType.FIXED,
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, i, true)) }),
           ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false)) }))] }),
    new Paragraph({ spacing: { after: 100, line: 40, lineRule: "exact" }, children: [] })];
}
const img = (file, widthPx) => { const d = fs.readFileSync(file);
  return new ImageRun({ type: "png", data: d, transformation: { width: widthPx, height: Math.round(widthPx * d.readUInt32BE(20) / d.readUInt32BE(16)) } }); };
const QA = (q, a) => [new Paragraph({ children: runs("Q : " + q, { bold: true, color: GREEN }), spacing: { before: 80, after: 30 }, keepNext: true }),
                      new Paragraph({ children: runs(a), alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 252 } })];
const PY = ".\\.venv\\Scripts\\python.exe";

// =================================================================================================
const C = [];
// ----- Page de garde
C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 300, after: 600 },
  children: [img(path.join(ROOT, "docs/article/assets/logo_emsi_rogne.png"), 400)] }));
C.push(P("DOSSIER DE PRÉPARATION À LA SOUTENANCE (2)", { align: AlignmentType.CENTER, run: { size: 24, bold: true, color: GREY }, after: 400 }));
C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: "HR RAG Assistant", size: 52, bold: true, color: GREEN, font: FONT })] }));
C.push(P("Fichiers du projet, prétraitement des données, notions (cours et années précédentes), justification du code, exécution et utilisation de l'interface", { align: AlignmentType.CENTER, run: { size: 26 }, after: 900 }));
C.push(P("**CHLIBAKH Othmane**   ·   **Sara NABIL**", { align: AlignmentType.CENTER, run: { size: 28 }, after: 120 }));
C.push(P("Classe 5IADS-7 — Module Traitement Automatique du Langage Naturel (Pr. Idriss BARBARA)", { align: AlignmentType.CENTER, run: { size: 22, color: GREY }, after: 1400 }));
C.push(P("Complément du « Guide de révision et de soutenance ». Ce dossier répond aux questions que le professeur pose sur le code : où se trouve chaque chose, pourquoi elle existe, à quoi elle sert, et comment la montrer.", { align: AlignmentType.CENTER, run: { size: 20, italics: true, color: GREY } }));

// ----- Sommaire
C.push(H1("Sommaire"));
C.push(...table(["Partie", "Contenu", "Quand la relire"], [
  ["1", "Carte des fichiers : chaque chemin et ce qu'il contient", "Pour savoir quoi ouvrir quand le professeur demande « montrez-moi… »"],
  ["2", "Le prétraitement des données, étape par étape", "Question très probable : « quelles sont vos étapes de prétraitement ? »"],
  ["3", "Rappels des années précédentes (algèbre, statistiques, ML, deep learning, systèmes)", "Pour les questions « de base » posées pour vérifier les fondamentaux"],
  ["4", "Les notions du cours TALN utilisées dans le projet", "Pour relier chaque choix au cours"],
  ["5", "Le code expliqué : « pourquoi cette partie ? à quoi sert-elle ? »", "Pour répondre sur n'importe quel fichier de `src/`"],
  ["6", "Lancer l'interface", "Avant la démonstration"],
  ["7", "L'interface élément par élément (capture annotée)", "Avant la démonstration"],
  ["8", "Scénario de démonstration et questions du jury sur l'interface", "Le jour J"],
], [0.7, 5, 4]));
C.push(...box([
  "1. Le professeur pose surtout des questions **« pourquoi »** : réponds toujours « parce que… » suivi d'une **mesure** ou d'une **contrainte** (machine, langue, citations).",
  "2. Si tu ne sais pas, ouvre le fichier : chaque module de `src/` commence par un commentaire qui explique son rôle et ses choix.",
  "3. Ne jamais inventer un chiffre : tous sont dans `results/RESULTATS.md`.",
], NOTE, "Trois règles d'or"));

// =================================================================================================
// 1. CARTE DES FICHIERS
// =================================================================================================
C.push(H1("1. Carte des fichiers du projet"));
C.push(P("Racine : `C:\\Users\\User\\Documents\\HR_RAG_Assistant`. Les chemins ci-dessous sont relatifs à cette racine. La colonne « À montrer ? » indique les fichiers utiles en soutenance (★ = à ouvrir absolument)."));
C.push(...code([
  "HR_RAG_Assistant/",
  "├── src/            le code du pipeline (modules Python)",
  "├── app/            l'interface web Streamlit",
  "├── data/           corpus brut, texte extrait, chunks, jeu d'évaluation",
  "├── vector_db/      base vectorielle ChromaDB + cache des embeddings (régénérable)",
  "├── notebooks/      expériences exécutées + notebook de rendu",
  "├── results/        métriques (CSV), réponses des LLM, graphiques, synthèse",
  "├── docs/           article, guide de révision, ce dossier",
  "├── tests/          78 tests automatiques (pytest)",
  "└── README.md, requirements.txt, pytest.ini, .gitignore, .claude/launch.json",
  "Hors projet : D:\\HR_RAG_models\\ (modèles Hugging Face et Ollama)",
]));

C.push(H2("1.1 Racine"));
C.push(...table(["Chemin", "Contenu", "À montrer ?"], [
  ["`README.md`", "Présentation du projet, structure, commande de lancement, état d'avancement", "★ en ouverture"],
  ["`requirements.txt`", "Les 212 paquets Python et leurs versions exactes (reproductibilité)", "Si on demande les bibliothèques"],
  ["`pytest.ini`", "Configuration des tests (dossier `tests/`)", "Non"],
  ["`.gitignore`", "Ce que Git ignore : `.venv/`, caches, index vectoriel (régénérable)", "Non"],
  ["`.claude/launch.json`", "Configuration de lancement du serveur Streamlit (port 8501)", "Non"],
  ["`.venv/`", "Environnement virtuel Python 3.12 (non versionné, se recrée avec `requirements.txt`)", "Non"],
], [2.6, 5.4, 1.8]));

C.push(H2("1.2 Code du pipeline : src/"));
C.push(P("Chaque module correspond à une étape du pipeline, dans cet ordre :"));
C.push(...table(["Chemin", "Contenu", "À montrer ?"], [
  ["`src/__init__.py`", "Fait de `src` un paquet Python (permet `python -m src.xxx`)", "Non"],
  ["`src/config.py`", "Tous les chemins et paramètres en un seul endroit : dossier des modèles (D:), modèles d'embeddings, chunking retenu (structural), k = 5, modèle NLI, URL d'Ollama, 3 LLM, LLM par défaut (qwen2.5:3b), politique prudente, graine 42", "★ les choix finaux"],
  ["`src/document_loader.py`", "**Prétraitement** : lecture des PDF (PyMuPDF), vérification SHA-256, suppression des en-têtes/pieds répétés et des numéros de page, séparation des notes de bas de page, normalisation Unicode, recollage des lignes, détection du sommaire → `data/processed/pages.jsonl`", "★ prétraitement"],
  ["`src/corpus_search.py`", "Outil de recherche exacte dans le corpus (`--article 14` affiche un article) ; sert à écrire et vérifier les questions", "Si on demande comment le jeu a été construit"],
  ["`src/dataset.py`", "Chargement et **validation** des 60 questions : catégories, champs obligatoires, preuve présente mot pour mot à la page et à l'article indiqués", "Oui"],
  ["`src/chunking.py`", "Les **3 stratégies de découpage** (fixe, récursive, structurelle) + l'ablation sans en-tête ; chaque chunk garde ses pages et son article", "★ chunking"],
  ["`src/chunk_metrics.py`", "Mesures sur les chunks : tailles en tokens, articles coupés, chunks multi-articles, preuves intactes, redondance", "Non (résultats au notebook 03)"],
  ["`src/embeddings.py`", "Classe `Embedder` : charge E5-small / E5-base / MiniLM, ajoute les préfixes `query:` / `passage:`, normalise les vecteurs", "★ embeddings"],
  ["`src/vector_store.py`", "ChromaDB : une collection par couple (stratégie, modèle), distance cosinus, index HNSW, métadonnées (pages, article, date)", "Oui"],
  ["`src/build_index.py`", "Calcule tous les embeddings avec un **cache reprenable** (empreinte des chunks) et remplit ChromaDB", "Si on demande le temps de calcul"],
  ["`src/retriever.py`", "`DenseRetriever` (sémantique, ChromaDB) et `BM25Retriever` (lexical, baseline) ; tokeniseur français pour BM25", "★ recherche"],
  ["`src/evaluation.py`", "Métriques de recherche (Recall@k, Precision@k, MRR, Hit@1), intervalles bootstrap, test bootstrap apparié", "Oui"],
  ["`src/prompts.py`", "Le **prompt** : consignes système (7 règles), phrase de refus fixe, sources numérotées [S1]…[S5] avec type et date", "★ prompt engineering"],
  ["`src/generator.py`", "Appel d'un LLM local via l'API d'Ollama : température 0, graine 42, contexte 4 096 tokens, 400 tokens max", "Oui"],
  ["`src/rag_pipeline.py`", "Assemble recherche + prompt + LLM ; détecte le refus (refus / refus partiel / réponse) ; extrait et vérifie les citations ; traduit [S1] en référence lisible", "★ pipeline"],
  ["`src/generation_metrics.py`", "Métriques de réponse : faits clés, exactitude, refus justifiés/injustifiés, précision et rappel des citations, respect des consignes", "Oui"],
  ["`src/run_generation.py`", "Fait répondre les 3 LLM aux 60 questions (mêmes passages pour tous), reprenable, mesure temps et mémoire → `results/generations/`", "Non"],
  ["`src/hallucination_detector.py`", "**Détection des hallucinations** : découpe la réponse en affirmations, NLI (mDeBERTa) contre les sources, verdicts, 3 politiques (aucune / prudente / stricte)", "★ NLI"],
  ["`src/run_verification.py`", "Applique le NLI aux 180 réponses → `results/verification/`", "Non"],
  ["`src/assistant.py`", "Classe `HRAssistant` : l'assistant complet utilisé par l'interface (recherche → LLM → NLI → politique) ; utilisable en ligne de commande", "★ cœur de l'application"],
], [2.6, 5.4, 1.8]));

C.push(H2("1.3 Interface : app/"));
C.push(...table(["Chemin", "Contenu", "À montrer ?"], [
  ["`app/streamlit_app.py`", "Interface web : barre latérale (réglages, corpus), exemples, zone de question, affichage de la réponse, des sources, des temps, de la vérification NLI et des passages. Ne contient **que l'affichage** : la logique est dans `src/assistant.py`", "★ pendant la démo"],
  ["`app/.gitkeep`", "Fichier vide qui fait exister le dossier dans Git (idem dans les autres dossiers)", "Non"],
], [2.6, 5.4, 1.8]));

C.push(H2("1.4 Données : data/"));
C.push(...table(["Chemin", "Contenu", "À montrer ?"], [
  ["`data/corpus_manifest.csv`", "Fiche d'identité des 3 documents : titre, type (officiel / institutionnel / avis), éditeur, URL officielle, date de version, date de téléchargement, empreinte SHA-256, remarques", "★ traçabilité"],
  ["`data/raw_documents/code_du_travail_loi_65-99_consolide_2011.pdf`", "Code du travail marocain, version consolidée au 26/10/2011 (portail Adala, 201 pages, 589 articles)", "Oui"],
  ["`data/raw_documents/acaps_fiche_synthetique_cnss_2025.pdf`", "Fiche ACAPS sur le régime CNSS (3 pages)", "Non"],
  ["`data/raw_documents/cese_avis_indemnite_perte_emploi_2021.pdf`", "Avis du CESE sur l'indemnité pour perte d'emploi (2021, 47 pages) : contient des **recommandations**", "Non"],
  ["`data/processed/pages.jsonl`", "Sortie du prétraitement : **une ligne JSON par page** (251) avec texte nettoyé, notes de bas de page, appels de notes, page imprimée, drapeau sommaire, métadonnées", "★ résultat du prétraitement"],
  ["`data/processed/chunks_fixed.jsonl`", "482 chunks de la stratégie taille fixe", "Non"],
  ["`data/processed/chunks_recursive.jsonl`", "491 chunks de la stratégie récursive", "Non"],
  ["`data/processed/chunks_structural.jsonl`", "745 chunks structurels (**retenus**) : un par article avec son en-tête Livre > Titre > Chapitre", "★ un chunk exemple"],
  ["`data/processed/chunks_structural_nohead.jsonl`", "745 chunks structurels **sans** en-tête (ablation)", "Non"],
  ["`data/evaluation/questions.jsonl`", "Le **jeu d'évaluation** : 60 questions (30 simples, 10 multi-passages, 10 sans réponse, 10 ambiguës), réponse attendue, sources avec preuve mot pour mot, faits clés", "★ vérité terrain"],
  ["`data/evaluation/questions_etudiant.jsonl`", "Fichier prévu pour des questions rédigées par les étudiants (vide)", "Non"],
  ["`data/evaluation/GUIDE_REDACTION.md`", "Règles de rédaction des questions (format, preuves, faits clés, pièges)", "Si on demande la méthode"],
  ["`data/evaluation/claims_annotation.csv`", "32 affirmations annotées à la main (correcte / non soutenue) pour mesurer la précision et le rappel du détecteur NLI", "Oui (évaluation du NLI)"],
], [3.6, 4.6, 1.6]));

C.push(H2("1.5 Index : vector_db/"));
C.push(...table(["Chemin", "Contenu", "À montrer ?"], [
  ["`vector_db/chroma.sqlite3` et sous-dossiers", "Base ChromaDB : vecteurs, textes et métadonnées des chunks ; une collection par couple stratégie × modèle (ex. `structural__e5-small`)", "Non (binaire)"],
  ["`vector_db/embeddings_cache/`", "Embeddings déjà calculés (`.npy`) et leur empreinte : relancer `build_index` ne recalcule que ce qui a changé", "Non"],
], [3, 5.2, 1.6]));

C.push(H2("1.6 Notebooks : notebooks/"));
C.push(...table(["Chemin", "Contenu", "À montrer ?"], [
  ["`notebooks/HR_RAG_Assistant_CHLIBAKH_NABIL.ipynb`", "**Notebook de rendu** exécuté (46 cellules) : tout le projet, exigences A à H, avec démonstrations réelles", "★ livrable"],
  ["`notebooks/03_chunking_comparison.ipynb`", "Comparaison des 3 stratégies de découpage (mesures intrinsèques, tailles, tokens, recouvrement)", "Oui"],
  ["`notebooks/04_retrieval_comparison.ipynb`", "12 configurations de recherche, Recall@k, MRR, tests de significativité, ablation de l'en-tête, refus par seuil", "Oui"],
  ["`notebooks/06_llm_comparison.ipynb`", "Comparaison des 3 LLM (exactitude, refus, citations, consignes, temps, mémoire)", "Oui"],
  ["`notebooks/07_hallucination_detection.ipynb`", "Vérification NLI, annotation manuelle, politiques stricte et prudente", "Oui"],
  ["`notebooks/08_evaluation_finale.ipynb`", "Évaluation du système complet, questions difficiles, temps ; écrit `results/RESULTATS.md`", "Oui"],
  ["`notebooks/builders/*.py`", "Scripts qui **génèrent** les notebooks (et les questions : `make_batch1.py`, `make_batch2.py`)", "Non"],
], [3.6, 4.6, 1.6]));
C.push(P("Il n'y a pas de notebook 01, 02 ni 05 : ces étapes (prétraitement, jeu de questions, génération) sont des scripts de `src/` exécutés en ligne de commande, car elles sont longues ou doivent être reprenables."));

C.push(H2("1.7 Résultats : results/"));
C.push(...table(["Chemin", "Contenu"], [
  ["`results/RESULTATS.md`", "★ **Synthèse générée automatiquement** de tous les chiffres (ne pas modifier à la main)"],
  ["`results/chunking_comparison.csv`", "Mesures des 3 stratégies (chunks, articles coupés, multi-articles, preuves intactes, tronqués à 128 tokens)"],
  ["`results/chunking_overlap.csv`", "Effet du recouvrement (avec / sans) sur les preuves intactes"],
  ["`results/chunking_size_sweep.csv`", "Effet de la taille des chunks (balayage)"],
  ["`results/retrieval_comparison.csv`", "Les 12 configurations de recherche : Recall@1/3/5/10, Precision@k, MRR"],
  ["`results/retrieval_ic95.csv`", "Intervalles de confiance à 95 % de la recherche"],
  ["`results/retrieval_par_categorie.csv`", "Recherche par catégorie de question"],
  ["`results/retrieval_per_question.csv`", "Détail question par question (pour l'analyse d'erreurs)"],
  ["`results/retrieval_ablation_entete.csv`", "Ablation : avec / sans en-tête hiérarchique"],
  ["`results/generations/<modèle>.jsonl`", "Les 60 réponses brutes de chaque LLM (texte, refus, citations, passages, temps, tokens)"],
  ["`results/llm_comparison.csv`, `llm_ic95.csv`, `llm_par_categorie.csv`, `llm_per_question.csv`", "Comparaison des LLM (globale, intervalles, par catégorie, par question)"],
  ["`results/verification/<modèle>.jsonl`", "Résultat du NLI pour chaque réponse : affirmations, verdicts, probabilités, décision"],
  ["`results/hallucination_fidelite.csv`", "Fidélité (faithfulness) par modèle"],
  ["`results/hallucination_correction.csv`, `hallucination_politiques.csv`", "Effet des politiques stricte et prudente"],
  ["`results/final_table.csv`, `final_retrieval.csv`, `final_par_categorie.csv`, `final_per_question.csv`", "Évaluation du système complet (politique prudente)"],
  ["`results/final_questions_difficiles.csv`", "Les 18 questions ratées par les 3 LLM"],
  ["`results/graphs/*.png`", "11 graphiques : chunking (3), recherche (3), LLM (2), hallucinations (1), tableau de bord final, temps"],
], [4.2, 5.8]));

C.push(H2("1.8 Documents et tests"));
C.push(...table(["Chemin", "Contenu"], [
  ["`docs/article/Article_HR_RAG_Assistant_CHLIBAKH_NABIL.pdf` (et `.docx`)", "L'article scientifique de 7 pages"],
  ["`docs/article/build_article.js`", "Script qui génère l'article (Word) ; `assets/` contient le logo EMSI"],
  ["`docs/guide/Guide_revision_soutenance_CHLIBAKH_NABIL.pdf`", "Le guide de révision (pitch, résultats, démo, Q&R)"],
  ["`docs/guide/Dossier_fichiers_code_interface_CHLIBAKH_NABIL.pdf`", "Ce dossier"],
  ["`docs/guide/build_guide.js`, `build_dossier.js`, `assets/`", "Scripts de génération et captures d'écran"],
  ["`tests/test_document_loader.py`", "14 tests du prétraitement (recollage, traits d'union, notes appariées, 589 articles retrouvés, SHA-256…)"],
  ["`tests/test_chunking.py`", "10 tests du découpage (taille respectée, un chunk par article, note ajoutée, article long sous-découpé…)"],
  ["`tests/test_dataset.py`", "13 tests du validateur (preuve inventée, mauvaise page, mauvais article détectés…)"],
  ["`tests/test_retrieval.py`", "10 tests (tokenisation, métriques, BM25, ChromaDB, recherche E5 réelle, bootstrap)"],
  ["`tests/test_generation.py`", "Tests du prompt, de la détection du refus et des citations, appel réel à Ollama"],
  ["`tests/test_generation_metrics.py`", "6 tests des métriques de réponse (normalisation des nombres, faits clés…)"],
  ["`tests/test_hallucination.py`", "7 tests du NLI (découpage en affirmations, verdicts, décisions, politiques, modèle réel)"],
  ["`tests/test_assistant.py`", "5 tests de l'assistant complet avec des composants simulés (acceptée, avertissement, refus…)"],
], [4.2, 5.8]));

// =================================================================================================
// 2. PRÉTRAITEMENT
// =================================================================================================
C.push(H1("2. Le prétraitement des données, étape par étape"));
C.push(P("Le cours (diapos 13-15) présente le pipeline classique : acquisition → nettoyage → normalisation → tokenisation → suppression des mots vides → racinisation/lemmatisation → représentation. Voici exactement ce que nous avons fait, où, et **pourquoi** certaines étapes ont été écartées."));
C.push(...code([
  "PDF officiels ──► document_loader.py ──► pages.jsonl ──► chunking.py ──► chunks_*.jsonl",
  "                  (extraction, nettoyage,                 (découpage +      │",
  "                   normalisation, notes)                   métadonnées)     ▼",
  "                                         embeddings.py (tokenisation SentencePiece, vecteurs 384 dim.)",
  "                                                            │",
  "                                         vector_store.py ──► ChromaDB (cosinus, HNSW)",
]));

C.push(H2("Étape 1 — Acquisition et traçabilité"));
C.push(B("Trois PDF **publics** téléchargés depuis les sites officiels (Adala, ACAPS, CESE), enregistrés dans `data/raw_documents/` et **jamais modifiés**."));
C.push(B("Chaque document a une ligne dans `data/corpus_manifest.csv` : source, **date de version** (affichée dans chaque citation), type, et **empreinte SHA-256**. Le chargeur recalcule l'empreinte et refuse un fichier modifié (`sha256_file`, testé par `test_build_corpus_verifie_le_sha256`)."));
C.push(B("**Pourquoi ?** En droit, une réponse n'a de valeur que si l'on sait de quel texte et de quelle version elle vient. La date de version est indispensable : le Code date de 2011."));

C.push(H2("Étape 2 — Extraction du texte avec sa mise en forme"));
C.push(B("Bibliothèque **PyMuPDF** : elle donne pour chaque morceau de texte sa **taille de police**, sa **position** et s'il est en **exposant**. Un simple « copier le texte » ne suffit pas à distinguer le corps, les notes et les en-têtes."));
C.push(B("Travail **page par page** : chaque page devient un enregistrement JSON. **Pourquoi ?** Les citations doivent indiquer une page ; si l'on concaténait tout le PDF, on perdrait cette information."));
C.push(B("Le texte minuscule (< 6 pt : valeurs d'axes des graphiques du CESE) est ignoré : hors de leur graphique, ces nombres n'ont pas de sens."));

C.push(H2("Étape 3 — Nettoyage (bruit de mise en page)"));
C.push(...table(["Bruit retiré", "Comment", "Pourquoi"], [
  ["Numéros de page imprimés", "Nombre seul dans la marge (10 % haut/bas) → conservé à part (`printed_page`)", "Sinon « 94 » se mélange au texte"],
  ["En-têtes et pieds de page répétés", "Ligne de marge présente sur ≥ 20 % des pages (et ≥ 3 pages) → supprimée", "Le titre courant du rapport CESE se répétait sur chaque page"],
  ["Notes de bas de page", "Taille de police des notes **mesurée sur chaque document** (Code : 12 pt, CESE : 8 pt), dans la moitié basse de la page → séparées dans `footnotes`", "Une note « Abrogé par… » n'est pas le texte de l'article, mais doit rester liée à lui"],
  ["Appels de note en exposant", "Remplacés par un marqueur `[^35]` ; les 101 notes du Code et les 36 du CESE sont toutes appariées", "On sait quelle note appartient à quel article"],
  ["Notes à cheval sur deux pages", "Suite de note rattachée à la note de la page précédente", "Observé 5 fois dans le Code"],
  ["Sommaire", "Page avec ≥ 5 lignes à points de conduite (« …… 13 ») → marquée `is_toc` et exclue du chunking", "Un sommaire « ressemble » à toutes les questions sans rien dire"],
], [2.4, 4.4, 3.2]));
C.push(...box(["**Principe de généralisation** : aucun seuil n'est codé en dur pour un document. Le Code a un corps de 14 pt et des notes de 12 pt, la fiche ACAPS un corps de 12 pt : un seuil fixe aurait pris tout le texte ACAPS pour des notes. On **mesure** la taille des notes sur chaque PDF (`detect_note_font_size`), et un test vérifie le cas ACAPS (`test_acaps_corps_12pt_non_pris_pour_des_notes`)."], LIGHT));

C.push(H2("Étape 4 — Normalisation"));
C.push(P("Fonction `normalize_line` de `src/document_loader.py` (code réel) :"));
C.push(...code([
  "line = unicodedata.normalize(\"NFC\", line)            # é précomposé = une seule représentation",
  "line = line.replace(\"’\", \"'\").replace(\" \", \" \")     # apostrophe typographique, espace insécable",
  "line = re.sub(r\"\\s+\", \" \", line).strip()             # espaces multiples -> un espace",
  "return BULLET_RE.sub(\"- \", line).strip()               # puces •, ■, Wingdings -> \"- \"",
]));
C.push(B("**NFC** : « é » peut s'écrire avec 1 ou 2 caractères Unicode ; sans normalisation, deux mots identiques à l'écran sont différents pour la machine."));
C.push(B("**Apostrophe** : « l’article » et « l'article » deviennent identiques (important pour la recherche exacte des preuves)."));

C.push(H2("Étape 5 — Reconstruction des paragraphes"));
C.push(P("Dans un PDF, un retour à la ligne est **visuel** : « est tenu, dans les deux années » / « suivant l'ouverture » est une seule phrase. `join_lines` garde un retour à la ligne seulement s'il a un sens (avant/après un titre « Article 14 », avant un élément de liste, après « . : ; ») et recolle sinon. Un mot coupé par un tiret en fin de ligne est recollé **sans espace** (« ci- » + « dessus » → « ci-dessus ») : nous avons vérifié que les 26 tirets de fin de ligne du Code sont de vrais traits d'union. Les expressions régulières distinguent une liste « 1. » d'un montant « 2.000 dirhams »."));

C.push(H2("Étape 6 — Ce que nous n'avons volontairement PAS fait"));
C.push(...table(["Étape du cours", "Décision", "Justification"], [
  ["Mise en minuscules", "Non pour les embeddings ; **oui pour BM25** (`tokenize_fr`)", "Les modèles Transformer ont leur propre tokeniseur, sensible à la casse ; BM25 compte des mots, il faut donc les uniformiser"],
  ["Suppression des mots vides (stop-words)", "Non pour les embeddings ; **oui pour BM25**", "« ne peut **pas** licencier » : retirer « pas » inverse le sens. Le Transformer utilise tout le contexte. BM25, lui, ne profite pas des mots trop fréquents (IDF faible)"],
  ["Racinisation / lemmatisation", "Non", "Les citations doivent reprendre le **texte exact** de la loi, et le tokeniseur sous-mot (SentencePiece) gère déjà « licencier / licenciement » en partageant des morceaux de mots"],
  ["Retrait des accents", "Seulement pour BM25 et pour comparer des faits clés", "Les questions des utilisateurs n'ont pas toujours d'accents"],
], [2.4, 3, 4.6]));
C.push(...box(["Phrase à dire : « Le cours précise (diapo 15) que toutes les étapes ne sont pas utiles à toutes les tâches et qu'avec les Transformers certaines deviennent inutiles. Nous avons gardé le nettoyage et la normalisation, et nous avons appliqué minuscules, accents et mots vides **seulement** à la baseline lexicale BM25. »"], NOTE));

C.push(H2("Étape 7 — Découpage (chunking)"));
C.push(B("**Pourquoi découper ?** (1) le modèle d'embeddings tronque au-delà de 512 tokens (E5) ou 128 (MiniLM), sans prévenir ; (2) un vecteur résume tout son texte : plus il est long, plus il est « moyen » ; (3) le LLM reçoit 5 passages dans une fenêtre limitée."));
C.push(B("Même budget pour les 3 stratégies : **1 000 caractères** (≈ 240 tokens, sous la limite de 512 ; un article médian fait 408 caractères), **recouvrement 200** (20 %) pour la taille fixe et la récursive."));
C.push(B("**Structurelle (retenue)** : un chunk par article, précédé de son contexte, et suivi de ses notes de bas de page. Exemple réel (`chunks_structural.jsonl`, article 14) :"));
C.push(...code([
  "[Code du travail (loi n° 65-99), version consolidée > Livre premier : Des conventions",
  " relatives au travail > Titre premier : Du contrat de travail > Chapitre premier : De la",
  " période d'essai]",
  "Article 14",
  "1. La période d'essai en ce qui concerne les contrats à durée indéterminée est fixée à :",
  "- trois mois pour les cadres et assimilés ;",
  "- un mois et demi pour les employés ; ...",
  "métadonnées : pages [17, 18], article 14, version_date 2011-10-26, chunk_id structural-code_travail_2011-0035",
]));

C.push(H2("Étape 8 — Tokenisation et représentation"));
C.push(B("La tokenisation est faite par le tokeniseur de chaque modèle : **SentencePiece** (sous-mots, famille BPE/unigram du cours, diapos 16-39) pour E5 multilingue et mDeBERTa. Un mot rare est découpé en morceaux connus : pas de mot « inconnu »."));
C.push(B("Chaque chunk reçoit le préfixe `passage: `, chaque question `query: ` (format d'entraînement d'E5), puis devient un vecteur de 384 dimensions, **normalisé** (norme 1)."));
C.push(B("Le prétraitement de la **question** est donc minimal : préfixe + même tokeniseur. Pour BM25 : `tokenize_fr` (minuscules, sans accents, sans mots vides)."));

// =================================================================================================
// 3. RAPPELS DES ANNÉES PRÉCÉDENTES
// =================================================================================================
C.push(H1("3. Rappels des années précédentes utilisés dans le projet"));
C.push(P("Le professeur peut vérifier les fondamentaux vus avant le cours de TALN. Pour chaque notion : la définition à savoir, et **où** elle apparaît dans le projet."));

C.push(H2("3.1 Algèbre linéaire"));
C.push(...table(["Notion", "Ce qu'il faut savoir dire", "Dans le projet"], [
  ["Vecteur, dimension", "Un texte devient une liste de nombres (384 pour E5-small, 768 pour E5-base)", "`embeddings.py`"],
  ["Produit scalaire", "u·v = Σ uᵢ vᵢ", "Calcul de similarité"],
  ["Norme L2, normalisation", "|u| = √(Σ uᵢ²) ; normaliser = diviser par la norme pour obtenir |u| = 1", "`normalize_embeddings=True`"],
  ["Similarité cosinus", "cos(u, v) = u·v / (|u| |v|) ∈ [−1, 1] ; mesure l'**angle**, pas la longueur. Avec des vecteurs normalisés, cosinus = produit scalaire. Distance cosinus = 1 − cos", "ChromaDB `space: cosine` ; « similarité 0,883 » dans l'interface"],
  ["Plus proches voisins", "Chercher les k vecteurs les plus proches de la question", "Recherche dense, k = 5"],
], [2.2, 5, 2.8]));

C.push(H2("3.2 Probabilités et statistiques"));
C.push(...table(["Notion", "Ce qu'il faut savoir dire", "Dans le projet"], [
  ["Softmax", "Transforme des scores (logits) en probabilités positives de somme 1 : pᵢ = e^zᵢ / Σ e^zⱼ", "Sortie du NLI (3 classes) et choix du mot suivant par le LLM"],
  ["Argmax", "La classe de probabilité maximale", "Verdict NLI ; température 0 = toujours le mot le plus probable"],
  ["Moyenne, médiane, 90e centile", "La médiane résiste aux valeurs extrêmes ; le p90 décrit le « pire cas courant »", "Temps de réponse : médiane 12 s (qwen), p90 20 s"],
  ["Intervalle de confiance à 95 %", "Plage plausible de la vraie valeur ; large si l'échantillon est petit (60 questions → ± 0,13)", "Tous les tableaux de résultats"],
  ["Bootstrap", "Rééchantillonner les questions avec remise (2 000 fois) et regarder la variation de la métrique ; pas d'hypothèse de loi normale", "`evaluation.bootstrap_ci`"],
  ["Test apparié, p-value", "Comparer deux systèmes **sur les mêmes questions** ; p = probabilité d'observer un tel écart par hasard s'il n'y a pas de vraie différence ; seuil 0,05", "`paired_bootstrap_pvalue` ; ex. E5 vs BM25 p = 0,017"],
  ["Échantillonnage stratifié", "Tirer dans chaque catégorie pour que toutes soient représentées", "Les 32 affirmations annotées"],
], [2.2, 5, 2.8]));

C.push(H2("3.3 Machine learning"));
C.push(...table(["Notion", "Ce qu'il faut savoir dire", "Dans le projet"], [
  ["Classification", "Prédire une classe parmi plusieurs", "NLI : implication / neutre / contradiction"],
  ["Matrice de confusion", "Tableau vrais/faux positifs/négatifs", "Détecteur : 10 VP, 10 FP, 3 FN, 9 VN (notebook 07)"],
  ["Précision, rappel, F1", "Précision = VP/(VP+FP) : quand il signale, a-t-il raison ? Rappel = VP/(VP+FN) : attrape-t-il les vrais cas ? F1 = moyenne harmonique", "Détecteur : P = 0,50, R = 0,77, F1 ≈ 0,61"],
  ["Accuracy et ses limites", "Part de bonnes décisions ; trompeuse si les classes sont déséquilibrées ou si on refuse tout", "Nous rapportons aussi refus justifiés et injustifiés"],
  ["Vérité terrain, jeu de test", "Données annotées, fixées **avant** de voir les résultats ; pas de réglage sur le test", "60 questions écrites avant le système ; faits clés jamais modifiés après coup"],
  ["Baseline", "Méthode simple de référence pour juger un gain", "BM25 face aux embeddings"],
  ["Ablation", "Retirer un composant pour mesurer son effet", "Chunks sans en-tête hiérarchique"],
  ["Transfert / modèle pré-entraîné", "Réutiliser un modèle entraîné sur de grandes données, sans le réentraîner", "Aucun entraînement dans le projet : E5, mDeBERTa et les LLM sont utilisés tels quels"],
], [2.2, 5, 2.8]));

C.push(H2("3.4 Deep learning"));
C.push(...table(["Notion", "Ce qu'il faut savoir dire", "Dans le projet"], [
  ["Réseau de neurones, poids, paramètres", "Couches de neurones ; « 3B » = 3 milliards de paramètres", "llama3.2:3b, qwen2.5:3b, mistral:7b"],
  ["Embedding", "Représentation dense apprise : des textes de même sens ont des vecteurs proches", "E5"],
  ["Transformer, attention", "Chaque token « regarde » tous les autres et pondère leur importance (self-attention) ; remplace les RNN", "Tous nos modèles"],
  ["Encodeur vs décodeur", "Encodeur (BERT) : comprend tout le texte d'un coup → vecteurs, classification. Décodeur (GPT) : génère mot par mot", "Encodeurs : E5, mDeBERTa. Décodeurs : les 3 LLM"],
  ["Mean pooling", "Moyenne des vecteurs de tokens → un vecteur de phrase", "Sentence-Transformers (E5)"],
  ["Apprentissage contrastif", "Rapprocher les paires (question, bon passage), éloigner les autres", "Entraînement d'E5 (nous ne faisons que l'utiliser)"],
  ["Fine-tuning", "Spécialiser un modèle pré-entraîné sur une tâche", "mDeBERTa affiné sur des données NLI"],
  ["Fenêtre de contexte", "Nombre maximal de tokens lus en une fois", "512 (E5, NLI), 4 096 (LLM via `num_ctx`)"],
], [2.2, 5, 2.8]));

C.push(H2("3.5 Systèmes, génie logiciel et bases de données"));
C.push(...table(["Notion", "Ce qu'il faut savoir dire", "Dans le projet"], [
  ["CPU vs GPU, mémoire vidéo", "Le GPU calcule en parallèle ; un modèle qui ne tient pas en mémoire GPU déborde sur le CPU, beaucoup plus lent", "mistral (4,8 Go > 4 Go de GPU) : 6 tokens/s contre 42 pour qwen"],
  ["Quantification", "Stocker les poids sur 4 bits au lieu de 16 : 4 fois moins de mémoire, légère perte de qualité", "Modèles Ollama en Q4_K_M"],
  ["float16 vs float32", "Le CPU n'a pas d'instructions float16 natives", "NLI chargé en float32 : 17 fois plus rapide sur CPU"],
  ["Latence et débit", "Temps d'une requête / nombre traité par seconde", "Temps médian, tokens par seconde"],
  ["API REST, HTTP, JSON", "Un programme en appelle un autre par des requêtes web", "`generator.py` appelle `http://localhost:11434/api/chat`"],
  ["Index et recherche approchée", "Une base vectorielle indexe pour chercher vite sans tout comparer ; HNSW = graphe de voisinage à plusieurs niveaux", "ChromaDB"],
  ["Formats JSON / JSONL / CSV", "JSONL = un objet JSON par ligne : lisible ligne par ligne, facile à reprendre", "pages, chunks, questions, réponses"],
  ["Expressions régulières", "Motifs de texte", "Détection des articles, listes, notes, citations [S1]"],
  ["Environnement virtuel", "Isoler les versions des bibliothèques d'un projet", "`.venv` + `requirements.txt`"],
  ["Tests unitaires", "Vérifier automatiquement chaque fonction", "78 tests pytest"],
  ["Cache", "Garder un résultat coûteux pour ne pas le recalculer", "Cache d'embeddings ; `st.cache_resource` dans l'interface"],
  ["Gestion de versions", "Historique des modifications", "Git"],
], [2.2, 5, 2.8]));

// =================================================================================================
// 4. NOTIONS DU COURS
// =================================================================================================
C.push(H1("4. Les notions du cours TALN dans le projet"));
C.push(P("Numéros de diapositives du support « Cours TALN » (Pr. BARBARA). À citer pour montrer le lien entre le cours et le projet."));
C.push(...table(["Notion du cours (diapos)", "Où dans le projet", "Phrase à dire"], [
  ["Pipeline de prétraitement (13-15)", "`document_loader.py`, `chunking.py`", "Nettoyage et normalisation oui ; mots vides et lemmatisation seulement pour BM25"],
  ["Tokenisation, BPE, WordPiece, sous-mots (16-39)", "Tokeniseurs d'E5, de mDeBERTa et des LLM", "Le découpage en sous-mots évite les mots inconnus ; nos limites (512, 128, 4 096) sont en tokens, pas en mots"],
  ["Mots vides (40)", "`retriever.STOPWORDS` (BM25 seulement)", "Utiles pour un modèle de comptage, nuisibles pour un Transformer (négations)"],
  ["Racinisation / lemmatisation (41)", "Non utilisées", "Citations exactes ; sous-mots suffisants"],
  ["Sac de mots, TF-IDF (43-52)", "BM25 = TF-IDF amélioré (saturation du terme, normalisation par la longueur)", "Baseline lexicale : Recall@5 0,68 contre 0,76 pour E5"],
  ["Limites du sac de mots, embeddings, hypothèse distributionnelle (48, 53-72)", "`embeddings.py`", "« jeune de 14 ans » et « quinze ans révolus » n'ont pas de mots communs mais des vecteurs proches"],
  ["Similarité cosinus (embeddings)", "ChromaDB, distance cosinus", "Mesure l'angle entre deux vecteurs"],
  ["BERT (encodeur) vs GPT (décodeur) (72)", "E5 et mDeBERTa = encodeurs ; LLM = décodeurs", "On encode pour chercher et vérifier, on décode pour rédiger"],
  ["Modèles de langage, probabilité du mot suivant (74-87)", "`generator.py`", "Température 0 = on prend toujours le mot le plus probable"],
  ["Bibliothèques (89-95)", "PyMuPDF, LangChain (découpeur), sentence-transformers, transformers, ChromaDB, rank_bm25, Streamlit", "Chaque bibliothèque correspond à une étape"],
  ["Classification et métriques, matrice de confusion (96-107)", "Évaluation du NLI et des réponses", "Précision 0,50 / rappel 0,77 : on utilise le NLI comme signal"],
  ["RNN, attention, Transformers (110-155)", "Tous les modèles utilisés", "L'attention permet de relier une question à un passage long"],
], [3, 3.2, 3.8]));
C.push(...box([
  "**RAG** (Retrieval-Augmented Generation) : chercher d'abord les passages pertinents, puis demander au LLM de répondre **uniquement** à partir d'eux.",
  "**Grounding** (ancrage) : la réponse doit être justifiée par les sources fournies.",
  "**Hallucination** : affirmation non justifiée par les sources (intrinsèque si elle contredit la source, extrinsèque si elle est invérifiable).",
  "**NLI** (inférence en langage naturel) : une prémisse implique-t-elle, contredit-elle ou laisse-t-elle neutre une hypothèse ?",
  "**Faithfulness** (fidélité) : part des affirmations soutenues par les sources.",
], LIGHT, "Notions au-delà du support, propres au projet"));

// =================================================================================================
// 5. LE CODE EXPLIQUÉ
// =================================================================================================
C.push(H1("5. Le code expliqué : « pourquoi cette partie ? à quoi sert-elle ? »"));
C.push(P("Pour chaque fichier : son rôle, puis les questions que le professeur peut poser sur une partie précise du code, avec la réponse."));

C.push(H2("5.1 src/config.py — la configuration centrale"));
C.push(...QA("Pourquoi un fichier de configuration ?", "Tous les chemins et paramètres sont définis à un seul endroit. Les notebooks, les scripts et l'interface importent les mêmes valeurs : impossible qu'un notebook lise un autre dossier ou un autre modèle que l'application. Pour une expérience, on change une ligne."));
C.push(...QA("Pourquoi `MODELS_DIR` sur D: ?", "Le disque C: était plein à 98 %. Les modèles (Hugging Face et Ollama) sont sur `D:\\HR_RAG_models`, et le chemin est modifiable par la variable d'environnement `HR_RAG_MODELS_DIR` sans toucher au code."));
C.push(...QA("Pourquoi `DEFAULT_CHUNKING = \"structural\"` et `DEFAULT_EMBEDDING = \"e5-small\"` ?", "Décision mesurée au notebook 04 : la recherche est statistiquement équivalente entre stratégies, mais le chunk structurel ne mélange jamais deux articles et porte son numéro d'article (citation précise). E5-base n'apporte aucun gain démontré (p = 0,53) pour un encodage trois fois plus lent."));
C.push(...QA("Pourquoi `RANDOM_SEED = 42` ?", "Pour la reproductibilité : bootstrap et LLM rejouent le même aléatoire. La valeur elle-même n'a pas d'importance, il faut seulement qu'elle soit fixe."));

C.push(H2("5.2 src/document_loader.py — extraction et nettoyage"));
C.push(...QA("Pourquoi PyMuPDF et pas un simple extracteur de texte ?", "Il faut la taille de police, la position et le drapeau « exposant » de chaque morceau de texte pour séparer corps, notes, en-têtes et appels de notes."));
C.push(...QA("Pourquoi lire le PDF en deux passes ?", "Passe 1 : on lit toutes les pages pour **mesurer** le document (taille des notes, lignes répétées en marge). Passe 2 : on classe chaque ligne avec ces mesures. On ne peut pas savoir qu'une ligne est un en-tête répété sans avoir vu les autres pages."));
C.push(...QA("À quoi servent les expressions régulières `ARTICLE_LINE_RE` et `HEADING_RE` ?", "À reconnaître « Article 14 » ou « Chapitre II » : ces lignes structurent le Code et servent au chunking structurel. `[IVXLl]` tolère la coquille « Chapitre Il » (l minuscule) présente dans le PDF."));
C.push(...QA("Pourquoi `LIST_ITEM_RE` exige un espace après « 1. » ?", "Pour que « 2.000 dirhams » ne soit pas pris pour un élément de liste : sinon on couperait un montant en deux paragraphes. Un test le vérifie."));
C.push(...QA("Que fait `quality_report` ?", "Il contrôle automatiquement l'extraction : pages vides, pages de sommaire, articles trouvés (589), articles manquants ou en double, ordre croissant des articles, appels de note sans note. Il ne prouve pas que tout est parfait, mais détecte les défauts typiques."));

C.push(H2("5.3 src/chunking.py — découpage"));
C.push(...QA("Pourquoi garder `start` et `end` pour chaque chunk ?", "Pour retrouver les **pages** couvertes par le chunk (citation « p. 17-18 ») et mesurer les articles coupés entre deux chunks."));
C.push(...QA("Pourquoi ajouter l'en-tête « Livre > Titre > Chapitre » ?", "Un article seul (« La période d'essai peut être renouvelée une seule fois ») ne dit pas toujours de quoi il parle ; l'en-tête apporte le contexte. L'ablation montre qu'il ne change rien pour E5 mais pénalise MiniLM, qui ne lit que 128 tokens dont 55 pris par l'en-tête."));
C.push(...QA("Pourquoi ajouter les notes de bas de page au chunk ?", "« Article 256 » n'a de sens qu'avec sa note « Abrogé par… ». Sans la note, le LLM appliquerait un article abrogé."));
C.push(...QA("Que se passe-t-il pour un article de plus de 1 000 caractères ?", "Il est sous-découpé (33 articles concernés, 5,6 %), chaque morceau gardant l'en-tête et le numéro d'article. Testé par `test_structural_sous_decoupe_un_article_trop_long`."));
C.push(...QA("Pourquoi `RecursiveCharacterTextSplitter` de LangChain ?", "C'est l'implémentation standard de la stratégie récursive (retours à la ligne, puis phrases, puis mots). Nous n'utilisons LangChain que pour cela : le reste du pipeline est écrit à la main pour être compris et mesuré."));

C.push(H2("5.4 src/embeddings.py et src/vector_store.py — vecteurs et index"));
C.push(...code([
  "PREFIXES = {\"e5-small\": (\"query: \", \"passage: \"), \"e5-base\": (\"query: \", \"passage: \"),",
  "            \"minilm-l12\": (\"\", \"\")}",
  "...",
  "return self.model.encode([self.passage_prefix + t for t in texts], ...,",
  "                         normalize_embeddings=True, ...)",
]));
C.push(...QA("Pourquoi les préfixes « query: » et « passage: » ?", "E5 a été entraîné avec ces préfixes : il encode différemment une question et un passage. Les oublier dégrade la recherche. MiniLM n'en utilise pas."));
C.push(...QA("Pourquoi `normalize_embeddings=True` ?", "Avec des vecteurs de norme 1, la similarité cosinus devient un simple produit scalaire, et les scores sont comparables d'une question à l'autre."));
C.push(...QA("Pourquoi `HF_HUB_OFFLINE = 1` ?", "Les modèles sont déjà sur D: ; on interdit tout accès réseau : le système fonctionne hors ligne et aucune donnée ne sort de la machine."));
C.push(...QA("Pourquoi calculer les embeddings nous-mêmes (`embedding_function=None` dans Chroma) ?", "Pour contrôler le modèle, les préfixes et la normalisation, et comparer trois modèles avec la même base."));
C.push(...QA("Pourquoi une collection par couple (stratégie, modèle) ?", "Pour comparer les 12 configurations sans les mélanger : `structural__e5-small` est celle de l'application."));
C.push(...QA("Pourquoi ChromaDB et pas FAISS ?", "FAISS ne stocke que des vecteurs ; Chroma stocke aussi le texte et les métadonnées (pages, article, date de version) sur disque, indispensables pour citer."));

C.push(H2("5.5 src/build_index.py — indexation"));
C.push(...QA("Pourquoi un cache avec une empreinte des chunks ?", "Encoder les chunks prend du temps sur CPU. Le cache enregistre les vecteurs et une empreinte (hash) des chunks : si les chunks n'ont pas changé, on recharge au lieu de recalculer ; si la machine s'arrête, le calcul reprend. Nous l'avons ajouté après une mise en veille qui avait interrompu un calcul."));

C.push(H2("5.6 src/retriever.py — recherche"));
C.push(...QA("Pourquoi deux retrievers ?", "`DenseRetriever` (sémantique) est celui de l'application ; `BM25Retriever` (lexical) est la baseline du cours, pour prouver que les embeddings apportent un gain (+0,137 de Recall@5, p = 0,017)."));
C.push(...QA("Pourquoi les deux renvoient-ils le même format de « hit » ?", "Même interface `search(question, k)` : le reste du pipeline et l'évaluation fonctionnent avec n'importe quel retriever."));

C.push(H2("5.7 src/prompts.py — les consignes au LLM"));
C.push(...code([
  "Tu réponds UNIQUEMENT à partir des sources numérotées fournies dans le message ([S1], [S2], ...).",
  "1. N'utilise aucune connaissance extérieure aux sources, même si tu crois connaître la réponse.",
  "2. Termine chaque phrase factuelle par la ou les sources qui la justifient, par exemple [S1].",
  "3. Si les sources ne permettent pas de répondre : « Je ne trouve pas cette information dans",
  "   les documents fournis. » et n'ajoute rien d'autre.",
  "4. Question ambiguë : présente chaque cas prévu par les sources, ou demande une précision.",
  "5. Montant, taux ou délai : mentionne la date de version de la source.",
  "6. Un « avis consultatif » contient des recommandations, jamais une obligation légale.",
  "7. Réponds en français, de façon claire et concise (6 phrases au maximum).",
]));
C.push(...QA("Pourquoi des numéros [S1] et pas « article 152, page 64 » écrit par le modèle ?", "Un numéro court est fiable et **vérifiable automatiquement** ; le programme le traduit en référence complète. Un modèle qui recopie « article 152, p. 64 » peut se tromper de chiffre."));
C.push(...QA("Pourquoi une phrase de refus fixe ?", "Pour détecter le refus automatiquement et mesurer les refus justifiés et injustifiés."));
C.push(...QA("Pourquoi la date et le type dans l'en-tête de chaque source ?", "Pour que le modèle signale qu'un montant date de 2011 et qu'une recommandation du CESE n'est pas la loi."));
C.push(...QA("Pourquoi séparer message « system » et message « user » ?", "Les modèles instruits sont entraînés sur ce format : consignes dans « system », sources et question dans « user »."));

C.push(H2("5.8 src/generator.py — appel du LLM"));
C.push(...code([
  "self.options = {\"num_ctx\": num_ctx, \"temperature\": temperature, \"seed\": seed,",
  "                \"num_predict\": num_predict}     # 4096, 0.0, 42, 400",
]));
C.push(...QA("Pourquoi `temperature = 0` ?", "Le modèle choisit toujours le mot le plus probable : réponses (quasi) reproductibles, indispensable pour évaluer et comparer."));
C.push(...QA("Pourquoi fixer `num_ctx = 4096` ?", "C'est la taille de la fenêtre de contexte. Si le prompt la dépasse, Ollama **coupe le début sans erreur** ; on la fixe et on vérifie `prompt_tokens` (champ `context_saturated`)."));
C.push(...QA("Pourquoi `num_predict = 400` ?", "Limite la longueur de la réponse (pas de réponse sans fin) ; `truncated_answer` signale une réponse coupée."));
C.push(...QA("Pourquoi Ollama ?", "Il sert les LLM **localement** (aucune donnée envoyée à l'extérieur, gratuit), avec des modèles quantifiés en 4 bits qui tiennent sur notre machine (GPU 4 Go)."));

C.push(H2("5.9 src/rag_pipeline.py — l'assemblage"));
C.push(...QA("Qu'est-ce qu'un « refus partiel » ?", "Une réponse qui contient la phrase de refus **et** des affirmations (observé : un calcul faux puis « Je ne trouve pas cette information… »). Ce n'est pas un refus : ses affirmations doivent être vérifiées. `refusal_type` distingue « refus », « refus_partiel » et « reponse »."));
C.push(...QA("Que fait `extract_citations` ?", "Il sépare les citations valides (S1 à S5) des citations **inventées** (ex. [S7] alors qu'il n'y a que 5 sources) : une citation inventée est une hallucination mesurée."));

C.push(H2("5.10 src/hallucination_detector.py — la vérification NLI"));
C.push(...code([
  "# dtype=float32 OBLIGATOIRE sur CPU : ... 10,9 s par paire en float16 contre 0,65 s en float32 (x17).",
  "self.model = AutoModelForSequenceClassification.from_pretrained(",
  "    config.NLI_MODEL, cache_dir=str(config.HF_CACHE_DIR), dtype=torch.float32).eval()",
]));
C.push(...QA("Pourquoi découper la réponse en affirmations (`split_claims`) ?", "Une réponse peut être en partie juste et en partie fausse ; on vérifie chaque phrase ou chaque élément de liste séparément. On ignore la phrase de refus, les lignes d'introduction et les fragments de moins de 2 mots."));
C.push(...QA("Contre quelle source vérifie-t-on une phrase ?", "Contre les sources qu'elle **cite** ; si elle n'en cite aucune, contre les 5 sources. Le passage est la prémisse, la phrase est l'hypothèse."));
C.push(...QA("Pourquoi `truncation=\"only_first\"` ?", "Si la paire dépasse 512 tokens, on coupe la prémisse (le passage), jamais l'affirmation à vérifier."));
C.push(...QA("Pourquoi trier les paires par longueur ?", "Un lot est complété (padding) jusqu'à sa paire la plus longue ; regrouper des paires de longueur voisine évite des calculs inutiles."));
C.push(...QA("Quelle est la règle du verdict (`claim_verdict`) ?", "Soutenue si au moins une source l'implique (classe la plus probable = implication) ; sinon contredite si une source la contredit ; sinon non justifiée."));
C.push(...QA("Pourquoi trois politiques ?", "Pour mesurer comment utiliser le verdict. **Stricte** : retirer les phrases non soutenues (fait baisser l'accuracy, car le NLI se trompe sur des phrases correctes). **Prudente** (retenue) : refuser seulement si rien n'est soutenu, sinon garder la réponse avec un avertissement. **Aucune** : afficher le verdict sans rien modifier."));
C.push(...QA("Pourquoi `inference_mode()` et `.eval()` ?", "On n'entraîne pas : pas de calcul de gradients (plus rapide, moins de mémoire) et dropout désactivé (résultats déterministes)."));

C.push(H2("5.11 src/assistant.py — l'assistant complet"));
C.push(...code([
  "hits = self.retriever.search(question, k)                         # 1. recherche",
  "res = RAGPipeline(None, self.generator(model), k).answer_with_hits(question, hits, retrieval_ms)",
  "if verify and self.verifier is not None and res[\"refusal_type\"] != \"refus\":",
  "    ver = verify_answer(res[\"answer\"], [h[\"text\"] for h in hits], self.verifier)   # 3. NLI",
  "    final, warning = apply_policy(res[\"answer\"], ver, policy)                     # 4. politique",
]));
C.push(...QA("Pourquoi séparer l'assistant de l'interface ?", "Pour pouvoir le **tester** avec des composants simulés (5 tests dans `test_assistant.py`) et le réutiliser en ligne de commande ou dans un notebook. L'interface ne fait que l'affichage."));
C.push(...QA("Pourquoi ne pas vérifier un refus ?", "Un refus franc ne contient aucune affirmation à vérifier : on économise le temps du NLI."));
C.push(...QA("Pourquoi garder `raw_answer` ?", "Pour la transparence : si la vérification remplace la réponse par un refus, l'interface montre quand même la réponse initiale du modèle."));
C.push(...QA("Pourquoi un dictionnaire `_generators` ?", "Pour ne créer qu'un seul client par modèle, réutilisé à chaque question."));

C.push(H2("5.12 app/streamlit_app.py — l'interface"));
C.push(...QA("Pourquoi `@st.cache_resource` sur `load_assistant` ?", "Streamlit réexécute tout le script à chaque clic. Sans cache, E5 et mDeBERTa seraient rechargés à chaque question (plusieurs secondes). Le cache les charge une seule fois par serveur."));
C.push(...QA("Pourquoi `@st.cache_data(ttl=30)` sur `ollama_models` ?", "La liste des modèles installés est redemandée à Ollama au plus toutes les 30 s : l'interface reste réactive et détecte quand même un Ollama arrêté."));
C.push(...QA("Pourquoi `sys.path.insert(0, ROOT)` au début ?", "Streamlit lance le script depuis `app/` : sans cela, `from src import config` échouerait."));
C.push(...QA("Pourquoi un formulaire (`st.form`) ?", "La question n'est envoyée qu'au clic sur « Demander », pas à chaque frappe au clavier."));
C.push(...QA("Pourquoi `st.session_state` ?", "Pour garder la question choisie par un bouton d'exemple et l'historique des réponses entre deux réexécutions du script."));
C.push(...QA("Pourquoi un `try/except` autour de `assistant.ask` ?", "Si Ollama est arrêté ou le modèle absent, l'utilisateur voit un message clair au lieu d'une page d'erreur."));

C.push(H2("5.13 Évaluation : dataset.py, evaluation.py, generation_metrics.py"));
C.push(...QA("Pourquoi valider automatiquement les questions ?", "Une preuve mal recopiée ou une mauvaise page fausserait toute l'évaluation. Le validateur vérifie que chaque preuve existe **mot pour mot** à la page et à l'article indiqués."));
C.push(...QA("Quand un chunk est-il « pertinent » ?", "S'il contient entièrement une preuve de la question (`evidence_found`). On en déduit Recall@k (part des preuves retrouvées dans les k premiers), Precision@k et MRR (1 / rang du premier bon chunk)."));
C.push(...QA("Comment juger qu'une réponse est exacte ?", "Par des **faits clés** définis avant de voir les réponses, avec leurs variantes (« trois jours », « 3 jours ») ; `normalize` uniformise accents, majuscules et nombres (« 1.000 » = « 1000 », « 25 % » = « 25% »)."));
C.push(...QA("Pourquoi `run_generation` est-il « reprenable » ?", "180 générations prennent plus d'une heure ; s'il s'arrête, il reprend aux questions non faites (`done_ids`). Tous les LLM reçoivent exactement les mêmes passages (recherche faite une fois) : la comparaison est équitable."));

// =================================================================================================
// 6. LANCER L'INTERFACE
// =================================================================================================
C.push(H1("6. Lancer l'interface"));
C.push(H2("6.1 Prérequis (à vérifier la veille)"));
C.push(B("**Ollama** est démarré (icône dans la barre des tâches) et les modèles sont installés : `ollama list` doit afficher `qwen2.5:3b`, `llama3.2:3b`, `mistral:7b`."));
C.push(B("Le disque **D:** est présent (les modèles E5 et mDeBERTa y sont : `D:\\HR_RAG_models`)."));
C.push(B("L'index existe : dossier `vector_db/` non vide (sinon : `" + PY + " -X utf8 -m src.build_index`)."));
C.push(H2("6.2 Commandes (PowerShell)"));
C.push(...code([
  "cd C:\\Users\\User\\Documents\\HR_RAG_Assistant",
  "ollama list                                        # vérifier les 3 modèles",
  PY + " -m streamlit run app/streamlit_app.py",
]));
C.push(P("Le navigateur s'ouvre sur **http://localhost:8501** (sinon, ouvrir l'adresse à la main). Pour arrêter le serveur : `Ctrl + C` dans le terminal."));
C.push(H2("6.3 Ce qui se passe au lancement"));
C.push(N("Streamlit exécute `app/streamlit_app.py` ; la barre latérale interroge Ollama (`/api/tags`) pour savoir s'il répond et quels modèles sont installés."));
C.push(N("À la **première question**, `load_assistant()` charge E5-small et mDeBERTa (message « Chargement des modèles… ») et ouvre la collection `structural__e5-small` de ChromaDB : quelques secondes, une seule fois."));
C.push(N("Ollama charge le LLM en mémoire à son premier appel : la première réponse est plus lente. **Conseil** : poser une question de « chauffe » avant l'arrivée du jury."));
C.push(H2("6.4 Alternative sans interface"));
C.push(...code([PY + " -X utf8 -m src.assistant \"Quelle est la durée du congé de maternité ?\""]));
C.push(P("Affiche la réponse, les sources, puis le verdict NLI de chaque phrase. Utile si le navigateur pose problème."));
C.push(H2("6.5 Problèmes fréquents"));
C.push(...table(["Problème", "Solution"], [
  ["« Ollama ne répond pas » en rouge dans la barre latérale", "Lancer l'application Ollama, attendre 10 s, recharger la page (F5)"],
  ["« … n'est pas installé dans Ollama »", "`ollama pull qwen2.5:3b` (ou choisir un autre modèle)"],
  ["Port 8501 occupé", "Ajouter `--server.port 8502` à la commande et ouvrir http://localhost:8502"],
  ["Erreur sur la collection ChromaDB", "Reconstruire l'index : `" + PY + " -X utf8 -m src.build_index`"],
  ["Réponse très lente avec mistral:7b", "Normal : le modèle dépasse la mémoire du GPU (≈ 40 s) ; revenir à qwen2.5:3b"],
  ["L'application ne démarre pas", "Montrer le notebook de rendu : les démonstrations y sont exécutées avec leurs sorties"],
], [3.5, 6]));

// =================================================================================================
// 7. INTERFACE ÉLÉMENT PAR ÉLÉMENT
// =================================================================================================
C.push(H1("7. L'interface, élément par élément"));
C.push(P("Capture de l'écran d'accueil ; chaque numéro est expliqué ci-dessous (ce que c'est, à quoi ça sert, quel code est derrière)."));
C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [img(path.join(ROOT, "docs/guide/assets/interface_accueil_annotee.png"), 640)] }));
C.push(P("Figure — Écran d'accueil de l'assistant (`app/streamlit_app.py`), barre latérale à gauche, zone principale à droite.", { align: AlignmentType.CENTER, run: { size: SMALL, italics: true, color: GREY } }));

C.push(H2("7.1 Barre latérale « Réglages »"));
C.push(...table(["N°", "Élément", "À quoi il sert", "Derrière (code)"], [
  ["1", "**Modèle de langage** (liste déroulante)", "Choisit le LLM qui rédige la réponse : qwen2.5:3b (par défaut, prudent, ≈ 12 s), llama3.2:3b (≈ 17 s, refuse peu), mistral:7b (citations les plus complètes, ≈ 40 s). Les notes affichées viennent de nos mesures (notebook 06)", "`config.LLM_MODELS`, `DEFAULT_LLM` ; `MODEL_NOTES`. Si le modèle n'est pas installé, un avertissement s'affiche"],
  ["2", "**Nombre de passages récupérés (k)**, curseur de 3 à 8, valeur 5", "Nombre de chunks envoyés au LLM. Plus petit : risque de manquer la preuve. Plus grand : plus de bruit et un prompt plus long (plus lent). k = 5 est la valeur évaluée", "`k` passé à `retriever.search(question, k)`"],
  ["3", "**Vérifier la réponse (NLI)** (interrupteur)", "Active la vérification de chaque phrase par mDeBERTa. Désactivé : réponse brute du LLM, plus rapide, et les options du n° 4 sont grisées", "`verify` → `verify_answer`"],
  ["4", "**Si une phrase n'est pas soutenue** : prudente / stricte / aucune", "**Prudente** (recommandée) : refus si aucune phrase n'est soutenue, sinon réponse gardée avec un avertissement. **Stricte** : retire les phrases non soutenues. **Aucune** : montre seulement le verdict", "`apply_policy(answer, verification, policy)`"],
  ["5", "**Corpus**", "Liste les 3 documents avec leur type et leur date de version, puis l'avertissement : textes de 2011 à 2021, pas un conseil juridique", "Lu dans `data/corpus_manifest.csv` (`load_manifest`)"],
], [0.5, 2.3, 4.6, 2.6]));
C.push(H2("7.2 Zone principale"));
C.push(...table(["N°", "Élément", "À quoi il sert", "Derrière (code)"], [
  ["6", "**Titre et phrase d'introduction**", "Annonce la règle du système : réponses fondées uniquement sur le corpus, avec sources, et refus si l'information est absente", "`st.title`, `st.write`"],
  ["7", "**Exemples** (4 boutons)", "Un clic remplit la zone de question. Choisis pour montrer 4 comportements : réponse simple (naissance), question **ambiguë** (période d'essai : plusieurs cas), réponse avec citation (grossesse, art. 159), et question **sans réponse** dans le corpus (CIMR → refus attendu)", "`EXAMPLES`, `st.session_state.question`"],
  ["8", "**Ta question** (zone de texte)", "Question libre en français, comme un salarié ou un RH la poserait", "`st.text_area` dans un `st.form`"],
  ["9", "**Demander** (bouton)", "Lance la chaîne complète : recherche → génération → vérification → politique", "`assistant.ask(question, model, k, verify, policy)`"],
], [0.5, 2.3, 4.6, 2.6]));

C.push(H2("7.3 Après « Demander » : la zone de réponse"));
C.push(P("Ces éléments apparaissent sous le formulaire une fois la réponse calculée (fonction `render`) :"));
C.push(...table(["Élément affiché", "Ce qu'il montre", "Ce qu'il faut dire au jury"], [
  ["Message « Recherche des passages, génération avec qwen2.5:3b et vérification NLI… »", "Le calcul est en cours", "Les 3 étapes du RAG vérifié"],
  ["**Réponse**", "Le texte final ; les citations **[S1]**, **[S2]** sont en gras. Un refus apparaît dans un cadre bleu", "Chaque phrase factuelle cite sa source"],
  ["« Réponse initiale du modèle, rejetée par la vérification » (dépliant)", "Seulement si la politique a remplacé la réponse par un refus : on voit ce que le LLM avait écrit", "Transparence : on ne cache pas le travail du modèle"],
  ["Avertissement jaune", "Certaines phrases ne sont pas soutenues (politique prudente), ou le modèle signale une information incomplète (refus partiel)", "On prévient au lieu de tout supprimer"],
  ["**Sources citées**", "Pour chaque [Si] cité : document, article, pages, date de version, lien vers le PDF officiel ; un avis du CESE est marqué « recommandation, pas une règle »", "La citation est vérifiable par l'utilisateur"],
  ["« La réponse ne cite aucune source »", "Le modèle n'a pas respecté la consigne 2", "Le respect des consignes est mesuré (notebook 06)"],
  ["**4 compteurs** : Recherche (ms), Génération (s), Vérification (s), Total (s)", "Le coût de chaque étape", "La génération représente 82 à 97 % du temps ; la recherche ≈ 20 ms"],
  ["« Vérification NLI : x/y phrase(s) soutenue(s) — décision … » (dépliant)", "Tableau : verdict (✅ soutenue, ⚠️ non justifiée, ❌ contredite), phrase, sources examinées, P(implication), P(contradiction), et le rappel « précision 0,50, rappel 0,77 : c'est un signal, pas une preuve »", "Le NLI est évalué et utilisé comme signal"],
  ["« Passages récupérés (5) » (dépliant)", "Les k chunks : numéro [Si], document, article, pages, date, **similarité cosinus**, et le texte", "Preuve que la réponse vient des documents ; montre la recherche sémantique"],
  ["« Questions précédentes » (dépliant)", "Historique de la session : question, début de réponse, modèle, temps", "Permet de comparer deux modèles sur la même question"],
], [3, 3.8, 3.2]));
C.push(...box([
  "**Décision** de la vérification : « acceptee » (tout est soutenu), « corrigee » (une partie soutenue → avertissement en politique prudente), « refusee » (rien n'est soutenu → refus), « sans_affirmation » (rien à vérifier).",
], LIGHT, "Vocabulaire affiché"));

// =================================================================================================
// 8. SCÉNARIO DE DÉMONSTRATION
// =================================================================================================
C.push(H1("8. Scénario de démonstration (≈ 5 minutes)"));
C.push(P("Réglages par défaut : qwen2.5:3b, k = 5, NLI activé, politique prudente. Les réponses exactes peuvent varier ; ce qui compte est le **comportement** à commenter."));
C.push(...table(["Étape", "Action", "Comportement à montrer et commenter"], [
  ["0 (avant le jury)", "Poser une question de chauffe", "Charge E5, mDeBERTa et le LLM : les questions suivantes sont rapides"],
  ["1", "Taper « Quelle est la durée du congé de maternité ? »", "Réponse : 14 semaines, citée [S1] → article 152, p. 64, version 2011-10-26. Ouvrir « Vérification NLI » : phrases ✅ soutenues, décision « acceptee »"],
  ["2", "Ouvrir « Passages récupérés »", "Le premier passage est l'article 152 avec sa similarité ; expliquer l'en-tête Livre > Titre > Chapitre (chunking structurel)"],
  ["3", "Cliquer l'exemple « Mon entreprise doit-elle m'affilier à la CIMR ? »", "La CIMR n'est pas dans le corpus → refus « Je ne trouve pas cette information dans les documents fournis. » : le système sait dire « je ne sais pas »"],
  ["4", "Cliquer « Quelle est la durée de la période d'essai ? »", "Question **ambiguë** : le modèle présente plusieurs cas (consigne 4). Commenter : les ambiguës sont le point faible (10 à 30 % de réussite)"],
  ["5", "Changer de modèle pour mistral:7b et reposer une question", "Citations plus complètes mais ≈ 40 s : compromis qualité / temps mesuré, dû à la mémoire du GPU"],
  ["6 (si le temps le permet)", "Passer la politique à « stricte » ou « aucune »", "Montrer l'effet de la politique sur la même question ; rappeler que la stricte fait baisser l'accuracy"],
], [1.4, 3.4, 5.2]));
C.push(H2("Questions du jury sur l'interface"));
C.push(...QA("Pourquoi Streamlit ?", "Une interface web en Python pur, rapide à écrire, qui suffit pour une démonstration ; la logique reste dans `src/` et est testée."));
C.push(...QA("Pourquoi afficher les probabilités du NLI ?", "Pour que l'utilisateur juge lui-même : le NLI n'est pas parfait (précision 0,50). Nous montrons le signal au lieu de le cacher."));
C.push(...QA("Que se passe-t-il si on met k = 8 ?", "Plus de passages, donc plus de chances de contenir la preuve, mais un prompt plus long (plus lent) et plus de bruit pour le LLM. k = 5 est la valeur évaluée (Recall@5 = 0,76, Recall@10 = 0,88)."));
C.push(...QA("Pourquoi la réponse a-t-elle été refusée alors qu'elle était juste ?", "C'est un refus injustifié dû au NLI (ex. Q33 « 1 000 dirhams », jugée « neutre ») : ouvrir le dépliant « Réponse initiale du modèle » pour la montrer. C'est une limite mesurée (22 % de refus injustifiés pour qwen avec la politique prudente)."));
C.push(...QA("Les données de l'utilisateur sortent-elles de la machine ?", "Non : recherche, LLM (Ollama) et NLI tournent localement, en mode hors ligne."));
C.push(P("Bonne soutenance !", { align: AlignmentType.CENTER, run: { size: 26, bold: true, color: GREEN }, before: 300 }));

// =================================================================================================
const doc = new Document({
  creator: "CHLIBAKH Othmane, Sara NABIL", title: "HR RAG Assistant — Fichiers, prétraitement, notions, code et interface",
  styles: { default: { document: { run: { font: FONT, size: BODY } } }, paragraphStyles: [
    { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 30, bold: true, color: GREEN },
      paragraph: { spacing: { before: 120, after: 140 }, keepNext: true, outlineLevel: 0 } },
    { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true, color: "333333" },
      paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 1 } },
    { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 22, bold: true, color: GREEN },
      paragraph: { spacing: { before: 120, after: 60 }, keepNext: true, outlineLevel: 2 } }] },
  numbering: { config: [
    { reference: "puces", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] },
    { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 300 } } } }] },
  ] },
  sections: [{ properties: { titlePage: true, page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new TextRun({ text: "Dossier fichiers, code et interface — HR RAG Assistant — CHLIBAKH & NABIL — page ", size: 16, color: GREY }),
      new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GREY }), new TextRun({ text: " / ", size: 16, color: GREY }),
      new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: GREY })] })] }),
      first: new Footer({ children: [new Paragraph("")] }) },
    children: C }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("écrit :", OUT); });
