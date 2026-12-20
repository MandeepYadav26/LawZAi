"""Load structured JSON legal datasets and extract text from official PDFs."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REQUIRED_METADATA_FIELDS = (
    "act",
    "section",
    "category",
    "jurisdiction",
    "source",
    "last_verified",
)


@dataclass
class LegalDocument:
    """Normalized representation of an Indian legal provision or document chunk."""

    doc_id: str
    module: str
    category: str
    category_slug: str
    topic: str
    act: str
    section: str
    jurisdiction: str
    summary: str
    legal_text: str
    source: str
    source_url: str
    last_verified: str
    subsections: list[str] = field(default_factory=list)
    state_specific_rules: str = ""
    vehicle_type: str = "N/A"
    penalties: dict[str, Any] = field(default_factory=dict)
    exceptions: str = ""
    judgments: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    page_number: int | None = None

    def to_searchable_text(self) -> str:
        """Build rich searchable text combining statute, topic, keywords, and penalties."""
        parts = [
            f"Module: {self.module}",
            f"Category: {self.category}",
            f"Topic: {self.topic}",
            f"Act: {self.act}",
            f"Section: {self.section}",
            f"Jurisdiction: {self.jurisdiction}",
            f"Vehicle Type: {self.vehicle_type}",
            f"Summary: {self.summary}",
            f"Legal Provision: {self.legal_text}",
        ]
        if self.subsections:
            parts.append("Subsections: " + "; ".join(self.subsections))
        if self.penalties:
            penalty_text = "; ".join(f"{k}: {v}" for k, v in self.penalties.items() if v)
            parts.append(f"Penalties: {penalty_text}")
        if self.exceptions:
            parts.append(f"Exceptions: {self.exceptions}")
        if self.judgments:
            parts.append("Judgments: " + "; ".join(self.judgments))
        if self.state_specific_rules:
            parts.append(f"State Rules: {self.state_specific_rules}")
        if self.keywords:
            parts.append("Keywords: " + ", ".join(self.keywords))
        return "\n".join(parts)

    def to_dict(self) -> dict[str, Any]:
        """Serialize document fields for API responses and vector metadata."""
        return {
            "id": self.doc_id,
            "module": self.module,
            "category": self.category,
            "category_slug": self.category_slug,
            "topic": self.topic,
            "act": self.act,
            "section": self.section,
            "subsections": self.subsections,
            "jurisdiction": self.jurisdiction,
            "state_specific_rules": self.state_specific_rules,
            "vehicle_type": self.vehicle_type,
            "summary": self.summary,
            "legal_text": self.legal_text,
            "penalties": self.penalties,
            "exceptions": self.exceptions,
            "judgments": self.judgments,
            "keywords": self.keywords,
            "source": self.source,
            "source_url": self.source_url,
            "last_verified": self.last_verified,
            "page_number": self.page_number,
        }


def _validate_record(raw: dict[str, Any], file_path: Path) -> None:
    missing = [key for key in REQUIRED_METADATA_FIELDS if not raw.get(key)]
    if missing:
        raise ValueError(
            f"Legal record in {file_path} missing required metadata fields: {missing}"
        )


def load_json_dataset(dataset_dir: str | Path) -> list[LegalDocument]:
    """Load all structured legal JSON records from legal_dataset/."""
    root = Path(dataset_dir)
    if not root.exists():
        raise FileNotFoundError(f"Legal dataset directory not found: {root}")

    documents: list[LegalDocument] = []
    for json_file in sorted(root.rglob("*.json")):
        if json_file.name == "dataset_inventory.json":
            continue
        payload = json.loads(json_file.read_text(encoding="utf-8"))
        records = payload if isinstance(payload, list) else [payload]
        for idx, raw in enumerate(records):
            _validate_record(raw, json_file)
            documents.append(
                LegalDocument(
                    doc_id=str(raw.get("id") or f"{json_file.stem}-{idx}"),
                    module=str(raw.get("module", "indian_law")),
                    category=str(raw["category"]),
                    category_slug=str(raw.get("category_slug", "")),
                    topic=str(raw.get("topic", raw["section"])),
                    act=str(raw["act"]),
                    section=str(raw["section"]),
                    jurisdiction=str(raw["jurisdiction"]),
                    summary=str(raw.get("summary", "")),
                    legal_text=str(raw.get("legal_text", raw.get("summary", ""))),
                    source=str(raw["source"]),
                    source_url=str(raw.get("source_url", "https://www.indiacode.nic.in/")),
                    last_verified=str(raw["last_verified"]),
                    subsections=list(raw.get("subsections", [])),
                    state_specific_rules=str(raw.get("state_specific_rules", "")),
                    vehicle_type=str(raw.get("vehicle_type", "N/A")),
                    penalties=dict(raw.get("penalties", {})),
                    exceptions=str(raw.get("exceptions", "")),
                    judgments=list(raw.get("judgments", [])),
                    keywords=list(raw.get("keywords", [])),
                    page_number=raw.get("page_number"),
                )
            )
    return documents


def load_pdf_pages(pdf_path: str | Path) -> list[dict[str, Any]]:
    """Extract text page-by-page using PyMuPDF (fitz) with PyPDF2 fallback."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    try:
        import fitz  # PyMuPDF

        pages: list[dict[str, Any]] = []
        with fitz.open(path) as doc:
            for page_idx, page in enumerate(doc, start=1):
                pages.append(
                    {
                        "file": path.name,
                        "page_number": page_idx,
                        "text": page.get_text("text") or "",
                    }
                )
        return pages
    except ImportError:
        from PyPDF2 import PdfReader

        reader = PdfReader(str(path))
        pages = []
        for page_idx, page in enumerate(reader.pages, start=1):
            pages.append(
                {
                    "file": path.name,
                    "page_number": page_idx,
                    "text": page.extract_text() or "",
                }
            )
        return pages
