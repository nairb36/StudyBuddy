# StudyBuddy

PDF & web research study assistant using MCP (Model Context Protocol).

## Architecture

```
Next.js Frontend (Vercel) → HTTPS REST → FastAPI + MCP Client (Railway) → MCP protocol (in-memory) → MCP Server → Tools → JSON file storage
```

## Project Structure

- `backend/` — Python FastAPI app + MCP server
- `frontend/` — Next.js 14 + TypeScript + Tailwind CSS
- `idea.md` — Original project spec

## Backend

- **Python 3.12+**, dependencies in `backend/requirements.txt`
- Virtualenv at `backend/.venv/`
- `main.py` — FastAPI app, MCP client, LLM agent loop (supports Anthropic, OpenAI, Google)
- `mcp_server.py` — FastMCP server with 11 tools
- `tools/` — Tool implementations (chapters, ingest PDF, ingest URL, search, summarize, quiz, flashcards)
- `storage/store.py` — JSON file-based storage in `./data/`
- Run: `cd backend && source .venv/bin/activate && python main.py`

## Frontend

- Next.js 14 App Router, TypeScript, Tailwind CSS
- Run: `cd frontend && npm run dev`
- Build: `cd frontend && npx next build`

## Key Design Decisions

- MCP client-server communication uses in-memory transport (`create_connected_server_and_client_session`)
- LLM API keys are sent per-request from the frontend, never stored server-side
- Tools are pure data-in/data-out; LLM orchestration happens in the FastAPI agent loop
- Search uses TF-IDF (no vector DB)
- URL ingestion extracts visible text from HTML, chunks it same as PDFs
