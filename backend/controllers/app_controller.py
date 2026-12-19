"""Application controllers orchestrating auth, RAG chat, and legal search."""

from __future__ import annotations

import json
import time
from collections import defaultdict, deque
from typing import Any

from fastapi import HTTPException, status

from ai_engine.classification.classifier import INDIAN_LAW_RULES, TRAFFIC_CATEGORY_RULES
from ai_engine.rag_pipeline.pipeline import LowZAIRAGPipeline
from backend.authentication.auth_handler import (
    create_access_token,
    hash_password,
    verify_password,
)
from backend.config import settings
from backend.database.connection import DatabaseManager, get_db_manager
from backend.models.entities import ChatHistoryRepository, UserRepository
from backend.schemas.api_schemas import (
    AuthResponse,
    CategoryInfo,
    ChatQueryRequest,
    ChatQueryResponse,
    HealthResponse,
    LegalRecordSummary,
    LoginRequest,
    SignupRequest,
    UserProfile,
)

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    "helmet-safety": "Helmet violations, pillion safety, child safety",
    "glass-visibility": "Black film, tinted glass, curtains, windshield modifications",
    "number-plates": "Fancy plates, missing plates, incorrect fonts, HSRP",
    "vehicle-modifications": "Modified exhaust, horns, headlights, suspension, tyres",
    "driving-violations": "Wrong-side driving, rash driving, overspeeding, drunk driving",
    "parking": "Wrong parking, no-parking zones, footpath parking",
    "traffic-signals": "Red light jumping, illegal U-turns, wrong lanes",
    "vehicle-documents": "RC, DL, insurance, PUC, permits",
    "pollution": "Excessive smoke, noise, emission violations",
    "motorcycle-rules": "Triple riding, illegal modifications, dangerous riding",
    "car-rules": "Seat belts, tinted windows, illegal lighting",
    "commercial-vehicles": "Overloading, permits, fitness certificates",
    "road-safety": "Dangerous overtaking, racing, mobile phone usage",
    "other-violations": "Accident-related duties, traffic obstruction, temporary restrictions",
}


class SlidingWindowRateLimiter:
    """Simple per-client sliding-window rate limiter (requests per 60 seconds)."""

    def __init__(self, max_per_minute: int = 60) -> None:
        self.max_per_minute = max_per_minute
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        window = self._buckets[key]
        while window and now - window[0] > 60.0:
            window.popleft()
        if len(window) >= self.max_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait a minute before sending more queries.",
            )
        window.append(now)


