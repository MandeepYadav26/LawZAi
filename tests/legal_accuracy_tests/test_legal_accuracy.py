"""Legal accuracy, citation grounding, and anti-hallucination tests for LowZAI."""

from pathlib import Path

import pytest

from ai_engine.rag_pipeline import LowZAIRAGPipeline

DATASET_DIR = Path(__file__).resolve().parents[2] / "legal_dataset"


@pytest.fixture(scope="module")
def rag_pipeline() -> LowZAIRAGPipeline:
    return LowZAIRAGPipeline(dataset_dir=DATASET_DIR)


def test_black_film_cites_cmvr_and_supreme_court(rag_pipeline: LowZAIRAGPipeline):
    res = rag_pipeline.answer("What is the fine for black film on car windows?")
    assert res.grounded is True
    assert any("CMVR Rule 100" in p for p in res.relevant_provisions)
    assert any("Avishek Goenka" in j for j in res.supreme_court_judgments)
    assert res.last_verified is not None
    assert len(res.official_sources) >= 1
    assert "not professional legal advice" in res.disclaimer.lower()


def test_hinglish_helmet_query_retrieves_194d(rag_pipeline: LowZAIRAGPipeline):
    res = rag_pipeline.answer("bina helmet bike chalane pe kitna challan hai?")
    assert res.grounded is True
    assert any("194D" in p for p in res.relevant_provisions)
    assert any("1,000" in pen for pen in res.applicable_penalties)


def test_drunk_driving_and_wrong_side_retrieval(rag_pipeline: LowZAIRAGPipeline):
    drunk = rag_pipeline.answer("What is the penalty for drunk driving?")
    assert drunk.grounded is True
    assert any("185" in p for p in drunk.relevant_provisions)

    wrong_side = rag_pipeline.answer("What is the punishment for wrong-side driving?")
    assert wrong_side.grounded is True
    assert any("184" in p for p in wrong_side.relevant_provisions)


def test_module_b_core_statutes_retrieval(rag_pipeline: LowZAIRAGPipeline):
    zero_fir = rag_pipeline.answer("Can police refuse to register a Zero FIR?")
    assert zero_fir.grounded is True
    assert any("Section 173" in p for p in zero_fir.relevant_provisions)

    cheque = rag_pipeline.answer("What is the punishment for cheque bounce under Section 138?")
    assert cheque.grounded is True
    assert any("138" in p for p in cheque.relevant_provisions)

    cyber = rag_pipeline.answer("What is the IT Act section for online identity theft?")
    assert cyber.grounded is True
    assert any("66C" in p for p in cyber.relevant_provisions)


def test_out_of_scope_query_triggers_uncertainty_fallback(rag_pipeline: LowZAIRAGPipeline):
    res = rag_pipeline.answer("What is the municipal property tax rate in Mars colony?")
    assert res.grounded is False
    assert res.engine_mode == "uncertainty_fallback"
    assert res.relevant_provisions == []
    assert res.applicable_penalties == []
