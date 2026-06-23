from groq import Groq
from google import genai
from langfuse import observe, get_client

from app.config import settings


def build_prompt(question: str, sources: list[dict]) -> str:
    context_parts = []

    for index, source in enumerate(sources, start=1):
        context_parts.append(
            f"""
Source {index}
File: {source.get("filename")}
Chunk: {source.get("chunk_index")}
Similarity Score: {source.get("score")}

Content:
{source.get("text")}
"""
        )

    context = "\n\n".join(context_parts)

    return f"""
You are DocIntel AI, a professional document intelligence assistant.

Your job is to answer the user's question using ONLY the uploaded document context.

Core rules:
- Answer only what the user asked.
- Do NOT add extra sections unless they directly support the question.
- Do NOT use outside knowledge.
- Do NOT overclaim.
- Do NOT start with phrases like "Based on the provided context" or "Based on the document".
- If the answer is not found in the context, say: "I could not find this information in the uploaded document."
- Use clean headings and bullet points.
- Mention source numbers where useful, for example: [Source 1], [Source 2].

Special handling:
- If the user asks about professional experience, focus on work experience, internship, responsibilities, AI systems built, tools used, and practical project exposure.
- Do not include Education unless the user asks about education.
- Do not include Skills unless the user asks about skills.
- Do not include Projects unless they are relevant to professional/project experience.
- If the user asks about abstract, results, novelty, methodology, conclusion, or research contribution, organize the answer using those headings.

User Question:
{question}

Document Context:
{context}

Final Answer:
"""


def generate_with_groq(prompt: str) -> str:
    if not settings.groq_api_key:
        return "Groq API key is missing. Please set GROQ_API_KEY in backend/.env."

    client = Groq(api_key=settings.groq_api_key)

    completion = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {
                "role": "system",
                "content": "You are a careful document intelligence assistant.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.2,
        max_tokens=700,
    )

    return completion.choices[0].message.content.strip()


def generate_with_gemini(prompt: str) -> str:
    if not settings.gemini_api_key:
        return "Gemini API key is missing. Please set GEMINI_API_KEY in backend/.env."

    client = genai.Client(api_key=settings.gemini_api_key)

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
    )

    if not response.text:
        return "Gemini returned an empty response."

    return response.text.strip()


@observe(
    name="llm-answer-generation",
    as_type="generation",
    capture_input=False,
    capture_output=False,
)
def generate_answer(question: str, sources: list[dict]) -> str:
    prompt = build_prompt(question, sources)
    provider = settings.llm_provider.lower().strip()

    langfuse = get_client()

    try:
        model_name = settings.groq_model if provider == "groq" else settings.gemini_model

        langfuse.update_current_span(
            input={
                "question": question,
                "provider": provider,
                "model": model_name,
                "sources_count": len(sources),
            },
            metadata={
                "source_chunks": [
                    {
                        "filename": source.get("filename"),
                        "chunk_index": source.get("chunk_index"),
                        "score": source.get("score"),
                    }
                    for source in sources
                ]
            },
        )

        if provider == "groq":
            answer = generate_with_groq(prompt)

        elif provider == "gemini":
            answer = generate_with_gemini(prompt)

        else:
            answer = f"Unsupported LLM_PROVIDER: {settings.llm_provider}. Use 'groq' or 'gemini'."

        langfuse.update_current_span(
            output={
                "answer": answer,
                "answer_length": len(answer),
            }
        )

        return answer

    except Exception as ex:
        error_message = f"LLM generation failed: {str(ex)}"

        langfuse.update_current_span(
            level="ERROR",
            status_message=error_message,
            output={"error": error_message},
        )

        return error_message