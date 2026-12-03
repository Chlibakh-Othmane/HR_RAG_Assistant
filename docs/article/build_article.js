// Génère l'article scientifique (Word) — HR RAG Assistant — CHLIBAKH Othmane & Sara NABIL
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, WidthType, BorderStyle, ShadingType, LevelFormat, Footer, PageNumber, PageBreak,
  VerticalAlign, TableLayoutType,
} = require("docx");

const ROOT = "C:/Users/User/Documents/HR_RAG_Assistant";
const OUT = path.join(ROOT, "docs/article/Article_HR_RAG_Assistant_CHLIBAKH_NABIL.docx");
const GREEN = "1E7B34", GREY = "555555", LIGHT = "EAF4EC";
const FONT = "Calibri";
const BODY = 22;          // 11 pt
const SMALL = 18;         // 9 pt (tableaux, légendes, références)

// --- Mise en forme légère : **gras**, *italique* -----------------------------------------------
function runs(text, opts = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...opts }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...opts }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...opts }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...opts }));
  return out;
}
const P = (text, o = {}) => new Paragraph({
  children: runs(text, o.run || {}), alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { after: o.after ?? 80, before: o.before ?? 0, line: o.line ?? 252 }, keepNext: o.keepNext,
});
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const B = (text) => new Paragraph({
  numbering: { reference: "puces", level: 0 }, children: runs(text), alignment: AlignmentType.JUSTIFIED,
  spacing: { after: 40, line: 252 },
});
const CAPTION = (t) => new Paragraph({
  children: runs(t, { size: SMALL, italics: true, color: GREY }), alignment: AlignmentType.CENTER,
  spacing: { before: 60, after: 120 },
});

// --- Tableaux ----------------------------------------------------------------------------------
const TABLE_W = 9638;    // largeur utile A4 avec marges de 2 cm (en DXA)
const border = { style: BorderStyle.SINGLE, size: 4, color: "BBBBBB" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(header, rows, widths, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const w = widths.map((x) => Math.round((x / total) * TABLE_W));
  w[w.length - 1] += TABLE_W - w.reduce((a, b) => a + b, 0);
  const cell = (txt, i, isHead, shade, last) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: isHead ? { fill: GREEN, type: ShadingType.CLEAR, color: "auto" }
                    : shade ? { fill: LIGHT, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: [new Paragraph({
      keepNext: !last, keepLines: true,
      alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: runs(String(txt), { size: SMALL, bold: isHead, color: isHead ? "FFFFFF" : undefined }),
    })],
  });
  return new Table({
    width: { size: TABLE_W, type: WidthType.DXA }, columnWidths: w, layout: TableLayoutType.FIXED,
    rows: [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, i, true)) }),
           ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, false, (opts.highlight || []).includes(ri), ri === rows.length - 1)) }))],
  });
}
const img = (file, widthPx) => {
  const data = fs.readFileSync(file);
  const wpx = data.readUInt32BE(16), hpx = data.readUInt32BE(20);    // dimensions lues dans l'en-tête PNG
  return new ImageRun({ type: "png", data, transformation: { width: widthPx, height: Math.round(widthPx * hpx / wpx) } });
};

