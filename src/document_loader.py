"""
Chargement et nettoyage du corpus documentaire.

Rôle dans le pipeline RAG
-------------------------
    PDF bruts  --(ce module)-->  pages propres + métadonnées  -->  chunking  -->  embeddings ...

Chaque page extraite devient un enregistrement JSON contenant :
    - le texte nettoyé de la page,
    - ses notes de bas de page (séparées du corps du texte),
    - les métadonnées du document (titre, source, date de version...) issues du manifeste.

Pourquoi travailler PAGE PAR PAGE ?
    Les citations doivent indiquer une page. Si on concaténait tout le PDF dès
    maintenant, on perdrait cette information. Le chunking (étape suivante)
    partira de ces pages et conservera le numéro de page de chaque chunk.

Principe de généralisation
    Chaque PDF a sa propre mise en page (Code du travail : corps 14 pt / notes
    12 pt ; fiche ACAPS : corps 12 pt ; avis CESE : corps 11 pt / notes 8 pt).
    Aucun seuil de taille n'est donc codé en dur : il est MESURÉ sur chaque
    document (taille des notes, en-têtes répétés).

Utilisation (PowerShell, depuis la racine du projet) :
    .\\.venv\\Scripts\\python.exe -m src.document_loader
"""

from __future__ import annotations

import collections
import csv
import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path

import pymupdf  # PyMuPDF : lecture des PDF, accès au texte ET à la mise en forme (police, taille)

from src import config

# ---------------------------------------------------------------------------
# Paramètres d'extraction (relatifs, valables pour tous les documents)
# ---------------------------------------------------------------------------

# Dans PyMuPDF, chaque "span" (morceau de texte de même style) a un champ
# `flags` ; le bit 0 vaut 1 quand le texte est en exposant (superscript).
SUPERSCRIPT_FLAG = 1

# Texte minuscule (< 6 pt) : étiquettes d'axes et valeurs des graphiques (avis CESE).
# Hors de leur graphique, ces nombres isolés n'ont aucun sens -> ignorés.
TINY_FONT_SIZE = 6.0

# En-têtes / pieds de page : 10 % du haut et du bas de la page.
MARGIN_ZONE = 0.10

# Une ligne de marge présente sur au moins 20 % des pages (et 3 pages minimum)
# est un en-tête ou pied de page répété (ex. titre courant du rapport CESE).
REPEAT_MIN_RATIO = 0.20
REPEAT_MIN_PAGES = 3

# Les notes de bas de page sont dans la moitié basse de la page.
NOTE_ZONE_START = 0.50

# Tolérance (en points) pour reconnaître la taille de police des notes.
NOTE_SIZE_TOLERANCE = 0.3

# ---------------------------------------------------------------------------
# Expressions régulières
# ---------------------------------------------------------------------------

# Ligne qui est UNIQUEMENT un titre d'article : "Article 138", "Article premier",
# éventuellement suivi d'un appel de note "[^35]".
ARTICLE_LINE_RE = re.compile(r"^Article\s+(premier|\d+)\s*(\[\^\d+\])?\s*$")

# Titres de niveau supérieur. [IVXLl] tolère la coquille "Chapitre Il" observée dans le PDF.
HEADING_RE = re.compile(
    r"^(Livre|Titre|Chapitre|Section|Sous-section)\s+(premier|PREMIER|préliminaire|[IVXLl]+)\b"
)

# Début d'élément de liste : "- ", "1° ", "2) ", "1. ", "a) "
# ("\d+\.\s" exige un espace après le point : "2.000 dirhams" n'est PAS une liste.)
LIST_ITEM_RE = re.compile(r"^([-–]\s|\d+\s?[°)]\s?|\d+\.\s|[a-z]\)\s)")

# Début d'une note de bas de page : "35 - Abrogé par..." ou "36 Arrêté du ..."
FOOTNOTE_START_RE = re.compile(r"^(\d+)\s*-?\s+(.*)$")

