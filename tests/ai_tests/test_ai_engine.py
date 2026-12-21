"""Unit tests for ai_engine loaders, text processing, embeddings, vector store, and classifier."""

from pathlib import Path

from ai_engine.classification import LegalQueryClassifier
from ai_engine.document_loader import load_json_dataset
from ai_engine.embeddings import TfidfEmbedder
from ai_engine.text_processing import (
    chunk_legal_document,
    detect_query_intent,
    extract_sections_from_text,
    extract_statute_refs,
    normalize_hinglish_query,
    normalize_typos,
    stem_token,
)
from ai_engine.vector_store import VectorStore

DATASET_DIR = Path(__file__).resolve().parents[2] / "legal_dataset"


def test_dataset_loads_with_required_metadata():
    docs = load_json_dataset(DATASET_DIR)
    assert len(docs) >= 20
    for doc in docs:
        assert doc.act
        assert doc.section
        assert doc.jurisdiction
        assert doc.source_url
        assert doc.last_verified


def test_hinglish_normalization_and_section_extraction():
    norm = normalize_hinglish_query("bina helmet bike chalane pe challan kitna hai?")
    assert "section 194D" in norm
    assert "protective headgear" in norm

    raw_text = (
        "Section 194D: Penalty for failure to wear protective headgear.\n"
        "A rider and pillion must wear a helmet.\n"
        "Section 185: Driving by a drunken person.\n"
        "Exceeding 30mg alcohol per 100ml blood is punishable."
    )
    extracted = extract_sections_from_text(raw_text)
    assert len(extracted) == 2
    assert extracted[0]["section_number"] == "194D"
    assert extracted[1]["section_number"] == "185"


def test_chunking_and_vector_store_roundtrip(tmp_path: Path):
    docs = load_json_dataset(DATASET_DIR)
    chunks = []
    for doc in docs:
        chunks.extend(chunk_legal_document(doc, chunk_size=500, overlap=50))
    assert len(chunks) >= len(docs)

    embedder = TfidfEmbedder()
    texts = [c["text"] for c in chunks]
    vecs = embedder.embed_documents(texts)

    store = VectorStore(dimension=int(vecs.shape[1]))
    store.add(vecs, chunks)
    store.save(tmp_path)

    reloaded = VectorStore.load(tmp_path)
    q_vec = embedder.embed_query("protective headgear helmet fine")
    hits = reloaded.search(q_vec, top_k=2)
    assert len(hits) >= 1
    assert "194D" in hits[0].metadata["section"]


def test_query_classifier_routes_traffic_and_indian_law():
    clf = LegalQueryClassifier()

    traffic = clf.classify("What is the fine for black film on car windows in Delhi?")
    assert traffic.module == "traffic_law"
    assert traffic.category_slug == "glass-visibility"
    assert traffic.jurisdiction == "Delhi"
    assert traffic.vehicle_type == "Four-Wheeler"

    cyber = clf.classify("Someone hacked my bank password and made a fake profile")
    assert cyber.module == "indian_law"
    assert cyber.category_slug == "cyber_laws"

    legacy_norm = normalize_hinglish_query("Need 65B whatsapp proof and 498a arrest safeguards")
    assert "BSA section 63" in legacy_norm
    assert "BNS section 85" in legacy_norm


def test_all_twenty_indian_law_and_traffic_categories_seeded():
    docs = load_json_dataset(DATASET_DIR)
    traffic_slugs = {d.category_slug for d in docs if d.module == "traffic_law"}
    indian_slugs = {d.category_slug for d in docs if d.module == "indian_law"}
    assert len(traffic_slugs) == 14
    assert len(indian_slugs) == 20


def test_stemming_typos_statute_refs_and_intent():
    assert stem_token("driving") == stem_token("drive")
    assert stem_token("penalties") == stem_token("penalty")
    assert stem_token("194d") == "194d"
    assert normalize_typos("helmut insurence blak flim divorsed") == "helmet insurance black film divorce"

    bns_refs = extract_statute_refs("BNS Section 106 negligence")
    assert "bns_106" in bns_refs
    assert "106" in bns_refs
    assert "tpa_106" not in bns_refs

    rule_refs = extract_statute_refs("CMVR Rule 100")
    assert "rule_100" in rule_refs
    assert "cmvr_100" in rule_refs

    assert detect_query_intent("What is the fine for black film?") == "penalty"
    assert detect_query_intent("Are there any exceptions?") == "exceptions"
    assert detect_query_intent("What are my arrest rights?") == "rights"
    assert detect_query_intent("How to file a Zero FIR?") == "procedure"