// ================================================================================================
// PAGE DE GARDE
// ================================================================================================
const cover = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 400, after: 900 },
                  children: [img(path.join(ROOT, "docs/article/assets/logo_emsi_rogne.png"), 430)] }),
  P("ARTICLE SCIENTIFIQUE — MODULE TRAITEMENT AUTOMATIQUE DU LANGAGE NATUREL (NLP)",
    { align: AlignmentType.CENTER, run: { size: 20, color: GREY, bold: true }, after: 600 }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "HR RAG Assistant", font: FONT, size: 52, bold: true, color: GREEN })] }),
  P("Un assistant RH fondé sur la génération augmentée par la recherche, avec citations vérifiables et détection des hallucinations, appliqué au droit du travail marocain",
    { align: AlignmentType.CENTER, run: { size: 28, color: "222222" }, after: 1500, line: 300 }),
  P("Réalisé par", { align: AlignmentType.CENTER, run: { size: 22, color: GREY }, after: 60 }),
  P("**CHLIBAKH Othmane**   ·   **Sara NABIL**", { align: AlignmentType.CENTER, run: { size: 30 }, after: 240 }),
  P("Classe : **5IADS-7**", { align: AlignmentType.CENTER, run: { size: 24 }, after: 60 }),
  P("Cycle ingénieur — Intelligence Artificielle et Data Science", { align: AlignmentType.CENTER, run: { size: 22, color: GREY }, after: 2600 }),
  P("École Marocaine des Sciences de l'Ingénieur (EMSI) — Membre de Honoris United Universities",
    { align: AlignmentType.CENTER, run: { size: 20, color: GREY }, after: 60 }),
  P("Année universitaire 2026–2027 — Décembre 2026", { align: AlignmentType.CENTER, run: { size: 20, color: GREY } }),
  new Paragraph({ children: [new PageBreak()] }),
];