# Puces : "•", "■", et caractères des polices Symbol/Wingdings (zone Unicode privée
# U+F000-U+F0FF, ex. U+F0A7 dans la fiche ACAPS) -> remplacées par "- ".
BULLET_RE = re.compile(r"^[•■▪●-]\s*")

# Points de conduite d'un sommaire : "Synthèse ........ 13"
DOT_LEADER_RE = re.compile(r"\.{5,}")


# ---------------------------------------------------------------------------
# 1. Manifeste et intégrité
# ---------------------------------------------------------------------------

def load_manifest(path: Path = config.CORPUS_MANIFEST) -> list[dict]:
    """Lit le manifeste CSV : une ligne = un document du corpus avec ses métadonnées."""
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: Path) -> str:
    """Empreinte SHA-256 du fichier : prouve que le document n'a pas changé depuis son téléchargement."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):  # lecture par blocs de 1 Mo
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 2. Nettoyage du texte
# ---------------------------------------------------------------------------

def normalize_line(line: str) -> str:
    """
    Normalise une ligne :
    - NFC : une seule représentation Unicode pour les lettres accentuées
      ("é" précomposé plutôt que "e" + accent combinant) ;
    - apostrophe typographique ’ -> ' (sinon "l’article" et "l'article" diffèrent) ;
    - puces (•, ■, Wingdings) -> "- " ;
    - espaces insécables, tabulations et espaces multiples -> un seul espace.
    """
    line = unicodedata.normalize("NFC", line)
    line = line.replace("’", "'").replace(" ", " ").replace(" ", " ")
    line = re.sub(r"\s+", " ", line).strip()
    return BULLET_RE.sub("- ", line).strip()


def is_structural(line: str) -> bool:
    """Vrai si la ligne est un titre d'article ou de partie (Livre, Titre, Chapitre...)."""
    return bool(ARTICLE_LINE_RE.match(line) or HEADING_RE.match(line))


def join_lines(lines: list[str]) -> str:
    """
    Reconstruit les paragraphes à partir des lignes visuelles du PDF.

    Problème : dans un PDF, un retour à la ligne est purement visuel.
    "est tenu, dans les deux années" / "suivant l'ouverture" forment UNE phrase.
    Si on garde ces retours, le chunking structurel et les embeddings voient
    des fragments artificiels.

    Règle : on garde un retour à la ligne seulement s'il a un sens logique
      - avant/après un titre (Article, Chapitre...),
      - avant un élément de liste,
      - après une fin de phrase (. : ;).
    Sinon on recolle avec un espace ; si la ligne finit par "-", on recolle
    SANS espace en gardant le tiret ("ci-" + "dessus" -> "ci-dessus") : on a
    vérifié que les 26 tirets de fin de ligne du Code sont de vrais traits d'union.
    """
    out: list[str] = []
    for raw in lines:
        line = normalize_line(raw)
        if not line:
            continue
        if not out:
            out.append(line)
            continue
        prev = out[-1]
        if (
            is_structural(line)
            or is_structural(prev)
            or LIST_ITEM_RE.match(line)
            or prev.endswith((".", ":", ";"))
        ):
            out.append(line)                 # nouveau paragraphe
        elif prev.endswith("-") and prev != "-" and not prev.endswith(" -"):
            # (prev == "-" : puce seule sur sa ligne, cas ACAPS -> on garde l'espace)
            out[-1] = prev + line            # trait d'union conservé
        else:
            out[-1] = prev + " " + line      # même paragraphe
    return "\n".join(out)


