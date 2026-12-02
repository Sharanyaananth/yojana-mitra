"""
Retrieval part of RAG:
  1. embed the user's question (any language)
  2. find the closest chunks in ChromaDB
  3. group them by scheme and drop schemes the user is clearly NOT eligible for
     (age / gender / rural-urban rules from schemes.json)
"""
import json
from functools import lru_cache

import chromadb

from app.config import CHROMA_DIR, COLLECTION, SCHEMES_FILE, TOP_K
from app.embeddings import embed


@lru_cache
def _collection():
    return chromadb.PersistentClient(path=str(CHROMA_DIR)).get_collection(COLLECTION)


@lru_cache
def all_schemes() -> dict:
    data = json.loads(SCHEMES_FILE.read_text(encoding="utf-8"))
    return {s["id"]: s for s in data}


def profile_to_text(p: dict | None) -> str:
    """Turn the profile form into a sentence that helps retrieval."""
    if not p:
        return ""
    parts = []
    if p.get("age"): parts.append(f"age {p['age']}")
    if p.get("gender"): parts.append(p["gender"])
    if p.get("occupation"): parts.append(p["occupation"])
    if p.get("area"): parts.append(f"lives in {p['area']} area")
    if p.get("state"): parts.append(f"from {p['state']}")
    if p.get("category"): parts.append(f"social category {p['category']}")
    if p.get("income"): parts.append(f"annual family income Rs {p['income']}")
    return "User profile: " + ", ".join(parts) if parts else ""


def is_eligible(scheme: dict, p: dict | None) -> bool:
    """Hard filter on simple rules. If the user didn't give a value, we don't filter on it."""
    if not p:
        return True
    r = scheme.get("rules", {})
    try:
        age = int(p["age"]) if p.get("age") else None
    except ValueError:
        age = None
    if age is not None:
        if "min_age" in r and age < r["min_age"]:
            return False
        if "max_age" in r and age > r["max_age"]:
            return False
    if r.get("gender") and p.get("gender") and p["gender"].lower() != r["gender"]:
        return False
    if r.get("area") and p.get("area") and p["area"].lower() != r["area"]:
        return False
    return True


def retrieve(question: str, profile: dict | None = None, k: int = TOP_K) -> list[dict]:
    query = f"{question}\n{profile_to_text(profile)}".strip()
    vec = embed([query])
    res = _collection().query(query_embeddings=vec, n_results=30)

    # Best score per scheme (lower distance = more similar)
    best: dict[str, float] = {}
    for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
        sid = meta["scheme_id"]
        best[sid] = min(best.get(sid, 9.0), dist)

    schemes = all_schemes()
    ranked = sorted(best, key=best.get)
    out = []
    for sid in ranked:
        s = schemes[sid]
        if is_eligible(s, profile):
            out.append({**s, "score": round(1 - best[sid], 3)})
        if len(out) == k:
            break
    return out