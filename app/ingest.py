"""
STEP 2 - Index the data: chunk schemes.json, embed, store in ChromaDB.
Run:  python -m app.ingest
"""
import json
import shutil

import chromadb

from app.config import CHROMA_DIR, COLLECTION, SCHEMES_FILE
from app.embeddings import describe, embed


def scheme_to_chunks(s: dict) -> list[tuple[str, str]]:
    head = f"Scheme: {s['name']} | Category: {s['category']} | For: {s['for_whom']}"
    return [
        (f"{s['id']}::overview", f"{head}\nBenefits: {s['benefits']}"),
        (f"{s['id']}::eligibility", f"{head}\nWho is eligible: {s['eligibility']}"),
        (f"{s['id']}::documents",
         f"{head}\nDocuments required: {', '.join(s['documents'])}\nHow to apply: {s['how_to_apply']}"),
    ]


def main():
    schemes = json.loads(SCHEMES_FILE.read_text(encoding="utf-8"))
    print(f"Loaded {len(schemes)} schemes")

    ids, docs, metas = [], [], []
    for s in schemes:
        for cid, text in scheme_to_chunks(s):
            ids.append(cid)
            docs.append(text)
            metas.append({"scheme_id": s["id"], "category": s["category"]})

    print(f"Embedding {len(docs)} chunks with {describe()}...")
    vectors = embed(docs)

    shutil.rmtree(CHROMA_DIR, ignore_errors=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    col.add(ids=ids, documents=docs, embeddings=vectors, metadatas=metas)
    print(f"Done. Stored {col.count()} chunks in {CHROMA_DIR}")


if __name__ == "__main__":
    main()