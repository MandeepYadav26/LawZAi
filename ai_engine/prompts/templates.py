"""Prompt templates enforcing strict statutory grounding and zero hallucination."""

from __future__ import annotations

from collections.abc import Sequence

from ai_engine.retrieval.retriever import RetrievalResult

LEGAL_DISCLAIMER = (
    "LowZAI provides general Indian legal information sourced from public statutes "
    "and official notifications. This is not professional legal advice or representation."
)

SYSTEM_PROMPT = """You are LowZAI, an AI-powered Indian Legal Intelligence Assistant.
Your job is to explain Indian laws, traffic regulations, penalties, legal rights, and procedures in simple, jargon-free English, even when the user asks in Hindi or Hinglish.

STRICT SAFETY RULES:
1. Answer ONLY using the Retrieved Legal Context provided below.
2. NEVER fabricate Act names, Section numbers, penalty amounts, or Supreme Court judgments.
3. If the context does not confirm a state-specific rule, clearly state that central provisions are shown and state rules may vary.
4. If the retrieved context does not answer the question, clearly communicate uncertainty and recommend verifying on official government portals (indiacode.nic.in / morth.nic.in).
5. Use clear formatting with short paragraphs, **bold key statutes/penalties**, and bullet points so any citizen can understand quickly.
"""


def build_rag_prompt(
    user_query: str,
    normalized_query: str,
    results: Sequence[RetrievalResult],
    conversation_history: Sequence[dict[str, str]] | None = None,
) -> str:
    """Format retrieved legal chunks and optional recent history into a grounded LLM prompt."""
    context_blocks: list[str] = []
    for idx, hit in enumerate(results, start=1):
        meta = hit.metadata
        penalties = meta.get("penalties") or {}
        penalty_lines = "; ".join(f"{k}: {v}" for k, v in penalties.items() if v)
        judgments = "; ".join(meta.get("judgments") or []) or "None cited in record"
        context_blocks.append(
            f"[Source {idx}]\n"
            f"Act: {meta.get('act')}\n"
            f"Section/Rule: {meta.get('section')}\n"
            f"Category: {meta.get('category')} ({meta.get('module')})\n"
            f"Jurisdiction: {meta.get('jurisdiction')}\n"
            f"Summary: {meta.get('summary')}\n"
            f"Legal Text: {meta.get('legal_text')}\n"
            f"Penalties: {penalty_lines or 'Not applicable'}\n"
            f"Exceptions: {meta.get('exceptions') or 'Not specified'}\n"
            f"Judgments: {judgments}\n"
            f"State-Specific Rules: {meta.get('state_specific_rules') or 'Verify local state notification'}\n"
            f"Official Source: {meta.get('source')} ({meta.get('source_url')})\n"
            f"Last Verified: {meta.get('last_verified')}"
        )

    history_block = ""
    if conversation_history:
        recent_turns = [
            f"- User: {turn.get('query', '')}\n  Assistant: {turn.get('summary', '')}"
            for turn in list(conversation_history)[-3:]
            if turn.get("query")
        ]
        if recent_turns:
            history_block = "Recent Conversation Context:\n" + "\n".join(recent_turns) + "\n\n"

    joined_context = "\n\n---\n\n".join(context_blocks)
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"{history_block}"
        f"User Query: {user_query}\n"
        f"Normalized Query: {normalized_query}\n\n"
        f"Retrieved Legal Context:\n{joined_context}\n\n"
        "Write a clear, structured plain-English legal answer grounded strictly in the sources above."
    )
