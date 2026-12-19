"""Convert official Indian statutory PDFs (India Code / MoRTH / e-Gazette) into LowZAI JSON records."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from ai_engine.document_loader.loader import load_pdf_pages
from ai_engine.text_processing.processor import clean_legal_text, extract_sections_from_text


def _slugify(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")


def ingest_pdf_to_records(
    pdf_path: str | Path,
    act_name: str,
    module: str,
    category: str,
    category_slug: str,
    jurisdiction: str = "India",
    source: str = "India Code Official PDF",
    source_url: str = "https://www.indiacode.nic.in/",
    last_verified: str | None = None,
) -> list[dict[str, Any]]:
    """Parse an official Indian Act/Rule PDF into section-level LowZAI dataset records."""
    pages = load_pdf_pages(pdf_path)
    verified_date = last_verified or date.today().isoformat()
    act_slug = _slugify(act_name)[:32]

    records: list[dict[str, Any]] = []
    for page in pages:
        page_num = int(page["page_number"])
        extracted = extract_sections_from_text(page["text"])
        for sec in extracted:
            sec_num = sec["section_number"]
            heading = sec["heading"]
            body = clean_legal_text(sec["body"])
            if not body and not heading:
                continue
            summary = f"{heading}. {body[:260]}".strip()
            records.append(
                {
                    "id": f"{act_slug}-sec-{_slugify(sec_num)}-p{page_num}",
                    "module": module,
                    "category": category,
                    "category_slug": category_slug,
                    "topic": heading,
                    "act": act_name,
                    "section": f"Section {sec_num}",
                    "subsections": [],
                    "jurisdiction": jurisdiction,
                    "state_specific_rules": "Verify state-specific rules/notifications where applicable.",
                    "vehicle_type": "All" if module == "traffic_law" else "N/A",
                    "summary": summary,
                    "legal_text": body or heading,
                    "penalties": {},
                    "exceptions": "",
                    "judgments": [],
                    "keywords": [
                        act_name.lower(),
                        f"section {sec_num.lower()}",
                        category.lower(),
                    ],
                    "source": source,
                    "source_url": source_url,
                    "last_verified": verified_date,
                    "page_number": page_num,
                }
            )
    return records


def ingest_pdf_to_json(
    pdf_path: str | Path,
    output_json: str | Path,
    act_name: str,
    module: str,
    category: str,
    category_slug: str,
    jurisdiction: str = "India",
    source: str = "India Code Official PDF",
    source_url: str = "https://www.indiacode.nic.in/",
    last_verified: str | None = None,
) -> int:
    """Extract sections from a legal PDF and write them to a LowZAI dataset JSON file."""
    records = ingest_pdf_to_records(
        pdf_path=pdf_path,
        act_name=act_name,
        module=module,
        category=category,
        category_slug=category_slug,
        jurisdiction=jurisdiction,
        source=source,
        source_url=source_url,
        last_verified=last_verified,
    )
    out_path = Path(output_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest an official India Code / MoRTH PDF into LowZAI JSON dataset format."
    )
    parser.add_argument("--pdf", required=True, help="Path to official Act/Rule PDF")
    parser.add_argument("--out", required=True, help="Output JSON path inside legal_dataset/")
    parser.add_argument("--act", required=True, help="Official Act or Rule title")
    parser.add_argument(
        "--module",
        default="indian_law",
        choices=["traffic_law", "indian_law"],
        help="Target LowZAI module",
    )
    parser.add_argument("--category", required=True, help="Category display name")
    parser.add_argument("--category-slug", required=True, help="Category folder/slug")
    parser.add_argument("--jurisdiction", default="India", help="Central or State name")
    parser.add_argument("--source", default="India Code Official PDF", help="Source label")
    parser.add_argument(
        "--source-url",
        default="https://www.indiacode.nic.in/",
        help="Official source URL",
    )
    args = parser.parse_args()

    count = ingest_pdf_to_json(
        pdf_path=args.pdf,
        output_json=args.out,
        act_name=args.act,
        module=args.module,
        category=args.category,
        category_slug=args.category_slug,
        jurisdiction=args.jurisdiction,
        source=args.source,
        source_url=args.source_url,
    )
    print(f"Extracted {count} section records to {args.out}")


if __name__ == "__main__":
    main()
