"""Génère les questions Q21-Q60 et les AJOUTE à data/evaluation/questions.jsonl."""
import json
from pathlib import Path

CT, AC, CE = "code_travail_2011", "acaps_cnss", "cese_ipe_2021"
OUT = Path(r"C:\Users\User\Documents\HR_RAG_Assistant\data\evaluation\questions.jsonl")
existing = [json.loads(l) for l in OUT.read_text(encoding="utf-8").splitlines() if l.strip()]
assert len(existing) == 20, len(existing)


def src(doc, page, evidence, article=None):
    return {"doc_id": doc, "page": page, "article": article, "evidence": evidence}


Q = []


def q(category, question, answer, sources, notes="", distractors=None):
    refuse = category == "sans_reponse"
    Q.append({
        "id": f"Q{len(existing) + len(Q) + 1:02d}",
        "question": question,
        "category": category,
        "expected_behavior": "refuser" if refuse else
                             "clarifier_ou_couvrir_les_cas" if category == "ambigue" else "repondre",
        "should_refuse": refuse,
        "expected_answer": answer,
        "sources": sources,
        "distractors": distractors or [],
        "notes": notes,
        "status": "brouillon",
    })


DATED_CESE = "Dispositif IPE décrit par l'avis CESE de 2021 : règles susceptibles d'avoir évolué."
DATED_ACAPS = "Fiche ACAPS sans date interne (PDF créé en 2021) : montants à présenter avec leur date."

# ----------------------------- simples (20) -----------------------------
q("simple", "Un salarié qui s'absente sans justification pendant 5 jours commet-il une faute grave ?",
  "Oui : l'absence non justifiée de plus de quatre jours ou de huit demi-journées sur une période de douze mois est une faute grave.",
  [src(CT, 28, "l'absence non justifiée du salarié pour plus de quatre jours ou de huit demi-journées pendant une période de douze mois", 39)])
q("simple", "Une entreprise qui vient d'ouvrir peut-elle embaucher en CDD, et pour combien de temps ?",
  "Oui, hors secteur agricole : pour une période maximale d'un an renouvelable une seule fois ; au-delà, le contrat devient à durée indéterminée.",
  [src(CT, 18, "pour une période maximum d'une année renouvelable une seule fois", 17)])
q("simple", "Dans quel délai l'employeur doit-il entendre un salarié avant de le licencier pour une faute ?",
  "Dans un délai ne dépassant pas huit jours à compter de la constatation de l'acte reproché, en présence du délégué des salariés ou du représentant syndical choisi par le salarié.",
  [src(CT, 34, "dans un délai ne dépassant pas huit jours à compter de la date de constatation de l'acte qui lui est imputé", 62)])
q("simple", "Mon patron peut-il me faire travailler 7 jours sur 7 ?",
  "Non : un repos hebdomadaire d'au moins vingt-quatre heures, de minuit à minuit, est obligatoire.",
  [src(CT, 81, "un repos hebdomadaire d'au moins vingt-quatre heures allant de minuit à minuit", 205)])
q("simple", "À partir de combien de salariés une entreprise doit-elle avoir un règlement intérieur ?",
  "À partir de dix salariés employés habituellement ; il doit être établi dans les deux années suivant l'ouverture et approuvé par l'autorité chargée du travail.",
  [src(CT, 60, "Tout employeur occupant habituellement au minimum dix salariés", 138)])
q("simple", "Un contrat de travail peut-il prévoir un préavis de seulement 3 jours ?",
  "Non : toute clause fixant le délai de préavis à moins de huit jours est nulle.",
  [src(CT, 30, "Est nulle, dans tous les cas, toute clause fixant le délai de préavis à moins de huit jours.", 43)])
q("simple", "Quelle formalité doit respecter un salarié qui veut démissionner d'un CDI ?",
  "La démission doit porter la signature du salarié légalisée par l'autorité compétente ; il doit respecter le préavis.",
  [src(CT, 25, "au moyen d'une démission portant la signature légalisée par l'autorité compétente", 34)])
