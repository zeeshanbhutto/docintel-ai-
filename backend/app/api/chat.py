from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from langfuse import observe, get_client, propagate_attributes

from app.config import settings
from app.db import ChatMessage, get_db
from app.services.agentic_rag_service import run_agentic_rag

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str
    document_id: str | None = None


class FeedbackRequest(BaseModel):
    chat_id: int
    trace_id: str | None = None
    value: int
    comment: str | None = None


@observe(
    name="docintel-agentic-rag-workflow",
    capture_input=False,
    capture_output=False,
)
def execute_chat_pipeline(question: str, document_id: str | None):
    langfuse = get_client()

    with propagate_attributes(
        trace_name="DocIntel AI Agentic RAG",
        session_id=document_id or "all-documents",
        user_id="local-dev-user",
        tags=[
            "docintel-ai",
            "agentic-rag",
            "langgraph",
            "qdrant",
            settings.llm_provider,
        ],
        metadata={
            "llm_provider": settings.llm_provider,
            "qdrant_collection": settings.qdrant_collection,
            "workflow": "langgraph-agentic-rag",
        },
    ):
        langfuse.update_current_span(
            input={
                "question": question,
                "document_id": document_id,
            }
        )

        result = run_agentic_rag(
            question=question,
            document_id=document_id,
        )

        trace_id = langfuse.get_current_trace_id()

        result["trace_id"] = trace_id

        langfuse.update_current_span(
            output={
                "answer_preview": result.get("answer", "")[:500],
                "sources_count": len(result.get("sources", [])),
                "validation": result.get("validation"),
                "trace_id": trace_id,
            }
        )

        return result


@router.post("/ask")
def ask_document(request: ChatRequest, db: Session = Depends(get_db)):
    result = execute_chat_pipeline(
        question=request.question,
        document_id=request.document_id,
    )

    chat_message = ChatMessage(
        document_id=request.document_id,
        trace_id=result.get("trace_id"),
        question=request.question,
        answer=result["answer"],
    )

    db.add(chat_message)
    db.commit()
    db.refresh(chat_message)

    result["chat_id"] = chat_message.id

    return result


@router.post("/feedback")
def submit_feedback(request: FeedbackRequest, db: Session = Depends(get_db)):
    if request.value not in [0, 1]:
        raise HTTPException(status_code=400, detail="Feedback value must be 1 or 0.")

    chat_message = (
        db.query(ChatMessage)
        .filter(ChatMessage.id == request.chat_id)
        .first()
    )

    if not chat_message:
        raise HTTPException(status_code=404, detail="Chat message not found.")

    feedback_text = "positive" if request.value == 1 else "negative"

    chat_message.feedback = feedback_text
    db.commit()

    langfuse_score_status = "not_sent"

    try:
        trace_id = request.trace_id or chat_message.trace_id

        if trace_id:
            langfuse = get_client()

            langfuse.create_score(
                trace_id=trace_id,
                name="user-feedback",
                value=request.value,
                data_type="NUMERIC",
                comment=request.comment or feedback_text,
            )

            langfuse.flush()
            langfuse_score_status = "sent"

    except Exception as ex:
        langfuse_score_status = f"failed: {str(ex)}"

    return {
        "message": "Feedback submitted successfully.",
        "chat_id": request.chat_id,
        "feedback": feedback_text,
        "langfuse_score_status": langfuse_score_status,
    }


@router.get("/history")
def get_chat_history(document_id: str | None = None, db: Session = Depends(get_db)):
    query = db.query(ChatMessage)

    if document_id:
        query = query.filter(ChatMessage.document_id == document_id)

    history = query.order_by(ChatMessage.created_at.desc()).limit(20).all()

    return [
        {
            "id": item.id,
            "document_id": item.document_id,
            "trace_id": item.trace_id,
            "question": item.question,
            "answer": item.answer,
            "feedback": item.feedback,
            "created_at": item.created_at,
        }
        for item in history
    ]