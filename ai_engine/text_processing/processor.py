"""Legal text cleaning, section extraction, Hinglish normalization, and chunking."""

from __future__ import annotations

import re
from typing import Any

from ai_engine.document_loader.loader import LegalDocument

# Map common Hindi / Hinglish legal and traffic phrases to canonical legal search terms
HINGLISH_TERM_MAP: dict[str, str] = {
    "bina helmet": "without helmet protective headgear section 194D",
    "helmet nahi": "without helmet protective headgear section 194D",
    "kaali film": "black film tinted glass window CMVR rule 100",
    "kali film": "black film tinted glass window CMVR rule 100",
    "black film": "black film tinted glass sun control film CMVR rule 100",
    "tinted glass": "tinted glass black film CMVR rule 100",
    "bina licence": "driving without licence section 181",
    "bina license": "driving without licence section 181",
    "bina insurance": "driving without insurance section 196",
    "bina puc": "without PUC pollution control section 190(2)",
    "teen sawari": "triple riding two wheeler overloading section 194C",
    "daaru": "drunk driving alcohol blood limit section 185",
    "sharab": "drunk driving alcohol blood limit section 185",
    "nasha": "driving under influence drugs alcohol section 185",
    "galat side": "wrong side driving dangerous driving section 184",
    "lal batti": "red light jumping traffic signal section 184",
    "tez chalana": "overspeeding speed limit section 183",
    "challan": "traffic penalty fine motor vehicles act",
    "chalan": "traffic penalty fine motor vehicles act",
    "silencer": "modified exhaust noise pollution section 190(2)",
    "pataka": "modified exhaust silencer noise pollution section 190(2)",
    "dahej": "dowry prohibition act section 3 4",
    "gharelu hinsa": "domestic violence protection residence order PWDVA",
    "police complaint": "FIR Zero FIR e-FIR cognizable offence BNSS section 173",
    "giraftar": "arrest rights magistrate 24 hours article 22",
    "nakli": "impersonation copyright infringement",
    "dhokha": "cheating cyber fraud personation",
}

_SECTION_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:Section|Sec\.?|Rule|Article)\s+(\d+[A-Za-z]*(?:\(\d+\))?)\s*[:.\-–]?\s*([^\n]+)",
    re.IGNORECASE,
)


def clean_legal_text(text: str) -> str:
    """Normalize PDF spacing, page numbers, and irregular line breaks."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_sections_from_text(text: str) -> list[dict[str, str]]:
    """Extract section/rule/article numbers and headings from raw statutory text."""
    cleaned = clean_legal_text(text)
    matches = list(_SECTION_PATTERN.finditer(cleaned))
    sections: list[dict[str, str]] = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned)
        body = cleaned[start:end].strip()
        sections.append(
            {
                "section_number": match.group(1).strip(),
                "heading": match.group(2).strip(),
                "body": body,
            }
        )
    return sections


def normalize_hinglish_query(query: str) -> str:
    """Expand colloquial Hindi/Hinglish terms into canonical English legal keywords."""
    original = clean_legal_text(query)
    lowered = original.lower()
    expansions: list[str] = []
    for phrase, canonical in HINGLISH_TERM_MAP.items():
        if phrase in lowered:
            expansions.append(canonical)
    if not expansions:
        return original
    return f"{original} | {' '.join(expansions)}"


def _split_text_fallback(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    step = max(chunk_size - overlap, 100)
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + step // 2, end)
            if boundary > start:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def chunk_legal_document(
    document: LegalDocument,
    chunk_size: int = 900,
    overlap: int = 120,
) -> list[dict[str, Any]]:
    """Split a LegalDocument into metadata-preserving chunks for vector indexing."""
    full_text = document.to_searchable_text()
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        raw_chunks = splitter.split_text(full_text)
    except ImportError:
        raw_chunks = _split_text_fallback(full_text, chunk_size, overlap)

    base_meta = document.to_dict()
    return [
        {
            "chunk_id": f"{document.doc_id}#chunk-{idx}",
            "text": chunk_text,
            "metadata": base_meta,
        }
        for idx, chunk_text in enumerate(raw_chunks)
    ]
