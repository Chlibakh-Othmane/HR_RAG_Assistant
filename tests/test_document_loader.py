"""
Tests du module document_loader.

Deux niveaux :
- tests UNITAIRES sur de petits exemples écrits à la main (rapides, sans PDF) :
  ils vérifient chaque règle de nettoyage isolément ;
- tests d'INTÉGRATION sur le vrai Code du travail (sautés si le PDF est absent) :
  ils vérifient le résultat global (589 articles, notes appariées...).

Lancement (PowerShell) :  .\\.venv\\Scripts\\python.exe -m pytest -v
"""

import pytest

from src import config
from src.document_loader import (
    build_corpus,
    extract_document,
    join_lines,
    load_manifest,
    normalize_line,
    parse_footnotes,
    quality_report,
)

# ----------------------------- tests unitaires -----------------------------

def test_normalize_line_apostrophe_et_espaces():
    assert normalize_line("l’article  12   ") == "l'article 12"


def test_join_lines_recolle_une_phrase_coupee():
    lines = ["Tout employeur occupant habituellement", "au minimum dix salariés", "est tenu."]
    assert join_lines(lines) == "Tout employeur occupant habituellement au minimum dix salariés est tenu."


def test_join_lines_garde_le_trait_d_union():
    # Cas réel : "ci-" en fin de ligne + "dessus" -> "ci-dessus" (et non "cidessus")
    assert join_lines(["prévues à l'article 43 ci-", "dessus, celui-ci"]) == "prévues à l'article 43 ci-dessus, celui-ci"


def test_puce_wingdings_seule_sur_sa_ligne():
    # Cas réel ACAPS : la puce U+F0A7 est une ligne à part, suivie du texte.
    assert join_lines([" ", "indemnités journalières ;"]) == "- indemnités journalières ;"


def test_join_lines_isole_les_titres_d_article():
    text = join_lines(["fin de l'article précédent", "Article 138", "Tout employeur"])
    assert text.splitlines() == ["fin de l'article précédent", "Article 138", "Tout employeur"]


def test_join_lines_liste_numerotee_mais_pas_les_montants():
    text = join_lines(["sont chargés :", "1. d'assurer", "l'application ;", "2.000 dirhams"])
    # "1." ouvre un élément de liste ; "2.000" est un montant -> recollé à la ligne précédente
    assert text.splitlines() == ["sont chargés :", "1. d'assurer l'application ;", "2.000 dirhams"]


def test_parse_footnotes_continuation_commencant_par_un_chiffre():
    # Cas réel p.94 : la 2e ligne de la note 36 commence par "1425", qui n'est pas un appel.
    lines = ["35 - Abrogé par la loi 48-06.", "36 Arrêté n° 344-05 du 29 Hijja", "1425 (9 Février 2005)."]
    notes = parse_footnotes(lines, {35, 36})
    assert [n["num"] for n in notes] == [35, 36]
    assert notes[1]["text"].endswith("1425 (9 Février 2005).")


# --------------------------- tests d'intégration ---------------------------

def _code_du_travail():
    meta = next((m for m in load_manifest() if m["doc_id"] == "code_travail_2011"), None)
    if meta is None or not (config.RAW_DOCS_DIR / meta["filename"]).exists():
        pytest.skip("PDF du Code du travail absent")
    return meta


@pytest.fixture(scope="module")
def pages():
    meta = _code_du_travail()
    pages, _profile = extract_document(config.RAW_DOCS_DIR / meta["filename"], meta)
    return pages


def test_tous_les_articles_sont_retrouves(pages):
    report = quality_report(pages)
    assert report["articles_premier_dernier"] == (1, 589)
    assert report["articles_manquants"] == []
    assert report["articles_en_double"] == []
    assert report["ordre_croissant"]


def test_appel_de_note_separe_du_numero_d_article(pages):
    # Sans traitement des exposants, on obtenait le faux "Article 25635".
    page94 = pages[93]["text"]
    assert "Article 256[^35]" in page94
    assert "25635" not in page94
    note35 = next(n for n in pages[93]["footnotes"] if n["num"] == 35)
    assert "Abrogé" in note35["text"]


def test_toutes_les_notes_sont_appariees(pages):
    report = quality_report(pages)
    assert report["notes_sans_numero"] == 0
    assert report["appels_sans_note"] == []


def test_metadonnees_et_date_de_version_conservees(pages):
    assert all(p["version_date"] == "2011-10-26" and p["doc_id"] == "code_travail_2011" for p in pages)
    assert "Version consolidée en date du 26 octobre 2011" in pages[0]["text"]
    assert all(p["page"] == i + 1 for i, p in enumerate(pages))


def test_build_corpus_verifie_le_sha256(tmp_path):
    _code_du_travail()
    reports = build_corpus(out_path=tmp_path / "pages.jsonl")
    assert "code_travail_2011" in reports
    assert (tmp_path / "pages.jsonl").stat().st_size > 0


# ------------------- généralisation aux autres documents -------------------

def _doc(doc_id):
    meta = next((m for m in load_manifest() if m["doc_id"] == doc_id), None)
    if meta is None or not (config.RAW_DOCS_DIR / meta["filename"]).exists():
        pytest.skip(f"{doc_id} absent")
    return extract_document(config.RAW_DOCS_DIR / meta["filename"], meta)


def test_cese_entete_courant_supprime_et_notes_8pt():
    pages, profile = _doc("cese_ipe_2021")
    assert profile["note_font_size"] == 8.0
    # Le titre courant ne doit plus polluer le corps des pages de contenu (13 et suivantes)
    assert all("quelles alternatives à la lumière" not in p["text"] for p in pages[12:])
    p13 = pages[12]
    assert "77 826[^1]" in p13["text"]
    assert p13["footnotes"][0]["num"] == 1
    assert [p["page"] for p in pages if p["is_toc"]] == [9]


def test_acaps_corps_12pt_non_pris_pour_des_notes():
    pages, profile = _doc("acaps_cnss")
    assert profile["note_font_size"] is None          # pas de notes dans ce document
    assert sum(p["n_chars"] for p in pages) > 4000     # tout le texte est dans le corps
    assert "- indemnités journalières" in pages[1]["text"]