def parse_footnotes(note_lines: list[str], page_refs: set[int]) -> list[dict]:
    """
    Regroupe les lignes de notes en notes numérotées.

    Une ligne commence une nouvelle note seulement si elle débute par un numéro
    qui a été APPELÉ (page_refs). Sinon c'est la suite de la note précédente :
    ex. "1425 (9 Février 2005)..." commence par un chiffre mais continue la
    note 36. Une note sans appel identifié reçoit num=None.
    """
    notes: list[dict] = []
    for line in note_lines:
        m = FOOTNOTE_START_RE.match(line)
        if m and int(m.group(1)) in page_refs:
            notes.append({"num": int(m.group(1)), "lines": [m.group(2)]})
        elif notes:
            notes[-1]["lines"].append(line)
        else:
            notes.append({"num": None, "lines": [line]})
    return [{"num": n["num"], "text": join_lines(n["lines"]).replace("\n", " ")} for n in notes]


# ---------------------------------------------------------------------------
# 3. Lecture brute d'une page (passe 1)
# ---------------------------------------------------------------------------

def read_page_lines(page: pymupdf.Page) -> dict:
    """
    Lit une page en exploitant la MISE EN FORME, pas seulement le texte brut.

    get_text("dict") renvoie une hiérarchie blocs > lignes > spans ; chaque span
    connaît sa taille de police et ses drapeaux (gras, exposant...). Cela permet :
      - d'isoler les appels de note en exposant ("Article 256" + "35") au lieu
        d'obtenir le faux numéro "Article 25635" ;
      - de mémoriser la taille et la position de chaque ligne, utilisées ensuite
        pour séparer corps, notes, en-têtes et pieds de page.

    Renvoie {"lines": [{"text", "size", "y"}], "refs": [numéros de notes appelées]}
    où y est la position verticale relative (0 = haut, 1 = bas de la page).
    """
    lines: list[dict] = []
    refs: list[int] = []
    height = page.rect.height

    # sort=True : lignes triées dans l'ordre de lecture (haut -> bas, gauche -> droite)
    for block in page.get_text("dict", sort=True)["blocks"]:
        if block.get("type") != 0:          # 0 = bloc texte, 1 = image
            continue
        for line in block["lines"]:
            parts: list[str] = []
            sizes: list[float] = []
            for span in line["spans"]:
                txt = span["text"]
                stripped = txt.strip()
                if stripped and (span["flags"] & SUPERSCRIPT_FLAG) and stripped.isdigit():
                    refs.append(int(stripped))
                    parts.append(f"[^{stripped}]")   # marqueur de note (syntaxe Markdown)
                    continue
                if stripped and span["size"] < TINY_FONT_SIZE:
                    continue                          # étiquette de graphique
                parts.append(txt)
                if stripped:
                    sizes.append(span["size"])
            text = normalize_line("".join(parts))
            if text:
                lines.append({
                    "text": text,
                    "size": round(max(sizes), 1) if sizes else None,
                    "y": line["bbox"][1] / height,
                })
    return {"lines": lines, "refs": refs}


# ---------------------------------------------------------------------------
# 4. Mesures à l'échelle du document
# ---------------------------------------------------------------------------

def _in_margin(y: float) -> bool:
    return y < MARGIN_ZONE or y > 1 - MARGIN_ZONE


def _margin_key(text: str) -> str:
    """Clé de comparaison : les chiffres sont neutralisés ("Page 12" == "Page 13")."""
    return re.sub(r"\d+", "#", text)


def detect_repeated_margin_lines(raw_pages: list[dict]) -> set[str]:
    """
    En-têtes et pieds de page = lignes de marge qui se répètent sur beaucoup de pages.
    Méthode classique en analyse de documents : un titre courant apparaît à la même
    place sur presque toutes les pages, alors qu'une phrase de contenu ne se répète pas.

    Les titres structurels (Article, Chapitre...) sont exclus : "Article 137" en haut
    d'une page devient "Article #" et se "répète" sur de nombreuses pages, sans être
    un en-tête (régression détectée par le rapport qualité : 533 articles au lieu de 589).
    """
    counts: collections.Counter = collections.Counter()
    for rp in raw_pages:
        counts.update({
            _margin_key(l["text"]) for l in rp["lines"]
            if _in_margin(l["y"]) and not is_structural(l["text"])
        })
    threshold = max(REPEAT_MIN_PAGES, math.ceil(REPEAT_MIN_RATIO * len(raw_pages)))
    return {k for k, n in counts.items() if n >= threshold}


