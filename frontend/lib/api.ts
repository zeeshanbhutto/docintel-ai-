const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api";

export async function uploadPdf(file: File) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/documents/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Upload failed");
  }

  return response.json();
}

export async function listDocuments() {
  const response = await fetch(`${API_BASE_URL}/documents`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to load documents");
  }

  return response.json();
}

export async function askQuestion(question: string, documentId?: string) {
  const response = await fetch(`${API_BASE_URL}/chat/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      document_id: documentId || null,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Question failed");
  }

  return response.json();
}

export async function listChatHistory(documentId?: string) {
  const url = new URL(`${API_BASE_URL}/chat/history`);

  if (documentId) {
    url.searchParams.set("document_id", documentId);
  }

  const response = await fetch(url.toString());

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Failed to load chat history");
  }

  return response.json();
}

export async function submitFeedback(
  chatId: number,
  traceId: string | null | undefined,
  value: 1 | 0,
  comment?: string
) {
  const response = await fetch(`${API_BASE_URL}/chat/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: chatId,
      trace_id: traceId || null,
      value,
      comment: comment || null,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || "Feedback failed");
  }

  return response.json();
}