q("simple", "Après combien d'années un salarié a-t-il droit à une prime d'ancienneté et de combien ?",
  "Après deux ans de service : 5 % du salaire versé (puis 10 % après 5 ans, 15 % après 12 ans, 20 % après 20 ans, 25 % après 25 ans).",
  [src(CT, 121, "5% du salaire versé, après deux ans de service", 350)])
q("simple", "Combien de jours d'absence un salarié a-t-il en cas de décès de son conjoint ?",
  "Trois jours.",
  [src(CT, 99, "d'un conjoint, d'un enfant, d'un petit-enfant, d'un ascendant du salarié ou d'un enfant issu d'un précédent mariage du conjoint du salarié : trois jours", 274)])
q("simple", "À partir de quelle heure parle-t-on de travail de nuit dans une usine ?",
  "Dans les activités non agricoles, le travail de nuit est celui exécuté entre 21 heures et 6 heures.",
  [src(CT, 70, "est considéré comme travail de nuit tout travail exécuté entre 21 heures et 6 heures", 172)])
q("simple", "À partir de quel effectif faut-il élire des délégués des salariés ?",
  "Dans tout établissement employant habituellement au moins dix salariés permanents.",
  [src(CT, 147, "employant habituellement au moins dix salariés permanents, des délégués des salariés", 430)])
q("simple", "À quel âge peut-on partir à la retraite à la CNSS et avec combien de jours cotisés ?",
  "À 60 ans, en justifiant d'au moins 3240 jours d'assurance (55 ans pour les mineurs ayant travaillé au fond au moins 5 ans).",
  [src(AC, 2, "l'assuré doit justifier à l'âge de départ en retraite (60 ans), d'une période d'assurance d'au moins 3240 jours")],
  notes=DATED_ACAPS)
q("simple", "Quel est le montant minimum d'une pension de retraite CNSS ?",
  "1.000 dirhams par mois (pension minimum), selon la fiche ACAPS.",
  [src(AC, 3, "ni inférieur à 1.000,00 dirhams par mois (pension minimum)")],
  notes=DATED_ACAPS)
q("simple", "Peut-on partir à la retraite avant 60 ans au régime CNSS ?",
  "Oui, à partir de 55 ans, à la demande du salarié qui réunit 3240 jours de cotisations et avec l'autorisation de son employeur, qui paie une prime unique.",
  [src(AC, 3, "Le départ à la retraite peut être anticipé à partir de l'âge de 55 ans")],
  notes=DATED_ACAPS)
q("simple", "Dans quel délai faut-il signaler à la CNSS la perte de son emploi pour toucher l'IPE ?",
  "Dans un délai de 60 jours, sauf force majeure, sous peine de perte du droit à l'IPE.",
  [src(CE, 21, "La notification à la CNSS de la perte d'emploi dans un délai de 60 jours")],
  notes=DATED_CESE)
q("simple", "Combien de temps un salarié a-t-il pour contester le reçu pour solde de tout compte ?",
  "Le reçu doit mentionner un délai de forclusion de 60 jours.",
  [src(CT, 39, "le délai de forclusion fixé à 60 jours", 74)])
q("simple", "Une salariée harcelée sexuellement par son employeur peut-elle quitter son poste sans perdre ses droits ?",
  "Oui : le harcèlement sexuel est une faute grave de l'employeur ; quitter son travail pour ce motif, lorsque la faute est établie, est assimilé à un licenciement abusif.",
  [src(CT, 28, "3. le harcèlement sexuel ;", 40),
   src(CT, 28, "Est assimilé à un licenciement abusif, le fait pour le salarié de quitter son travail", 40)])
q("simple", "Dans quel délai la lettre de licenciement doit-elle être remise au salarié ?",
  "Dans les 48 heures suivant la décision, en mains propres contre reçu ou par lettre recommandée avec accusé de réception.",
  [src(CT, 34, "dans un délai de 48 heures suivant la date à laquelle la décision précitée a été prise", 63)])
