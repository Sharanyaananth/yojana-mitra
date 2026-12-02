"""All settings in one place. Values come from the .env file (or the hosting site's environment variables)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SCHEMES_FILE = ROOT / "data" / "schemes.json"
CHROMA_DIR = ROOT / "chroma_db"
COLLECTION = "schemes"

# ---------- Embeddings (used for RAG search) ----------
# "local" = sentence-transformers on your laptop | "api" = Gemini embeddings (use when deploying)
EMBED_PROVIDER = os.getenv("EMBED_PROVIDER", "local").lower()
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
EMBED_API_KEY = os.getenv("EMBED_API_KEY", "")
EMBED_BASE_URL = os.getenv("EMBED_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
EMBED_API_MODEL = os.getenv("EMBED_API_MODEL", "gemini-embedding-001")

# ---------- LLM (writes the answer) ----------
# "ollama" (local) | "openai" (OpenAI or any OpenAI-compatible API like Gemini) | "none"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "") or None

TOP_K = int(os.getenv("TOP_K", "4"))