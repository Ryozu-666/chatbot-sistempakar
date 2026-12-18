"""
main.py — Entry point aplikasi backend FastAPI
Mendukung eksekusi via:
1. Uvicorn: uvicorn backend.main:app --port 8000 --reload
2. Eksekusi langsung: python backend/main.py (tombol Play di VS Code)
"""
import os
import sys
from pathlib import Path

# Pastikan direktori root proyek selalu terdaftar di sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

try:
    from .config import KNOWLEDGE_DIR, LLM_PROVIDER, GEMINI_API_KEY, ANTHROPIC_API_KEY, LLM_MODEL
    from .llm.client import GeminiClient, ClaudeClient, MockLLMClient
    from .chat_service import ChatService
    from .api.chat import router as chat_router, set_chat_service
except (ImportError, ValueError):
    from backend.config import KNOWLEDGE_DIR, LLM_PROVIDER, GEMINI_API_KEY, ANTHROPIC_API_KEY, LLM_MODEL
    from backend.llm.client import GeminiClient, ClaudeClient, MockLLMClient
    from backend.chat_service import ChatService
    from backend.api.chat import router as chat_router, set_chat_service

app = FastAPI(
    title="Pakar Diagnosis Mesin Motor API",
    version="1.0.0",
    description="Sistem Pakar Berbasis Chatbot untuk Diagnosis Masalah Mesin Motor 4-Tak Injeksi"
)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    # Inisialisasi LLM Client sesuai konfigurasi
    if LLM_PROVIDER == "gemini":
        llm = GeminiClient(api_key=GEMINI_API_KEY, model=LLM_MODEL)
    elif LLM_PROVIDER == "claude":
        llm = ClaudeClient(api_key=ANTHROPIC_API_KEY)
    else:
        llm = MockLLMClient()

    # Inisialisasi ChatService
    service = ChatService(kb_dir=KNOWLEDGE_DIR, llm_client=llm)
    set_chat_service(service)


app.include_router(chat_router)


@app.get("/")
def root():
    return {
        "system": "Pakar Diagnosis Mesin Motor — Sistem Pakar",
        "status": "ready"
    }


if __name__ == "__main__":
    import uvicorn
    print("===================================================")
    print(" Menjalankan FastAPI Server di http://localhost:8000")
    print(" Dokumentasi Swagger API : http://localhost:8000/docs")
    print("===================================================")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
