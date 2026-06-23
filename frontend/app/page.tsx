"use client";

import { useEffect, useState } from "react";
import {
  askQuestion,
  listChatHistory,
  listDocuments,
   submitFeedback,
  uploadPdf,
} from "@/lib/api";

type UploadResult = {
  document_id: string;
  filename: string;
  total_chunks: number;
  message: string;
};

type DocumentItem = {
  document_id: string;
  filename: string;
  total_chunks: number;
  created_at: string;
};

type Source = {
  score: number;
  filename: string;
  document_id: string;
  chunk_index: number;
  text: string;
};

type ChatResult = {
  chat_id: number;
  trace_id: string | null;
  question: string;
  answer: string;
  sources: Source[];
  validation?: string;
  confidence?: string;
};

type ChatHistoryItem = {
  id: number;
  document_id: string | null;
  trace_id: string | null;
  question: string;
  answer: string;
  feedback: string | null;
  created_at: string;
};

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocumentId, setSelectedDocumentId] = useState("");

  const [question, setQuestion] = useState("");
  const [chatResult, setChatResult] = useState<ChatResult | null>(null);
  const [chatHistory, setChatHistory] = useState<ChatHistoryItem[]>([]);

  const [loading, setLoading] = useState(false);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");
  const [showSources, setShowSources] = useState(false);
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [feedbackStatus, setFeedbackStatus] = useState("");

  async function refreshDocuments() {
    setLoadingDocs(true);

    try {
      const docs = await listDocuments();
      setDocuments(docs);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingDocs(false);
    }
  }

  async function refreshChatHistory(documentId?: string) {
    setLoadingHistory(true);

    try {
      const history = await listChatHistory(documentId || undefined);
      setChatHistory(history);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingHistory(false);
    }
  }

  useEffect(() => {
    refreshDocuments();
  }, []);

  useEffect(() => {
    refreshChatHistory(selectedDocumentId || undefined);
  }, [selectedDocumentId]);

  async function handleUpload() {
    if (!file) return;

    setLoading(true);
    setError("");
    setChatResult(null);

    try {
      const result = await uploadPdf(file);

      setUploadResult(result);
      setSelectedDocumentId(result.document_id);

      await refreshDocuments();
      await refreshChatHistory(result.document_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleAsk() {
    if (!question.trim()) return;

    setLoading(true);
    setError("");
    setShowSources(false);
    setFeedbackStatus("");

    try {
      const result = await askQuestion(
        question,
        selectedDocumentId || undefined
      );

      setChatResult(result);
      setShowSources(false);
      setQuestion("");

      await refreshChatHistory(selectedDocumentId || undefined);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Question failed");
    } finally {
      setLoading(false);
    }
  }

  const selectedDocument = documents.find(
    (doc) => doc.document_id === selectedDocumentId
  );
async function handleFeedback(value: 1 | 0) {
  if (!chatResult?.chat_id) {
    setFeedbackStatus("Feedback is not available for this answer.");
    return;
  }

  setFeedbackLoading(true);
  setFeedbackStatus("");

  try {
    const result = await submitFeedback(
      chatResult.chat_id,
      chatResult.trace_id,
      value,
      value === 1 ? "Helpful answer" : "Not helpful answer"
    );

    setFeedbackStatus(
      value === 1 ? "Thanks for your positive feedback." : "Thanks, we recorded your feedback."
    );

    await refreshChatHistory(selectedDocumentId || undefined);

    console.log(result);
  } catch (err) {
    setFeedbackStatus(err instanceof Error ? err.message : "Feedback failed");
  } finally {
    setFeedbackLoading(false);
  }
}
  return (
    <main className="container">
      <h1>DocIntel AI</h1>

      <p className="small">
        Upload a PDF, index it into Qdrant, then ask questions from the selected
        document.
      </p>

      <section className="card">
        <h2>1. Upload PDF</h2>

        <div className="row">
          <input
            type="file"
            accept="application/pdf"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />

          <button onClick={handleUpload} disabled={!file || loading}>
            {loading ? "Processing..." : "Upload & Index"}
          </button>
        </div>

        {uploadResult && (
          <p className="small">
            Uploaded: <b>{uploadResult.filename}</b>
          </p>
        )}
      </section>

      <section className="card">
        <h2>2. Select Document</h2>

        {loadingDocs ? (
          <p className="small">Loading documents...</p>
        ) : (
          <>
            <select
              value={selectedDocumentId}
              onChange={(e) => setSelectedDocumentId(e.target.value)}
              style={{ width: "100%" }}
            >
              <option value="">Search all uploaded documents</option>

              {documents.map((doc) => (
                <option key={doc.document_id} value={doc.document_id}>
                  {doc.filename}
                </option>
              ))}
            </select>

            {selectedDocument && (
              <p className="small">
                Selected: <b>{selectedDocument.filename}</b>
              </p>
            )}
          </>
        )}
      </section>

      <section className="card">
        <h2>3. Ask Question</h2>

        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask something from the selected document..."
        />

        <br />
        <br />

        <button onClick={handleAsk} disabled={!question.trim() || loading}>
          {loading ? "Thinking..." : "Ask"}
        </button>
      </section>

      {error && (
        <section className="card">
          <b>Error:</b> {error}
        </section>
      )}

      {chatResult && (
        <section className="card">
          <h2>Answer</h2>

          <p className="answer">{chatResult.answer}</p>
          {chatResult.validation && (
  <p className="quality-note">
    <b>Quality Check:</b> {chatResult.validation}
  </p>
)}

{chatResult.confidence && (
  <p className="small">
    Confidence: <b>{chatResult.confidence}</b>
  </p>
)}

          <div className="source-actions">
  <button
    className="secondary-btn"
    onClick={() => setShowSources(!showSources)}
  >
    {showSources ? "Hide Sources" : "View Sources"}
  </button>
</div>

<div className="feedback-actions">
  <button
    className="secondary-btn"
    disabled={feedbackLoading}
    onClick={() => handleFeedback(1)}
  >
    👍 Helpful
  </button>

  <button
    className="secondary-btn"
    disabled={feedbackLoading}
    onClick={() => handleFeedback(0)}
  >
    👎 Not Helpful
  </button>

  {feedbackStatus && <span className="small">{feedbackStatus}</span>}
</div>

          {showSources && (
            <>
              <h3>Sources</h3>

              {chatResult.sources.map((source) => (
                <div
                  className="source"
                  key={`${source.document_id}-${source.chunk_index}`}
                >
                  <p className="small">
                    {source.filename} | Chunk {source.chunk_index} | Score{" "}
                    {source.score.toFixed(3)}
                  </p>

                  <p>{source.text}</p>
                </div>
              ))}
            </>
          )}
        </section>
      )}

      <section className="card">
        <h2>Chat History</h2>

        {selectedDocument && (
          <p className="small">
            Showing history for: <b>{selectedDocument.filename}</b>
          </p>
        )}

        {loadingHistory ? (
          <p className="small">Loading chat history...</p>
        ) : chatHistory.length === 0 ? (
          <p className="small">No chat history yet.</p>
        ) : (
          chatHistory.map((item) => (
            <div className="history-item" key={item.id}>
              <p className="history-question">
                <b>Q:</b> {item.question}
              </p>

              <p className="history-answer">
                <b>A:</b>{" "}
                {item.answer.length > 350
                  ? `${item.answer.slice(0, 350)}...`
                  : item.answer}
              </p>

              <p className="small">
  {new Date(item.created_at).toLocaleString()}
</p>

{item.feedback && (
  <p className="small">
    Feedback: <b>{item.feedback}</b>
  </p>
)}
            </div>
          ))
        )}
      </section>
    </main>
  );
}