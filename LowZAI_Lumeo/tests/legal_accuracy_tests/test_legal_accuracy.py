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


def test_typo_tolerance_and_exact_statute_targeting(rag_pipeline: LowZAIRAGPipeline):
    helmut = rag_pipeline.answer("helmut fine on bike")
    assert helmut.grounded is True
    assert "194D" in helmut.relevant_provisions[0]
    assert helmut.intent == "penalty"
    assert 0.5 <= helmut.confidence <= 0.98

    blak_flim = rag_pipeline.answer("blak flim windiow penalty")
    assert blak_flim.grounded is True
    assert "Rule 100" in blak_flim.relevant_provisions[0]

    divorse = rag_pipeline.answer("divorse mutual consent")
    assert divorse.grounded is True
    assert "13B" in divorse.relevant_provisions[0]

    exact_138 = rag_pipeline.answer("Section 138")
    assert exact_138.grounded is True
    assert "138" in exact_138.relevant_provisions[0]

    exact_art21 = rag_pipeline.answer("Article 21")
    assert exact_art21.grounded is True
    assert "Article 21" in exact_art21.relevant_provisions[0]

    exact_bns304 = rag_pipeline.answer("BNS 304")
    assert exact_bns304.grounded is True
    assert "304" in exact_bns304.relevant_provisions[0]


def test_cross_category_no_statute_collision_and_inflected_suggestions(
    rag_pipeline: LowZAIRAGPipeline,
):
    accident = rag_pipeline.answer("rash driving accident death")
    assert accident.grounded is True
    joined = " | ".join(accident.relevant_provisions)
    assert "Section 281" in joined or "Section 106" in joined
    assert "Section 184" in joined
    # Must NOT suffer cross-Act collision with Transfer of Property Act Section 106
    assert "Transfer of Property Act" not in joined

    arrest_rights = rag_pipeline.answer("got arrested police rights")
    assert arrest_rights.grounded is True
    assert arrest_rights.intent == "rights"

    for broad_word in ("arrested", "divorsed", "helmut"):
        res = rag_pipeline.answer(broad_word)
        assert res.grounded is False
        assert res.engine_mode == "topic_suggestions"
        assert "I caught" in res.answer_summary
        assert len(res.follow_up_suggestions) >= 1


def test_word_catch_gives_verified_info_and_everyday_queries(rag_pipeline: LowZAIRAGPipeline):
    police = rag_pipeline.answer("police")
    assert police.grounded is False
    assert police.engine_mode == "topic_suggestions"
    assert "I caught **police**" in police.answer_summary
    assert "Section 173" in police.answer_summary
    assert len(police.official_sources) >= 1

    helmet = rag_pipeline.answer("helmet")
    assert helmet.grounded is False
    assert helmet.engine_mode == "topic_suggestions"
    assert "Section 194D" in helmet.answer_summary
    assert "1,000" in helmet.answer_summary

    threat = rag_pipeline.answer("someone threatening me on phone")
    assert threat.grounded is True
    assert any("351" in p for p in threat.relevant_provisions)

    loud_music = rag_pipeline.answer("neighbor playing loud music")
    assert loud_music.grounded is True
    assert any("Section 15" in p or "EPA" in p for p in loud_music.relevant_provisions)

    fake_online = rag_pipeline.answer("fake product online delivery")
    assert fake_online.grounded is True
    assert any("Consumer Protection" in law for law in fake_online.applicable_law)

    expired_food = rag_pipeline.answer("expired food in shop")
    assert expired_food.grounded is True
    assert any("FSSAI" in p or "Food Safety" in law for p, law in zip(expired_food.relevant_provisions, expired_food.applicable_law, strict=False))

    insta = rag_pipeline.answer("blackmail on instagram")
    assert insta.grounded is True
    assert any("Information Technology" in law for law in insta.applicable_law)

    for oos in ("banana", "pizza recipe", "quantum physics black hole", "dog bite"):
        res = rag_pipeline.answer(oos)
        assert res.grounded is False
        assert res.engine_mode == "uncertainty_fallback"


