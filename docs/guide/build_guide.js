// Guide de révision et de soutenance — HR RAG Assistant — CHLIBAKH Othmane & Sara NABIL
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, WidthType, BorderStyle, ShadingType, LevelFormat, Footer, PageNumber, PageBreak,
  VerticalAlign, TableLayoutType,
} = require("docx");

const ROOT = "C:/Users/User/Documents/HR_RAG_Assistant";
const OUTDIR = path.join(ROOT, "docs/guide");
fs.mkdirSync(OUTDIR, { recursive: true });
const OUT = path.join(OUTDIR, "Guide_revision_soutenance_CHLIBAKH_NABIL.docx");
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
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const B = (t, lvl = 0) => new Paragraph({ numbering: { reference: "puces", level: lvl }, children: runs(t),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 50, line: 252 } });
const N = (t, ref = "num") => new Paragraph({ numbering: { reference: ref, level: 0 }, children: runs(t),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 60, line: 252 } });
const PB = () => new Paragraph({ children: [new PageBreak()] });
const W = 9638;
const border = { style: BorderStyle.SINGLE, size: 4, color: "BBBBBB" };
const borders = { top: border, bottom: border, left: border, right: border };

// Encadré (une cellule colorée)
function box(lines, fill = LIGHT, title = null) {
  const children = [];
  if (title) children.push(new Paragraph({ children: [new TextRun({ text: title, bold: true, color: GREEN })], spacing: { after: 60 } }));
  for (const l of lines) children.push(new Paragraph({ children: runs(l), spacing: { after: 50, line: 252 }, alignment: AlignmentType.LEFT }));
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ children: [
    new TableCell({ width: { size: W, type: WidthType.DXA }, borders: { top: border, bottom: border, left: { style: BorderStyle.SINGLE, size: 18, color: GREEN }, right: border },
      shading: { fill, type: ShadingType.CLEAR, color: "auto" }, margins: { top: 100, bottom: 100, left: 160, right: 160 }, children })] })] }),
    new Paragraph({ spacing: { after: 80 }, children: [] })];
}
// Bloc de commandes
function code(lines) {
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [new TableRow({ children: [
    new TableCell({ width: { size: W, type: WidthType.DXA }, borders, shading: { fill: CODEBG, type: ShadingType.CLEAR, color: "auto" },
      margins: { top: 80, bottom: 80, left: 140, right: 140 },
      children: lines.map((l) => new Paragraph({ children: [new TextRun({ text: l, font: "Consolas", size: 18 })] })) })] })] }),
    new Paragraph({ spacing: { after: 80 }, children: [] })];
}
// Tableau
function table(header, rows, widths, opts = {}) {
  const tot = widths.reduce((a, b) => a + b, 0);
  const w = widths.map((x) => Math.round((x / tot) * W)); w[w.length - 1] += W - w.reduce((a, b) => a + b, 0);
  const cell = (txt, i, head, last) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: head ? { fill: GREEN, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: String(txt).split("\n").map((part) => new Paragraph({ keepNext: !last, keepLines: true,
      alignment: opts.center && i > 0 ? AlignmentType.CENTER : AlignmentType.LEFT,
      children: runs(part, { size: SMALL, bold: head, color: head ? "FFFFFF" : undefined }) })),
  });
  return [new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: w, layout: TableLayoutType.FIXED,
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, i, true, false)) }),
           ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false, ri === rows.length - 1 || !opts.keep)) }))] }),
    new Paragraph({ spacing: { after: 100 }, children: [] })];
}
const img = (file, widthPx) => { const d = fs.readFileSync(file);
  return new ImageRun({ type: "png", data: d, transformation: { width: widthPx, height: Math.round(widthPx * d.readUInt32BE(20) / d.readUInt32BE(16)) } }); };
const QA = (q, a) => [new Paragraph({ children: runs("Q : " + q, { bold: true, color: GREEN }), spacing: { before: 80, after: 30 }, keepNext: true }),
                      new Paragraph({ children: runs(a), alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 252 } })];

// =================================================================================================
const C = [];
// ----- Page de garde
C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 300, after: 700 },
  children: [img(path.join(ROOT, "docs/article/assets/logo_emsi_rogne.png"), 400)] }));
C.push(P("GUIDE DE RÉVISION ET DE SOUTENANCE", { align: AlignmentType.CENTER, run: { size: 24, bold: true, color: GREY }, after: 400 }));
C.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: "HR RAG Assistant", size: 52, bold: true, color: GREEN, font: FONT })] }));
C.push(P("Assistant RH fondé sur la génération augmentée par la recherche (RAG), appliqué au droit du travail marocain", { align: AlignmentType.CENTER, run: { size: 26 }, after: 900 }));
C.push(P("**CHLIBAKH Othmane**   ·   **Sara NABIL**", { align: AlignmentType.CENTER, run: { size: 28 }, after: 120 }));
C.push(P("Classe 5IADS-7 — Module Traitement Automatique du Langage Naturel (Pr. Idriss BARBARA)", { align: AlignmentType.CENTER, run: { size: 22, color: GREY }, after: 1600 }));
C.push(P("Document de travail personnel : tout ce qu'il faut savoir, montrer et dire pendant la soutenance. Les numéros « diapo X » renvoient au support de cours TALN 2026/2027.", { align: AlignmentType.CENTER, run: { size: 20, italics: true, color: GREY } }));
C.push(PB());

// ----- Mode d'emploi
C.push(H1("Comment utiliser ce guide"));
C.push(...table(["Quand", "Quoi relire", "Section"], [
  ["J-3", "Comprendre le projet de bout en bout, les concepts du cours", "1, 2, 3"],
  ["J-2", "Les modèles, les résultats chiffrés et leur interprétation", "4, 5"],
  ["J-1", "Répéter la démonstration et les fichiers à montrer ; apprendre le pitch", "6, 7, 1"],
  ["Jour J (matin)", "Questions du jury, limites, glossaire ; lancer l'application une fois", "8, 9, 10, 11"],
], [1.3, 5, 1.2]));
C.push(...box([
  "1. **Ne jamais inventer un chiffre** : si tu ne te souviens pas d'une valeur, dis « c'est dans le tableau » et montre `results/RESULTATS.md`.",
  "2. **Toujours relier un choix à une mesure** : « nous avons choisi X parce que l'expérience Y montre Z ».",
  "3. **Assumer les limites** : un jury apprécie un étudiant qui connaît les faiblesses de son système.",
], LIGHT, "Les 3 règles d'or de la soutenance"));