class AppController:
    """Central service container for LowZAI FastAPI routes."""

    def __init__(
        self,
        db: DatabaseManager | None = None,
        gemini_api_key: str | None = None,
    ) -> None:
        self.db = db or get_db_manager()
        self.users = UserRepository(self.db)
        self.history = ChatHistoryRepository(self.db)
        self.rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_per_minute)
        self.rag = LowZAIRAGPipeline(
            dataset_dir=settings.dataset_dir,
            gemini_api_key=settings.gemini_api_key if gemini_api_key is None else gemini_api_key,
            llm_model=settings.llm_model,
            embedding_model=settings.embedding_model,
        )

    def health(self) -> HealthResponse:
        assert self.rag.vector_store is not None
        return HealthResponse(
            status="ok",
            app_name=settings.app_name,
            indexed_documents=len(self.rag.documents),
            indexed_chunks=len(self.rag.chunks),
            vector_backend=self.rag.vector_store.backend_name,
            embedder_backend=self.rag.embedder.backend_name,
        )

    def signup(self, req: SignupRequest) -> AuthResponse:
        if self.users.get_by_email(req.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        created = self.users.create(
            full_name=req.full_name,
            email=req.email,
            password_hash=hash_password(req.password),
            preferred_language=req.preferred_language,
        )
        token = create_access_token(
            subject=str(created["id"]),
            extra_claims={"email": created["email"], "role": created["role"]},
        )
        return AuthResponse(
            access_token=token,
            user=UserProfile(
                id=created["id"],
                full_name=created["full_name"],
                email=created["email"],
                preferred_language=created["preferred_language"],
                role=created["role"],
            ),
        )

    def login(self, req: LoginRequest) -> AuthResponse:
        user = self.users.get_by_email(req.email)
        if not user or not verify_password(req.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        token = create_access_token(
            subject=str(user["id"]),
            extra_claims={"email": user["email"], "role": user["role"]},
        )
        return AuthResponse(
            access_token=token,
            user=UserProfile(
                id=user["id"],
                full_name=user["full_name"],
                email=user["email"],
                preferred_language=user["preferred_language"],
                role=user["role"],
            ),
        )

    def ask_question(
        self,
        req: ChatQueryRequest,
        client_key: str,
        current_user: dict[str, Any] | None = None,
    ) -> ChatQueryResponse:
        self.rate_limiter.check(client_key)
        rag_result = self.rag.answer(
            query=req.query,
            jurisdiction_override=req.jurisdiction,
            module_override=req.module,
            category_override=req.category_slug,
            vehicle_type_override=req.vehicle_type,
            conversation_history=[
                {"query": t.query, "summary": t.summary}
                for t in req.conversation_history
            ],
        )
        payload = rag_result.to_dict()
        if current_user:
            self.history.save_entry(
                user_id=int(current_user["id"]),
                session_id=req.session_id,
                query_text=req.query,
                response_payload=payload,
            )
        return ChatQueryResponse(**payload)

    def get_user_history(self, user_id: int, limit: int = 25) -> list[dict[str, Any]]:
        rows = self.history.list_by_user(user_id=user_id, limit=limit)
        for row in rows:
            if row.get("created_at") is not None:
                row["created_at"] = str(row["created_at"])
        return rows

    def list_categories(self, module: str) -> list[CategoryInfo]:
        counts: dict[str, int] = defaultdict(int)
        for doc in self.rag.documents:
            if doc.module == module:
                counts[doc.category_slug] += 1

        if module == "traffic_law":
            rules = [
                *TRAFFIC_CATEGORY_RULES,
                ("Other Violations", "other-violations", ()),
            ]
        else:
            rules = INDIAN_LAW_RULES

        return [
            CategoryInfo(
                module=module,
                slug=slug,
                name=name,
                description=CATEGORY_DESCRIPTIONS.get(
                    slug, f"Central & state legal information for {name}"
                ),
                record_count=counts.get(slug, 0),
            )
            for name, slug, _ in rules
        ]

    def filter_records(
        self,
        module: str | None = None,
        category_slug: str | None = None,
        vehicle_type: str | None = None,
        jurisdiction: str | None = None,
        query: str | None = None,
    ) -> list[LegalRecordSummary]:
        q = (query or "").strip().lower()
        results: list[LegalRecordSummary] = []
        for doc in self.rag.documents:
            if module and doc.module != module:
                continue
            if category_slug and doc.category_slug != category_slug:
                continue
            if vehicle_type and vehicle_type != "All":
                if doc.vehicle_type not in ("All", vehicle_type, "Four-Wheeler & Two-Wheeler"):
                    continue
            if jurisdiction and jurisdiction != "India":
                if doc.jurisdiction not in ("India", jurisdiction):
                    continue
            if q:
                haystack = " ".join(
                    [
                        doc.topic,
                        doc.act,
                        doc.section,
                        doc.category,
                        doc.summary,
                        " ".join(doc.keywords),
                    ]
                ).lower()
                if q not in haystack:
                    continue

            results.append(
                LegalRecordSummary(
                    id=doc.doc_id,
                    module=doc.module,
                    category=doc.category,
                    category_slug=doc.category_slug,
                    topic=doc.topic,
                    act=doc.act,
                    section=doc.section,
                    jurisdiction=doc.jurisdiction,
                    vehicle_type=doc.vehicle_type,
                    summary=doc.summary,
                    penalties=doc.penalties,
                    exceptions=doc.exceptions,
                    judgments=doc.judgments,
                    state_specific_rules=doc.state_specific_rules,
                    source=doc.source,
                    source_url=doc.source_url,
                    last_verified=doc.last_verified,
                )
            )
        return results

    def get_inventory(self) -> dict[str, Any]:
        inv_path = settings.dataset_dir / "dataset_inventory.json"
        if not inv_path.exists():
            return {"modules": {}}
        return json.loads(inv_path.read_text(encoding="utf-8"))


_controller: AppController | None = None


def get_controller() -> AppController:
    global _controller
    if _controller is None:
        _controller = AppController()
    return _controller
