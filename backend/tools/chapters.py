from storage import StorageManager

store = StorageManager()


def create_chapter(name: str, description: str) -> dict:
    chapter = store.create_chapter(name, description)
    return {"chapter_id": chapter["id"], "name": chapter["name"], "description": chapter["description"]}


def list_chapters() -> list[dict]:
    return store.list_chapters()


def delete_chapter(chapter_id: str) -> dict:
    success = store.delete_chapter(chapter_id)
    if not success:
        return {"error": f"Chapter {chapter_id} not found"}
    return {"deleted": chapter_id}
