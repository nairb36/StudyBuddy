import base64
import fitz  # PyMuPDF
from storage import StorageManager

store = StorageManager()

CHUNK_SIZE = 500  # approximate tokens (~4 chars per token)
CHUNK_OVERLAP = 50
CHARS_PER_TOKEN = 4


def _extract_text_with_pages(pdf_bytes: bytes) -> list[dict]:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():
            pages.append({"page": page_num + 1, "text": text})
    doc.close()
    return pages


def _chunk_pages(pages: list[dict]) -> list[dict]:
    chunks = []
    chunk_chars = CHUNK_SIZE * CHARS_PER_TOKEN
    overlap_chars = CHUNK_OVERLAP * CHARS_PER_TOKEN

    full_text_segments = []
    for page in pages:
        for i in range(0, len(page["text"]), chunk_chars):
            full_text_segments.append({
                "text": page["text"][i:i + chunk_chars],
                "page": page["page"],
            })

    combined_text = ""
    current_pages = set()

    for segment in full_text_segments:
        combined_text += segment["text"]
        current_pages.add(segment["page"])

        while len(combined_text) >= chunk_chars:
            chunk_text = combined_text[:chunk_chars]
            chunks.append({
                "text": chunk_text,
                "pages": sorted(current_pages),
                "chunk_index": len(chunks),
            })
            combined_text = combined_text[chunk_chars - overlap_chars:]
            if len(combined_text) < overlap_chars:
                break

    if combined_text.strip():
        chunks.append({
            "text": combined_text,
            "pages": sorted(current_pages),
            "chunk_index": len(chunks),
        })

    return chunks


def ingest_pdf(chapter_id: str, filename: str, file_data: str) -> dict:
    chapter = store.get_chapter(chapter_id)
    if not chapter:
        return {"error": f"Chapter {chapter_id} not found"}

    pdf_bytes = base64.b64decode(file_data)
    pages = _extract_text_with_pages(pdf_bytes)

    if not pages:
        return {"error": "No text could be extracted from the PDF"}

    doc = store.add_document(chapter_id, filename)
    chunks = _chunk_pages(pages)

    for chunk in chunks:
        chunk["document_id"] = doc["id"]
        chunk["filename"] = filename

    store.save_chunks(chapter_id, doc["id"], chunks)

    return {
        "document_id": doc["id"],
        "filename": filename,
        "chunk_count": len(chunks),
        "page_count": len(pages),
    }
