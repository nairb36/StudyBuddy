import math
import re
from collections import Counter
from storage import StorageManager

store = StorageManager()


def _tokenize(text: str) -> list[str]:
    return re.findall(r'\b\w+\b', text.lower())


def _compute_tfidf(query_tokens: list[str], chunks: list[dict]) -> list[tuple[float, dict]]:
    doc_count = len(chunks)
    if doc_count == 0:
        return []

    # Document frequency for each token
    df = Counter()
    chunk_token_counts = []
    for chunk in chunks:
        tokens = set(_tokenize(chunk["text"]))
        chunk_token_counts.append(Counter(_tokenize(chunk["text"])))
        for token in tokens:
            df[token] += 1

    scored = []
    for i, chunk in enumerate(chunks):
        score = 0.0
        tc = chunk_token_counts[i]
        doc_len = sum(tc.values()) or 1
        for qt in query_tokens:
            tf = tc.get(qt, 0) / doc_len
            idf = math.log((doc_count + 1) / (df.get(qt, 0) + 1)) + 1
            score += tf * idf
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def search_documents(chapter_id: str, query: str, top_k: int = 5) -> dict:
    chapter = store.get_chapter(chapter_id)
    if not chapter:
        return {"error": f"Chapter {chapter_id} not found"}

    all_chunks = store.get_all_chunks(chapter_id)
    if not all_chunks:
        return {"results": [], "message": "No documents in this chapter yet."}

    query_tokens = _tokenize(query)
    if not query_tokens:
        return {"results": [], "message": "Empty query."}

    scored = _compute_tfidf(query_tokens, all_chunks)
    top_results = []
    for score, chunk in scored[:top_k]:
        if score > 0:
            top_results.append({
                "text": chunk["text"],
                "filename": chunk.get("filename", "unknown"),
                "pages": chunk.get("pages", []),
                "score": round(score, 4),
                "document_id": chunk.get("document_id", ""),
            })

    return {"results": top_results, "total_chunks_searched": len(all_chunks)}
