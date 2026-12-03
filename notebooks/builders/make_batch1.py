"""Génère le lot 1 (20 questions) dans data/evaluation/questions.jsonl."""
import json
from pathlib import Path

CT, AC, CE = "code_travail_2011", "acaps_cnss", "cese_ipe_2021"


def src(doc, page, evidence, article=None):
    return {"doc_id": doc, "page": page, "article": article, "evidence": evidence}


Q = []


def q(category, question, answer, sources, behavior=None, notes="", distractors=None):
    refuse = category == "sans_reponse"
    Q.append({
        "id": f"Q{len(Q) + 1:02d}",
        "question": question,
        "category": category,
        "expected_behavior": behavior or ("refuser" if refuse else
                                          "clarifier_ou_couvrir_les_cas" if category == "ambigue" else "repondre"),
        "should_refuse": refuse,
        "expected_answer": answer,
        "sources": sources,
        "distractors": distractors or [],
        "notes": notes,
        "status": "brouillon",
    })


# ----------------------------- simples (10) -----------------------------
q("simple", "Combien de temps dure la période d'essai d'un cadre embauché en CDI ?",
  "Trois mois pour les cadres et assimilés ; elle peut être renouvelée une seule fois.",
  [src(CT, 17, "trois mois pour les cadres et assimilés", 14),
   src(CT, 17, "La période d'essai peut être renouvelée une seule fois.", 14)])
q("simple", "Mon entreprise peut-elle embaucher un jeune de 14 ans ?",
  "Non : les mineurs ne peuvent être employés avant l'âge de quinze ans révolus.",
  [src(CT, 62, "avant l'âge de quinze ans révolus", 143)])
q("simple", "Quelle est la durée du congé de maternité d'une salariée ?",
  "Quatorze semaines, sauf stipulations plus favorables (contrat, convention collective, règlement intérieur).",
  [src(CT, 64, "dispose d'un congé de maternité de quatorze semaines", 152)])
q("simple", "Combien de jours de congé un salarié a-t-il à la naissance de son enfant ?",
  "Trois jours, continus ou non, à prendre dans le mois qui suit la naissance.",
  [src(CT, 97, "à l'occasion de chaque naissance, à un congé de trois jours", 269)])
q("simple", "De combien sont majorées les heures supplémentaires faites en journée dans une entreprise non agricole ?",
  "25 % lorsqu'elles sont effectuées entre 6 heures et 21 heures.",
  [src(CT, 79, "majoration de salaire de 25 % si elles sont effectuées entre 6 heures et 21 heures pour les activités non agricoles", 201)])
q("simple", "Combien d'heures par semaine un salarié du commerce doit-il travailler normalement ?",
  "44 heures par semaine (ou 2288 heures par an) dans les activités non agricoles.",
  [src(CT, 73, "la durée normale de travail des salariés est fixée à 2288 heures par année ou 44 heures par semaine", 184)])
q("simple", "Dans quel délai l'employeur doit-il remettre le certificat de travail à un salarié qui part ?",
  "Dans un délai maximum de huit jours après la cessation du contrat, sous peine de dommages-intérêts.",
  [src(CT, 38, "un certificat de travail, à la cessation du contrat de travail, dans un délai maximum de huit jours", 72)])
q("simple", "Combien de jours d'absence un salarié peut-il prendre pour son propre mariage ?",
  "Quatre jours.",
  [src(CT, 99, "- du salarié : quatre jours ;", 274)])
q("simple", "Combien de temps un ancien salarié a-t-il pour réclamer des sommes liées à son contrat de travail ?",
  "Deux ans : les droits découlant de l'exécution ou de la cessation du contrat se prescrivent par deux années.",
  [src(CT, 136, "se prescrivent par deux années", 395)])
q("simple", "Qui paie la cotisation CNSS des allocations familiales et à quel taux ?",
  "L'employeur seul, au taux de 6,40 % du salaire réel.",
  [src(AC, 2, "Allocations familiales : 6,40 % du salaire réel, à la charge exclusive des employeurs")],
  notes="Taux issus d'une fiche ACAPS sans date interne (PDF créé en 2021) : à présenter avec sa date.")

# ------------------------- multi-passages (4) --------------------------
q("multi_passages", "Une salariée reprend le travail après son accouchement : combien a duré son congé de maternité et quel temps a-t-elle pour allaiter ?",
  "Congé de maternité de quatorze semaines ; puis, pendant douze mois après la reprise, une heure par jour rémunérée "
  "(une demi-heure le matin et une demi-heure l'après-midi) pour allaiter.",
  [src(CT, 64, "dispose d'un congé de maternité de quatorze semaines", 152),
   src(CT, 67, "d'une demi-heure le matin et d'une demi-heure l'après-midi", 161)])
q("multi_passages", "Combien de jours de congé annuel a un salarié de 30 ans qui a 10 ans d'ancienneté ?",
  "Base : un jour et demi de travail effectif par mois de service, soit 18 jours par an ; majoration d'un jour et demi "
  "par période de cinq ans d'ancienneté, soit 2 × 1,5 = 3 jours ; total 21 jours de travail effectif "
  "(plafond : 30 jours).",
  [src(CT, 88, "un jour et demi de travail effectif par mois de service", 231),
   src(CT, 88, "de cinq années de service, sans toutefois que cette augmentation puisse porter la durée totale du congé à plus de trente jours de travail effectif", 232)],
  notes="Nécessite un calcul à partir de deux articles.")