// ----- 1. Pitch
C.push(H1("1. Le projet en 2 minutes (pitch à savoir par cœur)"));
C.push(P("« Un LLM seul répond avec ce qu'il a mémorisé : il peut inventer une règle ou confondre le droit français et marocain — dans nos essais, deux modèles sur trois ont développé « SMIG » comme le SMIC français. Pour un assistant RH, c'est inacceptable. Nous avons donc construit un **RAG entièrement local** : le système **cherche d'abord** les passages pertinents dans un corpus officiel (Code du travail marocain, documents CNSS et CESE), puis demande au LLM de répondre **uniquement** à partir de ces passages, en citant l'article, la page et la date de version. Il **refuse** quand l'information est absente, et il **vérifie ses propres réponses** avec un modèle d'inférence (NLI)."));
C.push(P("Nous avons évalué chaque choix sur un jeu de **60 questions** construit avant le système : trois stratégies de découpage, quatre méthodes de recherche, trois LLM, deux politiques de correction, avec des **intervalles de confiance** et des **tests statistiques**. Résultat : Recall@5 de 0,76 pour la recherche, accuracy du système de 0,53 à 0,62 selon le LLM, sans modèle significativement meilleur ; le détecteur d'hallucinations a un rappel de 0,77 mais une précision de 0,50, donc nous l'utilisons comme **signal** (refus prudent + avertissement) plutôt que comme censeur. »"));
C.push(...box([
  "Corpus : **3 documents**, 251 pages, **589 articles**, **745 chunks** structurels.",
  "Jeu d'évaluation : **60 questions** (30 simples, 10 multi-passages, 10 sans réponse, 10 ambiguës), 78 preuves, 87 faits clés.",
  "Recherche retenue : **structurel + E5-small** — Recall@5 = **0,76** [0,65 ; 0,87], MRR = **0,69**, ≈ 20 ms.",
  "LLM par défaut : **qwen2.5:3b** — 80 % de refus justifiés, fidélité 0,87, ≈ 12 s par réponse.",
  "Détecteur NLI : précision **0,50**, rappel **0,77**, F1 ≈ **0,61** (32 affirmations annotées).",
], NOTE, "Les 5 chiffres à retenir absolument"));
C.push(PB());

// ----- 2. Architecture
C.push(H1("2. Architecture et chemin d'une question"));
C.push(P("Le cours (diapo 13) décrit l'architecture générale d'un système TALN en trois étapes : **acquisition**, **prétraitement**, **modélisation & inférence**. Notre projet suit exactement ce schéma, avec deux étages de modélisation (recherche puis génération) et une vérification finale."));
C.push(...code([
  "QUESTION  « Combien de jours de congé quand mon enfant naît ? »",
  "   │  (1) embedding de la question   : E5-small  -> vecteur de 384 nombres",
  "   ▼",
  "CHROMADB  (2) recherche des k = 5 chunks les plus proches (similarité cosinus, index HNSW)",
  "   │       -> [S1] Code du travail, art. 269, p. 97-98 ... [S5]",
  "   ▼",
  "PROMPT    (3) consignes (system) + sources numérotées + question (user)",
  "   ▼",
  "LLM       (4) qwen2.5:3b via Ollama, température 0 -> réponse avec [S1]",
  "   ▼",
  "NLI       (5) chaque phrase est-elle soutenue par sa source ? (mDeBERTa)",
  "   ▼",
  "POLITIQUE (6) prudente : refus si rien n'est soutenu, sinon avertissement",
  "   ▼",
  "RÉPONSE   + citations « Code du travail, article 269, p. 97-98 (version du 2011-10-26) »",
]));
C.push(...table(["Étape", "Fichier(s)", "Ce que fait le code"], [
  ["Acquisition", "`data/corpus_manifest.csv`\n`src/document_loader.py`", "Fiche de chaque PDF (source, date de version, SHA-256) ; extraction page par page avec PyMuPDF"],
  ["Prétraitement", "`src/document_loader.py`", "Normalisation Unicode, notes de bas de page, en-têtes, césures, paragraphes"],
  ["Découpage", "`src/chunking.py`", "3 stratégies : fixe, récursive, structurelle (par article)"],
  ["Vectorisation", "`src/embeddings.py`\n`src/build_index.py`", "Encodage des chunks par E5 (préfixes query/passage), cache sur disque"],
  ["Base vectorielle", "`src/vector_store.py`", "Collections ChromaDB, distance cosinus, métadonnées"],
  ["Recherche", "`src/retriever.py`", "Recherche dense (E5) et lexicale (BM25)"],
  ["Prompt", "`src/prompts.py`", "Consignes, phrase de refus, contexte [S1]…[S5]"],
  ["Génération", "`src/generator.py`\n`src/rag_pipeline.py`", "Appel Ollama (T = 0), détection du refus, vérification des citations"],
  ["Vérification", "`src/hallucination_detector.py`", "Découpage en affirmations, NLI, verdict, politique"],
  ["Assistant complet", "`src/assistant.py`", "Enchaîne tout ; utilisé par l'application"],
  ["Interface", "`app/streamlit_app.py`", "Affichage uniquement (logique testée ailleurs)"],
  ["Évaluation", "`src/dataset.py`, `src/evaluation.py`\n`src/generation_metrics.py`", "Validation du jeu de questions ; Recall@k, MRR, bootstrap ; exactitude, refus, citations"],
], [1.4, 2.4, 4.2]));
C.push(PB());

