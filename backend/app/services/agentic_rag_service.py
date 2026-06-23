from typing import Any, TypedDict

from langgraph.graph import StateGraph, START, END
from langfuse import observe, get_client

from app.config import settings
from app.services.embedding_service import embed_texts
from app.services.vector_service import search_chunks
from app.services.llm_service import generate_answer


class AgenticRagState(TypedDict, total=False):
    question: str
    document_id: str | None
    normalized_question: str
    sources: list[dict[str, Any]]
    all_sources_count: int
    reliable_sources_count: int
    answer: str
    validation: str
    confidence: str


@observe(
    name="question-analyzer-node",
    capture_input=False,
    capture_output=False,
)
def question_analyzer_node(state: AgenticRagState) -> dict:
    question = state.get("question", "").strip()

    normalized_question = " ".join(question.split())

    langfuse = get_client()
    langfuse.update_current_span(
        input={"question": question},
        output={"normalized_question": normalized_question},
    )

    return {
        "normalized_question": normalized_question,
    }


@observe(
    name="retriever-node",
    capture_input=False,
    capture_output=False,
)
def retriever_node(state: AgenticRagState) -> dict:
    question = state.get("normalized_question") or state.get("question", "")
    document_id = state.get("document_id")

    query_vector = embed_texts([question])[0]

    results = search_chunks(
        query_vector=query_vector,
        document_id=document_id,
        limit=5,
    )

    all_sources = []

    for item in results:
        payload = item.payload or {}

        all_sources.append(
            {
                "score": item.score,
                "filename": payload.get("filename"),
                "document_id": payload.get("document_id"),
                "chunk_index": payload.get("chunk_index"),
                "text": payload.get("text"),
            }
        )

    reliable_sources = [
        source
        for source in all_sources
        if float(source.get("score") or 0) >= settings.min_retrieval_score
    ]

    langfuse = get_client()
    langfuse.update_current_span(
        input={
            "question": question,
            "document_id": document_id,
            "min_retrieval_score": settings.min_retrieval_score,
        },
        output={
            "all_sources_count": len(all_sources),
            "reliable_sources_count": len(reliable_sources),
            "retrieved_chunks": [
                {
                    "filename": source.get("filename"),
                    "chunk_index": source.get("chunk_index"),
                    "score": str(source.get("score")),
                    "is_reliable": float(source.get("score") or 0)
                    >= settings.min_retrieval_score,
                }
                for source in all_sources
            ],
        },
    )

    return {
        "sources": reliable_sources,
        "all_sources_count": len(all_sources),
        "reliable_sources_count": len(reliable_sources),
    }


def route_after_retrieval(state: AgenticRagState) -> str:
    reliable_sources_count = state.get("reliable_sources_count", 0)

    if reliable_sources_count >= settings.min_reliable_sources:
        return "answer_generator"

    return "no_answer"


@observe(
    name="no-answer-guardrail-node",
    capture_input=False,
    capture_output=False,
)
def no_answer_node(state: AgenticRagState) -> dict:
    question = state.get("normalized_question") or state.get("question", "")

    answer = (
        "I could not find reliable information in the selected document to answer this question. "
        "Please rephrase the question or upload a more relevant document."
    )

    validation = (
        f"No reliable source chunks met the minimum retrieval score threshold "
        f"of {settings.min_retrieval_score}."
    )

    langfuse = get_client()
    langfuse.update_current_span(
        input={
            "question": question,
            "reliable_sources_count": state.get("reliable_sources_count", 0),
            "min_retrieval_score": settings.min_retrieval_score,
        },
        output={
            "answer": answer,
            "validation": validation,
            "confidence": "low",
        },
    )

    return {
        "answer": answer,
        "validation": validation,
        "confidence": "low",
    }


@observe(
    name="answer-generator-node",
    capture_input=False,
    capture_output=False,
)
def answer_generator_node(state: AgenticRagState) -> dict:
    question = state.get("normalized_question") or state.get("question", "")
    sources = state.get("sources", [])

    answer = generate_answer(
        question=question,
        sources=sources,
    )

    top_score = 0.0

    if sources:
        top_score = max(float(source.get("score") or 0) for source in sources)

    if top_score >= 0.18:
        confidence = "high"
    elif top_score >= settings.min_retrieval_score:
        confidence = "medium"
    else:
        confidence = "low"

    langfuse = get_client()
    langfuse.update_current_span(
        input={
            "question": question,
            "sources_count": len(sources),
            "top_score": top_score,
        },
        output={
            "answer_preview": answer[:500],
            "answer_length": len(answer),
            "confidence": confidence,
        },
    )

    return {
        "answer": answer,
        "confidence": confidence,
    }


@observe(
    name="source-validator-node",
    capture_input=False,
    capture_output=False,
)
def source_validator_node(state: AgenticRagState) -> dict:
    sources = state.get("sources", [])
    answer = state.get("answer", "")
    confidence = state.get("confidence", "unknown")
    existing_validation = state.get("validation")

    if existing_validation:
        validation = existing_validation
    elif not sources:
        validation = "No reliable sources were available. Answer may not be grounded."
    elif "I could not find reliable information" in answer:
        validation = "No-answer guardrail was triggered."
    else:
        validation = (
            f"RAG guardrail passed. Answer generated using {len(sources)} reliable "
            f"source chunk(s). Confidence: {confidence}."
        )

    langfuse = get_client()
    langfuse.update_current_span(
        input={
            "sources_count": len(sources),
            "answer_preview": answer[:300],
            "confidence": confidence,
        },
        output={
            "validation": validation,
        },
    )

    return {
        "validation": validation,
    }


def build_agentic_rag_graph():
    graph_builder = StateGraph(AgenticRagState)

    graph_builder.add_node("question_analyzer", question_analyzer_node)
    graph_builder.add_node("retriever", retriever_node)
    graph_builder.add_node("answer_generator", answer_generator_node)
    graph_builder.add_node("no_answer", no_answer_node)
    graph_builder.add_node("source_validator", source_validator_node)

    graph_builder.add_edge(START, "question_analyzer")
    graph_builder.add_edge("question_analyzer", "retriever")

    graph_builder.add_conditional_edges(
        "retriever",
        route_after_retrieval,
        {
            "answer_generator": "answer_generator",
            "no_answer": "no_answer",
        },
    )

    graph_builder.add_edge("answer_generator", "source_validator")
    graph_builder.add_edge("no_answer", "source_validator")
    graph_builder.add_edge("source_validator", END)

    return graph_builder.compile()


agentic_rag_graph = build_agentic_rag_graph()


def run_agentic_rag(question: str, document_id: str | None = None) -> dict:
    initial_state: AgenticRagState = {
        "question": question,
        "document_id": document_id,
    }

    final_state = agentic_rag_graph.invoke(initial_state)

    return {
        "question": question,
        "answer": final_state.get("answer", ""),
        "sources": final_state.get("sources", []),
        "validation": final_state.get("validation", ""),
        "confidence": final_state.get("confidence", "unknown"),
    }