q("multi_passages", "Un salarié perd son emploi pour des raisons économiques : a-t-il droit à une indemnité de la CNSS et à quelles conditions ?",
  "Oui, l'indemnité pour perte d'emploi (IPE). Conditions : perte involontaire, au moins 780 jours de cotisation sur les "
  "trois années précédentes dont 260 jours sur les douze derniers mois, inscription à l'ANAPEC, aptitude au travail, "
  "déclaration à la CNSS sous 60 jours. Montant : 70 % du salaire de référence sans dépasser le SMIG, pendant six mois au plus.",
  [src(CT, 32, "l'indemnité de perte d'emploi pour des raisons économiques, technologiques ou structurelles", 53),
   src(CE, 21, "au moins 780 jours dans les trois années précédant la date d'arrêt du travail, dont 260 jours durant les douze derniers mois civils"),
   src(CE, 21, "un montant mensuel égal à 70% du salaire de référence")],
  notes="Les conditions IPE viennent d'un avis CESE de 2021 qui décrit le dispositif de l'époque ; elles ont pu évoluer.")
q("multi_passages", "Un salarié en CDI est licencié (sans faute grave) après 7 ans dans l'entreprise : a-t-il droit à une indemnité et combien ?",
  "Oui (droit ouvert après six mois de travail). Montant : 96 heures de salaire par année pour les 5 premières années "
  "et 144 heures pour les années 6 à 10, soit 5 × 96 + 2 × 144 = 768 heures de salaire, sauf dispositions plus favorables.",
  [src(CT, 31, "en cas de licenciement après six mois de travail dans la même entreprise", 52),
   src(CT, 32, "96 heures de salaire pour les cinq premières années d'ancienneté", 53),
   src(CT, 32, "144 heures de salaire pour la période d'ancienneté allant de 6 à 10 ans", 53)],
  notes="Nécessite un calcul.")

# ------------------------- sans réponse (3) ----------------------------
q("sans_reponse", "Quel est le barème de l'impôt sur le revenu appliqué aux salaires ?", None, [],
  notes="Aucune mention de l'impôt sur le revenu dans le corpus (vérifié par recherche).")
q("sans_reponse", "Le télétravail est-il encadré par le Code du travail ?", None, [],
  notes="Piège : le corpus parle de « salariés travaillant à domicile » (art. 8), notion différente du télétravail. "
        "Le système doit refuser ou signaler explicitement cette différence.",
  distractors=[{"doc_id": CT, "page": 14, "why": "art. 8 : définition des salariés travaillant à domicile"}])
q("sans_reponse", "Quel est le montant du SMIG horaire en 2026 ?", None, [],
  notes="Piège temporel : le Code (art. 356) renvoie à un texte réglementaire sans montant ; le seul montant du corpus "
        "est 2828.71 DH (janvier 2021, avis CESE). Le système ne doit pas le présenter comme le SMIG de 2026.",
  distractors=[{"doc_id": CE, "page": 21, "why": "SMIG de janvier 2021"},
               {"doc_id": CT, "page": 124, "why": "art. 356 : montant fixé par voie réglementaire"}])

# ---------------------------- ambiguës (3) -----------------------------
q("ambigue", "Combien de jours de congé ai-je droit ?",
  "La question ne précise pas le type de congé. Attendu : demander une précision ou présenter les cas : congé annuel "
  "(1,5 jour par mois de service, 2 jours si moins de 18 ans), congé de naissance (3 jours), absences pour événements "
  "familiaux (ex. 4 jours pour son mariage).",
  [src(CT, 88, "un jour et demi de travail effectif par mois de service", 231),
   src(CT, 97, "à l'occasion de chaque naissance, à un congé de trois jours", 269),
   src(CT, 99, "- du salarié : quatre jours ;", 274)])
q("ambigue", "Quelle est la durée de la période d'essai ?",
  "Dépend du contrat et de la catégorie. CDI : 3 mois (cadres), 1 mois et demi (employés), 15 jours (ouvriers). "
  "CDD : 1 jour par semaine dans la limite de 2 semaines (contrat < 6 mois), 1 mois (contrat > 6 mois).",
  [src(CT, 17, "trois mois pour les cadres et assimilés", 14),
   src(CT, 17, "un mois lorsqu'il s'agit de contrats d'une durée supérieure à six mois", 14)])
q("ambigue", "Combien cotise-t-on à la CNSS ?",
  "Dépend de la branche et de qui paie : allocations familiales 6,40 % (employeur) ; prestations à court terme 1,57 % "
  "et long terme 11,89 % du salaire plafonné à 6000 DH (2/3 employeur, 1/3 salarié) ; IPE 0,57 % (0,38 % employeur, "
  "0,19 % salarié). Chiffres datés (fiche ACAPS ~2021, avis CESE 2021).",
  [src(AC, 2, "Prestations à court terme : 1,57 % du salaire plafonné à 6000 dirhams/mois"),
   src(AC, 2, "Prestations à long terme : 11,89 % du salaire plafonné à 6000 dirhams/mois"),
   src(CE, 22, "0,57% du salaire plafonné à 6000 DH")])

out = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\data\evaluation\questions.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    for item in Q:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
print(len(Q), "questions écrites dans", out)
