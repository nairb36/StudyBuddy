from storage import StorageManager

store = StorageManager()

MAX_CONTENT_CHARS = 50000


def generate_quiz(chapter_id: str, num_questions: int = 5, difficulty: str = "medium") -> dict:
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
        "num_questions": num_questions,
        "difficulty": difficulty,
        "instruction": (
            f"Based on the following content from chapter '{chapter['name']}', "
            f"generate a quiz with exactly {num_questions} multiple-choice questions at {difficulty} difficulty. "
            f"Return the quiz as valid JSON with this exact structure: "
            f'{{"questions": [{{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], "correct_answer": "A", "explanation": "..."}}]}}. '
            f"Only return the JSON, no other text."
        ),
    }