// ================================================================================================
// CORPS DE L'ARTICLE
// ================================================================================================
const body = [
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Résumé", bold: true, size: 24, color: GREEN, font: FONT })] }),
  P("Les assistants conversationnels fondés sur des grands modèles de langage (LLM) produisent des réponses fluides mais peuvent inventer des règles, mélanger des droits nationaux ou citer des dispositions périmées — un risque majeur en ressources humaines. Nous présentons **HR RAG Assistant**, un système de génération augmentée par la recherche (RAG) entièrement local, qui répond aux questions RH à partir d'un corpus contrôlé (Code du travail marocain consolidé, documents CNSS et CESE), cite chaque source avec son article, sa page et sa date de version, refuse lorsque l'information est absente et vérifie ses propres réponses par inférence en langage naturel (NLI). Sur un jeu de 60 questions construit avant le système, nous comparons trois stratégies de découpage, quatre méthodes de recherche et trois LLM open source. La recherche atteint un Recall@5 de 0,76 (IC95 % : 0,65–0,87) ; aucun LLM n'est significativement plus exact (accuracy du système complet de 0,53 à 0,62), mais leurs profils de refus et de fidélité diffèrent nettement. Le détecteur NLI est un signal utile (rappel 0,77) mais imprécis (précision 0,50) : l'utiliser pour corriger automatiquement les réponses les dégrade, l'utiliser pour refuser prudemment ne les dégrade pas."),
  P("**Mots-clés :** RAG, recherche sémantique, embeddings multilingues, ChromaDB, LLM open source, hallucinations, NLI, évaluation, droit du travail marocain.", { after: 160 }),

  H1("1. Introduction et problématique"),
  P("Une question RH (« Combien de jours d'absence pour le décès de mon père ? », « Mon employeur peut-il me licencier pendant ma grossesse ? ») appelle une réponse exacte, sourcée et à jour. Un LLM seul répond avec ce qu'il a mémorisé : lors de nos premiers essais, deux modèles sur trois ont développé « SMIG » en « salaire minimum interprofessionnel de croissance », c'est-à-dire le SMIC français, hors sujet pour le Maroc. L'approche RAG (Lewis et al., 2020) cherche d'abord les passages pertinents dans un corpus contrôlé, puis demande au LLM d'y ancrer sa réponse. Elle ne supprime pas pour autant les erreurs : la recherche peut manquer le bon passage et le LLM peut s'écarter des sources."),
  P("**Problématique.** Dans quelle mesure un RAG entièrement local, sur une machine de puissance modeste, peut-il fournir des réponses RH exactes, fidèles aux documents et vérifiables, et savoir refuser lorsque le corpus ne contient pas la réponse ? Nous en dérivons quatre questions : (Q1) quelle stratégie de découpage et quel modèle d'embeddings maximisent la récupération ? (Q2) comment se comparent trois LLM open source sur l'exactitude, le respect des consignes, le refus et le coût ? (Q3) un modèle NLI peut-il détecter les affirmations non soutenues, et comment exploiter son verdict ? (Q4) où et pourquoi le système échoue-t-il ?"),
  P("**Contributions.** (i) un pipeline complet et reproductible, de l'extraction des PDF à une interface web ; (ii) un jeu d'évaluation de 60 questions dont chaque réponse attendue est liée à une citation exacte vérifiée automatiquement ; (iii) une comparaison statistiquement contrôlée (bootstrap apparié) des choix de conception ; (iv) une évaluation du détecteur d'hallucinations lui-même, par annotation manuelle."),

  H1("2. Travaux connexes"),
  P("**RAG et recherche dense.** Lewis et al. (2020) combinent un retriever dense (DPR, Karpukhin et al., 2020) et un générateur ; Gao et al. (2023) en dressent un panorama. Les encodeurs de phrases (Reimers et Gurevych, 2019) et leurs versions multilingues (Reimers et Gurevych, 2020 ; E5 multilingue, Wang et al., 2024) produisent des vecteurs comparables par similarité cosinus ; la recherche approchée s'appuie sur des graphes HNSW (Malkov et Yashunin, 2020). BM25 (Robertson et Zaragoza, 2009) reste une référence lexicale solide."),
  P("**Hallucinations et vérification.** Ji et al. (2023) distinguent les hallucinations *intrinsèques* (contredisant la source) et *extrinsèques* (invérifiables). Les modèles NLI, entraînés sur MNLI et XNLI (Conneau et al., 2018), servent de métrique de cohérence factuelle (Laban et al., 2022 ; Honovich et al., 2022) ; RAGAS (Es et al., 2024) formalise la *faithfulness* d'un RAG. Nous utilisons un mDeBERTa-v3 (He et al., 2023) affiné en NLI multilingue (Laurer, s. d.). Les LLM comparés sont Llama 3.2 (Grattafiori et al., 2024), Qwen2.5 (Qwen Team, 2024) et Mistral 7B (Jiang et al., 2023)."),

  H1("3. Méthodologie"),
  H2("3.1 Corpus et jeu d'évaluation"),
  P("Le corpus comprend trois documents publics en français, chacun daté et contrôlé par empreinte SHA-256 : le **Code du travail** (loi n° 65-99, version consolidée au 26/10/2011, 201 pages, 589 articles), une **fiche ACAPS** sur le régime CNSS (3 pages) et un **avis du CESE** sur l'indemnité pour perte d'emploi (2021, 47 pages), typé « avis » car il contient des recommandations et non des règles. L'extraction (PyMuPDF) exploite la mise en forme — taille de police, exposants, position — pour séparer appels et notes de bas de page (101 et 36, tous appariés) et retirer les en-têtes répétés ; les seuils sont mesurés par document. Le **jeu d'évaluation** compte 60 questions : 30 simples, 10 multi-passages, 10 sans réponse dans le corpus (absence vérifiée par plusieurs recherches) et 10 ambiguës. Chaque source porte une preuve citée mot pour mot (78 au total), vérifiée automatiquement sur la page et l'article indiqués, et 87 *faits clés* servent à juger l'exactitude des réponses."),
  H2("3.2 Découpage, recherche et génération"),
  P("Trois stratégies de découpage, à budget égal de 1 000 caractères (≈ 240 tokens, sous la limite de 512 d'E5 ; article médian : 408 caractères) : **taille fixe** (recouvrement 200), **récursive** (fins de ligne, puis de phrase, puis de mot) et **structurelle** (un chunk par article, précédé de sa hiérarchie Livre > Titre > Chapitre ; paragraphes entiers ailleurs). Les chunks sont encodés par trois modèles multilingues — E5-small, E5-base et paraphrase-multilingual-MiniLM — et stockés dans **ChromaDB** (distance cosinus, index HNSW), comparés à BM25. Le prompt impose de ne répondre qu'à partir des sources numérotées [S1]…[S5], de citer chaque phrase, de refuser par une phrase fixe et de signaler les montants datés et les recommandations ; le programme traduit chaque [Si] en référence (document, article, page, date). Les LLM sont servis par **Ollama** (quantification Q4_K_M, température 0, graine fixe, contexte de 4 096 tokens)."),
  H2("3.3 Détection des hallucinations"),
  P("Chaque réponse est découpée en affirmations ; chacune est confrontée par le modèle NLI aux sources qu'elle cite (ou aux cinq si elle n'en cite aucune) : *entailment* → soutenue, *contradiction* → contredite, *neutral* → non justifiée. Deux politiques sont comparées : **stricte** (retirer les affirmations non soutenues) et **prudente** (refuser si aucune affirmation n'est soutenue, sinon conserver la réponse avec un avertissement)."),
  H2("3.4 Protocole d'évaluation"),
  P("Un chunk est pertinent s'il contient entièrement une preuve de la question ; on en déduit Recall@k, Precision@k et MRR. Pour la génération : *accuracy globale* (réponse contenant tous ses faits clés, ou refus franc si la réponse est absente), refus justifiés et injustifiés, précision et rappel des citations, respect des consignes, temps et mémoire. Tous les LLM reçoivent exactement les mêmes sources. Les écarts sont jugés par intervalles de confiance bootstrap à 95 % et par test bootstrap apparié (Efron et Tibshirani, 1993). Matériel : Intel i9-10885H, 32 Go de RAM, GPU Quadro T2000 (4 Go) ; embeddings et NLI sur CPU."),

  H1("4. Résultats"),
  H2("4.1 Découpage (Q1)"),
  table(["Stratégie (1 000 car.)", "Chunks", "Articles coupés", "Chunks multi-articles", "Preuves intactes", "Tronqués > 128 tokens"],
        [["Taille fixe", "482", "32,1 %", "87,9 %", "100 %", "99,8 %"],
         ["Récursive", "491", "21,2 %", "80,0 %", "100 %", "97,4 %"],
         ["Structurelle", "745", "5,6 %", "0 %", "100 %", "75,8 %"]], [3, 1.3, 1.6, 2, 1.7, 2], { highlight: [2] }),
  CAPTION("Tableau 1 — Mesures intrinsèques des trois stratégies de découpage."),
  P("Les trois stratégies conservent toutes les preuves intactes ; la différence porte sur la cohérence : le découpage structurel ne coupe que les 33 articles plus longs que le budget et ne mélange jamais deux règles. Sans recouvrement, la taille fixe ne conserve que 89,7 % des preuves, alors que la stratégie récursive reste à 100 % : couper aux frontières de phrases rend le recouvrement presque inutile."),
  H2("4.2 Recherche (Q1)"),
  table(["Découpage + méthode", "Recall@5 [IC 95 %]", "MRR [IC 95 %]"],
        [["Fixe + E5-small", "0,820 [0,72 ; 0,91]", "0,634 [0,53 ; 0,74]"],
         ["Structurel + E5-base", "0,797 [0,69 ; 0,89]", "0,701 [0,60 ; 0,80]"],
         ["Récursif + E5-small", "0,780 [0,67 ; 0,88]", "0,761 [0,66 ; 0,85]"],
         ["**Structurel + E5-small (retenu)**", "0,763 [0,65 ; 0,87]", "0,689 [0,58 ; 0,80]"],
         ["Fixe + BM25", "0,683 [0,56 ; 0,80]", "0,545 [0,43 ; 0,66]"],
         ["Structurel + MiniLM", "0,423 [0,30 ; 0,56]", "0,331 [0,23 ; 0,43]"]], [3.4, 2.3, 2.3], { highlight: [3] }),
  CAPTION("Tableau 2 — Extrait des 12 configurations évaluées (50 questions ayant des sources)."),
  P("Le modèle d'embeddings pèse davantage que le découpage : entre stratégies, aucun écart de Recall@5 n'est significatif (fixe contre structurel : p = 0,28). Sont significatifs : E5-small contre BM25 (+0,137, p = 0,017), E5 contre MiniLM (p < 0,001) et récursif contre fixe en MRR (+0,126, p = 0,006). E5-base n'apporte aucun gain démontré (p = 0,53) pour un encodage trois fois plus lent. Une ablation montre que l'en-tête hiérarchique n'a pas d'effet sur E5 mais pénalise MiniLM (Recall@5 de 0,42 à 0,57 sans en-tête, p = 0,016) : MiniLM tronque à 128 tokens et l'en-tête en occupe 55. Nous retenons **structurel + E5-small** : recherche équivalente, chunks qui ne mélangent jamais deux articles et portent leur numéro d'article."),

  H2("4.3 Comparaison des LLM (Q2)"),
  table(["Mesure (60 questions)", "llama3.2:3b", "qwen2.5:3b", "mistral:7b"],
        [["Accuracy globale [IC 95 %]", "0,58 [0,45 ; 0,72]", "0,57 [0,45 ; 0,68]", "0,63 [0,50 ; 0,75]"],
         ["Exactitude (50 avec réponse)", "0,62", "0,52", "0,64"],
         ["Refus justifiés / injustifiés", "0,40 / 0,02", "0,80 / 0,14", "0,60 / 0,04"],
         ["Réponses citées / rappel des citations", "0,55 / 0,30", "0,86 / 0,53", "0,98 / 0,68"],
         ["Respect des consignes", "0,52", "0,70", "0,82"],
         ["Temps médian / débit", "14,3 s / 24,8 tok/s", "10,5 s / 41,8 tok/s", "37,7 s / 6,2 tok/s"],
         ["Mémoire / part sur le GPU", "2,8 Go / 80 %", "2,1 Go / 100 %", "4,8 Go / 46 %"]], [3.2, 2.3, 2.3, 2.3]),
  CAPTION("Tableau 3 — Trois LLM recevant les mêmes sources (180 réponses, avant vérification NLI)."),
  P("Aucun modèle n'est significativement plus exact (p de 0,31 à 0,90). Le respect des consignes les sépare : mistral (0,82) et qwen2.5 (0,70) dépassent llama3.2 (0,52 ; p < 0,001 et p = 0,041). Les profils diffèrent : llama3.2 est bavard et répond à six questions sur dix sans réponse ; qwen2.5 est prudent et rapide mais refuse à tort 14 % des questions ; mistral cite presque toujours ses sources mais, avec 4,8 Go, il dépasse la mémoire du GPU et devient quatre fois plus lent. Lors d'une première exécution, un audit manuel de neuf réponses jugées inexactes a confirmé sept vraies erreurs et deux cas où la mesure par faits clés était trop sévère : la mesure est conservatrice."),

  H2("4.4 Détection des hallucinations (Q3)"),
  table(["Mesure", "llama3.2:3b", "qwen2.5:3b", "mistral:7b"],
        [["Affirmations vérifiées", "168", "120", "153"],
         ["Faithfulness (part soutenue)", "0,63", "0,81", "0,74"],
         ["Accuracy : sans correction", "0,58", "0,57", "0,63"],
         ["Accuracy : politique stricte", "0,47 (p = 0,06)", "0,52 (p = 0,09)", "0,55 (p = 0,07)"],
         ["Accuracy : politique prudente", "0,55", "0,53", "0,62"],
         ["Refus justifiés (prudente)", "0,70", "0,80", "0,70"]], [3.2, 2.3, 2.3, 2.3]),
  CAPTION("Tableau 4 — Vérification NLI des 441 affirmations et effet des politiques de correction."),
  P("Le détecteur repère 10 des 13 réponses données à des questions sans réponse et signale davantage les réponses inexactes (59 %) que les exactes (37 %). Sur 32 affirmations annotées manuellement (échantillon stratifié), sa **précision est de 0,50 et son rappel de 0,77**. Corriger strictement fait donc baisser l'accuracy des trois modèles (des phrases correctes sont retirées ; tendance non significative au seuil de 5 %) ; la politique prudente est neutre sur l'accuracy (p ≥ 0,25) et ajoute 30 points de refus justifiés pour llama3.2 et 10 pour mistral, au prix de 8 à 12 points de refus injustifiés."),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60 }, keepNext: true,
                  children: [img(path.join(ROOT, "results/graphs/hallucination_verdicts.png"), 520)] }),
  CAPTION("Figure 1 — Verdict du modèle NLI sur les affirmations de chaque LLM (avant toute correction)."),

  H2("4.5 Système complet"),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60 },
                  children: [img(path.join(ROOT, "results/graphs/final_tableau_de_bord.png"), 600)] }),
  CAPTION("Figure 2 — Système complet (recherche + LLM + NLI, politique prudente) sur les 60 questions."),
  P("Avec la politique prudente, l'accuracy globale varie de 0,53 (qwen2.5) à 0,62 (mistral) sans écart significatif ; qwen2.5 obtient la meilleure fidélité (0,87) et le plus de refus justifiés (0,80) pour 12 s de réponse médiane, ce qui en fait le modèle par défaut de l'application. Les questions simples réussissent à 67–77 %, les multi-passages à 20–40 % et les ambiguës à 10–30 %. La génération représente 82 à 97 % du temps de réponse ; la recherche prend environ 20 ms."),

  H1("5. Analyse des erreurs (Q4)"),
  P("Dix-huit questions sont ratées par les trois LLM (système complet). **Dix** relèvent d'une **recherche incomplète** : décalage de vocabulaire (« salarié du commerce… travailler normalement » face à « durée normale de travail… activités non agricoles », « réclamer des sommes » face à « se prescrivent par deux années »), ou preuves réparties entre deux documents (décès d'un salarié : Code du travail et fiche CNSS). **Cinq** disposaient de toutes leurs preuves mais exigeaient un **raisonnement** ou de couvrir plusieurs cas : congé annuel avec ancienneté (21 jours attendus, « 1,5 × 10 = 15 jours » produit), indemnité de licenciement après sept ans (768 heures attendues, « 240 heures » produites), heures supplémentaires (taux de 25, 50 et 100 %, jamais tous cités). **Une** a été bien répondue par les trois modèles puis **refusée par le vérificateur** : « 1 000 dirhams par mois » (pension minimale CNSS) est jugé « neutre » par le NLI. Les **deux** dernières sont des questions sans réponse (congés payés en France, rupture conventionnelle) auxquelles les modèles répondent partiellement au lieu de refuser."),
  P("Les erreurs de génération observées sont : (i) des **articles inventés** (llama3.2 justifie le télétravail par « les articles 352 et 372 », qui traitent de la prime d'ancienneté et du livre de paye) ; (ii) la **confusion entre articles voisins** (« deux jours » d'absence pour le mariage, qui sont les jours *payés* de l'article 276, au lieu des quatre jours de l'article 274) ; (iii) des **erreurs de calcul** ; (iv) des **refus excessifs** de qwen2.5. Le détecteur NLI a ses propres erreurs : il lit des **négations** comme des contradictions (« ne peut pas vous licencier pendant la grossesse », pourtant conforme à l'article 159 ; 5 des 8 affirmations « contredites » sont correctes) et il a accepté « Oui, le télétravail est encadré par le Code du travail », qui est faux. Enfin, l'évaluation elle-même a révélé une **erreur dans notre jeu de questions** (une question classée « sans réponse » avait une réponse partielle à l'article 271), corrigée et documentée."),

  H1("6. Limites"),
  B("**Évaluation de taille réduite** : 60 questions et un seul annotateur ; les intervalles de confiance sont larges (± 0,13 sur l'accuracy), et 32 affirmations annotées seulement pour évaluer le détecteur."),
  B("**Corpus daté et déséquilibré** : 81 % des preuves proviennent du Code du travail consolidé en 2011 ; les montants récents (SMIG 2026) et les lois postérieures (accidents du travail, loi 18-12) sont absents."),
  B("**Mesures automatiques imparfaites** : l'exactitude par faits clés est conservatrice ; la faithfulness repose sur un NLI généraliste, entraîné sur des textes souvent traduits, qui juge une phrase contre un seul passage."),
  B("**Modèles et matériel modestes** : des LLM de 3 à 7 milliards de paramètres quantifiés en 4 bits, faibles en raisonnement et en calcul ; 12 à 41 s par réponse."),
  B("**Reproductibilité imparfaite de la génération** : malgré une température nulle et une graine fixe, une seconde exécution complète a redonné exactement les mêmes réponses pour qwen2.5 (entièrement sur GPU) mais des réponses légèrement différentes pour llama3.2 et mistral (en partie sur CPU) ; les écarts restent dans les intervalles de confiance."),

  H1("7. Aspects éthiques"),
  P("**Risque de conseil erroné.** Une réponse juridique fausse peut léser un salarié ou un employeur, d'autant que la fluidité d'un LLM inspire une confiance qui n'est pas toujours méritée (Bender et al., 2021). Le système n'est donc pas un conseil juridique : l'interface l'indique, affiche la date de version de chaque source et privilégie le refus et l'avertissement à une réponse non soutenue — choix assumé malgré les refus injustifiés qu'il entraîne. **Transparence et traçabilité** : chaque affirmation renvoie à un article et à une page vérifiables ; les recommandations du CESE sont présentées comme telles. **Données et confidentialité** : tout le traitement est local (aucune question n'est envoyée à un service externe), ce qui est conforme à l'esprit de la loi marocaine n° 09-08 sur la protection des données personnelles ; le corpus ne contient que des documents publics. **Biais et équité** : le corpus couvre surtout le salariat formel du secteur privé et peut mal servir les travailleurs informels ou agricoles."),

  H1("8. Conclusion et perspectives"),
  P("Un RAG entièrement local répond correctement à la majorité des questions RH simples, cite ses sources avec article, page et date de version, et refuse dans 70 à 80 % des cas où l'information est absente. Nos expériences montrent que les choix doivent être mesurés plutôt que supposés : le modèle d'embeddings compte plus que le découpage, un LLM de 7 milliards de paramètres n'est pas significativement plus exact que deux modèles de 3 milliards, et un détecteur d'hallucinations imprécis doit servir de signal plutôt que de censeur. Les perspectives découlent de l'analyse des erreurs : recherche hybride BM25 + E5 et reranking (premier goulot), mise à jour du corpus, outil de calcul pour les questions d'ancienneté, vérificateur NLI spécialisé et annotation par plusieurs personnes avec mesure d'accord (kappa de Cohen)."),

  H1("9. Reproductibilité et disponibilité"),
  P("Tout le système est open source et s'exécute localement : extraction (`document_loader`), validation du jeu de questions (`dataset`), découpage (`chunking`), indexation avec cache reprenable (`build_index`), génération par les trois LLM (`run_generation`, environ 1 h 15) et vérification NLI (`run_verification`, environ 22 min sur CPU), puis six notebooks exécutés (chunking, recherche, LLM, hallucinations, évaluation finale, notebook de synthèse) et 78 tests automatiques. Les résultats chiffrés de cet article sont lus dans des fichiers générés (`results/RESULTATS.md`) et non saisis à la main ; les graines aléatoires sont fixées et la température des LLM est nulle. Le corpus est constitué de documents publics dont les empreintes SHA-256 sont consignées dans un manifeste."),
  H1("Références"),
];

