"""
Découpage du corpus en chunks : trois stratégies comparées.

Pourquoi découper ?
    1. Un modèle d'embeddings a une limite de séquence (512 tokens pour E5,
       128 pour MiniLM) : au-delà, le texte est TRONQUÉ sans avertissement.
    2. Un vecteur résume tout son texte : plus le texte est long et varié,
       plus le vecteur est "moyen" et moins il correspond à une question précise.
    3. Le LLM reçoit les k meilleurs chunks : des chunks courts et ciblés
       laissent de la place pour plusieurs sources dans le contexte.

Les trois stratégies (même budget : max_chars caractères par chunk)
    - fixed      : fenêtres de taille fixe avec recouvrement, sans regarder le texte ;
    - recursive  : découpe d'abord aux retours à la ligne, puis aux phrases, puis
                   aux mots (RecursiveCharacterTextSplitter de LangChain) ;
    - structural : suit la structure du document. Code du travail : un chunk par
                   ARTICLE, précédé de son contexte (Livre > Titre > Chapitre...).
                   Autres documents : regroupement de paragraphes entiers.

Traçabilité
    Chaque chunk garde ses positions (start, end) dans le texte du document, ce
    qui permet de retrouver les PAGES couvertes (citations) et de mesurer les
    articles coupés. Les notes de bas de page appelées dans le chunk ([^35]) sont
    ajoutées à la fin du chunk : "Article 256" n'a de sens qu'avec sa note "Abrogé".
"""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass, field

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src import config
from src.document_loader import ARTICLE_LINE_RE, HEADING_RE, load_jsonl

STRATEGIES = ("fixed", "recursive", "structural")
DEFAULT_MAX_CHARS = 1000      # ≈ 240 tokens E5 (4,2 car./token mesurés) < limite de 512
DEFAULT_OVERLAP = 200         # 20 % : une phrase coupée à la frontière reste entière d'un côté
CODE_DOC_ID = "code_travail_2011"
FOOTNOTE_REF_RE = re.compile(r"\[\^(\d+)\]")
DOC_META_FIELDS = ("doc_id", "title", "doc_type", "publisher", "source_url", "version_date")


# ---------------------------------------------------------------------------
# Texte continu d'un document, avec correspondance position -> page
# ---------------------------------------------------------------------------

@dataclass
class DocText:
    """Texte complet d'un document + table des positions de début de chaque page."""
    meta: dict
    text: str
    page_starts: list[int] = field(default_factory=list)   # position du 1er caractère de chaque page
    page_numbers: list[int] = field(default_factory=list)  # numéro de page correspondant
    footnotes: dict[int, str] = field(default_factory=dict)

    def pages_for_span(self, start: int, end: int) -> list[int]:
        """Pages touchées par l'intervalle [start, end[ (recherche dichotomique)."""
        first = bisect_right(self.page_starts, start) - 1
        last = bisect_right(self.page_starts, max(start, end - 1)) - 1
        return self.page_numbers[max(first, 0): last + 1]


def build_doc_texts(pages: list[dict]) -> dict[str, DocText]:
    """
    Concatène les pages de chaque document. Les pages de sommaire (is_toc) et
    les pages vides sont exclues : elles n'apportent aucune information citable.
    """
    docs: dict[str, DocText] = {}
    for p in pages:
        if p["is_toc"] or not p["text"].strip():
            continue
        doc = docs.setdefault(p["doc_id"], DocText(meta={k: p[k] for k in DOC_META_FIELDS}, text=""))
        if doc.text:
            doc.text += "\n"
        doc.page_starts.append(len(doc.text))
        doc.page_numbers.append(p["page"])
        doc.text += p["text"]
        for n in p["footnotes"]:
            if n["num"] is not None:
                doc.footnotes[n["num"]] = n["text"]
    return docs


def _make_chunk(doc: DocText, strategy: str, start: int, end: int, body: str | None = None,
                header: str = "", article: int | None = None, section: str | None = None) -> dict:
    """Assemble un chunk : en-tête éventuel + texte + notes de bas de page appelées."""
    body = (doc.text[start:end] if body is None else body).strip()
    # Les appels de note peuvent être dans l'en-tête ("Article 256[^35]") ou dans le corps.
    refs = sorted({int(n) for n in FOOTNOTE_REF_RE.findall(header + "\n" + body)})
    notes = [f"[^{n}] {doc.footnotes[n]}" for n in refs if n in doc.footnotes]
    text = "\n".join(part for part in (header, body, *notes) if part)
    pages = doc.pages_for_span(start, end)
    return {
        **doc.meta,
        "strategy": strategy,
        "start": start, "end": end,          # positions dans doc.text (hors en-tête et notes)
        "pages": pages, "page_start": pages[0], "page_end": pages[-1],
        "article": article, "section": section,
        "text": text, "n_chars": len(text),
    }


