from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import chat, documents
from app.config import settings
from app.db import init_db
from app.services.vector_service import ensure_collection

app = FastAPI(title=settings.app_name)

origins = [origin.strip() for origin in settings.backend_cors_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_db()
    ensure_collection()


@app.get("/health")
def health_check():
    return {"status": "ok", "app": settings.app_name}


app.include_router(documents.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
