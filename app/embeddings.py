"""Turns text into vectors. Used by both ingest.py and rag.py."""
from functools import lru_cache

from app.config import (EMBED_API_KEY, EMBED_API_MODEL, EMBED_BASE_URL,
                        EMBED_MODEL, EMBED_PROVIDER)


@lru_cache
def _local_model():
    from sentence_transformers import SentenceTransformer  # only needed on laptop
    return SentenceTransformer(EMBED_MODEL)


@lru_cache
def _api_client():
    from openai import OpenAI
    if not EMBED_API_KEY:
        raise RuntimeError("EMBED_PROVIDER=api but EMBED_API_KEY is empty. Add your Gemini key.")
    return OpenAI(api_key=EMBED_API_KEY, base_url=EMBED_BASE_URL)


def describe() -> str:
    return EMBED_API_MODEL if EMBED_PROVIDER == "api" else EMBED_MODEL


def embed(texts: list[str]) -> list[list[float]]:
    if EMBED_PROVIDER == "api":
        vectors = []
        for i in range(0, len(texts), 50):
            r = _api_client().embeddings.create(model=EMBED_API_MODEL, input=texts[i:i + 50])
            vectors += [d.embedding for d in r.data]
        return vectors
    return _local_model().encode(texts, normalize_embeddings=True).tolist()