// ----- 3. Concepts du cours
C.push(H1("3. Les concepts du cours TALN dans notre projet"));
C.push(P("Tableau de correspondance à connaître : pour chaque notion du cours, **où** elle intervient dans le projet et **la phrase à dire**."));
C.push(...table(["Notion du cours (diapo)", "Où dans le projet", "Ce qu'on dit au jury"], [
  ["Architecture d'un système TALN (13)", "Pipeline complet", "Acquisition (PDF) → prétraitement → modélisation (recherche + LLM) → inférence (réponse)"],
  ["Pipeline de prétraitement (15)", "`document_loader.py`", "Nettoyage et normalisation oui ; stop-words et lemmatisation non pour les Transformers, comme le dit la diapo 15"],
  ["Tokenisation, sous-mots (16-39)", "Tokeniseurs d'E5, des LLM ; BM25", "Nos modèles découpent en sous-mots ; 4,21 caractères par token mesurés ; limite de 512 / 128 tokens"],
  ["BPE (19-28)", "Llama 3, Qwen2.5, Mistral", "Les LLM utilisent des variantes de BPE (fusion des paires fréquentes)"],
  ["WordPiece / BERT (29-39)", "Famille des encodeurs", "E5 et mDeBERTa sont des encodeurs de la famille BERT, avec un tokeniseur SentencePiece (sous-mots)"],
  ["Stop words (40)", "`retriever.py` (BM25)", "Liste de mots vides français retirés pour BM25 seulement"],
  ["Stemming / lemmatisation (41)", "Non utilisés", "Choix justifié : sous-mots + embeddings contextuels ; citations exactes nécessaires"],
  ["BoW, TF-IDF (43-52)", "BM25 (référence)", "BM25 = TF-IDF amélioré ; notre baseline lexicale : Recall@5 = 0,68"],
  ["Limites de BoW (48, 53)", "Motivation des embeddings", "« embaucher un jeune de 14 ans » ≠ « quinze ans révolus » en mots, mais proches en sens"],
  ["Hypothèse distributionnelle (55)", "Principe des embeddings", "Des textes de sens proche ont des vecteurs proches"],
  ["Word2Vec, GloVe, FastText (56-71)", "Contraste avec E5", "Statiques (1 vecteur par mot) vs nos embeddings contextuels de phrases"],
  ["Embeddings contextuels, BERT vs GPT (72)", "E5 / LLM", "Encodeur (BERT) pour comprendre et chercher ; décodeur (GPT) pour générer"],
  ["Modèle de langue (74-87)", "Les 3 LLM", "Un LLM prédit le token suivant ; ici guidé par les sources"],
  ["Perplexité (81)", "Non utilisée", "Mesure la prédiction du texte, pas la vérité : inadaptée pour juger une réponse juridique"],
  ["Bibliothèques NLTK, spaCy, HF (89-95)", "Hugging Face, sentence-transformers", "Diapo 95 : comparer une baseline classique et un modèle neuronal, avec latence et coûts : c'est notre protocole"],
  ["Classification (96-103)", "NLI = classification à 3 classes", "entailment / neutral / contradiction pour chaque phrase"],
  ["Matrice de confusion, précision, rappel, F1 (104-105)", "Évaluation du détecteur NLI", "P = 0,50, R = 0,77, F1 ≈ 0,61 sur 32 affirmations annotées"],
  ["Piège du déséquilibre, accuracy seule (106-107)", "Toute l'évaluation", "Nous ne publions jamais l'accuracy seule : refus, fidélité, citations, temps"],
  ["Génération séquentielle, RNN / LSTM (110-122)", "LLM autorégressifs", "Le LLM génère token par token ; température 0 = choix du plus probable"],
  ["Seq2Seq, teacher forcing (123-131)", "Contexte historique", "Les LLM modernes sont des décodeurs Transformer, pas des Seq2Seq RNN"],
  ["Attention (132-155)", "Tous nos modèles", "L'attention supprime le goulot du vecteur de contexte ; les LLM « regardent » les 5 sources à la fois"],
], [2.6, 2.2, 4.2]));
C.push(PB());

C.push(H2("3.1 Acquisition et prétraitement (diapos 13-15)"));
C.push(P("**Acquisition.** Trois PDF publics, chacun décrit dans `data/corpus_manifest.csv` avec sa source, son type (`officiel`, `institutionnel`, `avis`), sa **date de version** et son **empreinte SHA-256** (preuve que le fichier n'a pas changé)."));
C.push(P("**Nettoyage et normalisation** (`document_loader.py`) :"));
C.push(B("normalisation Unicode NFC (un « é » a une seule représentation), apostrophe typographique ’ → ', espaces insécables → espace ;"));
C.push(B("séparation des **notes de bas de page** grâce à la mise en forme (taille de police mesurée par document : 12 pt pour le Code, 8 pt pour le CESE) ;"));
C.push(B("séparation des appels de note en exposant : sans cela, « Article 256 » + note « 35 » devenait « Article 25635 » ;"));
C.push(B("suppression des en-têtes et pieds de page répétés (lignes présentes sur au moins 20 % des pages) ;"));
C.push(B("reconstruction des paragraphes (un retour à la ligne de PDF n'est que visuel) et des traits d'union (« ci- » + « dessus » → « ci-dessus »)."));
C.push(...box(["La diapo 15 précise que toutes les étapes du pipeline ne sont pas utiles à toutes les tâches, et qu'avec les Transformers certaines étapes deviennent inutiles. Nous gardons le **nettoyage** et la **normalisation**, mais **pas** la suppression des stop-words ni la lemmatisation pour les embeddings : le Transformer a besoin de la phrase complète (« ne peut pas » ≠ « peut »), et nos citations doivent reprendre le texte exact de la loi."], LIGHT, "Phrase clé"));

C.push(H2("3.2 Tokenisation (diapos 16-39)"));
C.push(P("La tokenisation découpe le texte en unités (tokens). Nos modèles utilisent la **tokenisation en sous-mots** vue en cours : les LLM (Llama 3, Qwen2.5, Mistral) utilisent des variantes de **BPE** (fusion itérative des paires les plus fréquentes, diapos 19-28) ; E5 et mDeBERTa, de la famille BERT, utilisent un tokeniseur en sous-mots de type **SentencePiece** (proche de WordPiece, diapos 29-39)."));
C.push(B("**Mesure** : 4,21 caractères par token en moyenne sur notre corpus (tokeniseur E5) ; 1 000 caractères ≈ 240 tokens."));
C.push(B("**Conséquence** : chaque modèle a une **limite de séquence** — 512 tokens pour E5, **128 pour MiniLM**. Au-delà, le texte est tronqué sans avertissement. C'est pourquoi MiniLM est si mauvais chez nous : il ignore la fin de 76 à 100 % des chunks."));
C.push(B("**BM25** utilise, lui, une tokenisation simple en mots (`tokenize_fr` : minuscules, accents retirés, découpage sur les caractères non alphanumériques, mots vides retirés)."));

C.push(H2("3.3 Représentations : de BoW/TF-IDF aux embeddings (diapos 43-72)"));
C.push(P("**BoW et TF-IDF** représentent un texte par des comptes de mots : vecteurs creux et de grande dimension, sans ordre ni sens (diapo 48). **BM25**, notre référence lexicale, est un TF-IDF amélioré : la fréquence d'un mot est « saturée » (paramètre k1 = 1,5) et le score est normalisé par la longueur du chunk (b = 0,75). Il est excellent pour les mots exacts (« CIMR », « article 39 ») mais aveugle aux synonymes."));
C.push(P("**Embeddings.** L'hypothèse distributionnelle (Firth, diapo 55) dit qu'un mot se définit par son contexte. Word2Vec en tire des vecteurs **statiques** : un seul vecteur par mot, même polysémique (« souris », diapo 67). Nos modèles produisent des embeddings **contextuels** de **phrases entières** : E5 est un encodeur Transformer (famille BERT, diapo 72) ; il produit un vecteur par token puis en fait la moyenne (*mean pooling*) pour obtenir **un vecteur de 384 nombres** par texte. Il a été entraîné par apprentissage **contrastif** : une question et le passage qui y répond doivent avoir des vecteurs proches."));
C.push(P("**Similarité cosinus** : cos(u, v) = u·v / (‖u‖·‖v‖), l'angle entre deux vecteurs. Nos vecteurs sont normalisés (‖u‖ = 1), donc le cosinus est un simple produit scalaire. **Préfixes E5** : `query:` devant la question, `passage:` devant les chunks — c'est ainsi que le modèle a été entraîné."));
C.push(...box(["« embaucher un jeune de 14 ans » et « les mineurs ne peuvent être employés avant l'âge de quinze ans révolus » n'ont presque aucun mot en commun (BM25 échoue), mais leurs embeddings sont proches : c'est tout l'intérêt de la recherche sémantique. Mesuré : E5-small bat BM25 de +0,137 en Recall@5 (p = 0,017)."], LIGHT, "Exemple à donner au jury"));

