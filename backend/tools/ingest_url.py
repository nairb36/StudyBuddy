import re
import html
from html.parser import HTMLParser

import httpx

from storage import StorageManager
from tools.ingest import _chunk_pages

store = StorageManager()


class _TextExtractor(HTMLParser):
    """Extracts visible text from HTML, skipping script/style/nav/header/footer tags."""

    SKIP_TAGS = {"script", "style", "nav", "header", "footer", "noscript", "svg", "iframe"}

    def __init__(self):
        super().__init__()
        self._result: list[str] = []
        self._skip_depth = 0
        self._current_tag = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        self._current_tag = tag
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        if tag in ("p", "br", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "blockquote"):
            self._result.append("\n")

    def handle_endtag(self, tag: str):
        if tag in self.SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        if tag in ("p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "blockquote", "article", "section"):
            self._result.append("\n")

    def handle_data(self, data: str):
        if self._skip_depth == 0:
            self._result.append(data)

    def get_text(self) -> str:
        text = "".join(self._result)
        text = html.unescape(text)
        # Collapse whitespace while preserving paragraph breaks
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def _extract_text_from_html(html_content: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(html_content)
    return extractor.get_text()


def _extract_title_from_html(html_content: str) -> str | None:
    match = re.search(r"<title[^>]*>(.*?)</title>", html_content, re.IGNORECASE | re.DOTALL)
    if match:
        return html.unescape(match.group(1)).strip()
    return None


def ingest_url(chapter_id: str, url: str) -> dict:
    chapter = store.get_chapter(chapter_id)
    if not chapter:
        return {"error": f"Chapter {chapter_id} not found"}

    try:
        resp = httpx.get(
            url,
            follow_redirects=True,
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; StudyBuddy/1.0)",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        return {"error": f"HTTP {e.response.status_code} fetching {url}"}
    except httpx.RequestError as e:
        return {"error": f"Failed to fetch {url}: {str(e)}"}

    content_type = resp.headers.get("content-type", "")
    body = resp.text

    if "html" in content_type or body.strip().startswith("<!") or body.strip().startswith("<html"):
        text = _extract_text_from_html(body)
        title = _extract_title_from_html(body) or url
    else:
        # Plain text, markdown, etc.
        text = body
        title = url

    if not text or len(text.strip()) < 50:
        return {"error": "Could not extract meaningful text from the URL"}

    # Build page-like structure (treat entire text as page 1)
    # Split into ~2000-char segments to simulate pages for chunking
    segment_size = 2000
    pages = []
    for i in range(0, len(text), segment_size):
        pages.append({"page": i // segment_size + 1, "text": text[i:i + segment_size]})

    doc_name = title[:80] if len(title) > 80 else title
    doc = store.add_document(chapter_id, doc_name)
    chunks = _chunk_pages(pages)

    for chunk in chunks:
        chunk["document_id"] = doc["id"]
        chunk["filename"] = doc_name
        chunk["source_url"] = url

    store.save_chunks(chapter_id, doc["id"], chunks)

    return {
        "document_id": doc["id"],
        "title": doc_name,
        "url": url,
        "chunk_count": len(chunks),
        "text_length": len(text),
    }