def detect_note_font_size(raw_pages: list[dict]) -> float | None:
    """
    Taille de police des notes de bas de page, mesurée sur le document :
    taille la plus fréquente parmi les lignes du bas de page qui commencent par
    un numéro de note APPELÉ sur la même page. None si le document n'a pas de notes.
    """
    counts: collections.Counter = collections.Counter()
    for rp in raw_pages:
        refs = set(rp["refs"])
        for l in rp["lines"]:
            m = FOOTNOTE_START_RE.match(l["text"])
            if m and int(m.group(1)) in refs and l["y"] > NOTE_ZONE_START and l["size"]:
                counts[l["size"]] += 1
    return counts.most_common(1)[0][0] if counts else None


# ---------------------------------------------------------------------------
# 5. Document complet (passe 2) et corpus
# ---------------------------------------------------------------------------

# Métadonnées du manifeste recopiées dans CHAQUE page (traçabilité autonome).
DOC_FIELDS = ("doc_id", "title", "doc_type", "publisher", "source_url", "version_date")


def extract_document(pdf_path: Path, doc_meta: dict) -> tuple[list[dict], dict]:
    """
    Extrait toutes les pages d'un PDF et y attache les métadonnées du document.

    Passe 1 : lecture brute de toutes les pages (texte, taille, position).
    Mesures : en-têtes/pieds répétés, taille de police des notes.
    Passe 2 : classement de chaque ligne -> numéro de page / marge répétée / note / corps.

    Gestion des notes qui débordent d'une page à l'autre (observé dans le Code
    du travail, pages 69-70, 84-85, 94-95, 165-166, 179-180) :
      - une note appelée page N peut être imprimée page N+1 : on accepte donc
        aussi les appels de la page précédente restés sans note ("pending") ;
      - une page peut commencer par la SUITE d'une note : ces lignes sans numéro
        sont rattachées à la dernière note de la page précédente ;
      - s'il n'y a aucune note précédente, ce texte n'est pas une note
        (ex. sous-titre de la page de garde) : il retourne dans le corps.

    Renvoie (pages, profil) ; le profil décrit les mesures faites sur le document.
    """
    with pymupdf.open(pdf_path) as doc:
        raw_pages = [read_page_lines(page) for page in doc]

    repeated = detect_repeated_margin_lines(raw_pages)
    note_size = detect_note_font_size(raw_pages)
    profile = {"note_font_size": note_size, "repeated_margin_lines": sorted(repeated),
               "removed_margin_lines": 0}

    records: list[dict] = []
    pending_refs: set[int] = set()
    for i, rp in enumerate(raw_pages):
        body_lines, note_lines, printed_page = [], [], None
        for l in rp["lines"]:
            text, size, y = l["text"], l["size"], l["y"]
            if _in_margin(y) and text.isdigit():
                printed_page = int(text)             # numéro imprimé ("- 94 -", "13")
                continue
            if _in_margin(y) and _margin_key(text) in repeated:
                profile["removed_margin_lines"] += 1  # en-tête / pied de page répété
                continue
            is_note = (
                note_size is not None and size is not None
                and abs(size - note_size) <= NOTE_SIZE_TOLERANCE
                and y > NOTE_ZONE_START
            )
            (note_lines if is_note else body_lines).append(text)

        refs = set(rp["refs"])
        notes = parse_footnotes(note_lines, refs | pending_refs)
        if notes and notes[0]["num"] is None:
            orphan = notes.pop(0)
            prev_notes = records[-1]["footnotes"] if records else []
            if prev_notes:
                prev_notes[-1]["text"] += " " + orphan["text"]   # suite de note
            else:
                body_lines.append(orphan["text"])                # pas une note
        pending_refs = (refs | pending_refs) - {n["num"] for n in notes}

        text = join_lines(body_lines)
        # Page de sommaire : nombreuses lignes à points de conduite. On la marque
        # (le chunking pourra l'exclure : elle "ressemble" à tout sans rien dire).
        is_toc = len(DOT_LEADER_RE.findall(text)) >= 5
        text = DOT_LEADER_RE.sub(" … ", text)

        rec = {k: doc_meta[k] for k in DOC_FIELDS}
        rec["page"] = i + 1                      # page physique du PDF (1 = première)
        rec["printed_page"] = printed_page
        rec["is_toc"] = is_toc
        rec["text"] = text
        rec["footnotes"] = notes
        rec["footnote_refs"] = rp["refs"]
        rec["n_chars"] = len(text)
        records.append(rec)
    return records, profile