C.push(H2("3.4 Modèles de langue, génération et attention (diapos 74-155)"));
C.push(B("**Modèle de langue** (diapo 74) : prédit le token suivant. Nos LLM sont des **décodeurs Transformer** (famille GPT, diapo 72), autorégressifs : ils génèrent la réponse token par token."));
C.push(B("**Température 0** : à chaque pas, le token le plus probable est choisi (décodage glouton) ; avec une graine fixe, les réponses sont reproductibles."));
C.push(B("**Fenêtre de contexte** : 4 096 tokens fixés explicitement (Ollama tronquerait sinon le début du prompt sans prévenir). Nos prompts font 1 300 à 2 000 tokens."));
C.push(B("**Attention** (diapos 132-155) : les RNN compressent toute la source dans un seul vecteur de contexte (goulot d'étranglement, diapo 134). L'attention permet au décodeur de pondérer **tous** les états de l'entrée ; le Transformer généralise cette idée. C'est ce qui permet au LLM d'exploiter nos 5 sources en même temps."));
C.push(B("**Perplexité** (diapo 81) : mesure la qualité de prédiction d'un texte, pas la vérité d'une réponse ; nous ne l'utilisons pas, nous mesurons l'exactitude, la fidélité et les citations."));

C.push(H2("3.5 Classification et métriques (diapos 96-107)"));
C.push(P("Le **NLI** est une **classification de paires de phrases à 3 classes** : *entailment* (la source implique la phrase), *contradiction*, *neutral*. Notre détecteur l'applique à chaque phrase de la réponse. Pour l'évaluer, nous avons construit une **matrice de confusion** sur 32 affirmations annotées à la main :"));
C.push(...table(["Verdict du NLI ↓ / Réalité →", "Vraiment non soutenue", "En réalité correcte"], [
  ["Signalée (non justifiée ou contredite)", "10 (vrais positifs)", "10 (faux positifs)"],
  ["Acceptée (soutenue)", "3 (faux négatifs)", "9 (vrais négatifs)"],
], [3, 2.5, 2.5], { center: true }));
C.push(P("**Précision** = 10 / (10 + 10) = **0,50** ; **rappel** = 10 / (10 + 3) = **0,77** ; **F1** = 2 × 10 / (2 × 10 + 10 + 3) = **0,61**. Comme le rappelle la diapo 106, l'accuracy seule est trompeuse : c'est pourquoi nous rapportons toujours plusieurs mesures (refus justifiés et injustifiés, fidélité, citations, temps)."));
C.push(P("**Pour la recherche**, nous utilisons les mêmes idées que précision et rappel : **Recall@k** (part des preuves retrouvées dans les k premiers chunks), **Precision@k** (part des k chunks pertinents) et **MRR** (moyenne de 1/rang du premier bon chunk : 1 si premier, 0,5 si deuxième)."));
C.push(PB());

// ----- 4. Modèles
C.push(H1("4. Les modèles utilisés"));
C.push(...table(["Modèle", "Rôle", "Type", "Caractéristiques", "Pourquoi"], [
  ["**multilingual-e5-small**", "Embeddings (retenu)", "Encodeur Transformer (BERT)", "118 M param., 384 dim., 512 tokens", "Meilleur compromis ; = E5-base en qualité, 3× plus rapide"],
  ["multilingual-e5-base", "Embeddings (comparé)", "Encodeur", "278 M param., 768 dim., 512 tokens", "Effet de la taille : aucun gain démontré (p = 0,53)"],
  ["paraphrase-multilingual-MiniLM-L12-v2", "Embeddings (comparé)", "Encodeur", "118 M param., 384 dim., **128 tokens**", "Montre l'effet de la troncature"],
  ["BM25 (rank_bm25)", "Recherche lexicale", "TF-IDF amélioré", "k1 = 1,5 ; b = 0,75", "Baseline classique (diapo 95)"],
  ["**qwen2.5:3b** (Alibaba)", "LLM par défaut", "Décodeur Transformer", "3,1 B param., Q4_K_M, 2,1 Go, 100 % GPU", "Le plus prudent et le plus rapide"],
  ["llama3.2:3b (Meta)", "LLM comparé", "Décodeur", "3,2 B param., Q4_K_M, 2,8 Go", "Même taille que qwen"],
  ["mistral:7b (Mistral AI)", "LLM comparé", "Décodeur", "7,2 B param., Q4_K_M, 4,8 Go, 46 % GPU", "Effet de la taille ; citations les plus complètes"],
  ["**mDeBERTa-v3-base-xnli** (MoritzLaurer)", "Détection d'hallucinations", "Encodeur, classification NLI", "≈ 280 M param., 3 classes, 512 tokens", "NLI multilingue dont le français (XNLI)"],
], [2.3, 1.5, 1.5, 2.2, 2.3]));
C.push(P("**Où sont-ils ?** Embeddings et NLI dans `D:\\HR_RAG_models\\huggingface` (cache Hugging Face, 2,5 Go) ; LLM dans `D:\\HR_RAG_models\\ollama` (7,75 Go), servis par **Ollama** (serveur local). **Quantification Q4_K_M** : poids stockés sur environ 4 bits au lieu de 16, pour tenir en mémoire, avec une légère perte de qualité."));
C.push(...box([
  "**ChromaDB plutôt que FAISS** : FAISS ne fait que la recherche de vecteurs (et son installation a échoué sous Windows) ; Chroma stocke aussi le **texte et les métadonnées** (article, page, date) indispensables aux citations. Index **HNSW** : graphe de voisinage pour une recherche rapide.",
  "**Ollama** : exécute les LLM localement, sur la carte graphique quand ils tiennent dans ses 4 Go ; aucune donnée ne sort de la machine.",
  "**float32 obligatoire pour le NLI sur CPU** : chargé en float16, il était 17 fois plus lent (10,9 s contre 0,65 s par paire).",
], LIGHT, "Choix techniques à savoir justifier"));
C.push(PB());

