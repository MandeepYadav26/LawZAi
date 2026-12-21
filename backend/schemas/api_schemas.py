"""Typed Pydantic schemas for LowZAI endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app_name: str
    indexed_documents: int
    indexed_chunks: int
    vector_backend: str
    embedder_backend: str


class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    preferred_language: str = Field(default="en", max_length=32)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserProfile(BaseModel):
    id: int
    full_name: str
    email: str
    preferred_language: str
    role: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile


class ConversationTurn(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    summary: str = Field(default="", max_length=2000)


class ChatQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    session_id: str = Field(default="default-session", max_length=64)
    jurisdiction: str | None = Field(default=None, max_length=64)
    module: str | None = Field(default=None, max_length=32)
    category_slug: str | None = Field(default=None, max_length=80)
    vehicle_type: str | None = Field(default=None, max_length=64)
    conversation_history: list[ConversationTurn] = Field(default_factory=list)


class SourceLink(BaseModel):
    source: str
    url: str


class CitationItem(BaseModel):
    id: str | None = None
    act: str
    section: str
    category: str | None = None
    jurisdiction: str | None = None
    source_url: str
    last_verified: str | None = None
    relevance_score: float


class ChatQueryResponse(BaseModel):
    query: str
    normalized_query: str
    module: str
    category: str
    jurisdiction: str
    grounded: bool
    answer_summary: str
    applicable_law: list[str]
    relevant_provisions: list[str]
    supreme_court_judgments: list[str]
    applicable_penalties: list[str]
    exceptions: list[str]
    state_specific_rules: list[str]
    official_sources: list[SourceLink]
    follow_up_suggestions: list[str] = Field(default_factory=list)
    last_verified: str | None = None
    disclaimer: str
    citations: list[CitationItem]
    engine_mode: str
    intent: str = "general"
    confidence: float = 0.0


class ChatHistoryItem(BaseModel):
    id: int
    session_id: str
    query_text: str
    detected_module: str | None = None
    detected_category: str | None = None
    jurisdiction_code: str
    response: dict[str, Any]
    created_at: str | None = None


class CategoryInfo(BaseModel):
    module: str
    slug: str
    name: str
    description: str
    record_count: int = 0


class LegalRecordSummary(BaseModel):
    id: str
    module: str
    category: str
    category_slug: str
    topic: str
    act: str
    section: str
    jurisdiction: str
    vehicle_type: str
    summary: str
    penalties: dict[str, Any]
    exceptions: str
    judgments: list[str]
    state_specific_rules: str
    source: str
    source_url: str
    last_verified: str
