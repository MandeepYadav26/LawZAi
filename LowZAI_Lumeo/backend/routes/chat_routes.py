"""AI Legal Chat and History endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request

from backend.authentication.auth_handler import get_current_user, get_optional_user
from backend.controllers.app_controller import AppController, get_controller
from backend.schemas.api_schemas import ChatHistoryItem, ChatQueryRequest, ChatQueryResponse

router = APIRouter(prefix="/chat", tags=["AI Chat"])


@router.post("/ask", response_model=ChatQueryResponse)
def ask_legal_question(
    payload: ChatQueryRequest,
    request: Request,
    current_user: dict[str, Any] | None = Depends(get_optional_user),
    controller: AppController = Depends(get_controller),
) -> ChatQueryResponse:
    client_host = request.client.host if request.client else "anonymous"
    client_key = f"user:{current_user['id']}" if current_user else f"ip:{client_host}"
    return controller.ask_question(payload, client_key=client_key, current_user=current_user)


@router.get("/history", response_model=list[ChatHistoryItem])
def chat_history(
    limit: int = 25,
    current_user: dict[str, Any] = Depends(get_current_user),
    controller: AppController = Depends(get_controller),
) -> list[dict[str, Any]]:
    return controller.get_user_history(user_id=int(current_user["id"]), limit=limit)