// ----- 5. Résultats
C.push(H1("5. Les résultats à connaître"));
C.push(H2("5.1 Découpage (chunking) — 1 000 caractères, recouvrement 200"));
C.push(...table(["Stratégie", "Chunks", "Articles coupés", "Chunks multi-articles", "Preuves intactes"], [
  ["Taille fixe", "482", "32,1 %", "87,9 %", "100 %"], ["Récursive", "491", "21,2 %", "80,0 %", "100 %"],
  ["**Structurelle**", "745", "**5,6 %**", "**0 %**", "100 %"]], [2, 1, 1.4, 1.8, 1.4], { center: true }));
C.push(P("**À dire** : la stratégie structurelle ne coupe que les 33 articles trop longs et ne mélange jamais deux règles. Sans recouvrement, la taille fixe tombe à 89,7 % de preuves intactes, la récursive reste à 100 % : couper aux fins de phrase rend le recouvrement presque inutile. **Pourquoi 1 000 caractères ?** 4,21 car./token → ≈ 240 tokens < 512 ; un article médian fait 408 caractères."));
C.push(H2("5.2 Recherche (50 questions avec sources)"));
C.push(...table(["Configuration", "Recall@5 [IC 95 %]", "MRR"], [
  ["Fixe + E5-small", "0,820 [0,72 ; 0,91]", "0,634"], ["Récursif + E5-small", "0,780 [0,67 ; 0,88]", "0,761"],
  ["**Structurel + E5-small (retenu)**", "0,763 [0,65 ; 0,87]", "0,689"], ["Structurel + E5-base", "0,797 [0,69 ; 0,89]", "0,701"],
  ["Fixe + BM25", "0,683 [0,56 ; 0,80]", "0,545"], ["Structurel + MiniLM", "0,423 [0,30 ; 0,56]", "0,331"]], [3.2, 2.5, 1.3], { center: true }));
C.push(P("**À dire** : le modèle d'embeddings compte plus que le découpage (aucun écart de Recall@5 significatif entre stratégies, p = 0,28). Écarts démontrés : E5 > BM25 (p = 0,017), E5 >> MiniLM (p < 0,001), récursif > fixe en MRR (p = 0,006). Ablation : l'en-tête hiérarchique ne change rien pour E5 mais pénalise MiniLM (0,42 → 0,57 sans en-tête, p = 0,016)."));
C.push(H2("5.3 Les trois LLM (mêmes sources, 60 questions)"));
C.push(...table(["Mesure", "llama3.2:3b", "qwen2.5:3b", "mistral:7b"], [
  ["Accuracy globale", "0,58", "0,57", "0,63"], ["Refus justifiés / injustifiés", "0,40 / 0,02", "**0,80** / 0,14", "0,60 / 0,04"],
  ["Réponses citées", "0,55", "0,86", "**0,98**"], ["Respect des consignes", "0,52", "0,70", "**0,82**"],
  ["Temps médian", "14,3 s", "**10,5 s**", "37,7 s"], ["Mémoire / GPU", "2,8 Go / 80 %", "2,1 Go / 100 %", "4,8 Go / 46 %"]], [2.6, 1.8, 1.8, 1.8], { center: true }));
C.push(P("**À dire** : aucun LLM n'est significativement plus exact (p = 0,31 à 0,90). Le respect des consignes les sépare (mistral et qwen > llama, p < 0,05). Profils : llama bavard (répond à 6 questions sur 10 sans réponse, invente des articles), qwen prudent et rapide, mistral fidèle aux citations mais 4× plus lent car il dépasse la mémoire du GPU."));
C.push(H2("5.4 Hallucinations (NLI) et système complet"));
C.push(...table(["Mesure", "llama3.2", "qwen2.5", "mistral"], [
  ["Fidélité (affirmations soutenues)", "0,63", "0,81", "0,74"], ["Accuracy sans correction", "0,58", "0,57", "0,63"],
  ["Accuracy, correction stricte", "**0,47** (p = 0,06)", "0,52 (p = 0,09)", "0,55 (p = 0,07)"], ["Accuracy, politique prudente (finale)", "0,55", "0,53", "0,62"],
  ["Refus justifiés (finale)", "0,70", "0,80", "0,70"]], [3, 1.7, 1.7, 1.7], { center: true }));
C.push(P("**À dire** : retirer automatiquement les phrases non soutenues fait **baisser** l'accuracy des trois modèles (tendance, p = 0,06 à 0,09 : le NLI se trompe sur des phrases correctes). La politique **prudente** est neutre sur l'accuracy et ajoute 30 points de refus justifiés pour llama et 10 pour mistral : on préfère un refus ou un avertissement à une règle inventée. **Où ça échoue** : 18 questions ratées par les 3 LLM, dont 10 à cause de la recherche, 5 à cause du raisonnement (calculs, plusieurs cas), 1 bonne réponse refusée à tort par le NLI (Q33) et 2 questions sans réponse mal refusées. Questions simples : 67-77 % ; multi-passages : 20-40 % ; ambiguës : 10-30 %."));
const DASH = path.join(ROOT, "results/graphs/final_tableau_de_bord.png");
if (fs.existsSync(DASH)) {
  C.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [img(DASH, 560)] }));
  C.push(P("Figure — tableau de bord du système complet (`results/graphs/final_tableau_de_bord.png`).", { align: AlignmentType.CENTER, run: { size: SMALL, italics: true, color: GREY } }));
}
C.push(PB());

// ----- 6. Fichiers à montrer
C.push(H1("6. Les fichiers à montrer au professeur (ordre conseillé)"));
C.push(...table(["#", "Fichier", "Ce qu'on montre", "Ce qu'on dit"], [
  ["1", "`README.md`", "Structure du projet, commandes", "« Projet modulaire : un module par étape du pipeline. »"],
  ["2", "`notebooks/HR_RAG_Assistant_CHLIBAKH_NABIL.ipynb`", "Le notebook de rendu, exécuté, section par section (A à H)", "« Chaque exigence du sujet a sa section, avec explications et résultats réels. »"],
  ["3", "`data/corpus_manifest.csv`", "Source, date de version, SHA-256", "« Chaque document est daté et vérifiable : on ne mélange pas droit ancien et récent sans le dire. »"],
  ["4", "`src/document_loader.py`", "`extract_page`, `parse_footnotes`", "« Nous lisons la mise en forme du PDF, pas seulement le texte : exemple de l'article 256. »"],
  ["5", "`data/evaluation/questions.jsonl`", "Une question : evidence, key_facts", "« Chaque réponse attendue est liée à une citation exacte, vérifiée automatiquement. »"],
  ["6", "`src/chunking.py`", "`_structural_code`", "« Un chunk = un article + son contexte Livre > Titre > Chapitre. »"],
  ["7", "`src/embeddings.py`, `src/vector_store.py`", "Préfixes E5, normalisation, collection Chroma", "« Le cosinus devient un produit scalaire ; Chroma garde texte et métadonnées. »"],
  ["8", "`src/prompts.py`", "`SYSTEM_PROMPT`", "« Grounding, citations [S#], phrase de refus fixe, dates, avis CESE. »"],
  ["9", "`src/hallucination_detector.py`", "`split_claims`, `claim_verdict`, `apply_policy`", "« Chaque phrase est jugée par le NLI ; politique prudente. »"],
  ["10", "`results/RESULTATS.md`", "Tous les chiffres finaux", "« Fichier généré automatiquement : aucun chiffre saisi à la main. »"],
  ["11", "`notebooks/04_…` et `07_…`", "Intervalles de confiance, ablation, annotation", "« Nous distinguons ce qui est démontré de ce qui ne l'est pas. »"],
  ["12", "`tests/`", "`pytest -q` → 78 tests", "« Le code est testé, y compris les cas d'erreur (preuve inventée, mauvaise page…). »"],
], [0.4, 3, 2.3, 3.3]));
C.push(...box(["Ouvre-les **à l'avance** dans VS Code (un onglet par fichier, dans cet ordre). Pour un fichier Python, montre une fonction, pas tout le fichier ; pour le notebook, montre une cellule de code **et sa sortie**."], NOTE, "Conseil"));
C.push(PB());

