"""Document loaders for LowZAI legal datasets and official PDFs."""

from .ingest_india_code import ingest_pdf_to_json, ingest_pdf_to_records
from .loader import LegalDocument, load_json_dataset, load_pdf_pages

__all__ = [
    "LegalDocument",
    "ingest_pdf_to_json",
    "ingest_pdf_to_records",
    "load_json_dataset",
    "load_pdf_pages",
]