def test_disambiguation_hinglish_evidence_and_foreign_jurisdiction(
    rag_pipeline: LowZAIRAGPipeline,
):
    # BNSS 482 (anticipatory bail) vs CrPC 482 (quash FIR = BNSS 528)
    bnss_bail = rag_pipeline.answer("BNSS Section 482 anticipatory bail")
    assert bnss_bail.grounded is True
    assert "482" in bnss_bail.relevant_provisions[0]

    crpc_quash = rag_pipeline.answer("CrPC 482 quash FIR")
    assert crpc_quash.grounded is True
    assert "528" in crpc_quash.relevant_provisions[0]

    # Longest-match-first ensures Triple Talaq ranks Muslim Women Act #1 (not HMA 13B)
    talaq = rag_pipeline.answer("triple talaq legal hai kya")
    assert talaq.grounded is True
    assert "Muslim Women" in talaq.applicable_law[0]

    # Hinglish digital evidence queries hit BSA Section 63
    for q in (
        "whatsapp chat court mein valid hai kya",
        "call recording proof court valid",
        "screenshot admissible evidence court",
    ):
        res = rag_pipeline.answer(q)
        assert res.grounded is True
        assert "63" in res.relevant_provisions[0]

    # Explicit foreign-law queries are politely declined instead of citing Indian statutes
    for foreign_q in (
        "UK divorce settlement law",
        "US california speeding ticket fine",
        "Dubai traffic fine overspeeding",
    ):
        res = rag_pipeline.answer(foreign_q)
        assert res.grounded is False
        assert res.category == "Jurisdiction Notice"
        assert "Indian law" in res.answer_summary

    # Lowercase pronoun "us" must NOT trigger foreign jurisdiction decline
    pronoun_q = rag_pipeline.answer("Can police arrest us without warrant?")
    assert pronoun_q.grounded is True
    assert pronoun_q.intent == "rights"


def test_multiturn_anchor_devanagari_and_greetings(rag_pipeline: LowZAIRAGPipeline):
    # 3-turn conversation stays anchored to Turn 1's topic across generic follow-up Turn 2
    turn3 = rag_pipeline.answer(
        "And what about repeat offence?",
        conversation_history=[
            {"query": "What is the fine for black film on car windows?", "summary": "CMVR Rule 100"},
            {"query": "Are there any exceptions?", "summary": "Factory safety glass"},
        ],
    )
    assert turn3.grounded is True
    assert "Rule 100" in turn3.relevant_provisions[0]

    # Pure greetings/meta return friendly assistant responses, while mixed queries still answer law
    hi = rag_pipeline.answer("namaste")
    assert hi.grounded is False
    assert hi.engine_mode == "assistant_greeting"

    about = rag_pipeline.answer("who are you")
    assert about.grounded is False
    assert about.engine_mode == "assistant_info"

    mixed = rag_pipeline.answer("hi, what is black film fine?")
    assert mixed.grounded is True
    assert "Rule 100" in mixed.relevant_provisions[0]

    # Devanagari Hindi legal & traffic queries
    hindi_cases = [
        ("हेलमेट चालान", "194D"),
        ("ब्लैक फिल्म जुर्माना", "Rule 100"),
        ("जीरो एफआईआर क्या है", "173"),
        ("चेक बाउंस सजा", "138"),
        ("तीन तलाक कानून", "Muslim Women"),
        ("दहेज मांगने की सजा", "Dowry"),
        ("गिरफ्तार अधिकार", "Article 22"),
    ]
    for query_text, expected in hindi_cases:
        res = rag_pipeline.answer(query_text)
        assert res.grounded is True, f"Expected grounded answer for {query_text}"
        combined_top = f"{res.relevant_provisions[0]} | {res.applicable_law[0]}"
        assert expected.lower() in combined_top.lower(), f"{query_text}: {combined_top}"

    # Everyday Hinglish / citizen phrases
    kagaz = rag_pipeline.answer("gadi bina kagaz challan")
    assert kagaz.grounded is True
    assert "181" in kagaz.relevant_provisions[0] or "192" in kagaz.relevant_provisions[0]

    tenant = rag_pipeline.answer("tenant not vacating house")
    assert tenant.grounded is True
    assert "106" in tenant.relevant_provisions[0]

    phone_chk = rag_pipeline.answer("police mobile check kar sakti hai kya")
    assert phone_chk.grounded is True
    assert "Article 21" in phone_chk.relevant_provisions[0]