// ----- 7. Démo
C.push(H1("7. La démonstration de l'application, pas à pas"));
C.push(H2("7.1 Avant la soutenance (10 minutes avant)"));
C.push(N("Brancher l'ordinateur sur le secteur et **désactiver la mise en veille** (sinon le calcul s'interrompt).", "demo"));
C.push(N("Lancer l'application **Ollama** (icône dans la zone de notification) ; vérifier que `qwen2.5:3b` apparaît dans `ollama list`.", "demo"));
C.push(N("Ouvrir un terminal PowerShell dans le dossier du projet et lancer l'application (commandes ci-dessous).", "demo"));
C.push(N("Poser **une question de chauffe** (la première prend 20 à 30 s : chargement des modèles E5, NLI et qwen en mémoire).", "demo"));
C.push(N("Laisser l'onglet ouvert sur http://localhost:8501.", "demo"));
C.push(...code(["cd C:\\Users\\User\\Documents\\HR_RAG_Assistant", "ollama list", ".\\.venv\\Scripts\\python.exe -m streamlit run app/streamlit_app.py"]));
C.push(H2("7.2 Pendant la démo : trois questions, trois comportements"));
C.push(...table(["Question à poser", "Ce qui doit se passer", "Ce qu'on montre et dit"], [
  ["« Quelle est la durée du congé de maternité ? »", "Réponse : 14 semaines (art. 152), sources citées, vérification « acceptée »", "Les **[S1]**, la liste « Sources citées » (article, page, date, lien), puis l'onglet « Vérification NLI » : toutes les phrases ✅"],
  ["« Quelle est la durée de la période d'essai ? » (ambiguë)", "qwen2.5 présente plusieurs cas : d'abord le travail temporaire (art. 502 : 2, 3 ou 5 jours), puis l'art. 14 (CDI : cadres 3 mois, employés 1,5 mois, ouvriers 15 jours ; CDD)", "« La question est ambiguë : au lieu de choisir un cas, le système liste ceux des sources. Il commence par l'intérim (art. 502), moins pertinent : c'est la faiblesse sur les questions ambiguës mesurée à l'étape 6. »"],
  ["« Mon entreprise doit-elle m'affilier à la CIMR ? » (bouton d'exemple)", "« Je ne trouve pas cette information dans les documents fournis. »", "« La CIMR n'est pas dans le corpus : le système refuse au lieu d'inventer. »"],
], [2.6, 3, 3.4]));
C.push(H2("7.3 Ce qu'il faut montrer dans l'interface"));
C.push(B("**Barre latérale** : choix du modèle (qwen2.5 par défaut), nombre de passages k = 5, interrupteur de vérification NLI, politique « prudente », liste du corpus avec les dates de version et l'avertissement juridique."));
C.push(B("**Réponse** : les citations **[S#]** en gras ; l'avertissement jaune si une phrase n'est pas soutenue."));
C.push(B("**Sources citées** : document, article, pages, date de version, lien vers le PDF officiel ; un avis du CESE est signalé comme recommandation."));
C.push(B("**Les 4 temps** : recherche (≈ 20-30 ms), génération (≈ 3-15 s), vérification (≈ 1-3 s), total."));
C.push(B("**Vérification NLI** (dépliant) : chaque phrase, son verdict ✅ ⚠️ ❌ et les probabilités d'implication et de contradiction."));
C.push(B("**Passages récupérés** (dépliant) : les 5 chunks et leur score de similarité — preuve que la réponse vient des documents."));
C.push(B("**Option** : changer de modèle pour **mistral:7b** et reposer la question : citations plus complètes mais ≈ 40 s d'attente (« compromis qualité / temps mesuré à l'étape 6 »)."));
C.push(H2("7.4 Si quelque chose ne marche pas"));
C.push(...table(["Problème", "Solution"], [
  ["« Ollama ne répond pas » dans la barre latérale", "Lancer l'application Ollama, attendre 10 s, recharger la page (F5)"],
  ["La première réponse est très lente", "Normal (chargement des modèles) : d'où la question de chauffe"],
  ["Le port 8501 est occupé", "Ajouter `--server.port 8502` et ouvrir http://localhost:8502"],
  ["Refus inattendu sur une question qui a une réponse", "L'expliquer : refus injustifié mesuré (≈ 22 % pour qwen) ; ouvrir « Vérification NLI » et montrer la réponse initiale"],
  ["L'application ne démarre pas du tout", "Montrer le notebook de rendu, §6 : les démonstrations y sont exécutées avec leurs sorties"],
], [3.5, 5.5]));

