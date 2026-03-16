from storage import StorageManager

store = StorageManager()

MAX_CONTENT_CHARS = 50000


def generate_flashcards(chapter_id: str, num_cards: int = 10) -> dict:
    chapter = store.get_chapter(chapter_id)
    if not chapter:
        return {"error": f"Chapter {chapter_id} not found"}

    chunks = store.get_all_chunks(chapter_id)
    if not chunks:
        return {"error": f"No content found in chapter '{chapter['name']}'"}

    combined = "\n\n".join(chunk["text"] for chunk in chunks)
    if len(combined) > MAX_CONTENT_CHARS:
        combined = combined[:MAX_CONTENT_CHARS] + "\n\n[Content truncated...]"

    return {
        "content": combined,
        "chapter_name": chapter["name"],
        "num_cards": num_cards,
        "instruction": (
            f"Based on the following content from chapter '{chapter['name']}', "
            f"generate exactly {num_cards} flashcards for studying. "
            f"Return the flashcards as valid JSON with this exact structure: "
            f'{{"flashcards": [{{"front": "question or concept", "back": "answer or explanation"}}]}}. '
            f"Only return the JSON, no other text."
        ),
    }