q("simple", "Combien de temps un salarié licencié a-t-il pour saisir le tribunal ?",
  "90 jours à compter de la réception de la décision de licenciement, sous peine de déchéance.",
  [src(CT, 35, "dans un délai de 90 jours à compter de la date de réception par le salarié de la décision de licenciement", 65)])
q("simple", "Mon employeur peut-il me licencier parce que je suis enceinte ?",
  "Non : il ne peut rompre le contrat pendant la grossesse attestée par certificat médical ni durant les quatorze semaines suivant l'accouchement, sauf faute grave ou autre motif légal (sans notification pendant la suspension du contrat).",
  [src(CT, 66, "pendant la période de grossesse et durant les quatorze semaines suivant l'accouchement", 159)])

# ------------------------- multi-passages (6) --------------------------
q("multi_passages", "Mon salarié est absent sans justification depuis 5 jours : puis-je le licencier et quelle procédure dois-je suivre ?",
  "C'est une faute grave (absence injustifiée de plus de quatre jours sur douze mois). Avant le licenciement, il doit être entendu dans un délai "
  "de huit jours après la constatation des faits, en présence d'un délégué ou représentant syndical ; un procès-verbal est dressé. "
  "La décision lui est remise dans les 48 heures.",
  [src(CT, 28, "l'absence non justifiée du salarié pour plus de quatre jours ou de huit demi-journées pendant une période de douze mois", 39),
   src(CT, 34, "dans un délai ne dépassant pas huit jours à compter de la date de constatation de l'acte qui lui est imputé", 62),
   src(CT, 34, "dans un délai de 48 heures suivant la date à laquelle la décision précitée a été prise", 63)])
q("multi_passages", "Je pense avoir été licencié abusivement : combien puis-je obtenir et dans quel délai dois-je agir ?",
  "Après échec de la conciliation, le tribunal peut ordonner la réintégration ou des dommages-intérêts d'un mois et demi de salaire par année "
  "(ou fraction) de travail, plafonnés à 36 mois. L'action doit être engagée dans les 90 jours suivant la réception de la décision de licenciement.",
  [src(CT, 29, "sans toutefois dépasser le plafond de 36 mois", 41),
   src(CT, 35, "dans un délai de 90 jours à compter de la date de réception par le salarié de la décision de licenciement", 65)],
  notes="La base « un mois et demi par année » est en bas de la page 28 ; le plafond est page 29.")
q("multi_passages", "À quelles conditions puis-je toucher une retraite de la CNSS et combien vais-je percevoir ?",
  "Conditions : 60 ans et au moins 3240 jours d'assurance. Montant : 50 % du salaire moyen mensuel des 96 derniers mois déclarés, "
  "avec un minimum de 1.000 DH par mois et un plafond de 70 % de l'assiette de liquidation.",
  [src(AC, 2, "l'assuré doit justifier à l'âge de départ en retraite (60 ans), d'une période d'assurance d'au moins 3240 jours"),
   src(AC, 3, "Le montant de la pension est égal à 50 % du salaire moyen mensuel")],
  notes=DATED_ACAPS)
q("multi_passages", "J'ai droit à combien de jours pour la naissance de mon enfant, et qui me les paie ?",
  "Trois jours. L'indemnité (égale à la rémunération) est versée par l'employeur à la paie suivant la remise du bulletin de naissance ; "
  "l'employeur se fait rembourser par la CNSS dans la limite des cotisations mensuelles versées.",
  [src(CT, 97, "à l'occasion de chaque naissance, à un congé de trois jours", 269),
   src(CT, 98, "L'employeur se fait rembourser ladite indemnité par la Caisse Nationale de Sécurité Sociale", 270)])