// ----- 8. Erreurs, limites, éthique
C.push(H1("8. Analyse des erreurs, limites et éthique"));
C.push(H2("8.1 Les erreurs observées (avec exemples)"));
C.push(B("**Recherche incomplète** (10 des 18 questions ratées par tous) : décalage de vocabulaire (« réclamer des sommes » vs « se prescrivent par deux années ») ; preuves réparties entre deux documents."));
C.push(B("**Raisonnement** (5 questions) : congé annuel avec ancienneté (21 jours attendus, « 15 jours » produit), indemnité après 7 ans (768 heures attendues, « 240 heures » produites), heures supplémentaires (25, 50 et 100 % : jamais les trois cités)."));
C.push(B("**Articles inventés** : llama3.2 justifie le télétravail par « les articles 352 et 372 » (prime d'ancienneté et livre de paye)."));
C.push(B("**Articles voisins confondus** : « deux jours » pour le mariage (jours *payés*, art. 276) au lieu de quatre jours (art. 274)."));
C.push(B("**Erreurs du NLI** : négations lues comme contradictions (« ne peut pas vous licencier pendant la grossesse », pourtant l'art. 159) ; a accepté « le télétravail est encadré par le Code », faux ; a jugé « neutre » la bonne réponse « 1 000 dirhams par mois » (pension minimale CNSS, Q33), refusée ensuite pour les trois LLM."));
C.push(B("**Notre propre jeu de questions** : une question classée « sans réponse » avait une réponse partielle (art. 271) ; corrigée et documentée."));
C.push(H2("8.2 Limites"));
C.push(B("60 questions et un seul annotateur : intervalles de confiance larges (± 0,13)."));
C.push(B("Corpus daté : Code du travail **consolidé en 2011** ; SMIG 2026 et loi 18-12 (accidents du travail) absents."));
C.push(B("Mesures automatiques imparfaites : exactitude par faits clés (conservatrice), NLI généraliste (précision 0,50)."));
C.push(B("LLM de 3 à 7 milliards de paramètres en 4 bits : faibles en calcul ; 12 à 41 s par réponse."));
C.push(H2("8.3 Éthique"));
C.push(B("**Risque de conseil erroné** : l'interface affiche que ce n'est pas un conseil juridique, montre les dates de version, et préfère refuser."));
C.push(B("**Traçabilité** : chaque affirmation renvoie à un article et une page vérifiables."));
C.push(B("**Confidentialité** : tout est local, aucune question n'est envoyée à l'extérieur (esprit de la loi 09-08 sur les données personnelles)."));
C.push(B("**Biais** : corpus centré sur le salariat formel privé ; peut mal servir les travailleurs informels ou agricoles."));
C.push(PB());

// ----- 9. Questions du jury
C.push(H1("9. Questions probables du jury et réponses"));
C.push(H2("Sur la problématique et le RAG"));
C.push(...QA("Pourquoi un RAG plutôt qu'un LLM seul ou un LLM réentraîné (fine-tuning) ?", "Un LLM seul invente et ne cite rien. Le fine-tuning coûte cher, fige les connaissances et ne donne pas de sources. Le RAG ancre la réponse dans des passages vérifiables et se met à jour en changeant le corpus."));
C.push(...QA("Comment garantissez-vous que le système ne cite pas un droit périmé ?", "Chaque document a une date de version dans le manifeste, recopiée dans chaque chunk et affichée dans la citation. Le prompt impose de mentionner la date pour un montant. Limite assumée : le Code consolidé date de 2011."));
C.push(...QA("Qu'est-ce qu'une hallucination ?", "Une affirmation générée qui n'est pas soutenue par la source : intrinsèque si elle la contredit, extrinsèque si elle est invérifiable (Ji et al., 2023)."));
C.push(H2("Sur le prétraitement et le découpage"));
C.push(...QA("Pourquoi ne pas avoir supprimé les stop-words ni lemmatisé ?", "Pour les embeddings Transformer, la phrase complète porte le sens (« ne peut pas »), et nos citations doivent reprendre le texte exact. La diapo 15 le précise : avec les Transformers, certaines étapes ne sont plus utiles. Nous retirons les stop-words seulement pour BM25."));
C.push(...QA("Pourquoi découper ? Comment avez-vous choisi 1 000 caractères ?", "Limite de séquence (512 tokens pour E5), vecteur trop « moyen » pour un long texte, place pour plusieurs sources dans le prompt. 1 000 caractères ≈ 240 tokens (4,21 car./token mesurés), un article médian fait 408 caractères ; un balayage de 300 à 1 500 caractères a confirmé le compromis."));
C.push(...QA("Qu'est-ce que le chevauchement (overlap) ?", "La partie commune à deux chunks voisins, pour qu'une phrase coupée reste entière d'un côté. Mesuré : sans recouvrement, la taille fixe perd 10 % des preuves ; la récursive n'en perd aucune."));
C.push(...QA("Pourquoi la stratégie structurelle si elle n'a pas le meilleur Recall@5 ?", "Les écarts de Recall@5 entre stratégies ne sont pas significatifs (p = 0,28 et 0,74). À recherche équivalente, elle ne mélange jamais deux articles et donne le numéro d'article : citations plus précises."));
C.push(H2("Sur les embeddings et la recherche"));
C.push(...QA("Comment un texte devient-il un vecteur ?", "Tokenisation en sous-mots → encodeur Transformer (attention) → un vecteur par token → moyenne (mean pooling) → normalisation : 384 nombres pour E5-small."));
C.push(...QA("Différence avec Word2Vec ?", "Word2Vec donne un vecteur statique par mot, sans contexte (polysémie ignorée, diapo 67). E5 donne un vecteur contextuel pour une phrase entière, appris pour rapprocher questions et réponses."));
C.push(...QA("Pourquoi ChromaDB et pas FAISS ?", "FAISS ne gère que les vecteurs (et ne s'installait pas sous Windows) ; Chroma stocke aussi texte et métadonnées (article, page, date) et persiste sur disque."));
C.push(...QA("Que signifient Recall@5 et MRR ?", "Recall@5 : part des preuves présentes dans les 5 premiers chunks (0,76). MRR : moyenne de 1/rang du premier bon chunk (0,69) — le bon passage arrive-t-il en tête ?"));
C.push(...QA("Pourquoi E5-small et pas E5-base, plus gros ?", "Aucun gain démontré (+0,033, p = 0,53) pour un encodage 3 fois plus lent et des vecteurs 2 fois plus grands."));
C.push(H2("Sur les LLM et le prompt"));
C.push(...QA("Comment empêchez-vous le LLM d'inventer ?", "Consignes de grounding, sources numérotées, phrase de refus fixe, température 0 ; puis contrôles automatiques : citations inventées, réponse sans citation, vérification NLI."));
C.push(...QA("Pourquoi des numéros [S1] et pas la référence complète ?", "Un numéro court est vérifiable automatiquement ; le programme le traduit en « article, page, date ». Une référence recopiée par le modèle pourrait être fausse."));
C.push(...QA("Quel LLM est le meilleur ?", "Aucun n'est significativement plus exact. C'est un compromis : qwen2.5 pour la prudence et la vitesse (choix par défaut), mistral pour les citations, au prix de 40 s."));
C.push(...QA("Pourquoi mistral:7b est-il si lent ?", "Quantifié, il occupe 4,8 Go, plus que les 4 Go de la carte graphique : 54 % du modèle reste sur le CPU (6 tokens/s contre 42 pour qwen)."));
C.push(H2("Sur le NLI et l'évaluation"));
C.push(...QA("Qu'est-ce que l'entailment ?", "La source implique logiquement la phrase. Le NLI ne dit pas si la phrase est vraie dans l'absolu, mais si elle découle du passage fourni."));
C.push(...QA("Pourquoi ne pas corriger automatiquement les réponses ?", "Mesuré : la correction stricte fait baisser l'accuracy pour les trois modèles (0,58 → 0,47 pour llama ; p = 0,06 à 0,09, tendance non significative) car le NLI (précision 0,50) retire des phrases correctes. Nous refusons seulement si rien n'est soutenu, sinon nous avertissons."));
C.push(...QA("Comment avez-vous mesuré l'exactitude ?", "Par des faits clés définis avant de voir les réponses (ex. « trois jours », « 3 jours »), ancrés dans la vérité terrain. Un audit de 9 réponses (première exécution) a montré que la mesure est conservatrice ; nous ne l'avons pas modifiée après coup."));
C.push(...QA("Vos écarts sont-ils significatifs ?", "Nous utilisons des intervalles de confiance bootstrap et des tests appariés (mêmes questions). Avec 50 questions, une question vaut 0,02 : nous ne concluons que sur les écarts avec p < 0,05."));
C.push(...QA("Pourquoi ne pas utiliser l'accuracy seule ?", "Comme dans la diapo 106 : elle masque les profils d'erreur. Un système qui refuse tout aurait 100 % de refus justifiés et une mauvaise exactitude. Nous rapportons plusieurs mesures."));
C.push(H2("Sur les limites et la suite"));
C.push(...QA("Quelle est la principale faiblesse ?", "La recherche (10 échecs sur 18), puis le raisonnement des petits LLM. Suite : recherche hybride BM25 + E5 avec reranking, outil de calcul, corpus mis à jour."));
C.push(...QA("Avez-vous utilisé des outils d'IA dans ce travail ?", "Préparez une réponse honnête et cohérente avec vos fichiers (le jeu de questions indique son auteur). Point clé à défendre : vous comprenez, avez vérifié et savez justifier chaque élément, et tous les résultats proviennent d'expériences réellement exécutées."));
C.push(...QA("Le projet est-il reproductible ?", "Oui : chaque étape est un script (`src/*.py`), les graines sont fixées, la température est nulle, les documents ont une empreinte SHA-256, les résultats sont générés automatiquement (`results/RESULTATS.md`), et 78 tests vérifient le code. Le projet a d'ailleurs été entièrement reconstruit à partir de ces scripts après une perte de fichiers : recherche et qwen2.5 (100 % GPU) ont redonné exactement les mêmes chiffres ; llama3.2 et mistral (en partie sur CPU) ont donné des réponses légèrement différentes malgré la température nulle — une limite de reproductibilité à citer honnêtement."));
C.push(PB());

