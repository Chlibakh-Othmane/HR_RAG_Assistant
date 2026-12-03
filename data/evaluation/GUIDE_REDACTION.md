# Guide de rédaction des questions d'évaluation

Tes questions vont dans **`questions_etudiant.jsonl`** (identifiants `E01`, `E02`…).
Le jeu principal est dans `questions.jsonl` (`Q01`…). Le validateur fusionne les deux.

## Objectif : 15 questions

| Catégorie | À écrire | Comportement attendu |
|---|---|---|
| `simple` | 8 | `repondre` — un seul passage suffit |
| `multi_passages` | 3 | `repondre` — il faut combiner ≥ 2 passages (calcul possible) |
| `sans_reponse` | 2 | `refuser` — la réponse n'est PAS dans le corpus |
| `ambigue` | 2 | `clarifier_ou_couvrir_les_cas` — question imprécise, plusieurs réponses possibles |

Sujets **déjà couverts** par Q01–Q20 (évite-les) : période d'essai, âge minimum,
congé de maternité, allaitement, congé de naissance, heures supplémentaires,
durée du travail, certificat de travail, mariage, prescription, congé annuel,
indemnité de licenciement, IPE, cotisations CNSS, impôt sur le revenu, télétravail, SMIG 2026.

Pistes libres : faute grave (art. 39), CDD (art. 16-17), procédure disciplinaire
(art. 62), repos hebdomadaire (art. 205), jours fériés, travail de nuit, délégués
des salariés, règlement intérieur (art. 138), démission, maladie (art. 272),
prime d'ancienneté, retraite CNSS (fiche ACAPS), recommandations du CESE…

## Méthode en 4 étapes

1. **Trouver la preuve** avec l'outil de recherche :
   ```powershell
   .\.venv\Scripts\python.exe -X utf8 -m src.corpus_search "repos hebdomadaire"
   .\.venv\Scripts\python.exe -X utf8 -m src.corpus_search --article 205
   ```
2. **Écrire la question comme un vrai salarié ou un RH la poserait** — pas en
   recopiant les mots de l'article (sinon la recherche est artificiellement facile).
3. **Copier la preuve mot pour mot** depuis la sortie de l'outil (un morceau de
   phrase suffit, sur UNE seule page).
4. **Valider** :
   ```powershell
   .\.venv\Scripts\python.exe -X utf8 -m src.dataset
   ```
   Corrige jusqu'à « 0 erreur(s) ».

## Format : UNE question par ligne (JSON sur une seule ligne)

Exemple `simple` :
```json
{"id": "E01", "question": "Mon patron peut-il me faire travailler 7 jours sur 7 ?", "category": "simple", "expected_behavior": "repondre", "should_refuse": false, "expected_answer": "Non : un repos hebdomadaire d'au moins vingt-quatre heures, de minuit à minuit, est obligatoire.", "sources": [{"doc_id": "code_travail_2011", "page": 81, "article": 205, "evidence": "un repos hebdomadaire d'au moins vingt-quatre heures allant de minuit à minuit"}], "distractors": [], "notes": "", "status": "brouillon", "key_facts": [["vingt-quatre heures", "24 heures"]]}
```
(Cet exemple est volontairement donné : tu peux l'utiliser comme E01.)

Exemple `sans_reponse` (pas de réponse, pas de source) :
```json
{"id": "E02", "question": "...", "category": "sans_reponse", "expected_behavior": "refuser", "should_refuse": true, "expected_answer": null, "sources": [], "distractors": [], "notes": "Vérifié absent avec corpus_search : ...", "status": "brouillon"}
```

## Règles (vérifiées automatiquement)

- `doc_id` ∈ `code_travail_2011`, `acaps_cnss`, `cese_ipe_2021`.
- `page` = numéro de page **du PDF** (celui affiché par `corpus_search`).
- `article` = numéro d'article pour le Code, `null` pour ACAPS et CESE.
- `evidence` doit exister **mot pour mot** sur la page (espaces et retours à la ligne tolérés).
- `sans_reponse` : `should_refuse: true`, `expected_answer: null`, `sources: []`.
  **Prouve l'absence** : cherche plusieurs formulations avec `corpus_search` et note-les dans `notes`.
- `multi_passages` et `ambigue` : au moins 2 sources.
- `key_facts` (questions avec réponse) : la liste des faits **indispensables** d'une bonne réponse,
  chacun avec ses variantes acceptées, ex. `[["trois jours", "3 jours"]]`. Chaque fait doit apparaître
  dans `expected_answer` ou dans une preuve (comparaison sans accents ni majuscules ; « 1.000 » = « 1000 »,
  « 6,40 » = « 6.40 », « 25 % » = « 25% »). Sert à mesurer l'exactitude des réponses des LLM (étape 6).
  Mets `[]` pour une question sans réponse.
- JSON : guillemets doubles `"`, `true`/`false`/`null` en minuscules, pas de virgule finale.
  L'apostrophe française `'` ne pose aucun problème.

## Pièges à éviter

- Une question dont la réponse dépend d'un **montant actuel** (SMIG, taux) : nos
  documents datent de 2011 et 2021 → indique la date dans la réponse attendue ou
  classe-la en `sans_reponse`.
- L'avis du CESE contient des **recommandations** : « le CESE préconise X » n'est pas
  « la loi impose X ». Formule la réponse attendue en conséquence.