def article_numbers(pages: list[dict]) -> list[int]:
    """Numéros d'articles trouvés, dans l'ordre ("Article premier" -> 1)."""
    nums = []
    for p in pages:
        for line in p["text"].splitlines():
            m = ARTICLE_LINE_RE.match(line)
            if m:
                nums.append(1 if m.group(1) == "premier" else int(m.group(1)))
    return nums


def quality_report(pages: list[dict]) -> dict:
    """
    Contrôles automatiques de l'extraction. Ils ne prouvent pas que tout est
    parfait, mais détectent les défauts typiques (pages vides, numérotation
    cassée, notes orphelines, page imprimée décalée).
    """
    nums = article_numbers(pages)
    all_refs = [r for p in pages for r in p["footnote_refs"]]
    all_notes = [n for p in pages for n in p["footnotes"]]
    found = set(nums)
    return {
        "pages": len(pages),
        "caracteres_total": sum(p["n_chars"] for p in pages),
        "pages_vides(<50 car.)": [p["page"] for p in pages if p["n_chars"] < 50],
        "pages_sommaire": [p["page"] for p in pages if p["is_toc"]],
        "pages_num_imprime_different": [
            p["page"] for p in pages if p["printed_page"] not in (None, p["page"])
        ],
        "articles_trouves": len(nums),
        "articles_premier_dernier": (min(nums), max(nums)) if nums else None,
        "articles_manquants": [n for n in range(1, max(nums) + 1) if n not in found] if nums else [],
        "articles_en_double": sorted({n for n in nums if nums.count(n) > 1}),
        "ordre_croissant": nums == sorted(nums),
        "appels_de_note": len(all_refs),
        "notes_extraites": len(all_notes),
        "notes_sans_numero": sum(1 for n in all_notes if n["num"] is None),
        "appels_sans_note": sorted(set(all_refs) - {n["num"] for n in all_notes}),
    }


def save_jsonl(records: list[dict], path: Path) -> None:
    """JSON Lines : un objet JSON par ligne. Lisible, ajout facile, chargement ligne à ligne."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_corpus(out_path: Path = config.PROCESSED_DIR / "pages.jsonl") -> dict[str, dict]:
    """
    Pipeline complet : manifeste -> vérification SHA-256 -> extraction -> JSONL.
    Renvoie, pour chaque document, son profil de mise en page et son rapport qualité.
    """
    all_pages, reports = [], {}
    for meta in load_manifest():
        pdf_path = config.RAW_DOCS_DIR / meta["filename"]
        if sha256_file(pdf_path) != meta["sha256"]:
            raise ValueError(
                f"{meta['doc_id']} : SHA-256 différent du manifeste. "
                "Le fichier a changé : vérifiez la source avant de l'utiliser."
            )
        pages, profile = extract_document(pdf_path, meta)
        reports[meta["doc_id"]] = {**profile, **quality_report(pages)}
        all_pages.extend(pages)
    save_jsonl(all_pages, out_path)
    return reports


if __name__ == "__main__":
    for doc_id, report in build_corpus().items():
        print(f"\n=== {doc_id} ===")
        for k, v in report.items():
            print(f"  {k:30s} {v}")