// ----- 10. Glossaire
C.push(H1("10. Glossaire"));
C.push(...table(["Terme", "Définition simple"], [
  ["RAG", "Retrieval-Augmented Generation : chercher des passages puis générer une réponse à partir d'eux"],
  ["Chunk", "Morceau de texte vectorisé (ici, un article du Code ou un groupe de paragraphes)"],
  ["Overlap", "Recouvrement entre deux chunks voisins"],
  ["Token", "Unité de texte traitée par un modèle (souvent un sous-mot)"],
  ["Embedding", "Vecteur de nombres qui représente le sens d'un texte"],
  ["Similarité cosinus", "Angle entre deux vecteurs ; proche de 1 = sens proche"],
  ["Base vectorielle", "Base qui stocke des vecteurs et retrouve les plus proches (ChromaDB)"],
  ["HNSW", "Graphe de voisinage pour une recherche de plus proches voisins rapide et approchée"],
  ["BM25", "Score lexical dérivé de TF-IDF (fréquence saturée + normalisation par la longueur)"],
  ["LLM", "Grand modèle de langue qui génère du texte token par token"],
  ["Quantification", "Stockage des poids sur moins de bits (4 bits) pour réduire la mémoire"],
  ["Température", "Degré d'aléatoire de la génération ; 0 = toujours le token le plus probable"],
  ["Fenêtre de contexte", "Nombre maximal de tokens lus par le LLM (4 096 ici)"],
  ["Prompt engineering", "Conception des consignes et du contexte donnés au LLM"],
  ["Grounding", "Ancrer la réponse dans des sources fournies"],
  ["NLI", "Natural Language Inference : implication, contradiction ou neutralité entre deux phrases"],
  ["Faithfulness", "Fidélité : part des affirmations soutenues par les sources"],
  ["Recall@k / Precision@k", "Part des preuves trouvées dans les k premiers / part des k chunks pertinents"],
  ["MRR", "Mean Reciprocal Rank : moyenne de 1/rang du premier résultat pertinent"],
  ["Bootstrap", "Rééchantillonnage des questions pour estimer un intervalle de confiance"],
  ["Ablation", "Retirer un seul élément pour mesurer son effet"],
  ["Refus justifié / injustifié", "Refuser une question sans réponse (bien) / une question qui a une réponse (mal)"],
], [2.2, 6.8]));

// ----- 11. Commandes
C.push(H1("11. Commandes utiles (PowerShell, depuis le dossier du projet)"));
C.push(...table(["Objectif", "Commande"], [
  ["Activer l'environnement", "`.\\.venv\\Scripts\\Activate.ps1`"],
  ["Lancer l'application", "`.\\.venv\\Scripts\\python.exe -m streamlit run app/streamlit_app.py`"],
  ["Poser une question en ligne de commande", "`.\\.venv\\Scripts\\python.exe -X utf8 -m src.assistant \"ma question\"`"],
  ["Lancer les tests", "`.\\.venv\\Scripts\\python.exe -X utf8 -m pytest -q`"],
  ["Valider le jeu de questions", "`.\\.venv\\Scripts\\python.exe -X utf8 -m src.dataset`"],
  ["Chercher dans le corpus", "`.\\.venv\\Scripts\\python.exe -X utf8 -m src.corpus_search \"congé de maternité\"`"],
  ["Afficher un article", "`.\\.venv\\Scripts\\python.exe -X utf8 -m src.corpus_search --article 269`"],
  ["Lister les LLM installés", "`ollama list`"],
], [3, 6]));
C.push(P("Bonne soutenance !", { align: AlignmentType.CENTER, run: { size: 26, bold: true, color: GREEN }, before: 400 }));

// =================================================================================================
const doc = new Document({
  creator: "CHLIBAKH Othmane, Sara NABIL", title: "HR RAG Assistant — Guide de révision et de soutenance",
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
    { reference: "demo", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 300 } } } }] },
  ] },
  sections: [{ properties: { titlePage: true, page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new TextRun({ text: "Guide de révision — HR RAG Assistant — CHLIBAKH & NABIL — page ", size: 16, color: GREY }),
      new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GREY }), new TextRun({ text: " / ", size: 16, color: GREY }),
      new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: GREY })] })] }),
      first: new Footer({ children: [new Paragraph("")] }) },
    children: C }],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync(OUT, b); console.log("écrit :", OUT); });