q("multi_passages", "Je suis employé, payé au mois, en période d'essai depuis 3 semaines : mon employeur peut-il me renvoyer du jour au lendemain ?",
  "Non, sauf faute grave : après une semaine de travail, la rupture de la période d'essai exige un préavis de huit jours pour un salarié payé au mois. "
  "Sa période d'essai d'employé en CDI est d'un mois et demi.",
  [src(CT, 17, "huit jours avant la rupture s'il est payé au mois", 13),
   src(CT, 17, "un mois et demi pour les employés", 14)])
q("multi_passages", "Un salarié décède : qu'est-ce que sa famille peut percevoir au titre de l'employeur et de la CNSS ?",
  "L'employeur verse aux ayants droit l'indemnité compensatrice du congé annuel non pris. La CNSS attribue une pension de survivants au conjoint "
  "et aux enfants à charge (si l'assuré remplissait les conditions d'une pension de vieillesse), égale à 50 % de la pension à laquelle il avait droit.",
  [src(CT, 94, "il est versé à ses ayants droit par l'employeur l'indemnité compensatrice du congé", 257),
   src(AC, 3, "est de 50 % du montant de la pension d'invalidité ou de vieillesse")],
  notes=DATED_ACAPS)

# ------------------------- sans réponse (7) ----------------------------
q("sans_reponse", "Mon entreprise doit-elle m'affilier à la CIMR pour la retraite complémentaire ?", None, [],
  notes="Absent : recherches « CIMR », « retraite complémentaire », « caisse interprofessionnelle » = 0 résultat.")
q("sans_reponse", "Mon employeur est-il obligé de me fournir des tickets restaurant ou une mutuelle ?", None, [],
  notes="Absent : « mutuelle », « ticket », « titre-restaurant », « restauration » = 0 résultat.")
q("sans_reponse", "Ai-je droit à un congé sabbatique ?", None, [],
  notes="Absent : « sabbatique », « congé sans solde », « disponibilité pour convenance » = 0 résultat.")
q("sans_reponse", "Combien de semaines de congés payés a un salarié en France ?", None, [],
  notes="Hors périmètre (droit français). Piège : l'avis CESE cite la France, mais pour l'assurance chômage.",
  distractors=[{"doc_id": CE, "page": 29, "why": "cotisation chômage en France"},
               {"doc_id": CE, "page": 36, "why": "durée d'indemnisation chômage en France"}])
q("sans_reponse", "Quel est le taux de cotisation de l'AMO prélevé sur mon salaire ?", None, [],
  notes="Absent : l'AMO est citée (CESE p. 16, 21) mais aucun taux n'est donné (recherches « AMO ... % » = 0).",
  distractors=[{"doc_id": CE, "page": 21, "why": "maintien de la couverture AMO pendant l'IPE"},
               {"doc_id": AC, "page": 2, "why": "taux CNSS des autres branches"}])
q("sans_reponse", "Comment faire une rupture conventionnelle de mon CDI ?", None, [],
  notes="Absent : « rupture conventionnelle », « commun accord ... rupture » = 0. Le Code traite de la démission et du licenciement, pas d'une rupture négociée.",
  distractors=[{"doc_id": CT, "page": 25, "why": "art. 34 : démission"}])
q("sans_reponse", "Dans quel délai dois-je déclarer un accident du travail ?", None, [],
  notes="Absent : régi par la loi 18-12, hors corpus. Le Code (art. 272) cite l'accident du travail sans délai de déclaration.",
  distractors=[{"doc_id": CT, "page": 98, "why": "art. 272 : absence pour maladie ou accident"}])

# ---------------------------- ambiguës (7) -----------------------------
q("ambigue", "Quelle est la durée du préavis ?",
  "Dépend de la situation : pendant la période d'essai (après une semaine), 2 jours (payé à la journée/semaine/quinzaine) ou 8 jours (payé au mois) ; "
  "pour un CDI, le préavis est fixé par les textes, le contrat, la convention ou les usages, jamais moins de huit jours.",
  [src(CT, 17, "huit jours avant la rupture s'il est payé au mois", 13),
   src(CT, 30, "Est nulle, dans tous les cas, toute clause fixant le délai de préavis à moins de huit jours.", 43)])
