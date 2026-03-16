# Claude Code Prompt: StudyBuddy (MCP)

Paste everything below this line into Claude Code:

---

Build a full app called **StudyBuddy** using the Model Context Protocol (MCP). StudyBuddy is a PDF research and study assistant. The system has two parts: a Python MCP server (to deploy on Railway) and a Next.js frontend (to deploy on Vercel). The MCP server exposes tools that let an LLM ingest PDFs, organize them into chapters, search across documents, generate summaries, create quizzes, and generate flashcards.

## Architecture

```
Next.js Frontend (Vercel)
    ↓ HTTPS REST calls
FastAPI Backend + MCP Client (Railway)
    ↓ MCP protocol (internal, same process)
MCP Server with Tools (Railway)
    ↓
Local Storage (JSON files + text chunks on disk)
```

The FastAPI app acts as both the REST API for the frontend AND the MCP client that orchestrates tool calls. The MCP server runs in the same process (using the MCP Python SDK's in-process transport). The LLM (Claude via Anthropic API) is called from the FastAPI layer, which passes available tools from the MCP server and handles the tool call loop.

## Project Structure

```
studybuddy/
├── backend/
│   ├── requirements.txt
│   ├── main.py                  # FastAPI app + MCP client + LLM orchestration
│   ├── mcp_server.py            # MCP server with all tool definitions
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── chapters.py          # Chapter CRUD operations
│   │   ├── ingest.py            # PDF parsing + chunking
│   │   ├── search.py            # Search across document chunks
│   │   ├── summarize.py         # Generate summaries
│   │   ├── quiz.py              # Generate quizzes from content
│   │   └── flashcards.py        # Generate flashcards from content
│   ├── storage/
│   │   ├── __init__.py
│   │   └── store.py             # JSON-based storage for chapters, docs, chunks
│   ├── Dockerfile
│   └── railway.toml
├── frontend/
│   ├── package.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   ├── .env.example             # NEXT_PUBLIC_API_URL=http://localhost:8000
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx         # StudyBuddy main app page
│   │   │   └── globals.css
│   │   ├── components/
│   │   │   ├── Sidebar.tsx      # Chapter list + create chapter
│   │   │   ├── ChatPanel.tsx    # Chat interface with the LLM
│   │   │   ├── DocumentList.tsx # Shows docs in selected chapter
│   │   │   ├── FileUpload.tsx   # Drag-and-drop multi-file upload
│   │   │   ├── QuizView.tsx     # Displays generated quiz
│   │   │   └── FlashcardView.tsx # Displays flashcards
│   │   ├── lib/
│   │   │   └── api.ts           # API client for backend calls
│   │   └── types/
│   │       └── index.ts         # TypeScript types
│   └── vercel.json
└── README.md
```

## Backend Details

### Dependencies (requirements.txt)
```
fastapi
uvicorn
python-multipart
anthropic
mcp
pymupdf
httpx
python-dotenv
```

### MCP Server (`mcp_server.py`)
Use the `mcp` Python SDK. Register these tools:

1. **create_chapter** — Creates a named chapter. Params: `name: str, description: str`. Returns chapter ID.
2. **list_chapters** — Lists all chapters with doc counts. No params.
3. **delete_chapter** — Deletes a chapter and its docs. Params: `chapter_id: str`.
4. **ingest_pdf** — Receives PDF bytes (base64 encoded), extracts text using PyMuPDF, chunks it into ~500-token overlapping chunks, stores chunks with metadata. Params: `chapter_id: str, filename: str, file_data: str (base64)`. Returns doc ID + chunk count.
5. **list_documents** — Lists all docs in a chapter. Params: `chapter_id: str`.
6. **remove_document** — Removes a doc from a chapter. Params: `chapter_id: str, document_id: str`.
7. **search_documents** — Simple keyword/TF-IDF search across all chunks in a chapter. Params: `chapter_id: str, query: str, top_k: int = 5`. Returns matching chunks with source doc + page info.
8. **generate_summary** — Retrieves all chunks for a chapter (or a single doc) and returns them for the LLM to summarize. Params: `chapter_id: str, document_id: str | None`. Returns concatenated text (truncated to fit context).
9. **generate_quiz** — Retrieves content from a chapter and returns it so the LLM can generate a quiz. Params: `chapter_id: str, num_questions: int = 5, difficulty: str = "medium"`. Returns content for quiz generation.
10. **generate_flashcards** — Similar to quiz but for flashcard generation. Params: `chapter_id: str, num_cards: int = 10`. Returns content for flashcard generation.

### FastAPI + MCP Client (`main.py`)
- On startup, initialize the MCP server in-process and discover available tools
- Expose REST endpoints that the frontend calls:
  - `POST /chapters` — create chapter
  - `GET /chapters` — list chapters
  - `DELETE /chapters/{id}` — delete chapter
  - `POST /chapters/{id}/upload` — accept multiple PDF files (multipart form), call ingest_pdf tool for each
  - `GET /chapters/{id}/documents` — list documents in chapter
  - `DELETE /chapters/{id}/documents/{doc_id}` — remove document
  - `POST /chat` — accepts `{ message: str, chapter_id: str }`, runs the LLM agent loop:
    1. Send user message + tool definitions to Claude API
    2. If Claude wants to call a tool, execute it via MCP server, feed result back
    3. Loop until Claude gives a final text response
    4. Return the response (and any structured data like quizzes/flashcards)

The chat endpoint should detect when the LLM response contains structured data (quiz, flashcards) and return it in a structured format alongside the text response, like:
```json
{
  "response": "Here's a quiz based on your chapter...",
  "type": "quiz",  // or "flashcards", "text"
  "data": { ... }  // structured quiz or flashcard data
}
```

### Storage (`storage/store.py`)
Simple JSON file-based storage. Store data in a `./data/` directory:
- `./data/chapters.json` — chapter metadata
- `./data/chapters/{chapter_id}/documents.json` — document metadata
- `./data/chapters/{chapter_id}/chunks/{doc_id}.json` — text chunks with page numbers

No database needed. This keeps it simple for Railway deployment.

### Dockerfile
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Frontend Details

### Tech Stack
- Next.js 14 (App Router)
- TypeScript
- Tailwind CSS
- No component library — keep it clean and custom

### Layout
A two-panel layout:
- **Left sidebar** (~280px): Chapter list at top, "New Chapter" button. Clicking a chapter selects it and shows its docs below the list. Each chapter shows doc count. A file upload zone at the bottom of the sidebar (drag-and-drop, accepts multiple PDFs).
- **Main panel**: Chat interface. Messages between user and assistant. The chat is contextual to the selected chapter. Include quick-action buttons above the chat input: "Summarize", "Quiz me", "Flashcards". These pre-fill the chat input with the appropriate request.

### Key Interactions
1. **Create chapter**: Click "+" or "New Chapter" → modal/inline input for name + description → POST to backend
2. **Upload PDFs**: Drag-and-drop multiple files into the upload zone → shows upload progress for each file → POST multipart to backend → updates doc list
3. **Chat**: Type a message → POST to /chat with message + chapter_id → stream or display response. The LLM can use any tool — searching docs, generating summaries, etc.
4. **Quiz**: When response type is "quiz", render it in a special QuizView component with multiple-choice questions, submit button, and scoring
5. **Flashcards**: When response type is "flashcards", render in FlashcardView with flip-card animation (click to reveal answer)

### Design
- The app is called **StudyBuddy** — use this name in the page title, sidebar header, and browser tab
- Clean, minimal, modern
- Dark mode support
- Subtle animations on card flips, uploads, message appearance
- Use a monospace font for code/technical content in responses
- Color scheme: neutral grays with a teal/green accent (similar to the research/academic feel)

## Environment Variables

### Backend (.env)
```
ANTHROPIC_API_KEY=your-key-here
```

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Important Implementation Notes

1. **The MCP server tools do NOT call the LLM themselves.** Tools like `generate_quiz` just retrieve and return the relevant content. The FastAPI layer's agent loop feeds that content back to Claude, and Claude generates the actual quiz. This keeps the tool layer pure (data in → data out) and the LLM orchestration in one place.

2. **The chat endpoint runs an agent loop.** It's not a single LLM call. The flow is:
   - User says "quiz me on this chapter"
   - Claude decides to call `generate_quiz` tool
   - MCP server returns chapter content
   - Claude receives the content and generates a structured quiz
   - FastAPI parses the response and returns structured JSON to the frontend

3. **CORS**: The FastAPI app must allow requests from the Vercel frontend domain. Use `CORSMiddleware` with appropriate origins.

4. **File handling**: PDFs are uploaded to FastAPI as multipart form data. FastAPI base64-encodes them and passes them to the MCP server's `ingest_pdf` tool.

5. **Search is simple**: Use TF-IDF or basic keyword matching with Python's built-in libraries (no vector DB needed). This keeps deployment simple.

6. **Chunking strategy**: Split PDF text into ~500-token chunks with ~50-token overlap. Track page numbers for each chunk so search results can cite sources.

## Build Order
1. Start with the backend — get the MCP server and FastAPI running locally
2. Test tools manually via the FastAPI endpoints
3. Build the frontend and connect it
4. Test the full flow end-to-end
5. Add Dockerfile + railway.toml for deployment

Build the complete working project. Make sure every file is complete and functional — no placeholder comments or TODOs. The system should work end-to-end when I run the backend locally and the frontend with `npm run dev`.
