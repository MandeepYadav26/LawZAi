"""Legal text cleaning, section extraction, Hinglish normalization, and chunking."""

from __future__ import annotations

import re
from typing import Any

from ai_engine.document_loader.loader import LegalDocument

# Map common Hindi / Hinglish & legacy IPC/CrPC/IEA terms to canonical Indian legal search terms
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
    "bina puc": "without PUC pollution control CMVR rule 115 section 190(2)",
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
    "minor driving": "juvenile driving guardian liability section 199A 25000",
    "baccha drive": "juvenile driving guardian liability section 199A 25000",
    "towing": "wrong parking vehicle removal section 122 127 177A",
    "no parking": "wrong parking section 122 127 177A",
    "dahej": "dowry prohibition act section 3 4",
    "gharelu hinsa": "domestic violence protection residence order PWDVA",
    "police complaint": "FIR Zero FIR e-FIR cognizable offence BNSS section 173",
    "giraftar": "arrest rights magistrate 24 hours article 22 BNSS section 35",
    "chori": "theft BNS section 303",
    "dhamki": "criminal intimidation BNS section 351",
    "dhokha": "cheating fraud BNS section 318 cyber personation",
    "498a": "BNS section 85 matrimonial cruelty Arnesh Kumar BNSS 35",
    "420": "BNS section 318 cheating fraud",
    "482": "BNSS section 528 quash FIR inherent powers",
    "65b": "BSA section 63 electronic evidence certificate",
    "154 crpc": "BNSS section 173 FIR Zero FIR",
    "125 crpc": "BNSS section 144 maintenance",
    "279 ipc": "BNS section 281 rash driving",
    "304a": "BNS section 106 negligence death",
    "zameen": "property sale registration land acquisition RFCTLARR",
    "muawza": "land acquisition compensation solatium RFCTLARR",
    "whatsapp proof": "BSA section 63 electronic evidence digital records",
    "nakli": "impersonation copyright infringement",
    "302": "murder BNS section 103",
    "307": "attempt to murder BNS section 109",
    "323": "voluntarily causing hurt BNS section 115",
    "325": "grievous hurt BNS section 117",
    "376": "rape BNS section 64",
    "354": "outraging modesty BNS section 74",
    "406": "criminal breach of trust BNS section 316",
    "438": "anticipatory bail BNSS section 482",
    "438 crpc": "anticipatory bail BNSS section 482",
    "kabza": "illegal possession forcible eviction specific relief act section 6",
    "bal vivah": "child marriage prohibition act",
    "bal majdoori": "child labour prohibition act",
    "bina rc": "driving without registration certificate section 192",
    "chain snatching": "snatching BNS section 304",
    "mobile snatching": "snatching BNS section 304",
    "loot": "robbery BNS section 309",
    "free lawyer": "free legal aid NALSA DLSA Lok Adalat",
    "triple talaq": "muslim women protection rights marriage act 2019",
    "maa baap": "senior citizens parents maintenance gift deed section 23",
    "divyang": "rpwd disability quota 4 percent 5 percent",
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
    """Expand colloquial Hindi/Hinglish and legacy IPC/CrPC/IEA terms into canonical keywords."""
    original = clean_legal_text(query)
    lowered = original.lower()
    expansions: list[str] = []
    for phrase, canonical in HINGLISH_TERM_MAP.items():
        if re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", lowered):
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
