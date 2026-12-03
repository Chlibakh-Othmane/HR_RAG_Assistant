# Résultats — HR RAG Assistant

Fichier GÉNÉRÉ par `notebooks/08_evaluation_finale.ipynb` à partir de `results/` : ne pas modifier à la main.

Corpus : 3 documents, 745 chunks structurels. Jeu d'évaluation : 60 questions (simple 30, multi_passages 10, sans_reponse 10, ambigue 10).

## Chunking (1 000 caractères, recouvrement 200)

| strategie   |   n_chunks |   pct_articles_coupes |   pct_chunks_multi_articles |   pct_preuves_intactes |   pct_tronques_128 |
|:------------|-----------:|----------------------:|----------------------------:|-----------------------:|-------------------:|
| fixed       |        482 |                  32.1 |                        87.9 |                    100 |               99.8 |
| recursive   |        491 |                  21.2 |                        80   |                    100 |               97.4 |
| structural  |        745 |                   5.6 |                         0   |                    100 |               75.8 |

## Récupération (structurel + E5-small, k = 5)

| mesure                             |   valeur | IC95           |
|:-----------------------------------|---------:|:---------------|
| Hit@1                              |    0.58  | (0.44, 0.72)   |
| Recall@1                           |    0.467 | (0.343, 0.593) |
| Recall@5                           |    0.763 | (0.647, 0.867) |
| Recall@10                          |    0.883 | (0.797, 0.953) |
| Precision@5                        |    0.188 | (0.156, 0.22)  |
| MRR                                |    0.689 | (0.577, 0.797) |
| Latence de recherche (ms, médiane) |   20.2   | nan            |

## Système complet (politique prudente)

|                                                      | llama3.2:3b    | qwen2.5:3b     | mistral:7b   |
|:-----------------------------------------------------|:---------------|:---------------|:-------------|
| Accuracy globale                                     | 0.55           | 0.533          | 0.617        |
| IC95 accuracy                                        | (0.417, 0.683) | (0.417, 0.667) | (0.5, 0.75)  |
| Exactitude (50 avec réponse)                         | 0.52           | 0.48           | 0.6          |
| Score de faits                                       | 0.593          | 0.567          | 0.667        |
| Refus justifiés (10 sans réponse)                    | 0.7            | 0.8            | 0.7          |
| Refus injustifiés                                    | 0.14           | 0.22           | 0.14         |
| Faithfulness (réponses conservées)                   | 0.783          | 0.87           | 0.834        |
| Réponses hallucinées (NLI)                           | 0.457          | 0.35           | 0.413        |
| Hallucinations certaines (sans réponse non refusées) | 0.3            | 0.2            | 0.3          |
| Réponses citées                                      | 0.512          | 0.846          | 0.977        |
| Précision des citations                              | 0.508          | 0.533          | 0.55         |
| Rappel des citations                                 | 0.298          | 0.53           | 0.729        |
| Citations inventées                                  | 0.0            | 0.0            | 0.0          |
| Respect des consignes                                | 0.483          | 0.633          | 0.75         |
| Recherche (ms, médiane)                              | 22.6           | 22.6           | 22.6         |
| Génération (s, médiane)                              | 14.3           | 10.5           | 37.7         |
| Vérification NLI (s, médiane)                        | 3.1            | 0.8            | 1.3          |
| Total (s, médiane)                                   | 17.6           | 11.9           | 41.3         |
| Total (s, p90)                                       | 33.0           | 20.4           | 73.1         |
| Mémoire du LLM (Mo)                                  | 2800           | 2063           | 4849         |
| Part GPU                                             | 0.8            | 1.0            | 0.46         |

## Par catégorie (accuracy)

| category       |   llama3.2:3b |   qwen2.5:3b |   mistral:7b |   n |
|:---------------|--------------:|-------------:|-------------:|----:|
| ambigue        |         0.3   |          0.1 |        0.3   |  10 |
| multi_passages |         0.3   |          0.2 |        0.4   |  10 |
| sans_reponse   |         0.7   |          0.8 |        0.7   |  10 |
| simple         |         0.667 |          0.7 |        0.767 |  30 |

## Questions ratées par les 3 LLM (18)

| id   | catégorie      | question                                                                                                                    |   recall@5 recherche |
|:-----|:---------------|:----------------------------------------------------------------------------------------------------------------------------|---------------------:|
| Q06  | simple         | Combien d'heures par semaine un salarié du commerce doit-il travailler normalement ?                                        |             0        |
| Q09  | simple         | Combien de temps un ancien salarié a-t-il pour réclamer des sommes liées à son contrat de travail ?                         |             0        |
| Q12  | multi_passages | Combien de jours de congé annuel a un salarié de 30 ans qui a 10 ans d'ancienneté ?                                         |             1        |
| Q14  | multi_passages | Un salarié en CDI est licencié (sans faute grave) après 7 ans dans l'entreprise : a-t-il droit à une indemnité et combien ? |             1        |
| Q18  | ambigue        | Combien de jours de congé ai-je droit ?                                                                                     |             0.333333 |
| Q20  | ambigue        | Combien cotise-t-on à la CNSS ?                                                                                             |             0        |
| Q33  | simple         | Quel est le montant minimum d'une pension de retraite CNSS ?                                                                |             1        |
| Q41  | multi_passages | Mon salarié est absent sans justification depuis 5 jours : puis-je le licencier et quelle procédure dois-je suivre ?        |             1        |
| Q42  | multi_passages | Je pense avoir été licencié abusivement : combien puis-je obtenir et dans quel délai dois-je agir ?                         |             0        |
| Q44  | multi_passages | J'ai droit à combien de jours pour la naissance de mon enfant, et qui me les paie ?                                         |             0.5      |
| Q46  | multi_passages | Un salarié décède : qu'est-ce que sa famille peut percevoir au titre de l'employeur et de la CNSS ?                         |             0        |
| Q50  | sans_reponse   | Combien de semaines de congés payés a un salarié en France ?                                                                |           nan        |
| Q52  | sans_reponse   | Comment faire une rupture conventionnelle de mon CDI ?                                                                      |           nan        |
| Q55  | ambigue        | Combien est payée une heure supplémentaire ?                                                                                |             1        |
| Q56  | ambigue        | Au bout de combien de temps ai-je droit à une indemnité ?                                                                   |             1        |
| Q58  | ambigue        | Quel est l'âge minimum ?                                                                                                    |             0        |
| Q59  | ambigue        | Combien de temps peut durer un CDD ?                                                                                        |             0        |
| Q60  | ambigue        | Mon employeur peut-il me licencier ?                                                                                        |             0        |
