import json
from mcp.server.fastmcp import FastMCP

from tools.chapters import create_chapter, list_chapters, delete_chapter
from tools.ingest import ingest_pdf
from tools.search import search_documents
from tools.summarize import generate_summary
from tools.quiz import generate_quiz
from tools.flashcards import generate_flashcards
from tools.ingest_url import ingest_url
from storage import StorageManager

mcp = FastMCP("studybuddy")
store = StorageManager()


@mcp.tool()
def tool_create_chapter(name: str, description: str) -> str:
    """Creates a named chapter for organizing study materials."""
    return json.dumps(create_chapter(name, description))


@mcp.tool()
def tool_list_chapters() -> str:
    """Lists all chapters with document counts."""
    return json.dumps(list_chapters())


@mcp.tool()
def tool_delete_chapter(chapter_id: str) -> str:
    """Deletes a chapter and all its documents."""
    return json.dumps(delete_chapter(chapter_id))


@mcp.tool()
def tool_ingest_pdf(chapter_id: str, filename: str, file_data: str) -> str:
    """Ingests a PDF file into a chapter. Extracts text, chunks it, and stores it. file_data must be base64-encoded."""
    return json.dumps(ingest_pdf(chapter_id, filename, file_data))


@mcp.tool()
def tool_list_documents(chapter_id: str) -> str:
    """Lists all documents in a chapter."""
    chapter = store.get_chapter(chapter_id)
    if not chapter:
        return json.dumps({"error": f"Chapter {chapter_id} not found"})
    return json.dumps(store.list_documents(chapter_id))


@mcp.tool()
def tool_remove_document(chapter_id: str, document_id: str) -> str:
    """Removes a document from a chapter."""
    success = store.remove_document(chapter_id, document_id)
    if not success:
        return json.dumps({"error": f"Document {document_id} not found in chapter {chapter_id}"})
    return json.dumps({"deleted": document_id})


@mcp.tool()
def tool_search_documents(chapter_id: str, query: str, top_k: int = 5) -> str:
    """Searches across all document chunks in a chapter using TF-IDF keyword matching."""
    return json.dumps(search_documents(chapter_id, query, top_k))


@mcp.tool()
def tool_generate_summary(chapter_id: str, document_id: str | None = None) -> str:
    """Retrieves content from a chapter or document for summarization."""
    return json.dumps(generate_summary(chapter_id, document_id))


@mcp.tool()
def tool_generate_quiz(chapter_id: str, num_questions: int = 5, difficulty: str = "medium") -> str:
    """Retrieves content from a chapter to generate a quiz."""
    return json.dumps(generate_quiz(chapter_id, num_questions, difficulty))


@mcp.tool()
def tool_generate_flashcards(chapter_id: str, num_cards: int = 10) -> str:
    """Retrieves content from a chapter to generate flashcards."""
    return json.dumps(generate_flashcards(chapter_id, num_cards))


@mcp.tool()
def tool_ingest_url(chapter_id: str, url: str) -> str:
    """Ingests a web page (article, blog, docs, arXiv) into a chapter. Fetches the URL, extracts text, chunks it, and stores it."""
    return json.dumps(ingest_url(chapter_id, url))
