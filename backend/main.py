from pathlib import Path
import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from fastapi.staticfiles import StaticFiles

from backend import memory
from backend.conversation import SYSTEM_PROMPT
from backend.feedback import Feedback, create as create_feedback
from backend.llm import LLMError, generate, is_configured
from backend.safety import check as safety_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
logger = logging.getLogger(__name__)
ESCALATION_REPLY = (
    "Roleplay paused. Please stop and speak to your trainer or supervisor. "
    "If you or anyone else is in immediate danger, call 112."
)

app = FastAPI(
    title="Margaret Care Simulator",
    description="An AI-powered elderly care communication training simulator",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=1000)

    @field_validator("session_id", "message")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


@app.get("/")
def home() -> dict[str, str]:
    return {"status": "ok", "message": "Margaret Care Simulator API is running"}


@app.get("/health")
def health_check() -> dict[str, bool | str]:
    return {"status": "ok", "groq_configured": is_configured()}


@app.post("/chat")
def chat(request: ChatRequest) -> dict[str, str | bool]:
    history = memory.get(request.session_id)
    if memory.is_paused(request.session_id) or safety_check(request.message):
        memory.pause(request.session_id)
        memory.append(request.session_id, {"role": "user", "content": request.message})
        memory.append(request.session_id, {"role": "assistant", "content": ESCALATION_REPLY})
        return {"response": ESCALATION_REPLY, "escalated": True}

    prompt_messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history[-40:],
        {"role": "user", "content": request.message},
    ]
    try:
        response = generate(prompt_messages)
    except LLMError as exc:
        logger.error("Chat LLM request failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Margaret is unavailable right now. Please try again.",
        ) from None

    memory.append(request.session_id, {"role": "user", "content": request.message})
    memory.append(request.session_id, {"role": "assistant", "content": response})
    return {"response": response, "escalated": False}


class FeedbackRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)

    @field_validator("session_id")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


@app.post("/feedback", response_model=Feedback)
def feedback(request: FeedbackRequest) -> Feedback:
    if not memory.exists(request.session_id) or not memory.get(request.session_id):
        raise HTTPException(status_code=404, detail="Session not found or empty.")
    try:
        return create_feedback(memory.get(request.session_id))
    except LLMError as exc:
        logger.error("Feedback LLM request or validation failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Feedback is unavailable right now. Please try again.",
        ) from None


app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
