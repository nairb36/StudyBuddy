from storage import StorageManager

store = StorageManager()

MAX_CONTENT_CHARS = 50000  # ~12.5k tokens


def generate_summary(chapter_id: str, document_id: str | None = None) -> dict:
    chapter = store.get_chapter(chapter_id)
    if not chapter:
        return {"error": f"Chapter {chapter_id} not found"}

    if document_id:
        chunks = store.get_chunks(chapter_id, document_id)
        docs = store.list_documents(chapter_id)
        doc_name = next((d["filename"] for d in docs if d["id"] == document_id), "unknown")
        scope = f"document '{doc_name}'"
    else:
        chunks = store.get_all_chunks(chapter_id)
        scope = f"chapter '{chapter['name']}'"

    if not chunks:
        return {"error": f"No content found in {scope}"}

    combined = "\n\n".join(chunk["text"] for chunk in chunks)
    if len(combined) > MAX_CONTENT_CHARS:
        combined = combined[:MAX_CONTENT_CHARS] + "\n\n[Content truncated...]"

    return {
        "content": combined,
        "scope": scope,
        "chunk_count": len(chunks),
        "instruction": f"Please provide a comprehensive summary of the following content from {scope}.",
    }
