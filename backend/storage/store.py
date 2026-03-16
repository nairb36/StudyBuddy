import json
import os
import uuid
from pathlib import Path
from typing import Any


DATA_DIR = Path(os.environ.get("DATA_DIR", "./data"))


class StorageManager:
    def __init__(self):
        self.data_dir = DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.chapters_file = self.data_dir / "chapters.json"
        if not self.chapters_file.exists():
            self._write_json(self.chapters_file, [])

    def _read_json(self, path: Path) -> Any:
        if not path.exists():
            return []
        with open(path, "r") as f:
            return json.load(f)

    def _write_json(self, path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    # --- Chapters ---

    def create_chapter(self, name: str, description: str) -> dict:
        chapters = self._read_json(self.chapters_file)
        chapter = {
            "id": str(uuid.uuid4()),
            "name": name,
            "description": description,
        }
        chapters.append(chapter)
        self._write_json(self.chapters_file, chapters)
        chapter_dir = self.data_dir / "chapters" / chapter["id"]
        chapter_dir.mkdir(parents=True, exist_ok=True)
        self._write_json(chapter_dir / "documents.json", [])
        return chapter

    def list_chapters(self) -> list[dict]:
        chapters = self._read_json(self.chapters_file)
        result = []
        for ch in chapters:
            docs = self.list_documents(ch["id"])
            result.append({**ch, "doc_count": len(docs)})
        return result

    def get_chapter(self, chapter_id: str) -> dict | None:
        chapters = self._read_json(self.chapters_file)
        for ch in chapters:
            if ch["id"] == chapter_id:
                return ch
        return None

    def delete_chapter(self, chapter_id: str) -> bool:
        chapters = self._read_json(self.chapters_file)
        new_chapters = [ch for ch in chapters if ch["id"] != chapter_id]
        if len(new_chapters) == len(chapters):
            return False
        self._write_json(self.chapters_file, new_chapters)
        chapter_dir = self.data_dir / "chapters" / chapter_id
        if chapter_dir.exists():
            import shutil
            shutil.rmtree(chapter_dir)
        return True

    # --- Documents ---

    def _docs_file(self, chapter_id: str) -> Path:
        return self.data_dir / "chapters" / chapter_id / "documents.json"

    def add_document(self, chapter_id: str, filename: str) -> dict:
        docs_file = self._docs_file(chapter_id)
        docs = self._read_json(docs_file)
        doc = {
            "id": str(uuid.uuid4()),
            "filename": filename,
            "chapter_id": chapter_id,
        }
        docs.append(doc)
        self._write_json(docs_file, docs)
        return doc

    def list_documents(self, chapter_id: str) -> list[dict]:
        return self._read_json(self._docs_file(chapter_id))

    def remove_document(self, chapter_id: str, document_id: str) -> bool:
        docs_file = self._docs_file(chapter_id)
        docs = self._read_json(docs_file)
        new_docs = [d for d in docs if d["id"] != document_id]
        if len(new_docs) == len(docs):
            return False
        self._write_json(docs_file, new_docs)
        chunks_file = self.data_dir / "chapters" / chapter_id / "chunks" / f"{document_id}.json"
        if chunks_file.exists():
            chunks_file.unlink()
        return True

    # --- Chunks ---

    def save_chunks(self, chapter_id: str, document_id: str, chunks: list[dict]) -> None:
        chunks_dir = self.data_dir / "chapters" / chapter_id / "chunks"
        chunks_dir.mkdir(parents=True, exist_ok=True)
        self._write_json(chunks_dir / f"{document_id}.json", chunks)

    def get_chunks(self, chapter_id: str, document_id: str) -> list[dict]:
        chunks_file = self.data_dir / "chapters" / chapter_id / "chunks" / f"{document_id}.json"
        return self._read_json(chunks_file)

    def get_all_chunks(self, chapter_id: str) -> list[dict]:
        chunks_dir = self.data_dir / "chapters" / chapter_id / "chunks"
        if not chunks_dir.exists():
            return []
        all_chunks = []
        for f in chunks_dir.glob("*.json"):
            all_chunks.extend(self._read_json(f))
        return all_chunks
