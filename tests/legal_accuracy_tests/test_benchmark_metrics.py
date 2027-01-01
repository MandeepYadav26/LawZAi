"""Persistent retrieval quality gate, helpline, and legacy crosswalk tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_engine.rag_pipeline import LowZAIRAGPipeline

DATASET_DIR = Path(__file__).resolve().parents[2] / "legal_dataset"

# (query, expected_substring_or_mode, should_be_grounded)
GOLDEN_CASES: list[tuple[str, str, bool]] = [
    ("helmet fine on two wheeler", "194D", True),
    ("child pillion safety harness 40 kmph", "Rule 138", True),
    ("black film on car windows fine", "Rule 100", True),
    ("fancy number plate hsrp fine", "Rule 50", True),
    ("modified exhaust loud horn fine", "190(2)", True),
    ("wrong side driving punishment", "184", True),
    ("drunk driving blood alcohol limit fine", "185", True),
    ("overspeeding car fine", "183", True),
    ("no parking towing vehicle rule", "127", True),
    ("red light jumping disobeying traffic police", "179", True),
    ("driving without licence or insurance", "181", True),
    ("driving without rc certificate", "192", True),
    ("puc certificate expired pollution fine", "Rule 115", True),
    ("triple riding bike challan", "194C", True),
    ("seat belt fine in car", "194B", True),
    ("commercial truck overloading extra tonne", "194", True),
    ("transport permit excess passengers", "194A", True),
    ("good samaritan minor driving 25000", "199A", True),
    ("unauthorized street racing fine", "189", True),
    ("not giving way to ambulance emergency vehicle", "194E", True),
    ("Section 194", "mv-1988-sec-194-overloading", True),
    ("Section 194A", "194A", True),
    ("Section 194B", "194B", True),
    ("Section 194C", "194C", True),
    ("Section 194D", "194D", True),
    ("Section 194E", "194E", True),
    ("Section 194F", "194F", True),
    ("Section 63 BSA electronic evidence", "BSA", True),
    ("Section 63 Copyright piracy", "Copyright", True),
    ("Section 6 HSA daughter property", "Hindu Succession", True),
    ("Section 6 Specific Relief illegal possession", "Specific Relief", True),
    ("BNSS Section 482 anticipatory bail", "482", True),
    ("CrPC 482 quash FIR", "528", True),
    ("triple talaq legal hai kya", "Muslim Women", True),
    ("rash driving accident death", "281", True),
    ("helmut fine on bike", "194D", True),
    ("blak flim windiow penalty", "Rule 100", True),
    ("insurence challan car", "196", True),
    ("divorse mutual consent", "13B", True),
    ("cheq bounce punishment", "138", True),
    ("bina helmet bike chalane pe kitna challan", "194D", True),
    ("daaru pike gaadi chalane pe fine", "185", True),
    ("gadi bina kagaz challan", "181", True),
    ("हेलमेट चालान", "194D", True),
    ("ब्लैक फिल्म जुर्माना", "Rule 100", True),
    ("चेक बाउंस सजा", "138", True),
    ("जीरो एफआईआर क्या है", "173", True),
    ("तीन तलाक कानून", "Muslim Women", True),
    ("दहेज की सजा", "Dowry", True),
    ("गिरफ्तार अधिकार", "Article 22", True),
    ("murder punishment bns", "103", True),
    ("domestic violence protection residence order", "PWDVA", True),
    ("posh workplace sexual harassment committee", "posh-2013-core", True),
    ("arnesh kumar false 498a arrest safeguards", "Arnesh", True),
    ("pocso mandatory reporting juvenile justice", "POCSO", True),
    ("consumer complaint district commission e-filing", "Consumer Protection", True),
    ("rera builder delay flat possession refund interest", "RERA", True),
    ("dpdp data breach penalty 250 crore", "DPDP", True),
    ("gratuity 5 years maternity leave 26 weeks", "Gratuity", True),
    ("income tax 234f late fee gst registration", "234F", True),
    ("rti right to information 30 days reply", "Right to Information", True),
    ("police", "topic_suggestions", False),
    ("helmet", "topic_suggestions", False),
    ("arrested", "topic_suggestions", False),
    ("hi", "assistant_greeting", False),
    ("who are you", "assistant_info", False),
    ("UK divorce settlement law", "Jurisdiction Notice", False),
    ("US california speeding ticket fine", "Jurisdiction Notice", False),
    ("banana", "uncertainty_fallback", False),
    ("quantum physics black hole", "uncertainty_fallback", False),
    ("What is the municipal property tax rate in Mars colony?", "uncertainty_fallback", False),
    ("dog bite", "uncertainty_fallback", False),
]


@pytest.fixture(scope="module")
def rag_pipeline() -> LowZAIRAGPipeline:
    return LowZAIRAGPipeline(dataset_dir=DATASET_DIR, gemini_api_key="")


def test_golden_benchmark_metrics(rag_pipeline: LowZAIRAGPipeline):
    t1 = 0
    t3 = 0
    mrr = 0.0
    n_pos = 0
    n_neg = 0
    neg_ok = 0

    for query, expected, should_ground in GOLDEN_CASES:
        res = rag_pipeline.answer(query)
        if should_ground:
            n_pos += 1
            cands = [
                f"{c.get('id', '')} {c.get('act', '')} {c.get('section', '')}"
                for c in res.citations
            ]
            rank = 0
            for idx, cand in enumerate(cands, start=1):
                if expected.lower() in cand.lower():
                    rank = idx
                    break
            assert rank > 0, f"Missed {query!r}: expected {expected}, got {cands[:1]}"
            t3 += 1
            mrr += 1.0 / rank
            if rank == 1:
                t1 += 1
        else:
            n_neg += 1
            if expected == "Jurisdiction Notice":
                ok = (not res.grounded) and res.category == expected
            else:
                ok = (not res.grounded) and res.engine_mode == expected
            assert ok, f"Bad non-grounded {query!r}: expected {expected}, got {res.engine_mode}/{res.category}"
            neg_ok += 1

    assert t1 / n_pos >= 0.98
    assert t3 == n_pos
    assert mrr / n_pos >= 0.99
    assert neg_ok == n_neg


def test_official_helplines_and_legacy_crosswalk_note(rag_pipeline: LowZAIRAGPipeline):
    cyber = rag_pipeline.answer("online otp fraud identity theft IT Act")
    assert cyber.grounded is True
    assert "1930" in cyber.answer_summary

    women = rag_pipeline.answer("domestic violence protection order PWDVA")
    assert women.grounded is True
    assert "181" in women.answer_summary

    child = rag_pipeline.answer("POCSO mandatory reporting child abuse")
    assert child.grounded is True
    assert "1098" in child.answer_summary

    consumer = rag_pipeline.answer("consumer complaint defective product refund")
    assert consumer.grounded is True
    assert "1915" in consumer.answer_summary

    legacy = rag_pipeline.answer("IPC 420 ka naya BNS section kya hai")
    assert legacy.grounded is True
    assert "1 July 2024" in legacy.answer_summary


def test_unseen_paraphrases_and_non_legal_traps(rag_pipeline: LowZAIRAGPipeline):
    paraphrases = [
        ("can i show soft copy of licence on phone", "181"),
        ("what happens if underage kid drives parents car", "199A"),
        ("how long can police keep someone without magistrate", "Article 22"),
        ("seller charged more than printed price on bottle", "Legal Metrology"),
        ("someone took over my land by force without court order", "Specific Relief"),
        ("bank threatening to seize my house for loan default", "SARFAESI"),
        ("son kicked out elderly parents from house", "Senior Citizens"),
        ("copied my book without permission penalty", "Copyright"),
        ("gaadi pe kala sheesha lagwana allowed hai kya", "Rule 100"),
        ("is ISI helmet mandatory by law?", "194D"),
    ]
    for query, expected in paraphrases:
        res = rag_pipeline.answer(query)
        top = f"{res.applicable_law[:1]} {res.relevant_provisions[:1]} {res.citations[:1]}"
        assert res.grounded is True, f"Expected grounded for {query!r}"
        assert expected.lower() in top.lower(), f"{query!r}: expected {expected}, got {top}"

    traps = [
        "weather forecast in delhi tomorrow",
        "best car to buy under 10 lakhs in india",
        "helmet brand recommendation for bike",
        "how to invest in stock market india",
    ]
    for query in traps:
        res = rag_pipeline.answer(query)
        assert res.grounded is False, f"Trap falsely grounded: {query!r} -> {res.relevant_provisions}"
        assert res.engine_mode == "uncertainty_fallback"


def test_comparison_queries_return_side_by_side_differences(rag_pipeline: LowZAIRAGPipeline):
    # Exact user screenshot query (with typo "diffrence")
    fir_comp = rag_pipeline.answer("what is diffrence between fir and zero fir")
    assert fir_comp.grounded is True
    assert fir_comp.intent == "comparison"
    assert "| Aspect |" in fir_comp.answer_summary
    assert "Zero FIR" in fir_comp.answer_summary
    assert "Key Difference" in fir_comp.answer_summary
    assert "territorial jurisdiction" in fir_comp.answer_summary.lower()

    # General coverage across curated, two-doc, same-doc, Hinglish, and Hindi pairs
    general_pairs = [
        ("difference between zero fir and e-fir", "3 days"),
        ("FIR aur Zero FIR mein kya fark hai", "any police station"),
        ("CrPC 482 vs BNSS 482", "anticipatory bail"),
        ("Article 32 vs Article 226", "High Court"),
        ("theft vs robbery", "309"),
        ("theft vs snatching", "304"),
        ("black film vs hsrp", "Rule 50"),
        ("cheque bounce vs cheating", "138"),
        ("hindu marriage act vs special marriage act", "Special Marriage"),
        ("defamation vs criminal intimidation", "356"),
        ("drunk driving vs overspeeding", "183"),
    ]
    for query, expected_detail in general_pairs:
        res = rag_pipeline.answer(query)
        assert res.grounded is True, f"Failed grounding for {query!r}"
        assert res.intent == "comparison", f"Wrong intent for {query!r}: {res.intent}"
        assert "| --- |" in res.answer_summary, f"Missing comparison table for {query!r}"
        assert expected_detail.lower() in res.answer_summary.lower(), (
            f"{query!r} missing {expected_detail!r}"
        )


def test_banking_sector_rbi_rules_and_screenshot_regressions(rag_pipeline: LowZAIRAGPipeline):
    # Exact user screenshot 1 query must answer RBI T+5 / ₹100 per day (NOT SARFAESI)
    atm_q = rag_pipeline.answer(
        "if bank withdrawal money from atm do not get and after 5 days the bank did not credit back the money to account then"
    )
    assert atm_q.grounded is True
    assert atm_q.citations[0]["id"] == "rbi-failed-txns-atm-tat-2019"
    assert "T+5" in atm_q.answer_summary
    assert "100 per day" in atm_q.answer_summary
    assert "SARFAESI" not in atm_q.answer_summary
    assert "14448" in atm_q.answer_summary

    # Exact user screenshot 2 query (single word "atm") catches ATM T+5 rule (NOT SARFAESI)
    atm_word = rag_pipeline.answer("atm")
    assert atm_word.grounded is False
    assert atm_word.engine_mode == "topic_suggestions"
    assert "T+5" in atm_word.answer_summary
    assert "SARFAESI" not in atm_word.answer_summary

    banking_cases = [
        ("atm se paise nahi nikle aur account se kat gaye", "rbi-failed-txns-atm-tat-2019"),
        ("upi failed money debited not credited", "rbi-failed-txns-atm-tat-2019"),
        ("unauthorized debit card transaction report zero liability", "rbi-unauthorised-txn-zero-liability"),
        ("bank failed is my 5 lakh fd safe dicgc", "rbi-dicgc-deposit-insurance-5lakh"),
        ("loan closed bank not returning original property documents", "rbi-property-docs-release-2023"),
        ("bank not closing my credit card after 7 days", "rbi-credit-card-closure-500-day"),
        ("how to file banking complaint rbi ombudsman", "rbi-integrated-ombudsman-2021"),
        ("bank threatening to seize my house for loan default", "sarfaesi-2002-sec-13"),
        ("cheque bounce punishment section 138", "ni-1881-sec-138"),
    ]
    for query, expected_id in banking_cases:
        res = rag_pipeline.answer(query)
        assert res.grounded is True, f"Expected grounded for {query!r}"
        assert res.citations[0]["id"] == expected_id, (
            f"{query!r}: expected {expected_id}, got {res.citations[0]['id']}"
        )

    atm_vs_upi = rag_pipeline.answer("difference between atm and upi failed transaction")
    assert atm_vs_upi.grounded is True
    assert "| --- |" in atm_vs_upi.answer_summary
    assert "T + 5" in atm_vs_upi.answer_summary
    assert "T + 1" in atm_vs_upi.answer_summary


def test_every_generated_follow_up_suggestion_is_answerable(rag_pipeline: LowZAIRAGPipeline):
    # Legacy screenshot queries (including typo "eitizen" and inside existing history)
    for variant, hist in (
        ("How can a citizen file a complaint or seek remedy under this law?", []),
        ("How can a eitizen file a complaint or seek remedy under this law?", []),
        (
            "How can a eitizen file a complaint or seek remedy under this law?",
            [{"query": "Outside coverage topic", "summary": "none"}],
        ),
    ):
        legacy_chip = rag_pipeline.answer(variant, conversation_history=hist)
        assert legacy_chip.grounded is True
        assert "Zero FIR" in legacy_chip.answer_summary
        assert "14448" in legacy_chip.answer_summary

    # Every suggestion emitted by every indexed record must resolve to a grounded answer
    for doc in rag_pipeline.documents:
        meta = doc.to_dict()
        clf = rag_pipeline.classifier.classify(doc.topic)
        suggs = rag_pipeline._build_follow_ups(
            meta, query=doc.topic, normalized=doc.topic, classification=clf
        )
        for sugg in suggs:
            res = rag_pipeline.answer(sugg)
            assert res.grounded is True, (
                f"Broken suggestion for {doc.doc_id}: {sugg!r} -> {res.engine_mode}"
            )

    # Suggestions from greetings, fallbacks, foreign notices, word-catch & comparisons
    for seed in (
        "hi",
        "who are you",
        "banana",
        "UK divorce law",
        "police",
        "helmet",
        "atm",
        "what is diffrence between fir and zero fir",
    ):
        seed_res = rag_pipeline.answer(seed)
        for sugg in seed_res.follow_up_suggestions:
            res = rag_pipeline.answer(sugg)
            assert res.grounded is True, (
                f"Broken seed suggestion from {seed!r}: {sugg!r} -> {res.engine_mode}"
            )


def test_expanded_citizen_laws_and_compound_queries(rag_pipeline: LowZAIRAGPipeline):
    cases = [
        ("company not paying salary for 3 months", "wages-epf-1952-salary-pf"),
        ("employer not depositing pf epfo", "wages-epf-1952-salary-pf"),
        ("cibil score wrong dispute 30 days rbi", "rbi-cibil-dispute-30-days-2023"),
        ("wrong upi transfer sent money to wrong number", "npci-wrong-upi-transfer-reversal"),
        ("college ragging complaint law india", "ugc-antiragging-2009-certificates"),
        ("college withholding original marksheet degree", "ugc-antiragging-2009-certificates"),
        ("fake call pretending to be police digital arrest", "digital-arrest-scam-1930"),
        ("someone took my photo without permission", "it-2000-sec-66-66e"),
        ("someone slapped me what bns section", "bns-2023-body-property-core"),
    ]
    for query, expected_id in cases:
        res = rag_pipeline.answer(query)
        assert res.grounded is True, f"Expected grounded for {query!r}"
        assert res.citations[0]["id"] == expected_id, (
            f"{query!r}: expected {expected_id}, got {res.citations[0]['id']}"
        )

    ragging = rag_pipeline.answer("college ragging complaint law india")
    assert "1800-180-5522" in ragging.answer_summary

    compound = rag_pipeline.answer("drunk driving and overspeeding penalty")
    assert compound.grounded is True
    assert "Also Covered in Your Question" in compound.answer_summary
    assert "Section 185" in compound.answer_summary
    assert "Section 183" in compound.answer_summary

    wrong_vs_failed = rag_pipeline.answer("difference between wrong upi and failed upi")
    assert wrong_vs_failed.grounded is True
    assert "| --- |" in wrong_vs_failed.answer_summary