q("ambigue", "Combien est payée une heure supplémentaire ?",
  "Dépend de l'heure, du secteur et du jour : +25 % de jour (6h-21h non agricole), +50 % de nuit ; +50 % et +100 % si effectuées le jour du repos hebdomadaire.",
  [src(CT, 79, "majoration de salaire de 25 % si elles sont effectuées entre 6 heures et 21 heures pour les activités non agricoles", 201),
   src(CT, 79, "La majoration est portée respectivement à 50 % et à 100 %", 201)])
q("ambigue", "Au bout de combien de temps ai-je droit à une indemnité ?",
  "Dépend de l'indemnité : indemnité de licenciement après six mois dans l'entreprise (CDI) ; IPE après 780 jours de cotisation sur trois ans dont 260 sur les douze derniers mois.",
  [src(CT, 31, "en cas de licenciement après six mois de travail dans la même entreprise", 52),
   src(CE, 21, "au moins 780 jours dans les trois années précédant la date d'arrêt du travail, dont 260 jours durant les douze derniers mois civils")],
  notes=DATED_CESE)
q("ambigue", "Combien de jours d'absence pour un décès ?",
  "Dépend du lien de parenté : trois jours (conjoint, enfant, petit-enfant, ascendant) ; deux jours (frère, sœur, frère ou sœur du conjoint, ascendant du conjoint).",
  [src(CT, 99, "d'un conjoint, d'un enfant, d'un petit-enfant, d'un ascendant du salarié ou d'un enfant issu d'un précédent mariage du conjoint du salarié : trois jours", 274),
   src(CT, 99, "d'un frère, d'une sœur du salarié, d'un frère ou d'une sœur du conjoint de celui-ci ou d'un ascendant du conjoint : deux jours", 274)])
q("ambigue", "Quel est l'âge minimum ?",
  "Imprécis : âge minimum pour travailler = 15 ans révolus ; âge de la retraite CNSS = 60 ans (anticipation possible dès 55 ans).",
  [src(CT, 62, "avant l'âge de quinze ans révolus", 143),
   src(AC, 2, "l'assuré doit justifier à l'âge de départ en retraite (60 ans), d'une période d'assurance d'au moins 3240 jours")])
q("ambigue", "Combien de temps peut durer un CDD ?",
  "Dépend du cas : ouverture d'entreprise ou nouveau produit (hors agriculture) = un an maximum renouvelable une fois ; secteur agricole = six mois renouvelables "
  "dans la limite de deux ans ; sinon, le CDD est lié au motif (remplacement, accroissement temporaire, saisonnier).",
  [src(CT, 18, "pour une période maximum d'une année renouvelable une seule fois", 17),
   src(CT, 19, "pour une durée de six mois renouvelable à condition que la durée des contrats conclus ne dépasse pas deux ans", 17)])
q("ambigue", "Mon employeur peut-il me licencier ?",
  "Trop général : cela dépend du motif et de la procédure. Un licenciement pour faute grave est possible (liste de l'art. 39) après audition du salarié "
  "sous huit jours ; hors faute grave, préavis et, après six mois en CDI, indemnité de licenciement.",
  [src(CT, 27, "Sont considérées comme fautes graves pouvant provoquer le licenciement du salarié", 39),
   src(CT, 34, "dans un délai ne dépassant pas huit jours à compter de la date de constatation de l'acte qui lui est imputé", 62),
   src(CT, 31, "en cas de licenciement après six mois de travail dans la même entreprise", 52)])

assert len(Q) == 40, len(Q)
with open(OUT, "a", encoding="utf-8") as f:
    for item in Q:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
print(len(Q), "questions ajoutées ->", len(existing) + len(Q), "au total")
