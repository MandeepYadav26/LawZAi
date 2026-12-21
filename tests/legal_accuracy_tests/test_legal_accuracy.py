"""Legal accuracy, citation grounding, and anti-hallucination tests for LowZAI."""

from pathlib import Path

import pytest

from ai_engine.rag_pipeline import LowZAIRAGPipeline

DATASET_DIR = Path(__file__).resolve().parents[2] / "legal_dataset"


@pytest.fixture(scope="module")
def rag_pipeline() -> LowZAIRAGPipeline:
    return LowZAIRAGPipeline(dataset_dir=DATASET_DIR, gemini_api_key="")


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


def test_expanded_indian_law_and_legacy_queries(rag_pipeline: LowZAIRAGPipeline):
    gratuity = rag_pipeline.answer("After how many years am I eligible for gratuity and maternity leave?")
    assert gratuity.grounded is True
    assert any("Gratuity" in law for law in gratuity.applicable_law)

    tax = rag_pipeline.answer("What is the late fee for ITR under Section 234F?")
    assert tax.grounded is True
    assert any("234F" in p for p in tax.relevant_provisions)

    rte = rag_pipeline.answer("Can a private school charge capitation fee under RTE Act?")
    assert rte.grounded is True
    assert any("13" in p for p in rte.relevant_provisions)

    arnesh = rag_pipeline.answer("Can police arrest directly in a 498A case or are Arnesh Kumar rules required?")
    assert arnesh.grounded is True
    assert any("BNSS" in p for p in arnesh.relevant_provisions)

    juvenile_traffic = rag_pipeline.answer("What is the penalty if a minor drives a car under Section 199A?")
    assert juvenile_traffic.grounded is True
    assert any("25,000" in pen for pen in juvenile_traffic.applicable_penalties)


def test_multi_turn_follow_up_context(rag_pipeline: LowZAIRAGPipeline):
    follow_up = rag_pipeline.answer(
        "Are there any exceptions?",
        conversation_history=[
            {
                "query": "What is the fine for black film on car windows?",
                "summary": "Aftermarket black film is prohibited under CMVR Rule 100.",
            }
        ],
    )
    assert follow_up.grounded is True
    assert any("CMVR Rule 100" in p for p in follow_up.relevant_provisions)
    assert len(follow_up.follow_up_suggestions) >= 1


def test_broad_keyword_queries_return_dynamic_suggestions(rag_pipeline: LowZAIRAGPipeline):
    police = rag_pipeline.answer("police")
    assert police.grounded is False
    assert police.engine_mode == "topic_suggestions"
    assert len(police.follow_up_suggestions) >= 3
    assert any("fir" in q.lower() or "arrest" in q.lower() for q in police.follow_up_suggestions)

    prop = rag_pipeline.answer("property")
    assert prop.grounded is False
    assert prop.engine_mode == "topic_suggestions"
    assert any("property" in q.lower() or "rera" in q.lower() for q in prop.follow_up_suggestions)

    car = rag_pipeline.answer("car")
    assert car.grounded is False
    assert car.engine_mode == "topic_suggestions"
    # Ensure short word "car" does not falsely match "cartel" / Competition Act
    assert all("competition" not in q.lower() for q in car.follow_up_suggestions)

    unknown = rag_pipeline.answer("banana")
    assert unknown.grounded is False
    assert unknown.engine_mode == "uncertainty_fallback"


def test_out_of_scope_query_triggers_uncertainty_fallback(rag_pipeline: LowZAIRAGPipeline):
    res = rag_pipeline.answer("What is the municipal property tax rate in Mars colony?")
    assert res.grounded is False
    assert res.engine_mode == "uncertainty_fallback"
    assert res.relevant_provisions == []
    assert res.applicable_penalties == []