const refs = [
  "Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the Dangers of Stochastic Parrots: Can Language Models Be Too Big? *Proceedings of FAccT 2021*, 610–623.",
  "Conneau, A., Rinott, R., Lample, G., Williams, A., Bowman, S., Schwenk, H., & Stoyanov, V. (2018). XNLI: Evaluating Cross-lingual Sentence Representations. *Proceedings of EMNLP 2018*.",
  "Efron, B., & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.",
  "Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. (2024). RAGAS: Automated Evaluation of Retrieval Augmented Generation. *Proceedings of EACL 2024 (System Demonstrations)*.",
  "Gao, Y. et al. (2023). Retrieval-Augmented Generation for Large Language Models: A Survey. *arXiv:2312.10997*.",
  "Grattafiori, A. et al. (2024). The Llama 3 Herd of Models. *arXiv:2407.21783*.",
  "He, P., Gao, J., & Chen, W. (2023). DeBERTaV3: Improving DeBERTa using ELECTRA-Style Pre-Training with Gradient-Disentangled Embedding Sharing. *Proceedings of ICLR 2023*.",
  "Honovich, O. et al. (2022). TRUE: Re-evaluating Factual Consistency Evaluation. *Proceedings of NAACL 2022*.",
  "Ji, Z. et al. (2023). Survey of Hallucination in Natural Language Generation. *ACM Computing Surveys*, 55(12).",
  "Jiang, A. Q. et al. (2023). Mistral 7B. *arXiv:2310.06825*.",
  "Karpukhin, V. et al. (2020). Dense Passage Retrieval for Open-Domain Question Answering. *Proceedings of EMNLP 2020*.",
  "Laban, P., Schnabel, T., Bennett, P. N., & Hearst, M. A. (2022). SummaC: Re-Visiting NLI-based Models for Inconsistency Detection in Summarization. *Transactions of the ACL*, 10, 163–177.",
  "Laurer, M. (s. d.). mDeBERTa-v3-base-xnli-multilingual-nli-2mil7 [modèle]. Hugging Face.",
  "Lewis, P. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in NeurIPS 33*.",
  "Malkov, Y. A., & Yashunin, D. A. (2020). Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs. *IEEE TPAMI*, 42(4), 824–836.",
  "Qwen Team (2024). Qwen2.5 Technical Report. *arXiv:2412.15115*.",
  "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. *Proceedings of EMNLP-IJCNLP 2019* ; (2020). Making Monolingual Sentence Embeddings Multilingual using Knowledge Distillation. *Proceedings of EMNLP 2020*.",
  "Robertson, S., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.",
  "Wang, L. et al. (2024). Multilingual E5 Text Embeddings: A Technical Report. *arXiv:2402.05672*.",
  "Royaume du Maroc. Loi n° 65-99 relative au Code du travail (B.O. n° 5210 du 6 mai 2004), version consolidée au 26 octobre 2011, Ministère de la Justice (portail Adala).",
  "Royaume du Maroc. Loi n° 09-08 relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel (2009).",
  "ACAPS. Le régime de la sécurité sociale (CNSS) — fiche synthétique. Autorité de contrôle des assurances et de la prévoyance sociale.",
  "CESE (2021). Indemnité pour perte d'emploi : quelles alternatives à la lumière de la loi-cadre sur la protection sociale ? Saisine n° 32/2021.",
];
const refParas = refs.map((r) => new Paragraph({
  numbering: { reference: "refs", level: 0 }, children: runs(r, { size: SMALL }),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 20, line: 228 },
}));

// ================================================================================================
const doc = new Document({
  creator: "CHLIBAKH Othmane, Sara NABIL", title: "HR RAG Assistant — Article scientifique",
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 25, bold: true, color: GREEN },
        paragraph: { spacing: { before: 180, after: 70 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: "333333" },
        paragraph: { spacing: { before: 110, after: 50 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "puces", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] },
    { reference: "refs", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "[%1]", alignment: AlignmentType.LEFT,
      style: { run: { size: SMALL }, paragraph: { indent: { left: 440, hanging: 440 } } } }] },
  ] },
  sections: [{
    properties: { titlePage: true, page: { size: { width: 11906, height: 16838 },
      margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: {
      default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: "CHLIBAKH Othmane & Sara NABIL — 5IADS-7 — HR RAG Assistant — page ", size: 16, color: GREY }),
                   new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GREY }),
                   new TextRun({ text: " / ", size: 16, color: GREY }),
                   new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: GREY })] })] }),
      first: new Footer({ children: [new Paragraph("")] }),
    },
    children: [...cover, ...body, ...refParas],
  }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("écrit :", OUT); });
