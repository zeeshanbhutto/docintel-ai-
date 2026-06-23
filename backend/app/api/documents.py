import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.db import Document, get_db
from app.services.embedding_service import embed_texts
from app.services.pdf_service import chunk_text, extract_pdf_text
from app.services.vector_service import upsert_chunks

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported in this MVP.")

    file_bytes = await file.read()
    text = extract_pdf_text(file_bytes)
    chunks = chunk_text(text)

    if not chunks:
        raise HTTPException(status_code=400, detail="No readable text found in this PDF.")

    document_id = str(uuid.uuid4())
    vectors = embed_texts(chunks)
    upsert_chunks(document_id=document_id, filename=file.filename, chunks=chunks, vectors=vectors)

    document = Document(id=document_id, filename=file.filename, total_chunks=len(chunks))
    db.add(document)
    db.commit()

    return {
        "document_id": document_id,
        "filename": file.filename,
        "total_chunks": len(chunks),
        "message": "Document uploaded, chunked, embedded, and indexed successfully.",
    }


@router.get("")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [
        {
            "document_id": doc.id,
            "filename": doc.filename,
            "total_chunks": doc.total_chunks,
            "created_at": doc.created_at,
        }
        for doc in docs
    ]