# ---------------------------------------------------------------------------
# Stratégie 1 : taille fixe
# ---------------------------------------------------------------------------

def chunk_fixed(doc: DocText, max_chars: int = DEFAULT_MAX_CHARS, overlap: int = DEFAULT_OVERLAP) -> list[dict]:
    """
    Fenêtre glissante de max_chars caractères, avancée de (max_chars - overlap).
    Avantage : simple, tailles parfaitement régulières.
    Limite : coupe au milieu des mots, des phrases et des articles.
    """
    if overlap >= max_chars:
        raise ValueError("overlap doit être < max_chars")
    chunks, step, n = [], max_chars - overlap, len(doc.text)
    for start in range(0, n, step):
        end = min(start + max_chars, n)
        chunks.append(_make_chunk(doc, "fixed", start, end))
        if end == n:
            break
    return chunks


# ---------------------------------------------------------------------------
# Stratégie 2 : récursive
# ---------------------------------------------------------------------------

def _recursive_splitter(max_chars: int, overlap: int) -> RecursiveCharacterTextSplitter:
    """
    Essaie les séparateurs dans l'ordre : paragraphe -> phrase -> point-virgule ->
    virgule -> mot -> caractère. Il ne descend au séparateur suivant que si un
    morceau dépasse encore max_chars.
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=max_chars, chunk_overlap=overlap,
        separators=["\n", ". ", "; ", ", ", " ", ""],
        keep_separator="end",        # le point reste attaché à la fin de sa phrase
        add_start_index=True,        # renvoie la position de chaque morceau (traçabilité)
        strip_whitespace=True,
    )


def chunk_recursive(doc: DocText, max_chars: int = DEFAULT_MAX_CHARS, overlap: int = DEFAULT_OVERLAP) -> list[dict]:
    """Découpage récursif aux frontières naturelles du texte, sans connaître sa structure."""
    chunks = []
    for d in _recursive_splitter(max_chars, overlap).create_documents([doc.text]):
        start = d.metadata["start_index"]
        chunks.append(_make_chunk(doc, "recursive", start, start + len(d.page_content), body=d.page_content))
    return chunks


# ---------------------------------------------------------------------------
# Stratégie 3 : structurelle
# ---------------------------------------------------------------------------

def _line_spans(text: str) -> list[tuple[int, int, str]]:
    """(début, fin, ligne) pour chaque ligne du texte."""
    spans, pos = [], 0
    for line in text.split("\n"):
        spans.append((pos, pos + len(line), line))
        pos += len(line) + 1
    return spans


HEADING_LEVELS = ("Livre", "Titre", "Chapitre", "Section", "Sous-section")


def _structural_code(doc: DocText, max_chars: int, overlap: int, context_header: bool = True) -> list[dict]:
    """
    Code du travail : un chunk par article. On suit la hiérarchie au fil du texte
    (un nouveau "Titre" efface le Chapitre/Section en cours) et on la place en
    en-tête du chunk : le contexte "Chapitre : De la période d'essai" aide la
    recherche et la citation. Un article plus long que max_chars est sous-découpé
    (récursivement), chaque morceau gardant l'en-tête.

    context_header=False (ablation) : on garde la ligne "Article N" mais pas la ligne
    de contexte [Titre du document > Livre > ...]. La hiérarchie reste dans la
    métadonnée `section`, donc la citation n'y perd rien.
    """
    chunks: list[dict] = []
    hierarchy: dict[str, str] = {}
    lines = _line_spans(doc.text)
    article, art_start, art_section, art_line = None, None, None, ""
    preamble_end = None

    def close(end: int) -> None:
        if article is None:
            return
        # art_line = ligne d'origine ("Article 256[^35]") : on garde l'appel de note.
        context = f"{doc.meta['title']} > {art_section}" if art_section else doc.meta["title"]
        header = f"[{context}]\n{art_line}" if context_header else art_line
        body_start = art_start
        if end - body_start <= max_chars:
            chunks.append(_make_chunk(doc, "structural", body_start, end, header=header,
                                      article=article, section=art_section))
            return
        for d in _recursive_splitter(max_chars, overlap).create_documents([doc.text[body_start:end]]):
            s = body_start + d.metadata["start_index"]
            chunks.append(_make_chunk(doc, "structural", s, s + len(d.page_content), body=d.page_content,
                                      header=header + " (suite)" if s > body_start else header,
                                      article=article, section=art_section))

    for start, end, line in lines:
        m_art, m_head = ARTICLE_LINE_RE.match(line), HEADING_RE.match(line)
        if m_art or m_head:
            if preamble_end is None:
                preamble_end = start
            close(start)
            article = None
        if m_head:
            level = m_head.group(1)
            hierarchy[level] = line
            for lower in HEADING_LEVELS[HEADING_LEVELS.index(level) + 1:]:
                hierarchy.pop(lower, None)          # un nouveau Titre efface le Chapitre en cours
        elif m_art:
            article = 1 if m_art.group(1) == "premier" else int(m_art.group(1))
            art_line = line
            art_start = end + 1                    # le corps commence après la ligne "Article N"
            art_section = " > ".join(hierarchy[l] for l in HEADING_LEVELS if l in hierarchy) or None
    close(len(doc.text))

    # Texte avant le premier titre (page de garde, liste des lois modificatives)
    if preamble_end:
        pre = _paragraph_chunks(doc, 0, preamble_end, max_chars, overlap)
        chunks = pre + chunks
    return chunks


def _paragraph_chunks(doc: DocText, lo: int, hi: int, max_chars: int, overlap: int) -> list[dict]:
    """
    Regroupe des paragraphes ENTIERS tant que max_chars n'est pas dépassé.
    Un paragraphe trop long est sous-découpé récursivement.
    """
    chunks, cur_start, cur_end = [], None, None
    for start, end, line in _line_spans(doc.text[lo:hi]):
        start, end = start + lo, end + lo
        if not line.strip():
            continue
        if cur_start is not None and end - cur_start > max_chars:
            chunks.append(_make_chunk(doc, "structural", cur_start, cur_end))
            cur_start = None
        if end - start > max_chars:                       # paragraphe géant
            for d in _recursive_splitter(max_chars, overlap).create_documents([line]):
                s = start + d.metadata["start_index"]
                chunks.append(_make_chunk(doc, "structural", s, s + len(d.page_content), body=d.page_content))
            continue
        if cur_start is None:
            cur_start = start
        cur_end = end
    if cur_start is not None:
        chunks.append(_make_chunk(doc, "structural", cur_start, cur_end))
    return chunks


def chunk_structural(doc: DocText, max_chars: int = DEFAULT_MAX_CHARS, overlap: int = DEFAULT_OVERLAP,
                     context_header: bool = True) -> list[dict]:
    """Code du travail : par article ; autres documents : par paragraphes entiers."""
    if doc.meta["doc_id"] == CODE_DOC_ID:
        return _structural_code(doc, max_chars, overlap, context_header)
    return _paragraph_chunks(doc, 0, len(doc.text), max_chars, overlap)


def chunk_structural_nohead(doc: DocText, max_chars: int = DEFAULT_MAX_CHARS,
                            overlap: int = DEFAULT_OVERLAP) -> list[dict]:
    """Ablation : structurel SANS la ligne de contexte hiérarchique en tête de chunk."""
    return chunk_structural(doc, max_chars, overlap, context_header=False)


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

CHUNKERS = {"fixed": chunk_fixed, "recursive": chunk_recursive, "structural": chunk_structural,
            "structural_nohead": chunk_structural_nohead}
ABLATIONS = ("structural_nohead",)   # variantes d'étude, hors des 3 stratégies principales


def chunk_corpus(pages: list[dict], strategy: str, max_chars: int = DEFAULT_MAX_CHARS,
                 overlap: int = DEFAULT_OVERLAP) -> list[dict]:
    """Découpe tous les documents avec une stratégie ; attribue des identifiants stables."""
    if strategy not in CHUNKERS:
        raise ValueError(f"stratégie inconnue : {strategy!r} (attendu : {STRATEGIES})")
    chunks = []
    for doc_id, doc in build_doc_texts(pages).items():
        for i, c in enumerate(CHUNKERS[strategy](doc, max_chars, overlap)):
            c["chunk_id"] = f"{strategy}-{doc_id}-{i:04d}"
            c["strategy"] = strategy
            chunks.append(c)
    return chunks


def chunks_path(strategy: str):
    return config.PROCESSED_DIR / f"chunks_{strategy}.jsonl"


if __name__ == "__main__":
    from src.document_loader import save_jsonl
    pages = load_jsonl(config.PAGES_JSONL)
    for s in (*STRATEGIES, *ABLATIONS):
        chunks = chunk_corpus(pages, s)
        save_jsonl(chunks, chunks_path(s))
        print(f"{s:17s} {len(chunks):5d} chunks -> {chunks_path(s).name}")
