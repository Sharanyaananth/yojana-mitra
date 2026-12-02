"""
STEP 4 - The API (FastAPI).
  GET  /api/schemes      -> all schemes (for the searchable directory page)
  POST /api/chat         -> RAG chatbot: retrieve schemes, then ask the LLM
  GET  /                 -> the website (web/ folder)

Run:  uvicorn app.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import LLM_PROVIDER, ROOT
from app.llm import fallback_answer, generate
from app.rag import all_schemes, profile_to_text, retrieve

app = FastAPI(title="Yojana Mitra - Government Scheme Finder")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ChatRequest(BaseModel):
    message: str
    language: str = "en"
    profile: dict | None = None
    history: list[dict] = []  # [{"role": "user"|"assistant", "content": "..."}]


@app.get("/api/schemes")
def list_schemes():
    return list(all_schemes().values())


@app.post("/api/chat")
def chat(req: ChatRequest):
    # Use recent user turns too, so a short follow-up like "I am 35" still retrieves well
    past_user = " ".join(m["content"] for m in req.history[-4:] if m.get("role") == "user")
    schemes = retrieve(f"{past_user} {req.message}", req.profile)

    answer = generate(req.message, schemes, req.history, profile_to_text(req.profile), req.language)
    used_llm = answer is not None
    if not used_llm:
        answer = fallback_answer(schemes)

    return {
        "answer": answer,
        "llm": LLM_PROVIDER if used_llm else "offline",
        "sources": [{"id": s["id"], "name": s["name"], "link": s["link"], "score": s["score"]} for s in schemes],
    }


@app.get("/api/health")
def health():
    return {"ok": True, "llm_provider": LLM_PROVIDER, "schemes": len(all_schemes())}


# Serve the website last so /api routes take priority
app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
