import base64
import json
import os
from contextlib import asynccontextmanager
from typing import Any

import anyio
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from mcp.client.session import ClientSession
from mcp.shared.memory import create_connected_server_and_client_session

from mcp_server import mcp as mcp_server

load_dotenv()

# --- LLM Provider Abstraction ---

class LLMProvider:
    """Base class for LLM providers that support tool calling."""

    def chat_with_tools(
        self, messages: list[dict], tools: list[dict], system: str
    ) -> dict:
        raise NotImplementedError


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def chat_with_tools(self, messages: list[dict], tools: list[dict], system: str) -> dict:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system,
            tools=tools,
            messages=messages,
        )
        # Normalize to a common format
        content_blocks = []
        for block in response.content:
            if block.type == "text":
                content_blocks.append({"type": "text", "text": block.text})
            elif block.type == "tool_use":
                content_blocks.append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                })
        return {
            "stop_reason": "tool_use" if response.stop_reason == "tool_use" else "end",
            "content": content_blocks,
        }


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def _convert_tools_to_openai(self, tools: list[dict]) -> list[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("input_schema", {}),
                },
            }
            for t in tools
        ]

    def _convert_messages_to_openai(self, messages: list[dict], system: str) -> list[dict]:
        oai_messages = [{"role": "system", "content": system}]
        for msg in messages:
            if msg["role"] == "user":
                # Check if it's tool results
                if isinstance(msg["content"], list) and msg["content"] and isinstance(msg["content"][0], dict) and msg["content"][0].get("type") == "tool_result":
                    for tr in msg["content"]:
                        oai_messages.append({
                            "role": "tool",
                            "tool_call_id": tr["tool_use_id"],
                            "content": tr["content"] if isinstance(tr["content"], str) else json.dumps(tr["content"]),
                        })
                else:
                    oai_messages.append({"role": "user", "content": msg["content"] if isinstance(msg["content"], str) else json.dumps(msg["content"])})
            elif msg["role"] == "assistant":
                # Rebuild assistant message with tool_calls if present
                content_parts = msg.get("content", [])
                if isinstance(content_parts, str):
                    oai_messages.append({"role": "assistant", "content": content_parts})
                else:
                    text_parts = [b["text"] for b in content_parts if b.get("type") == "text"]
                    tool_calls = [
                        {
                            "id": b["id"],
                            "type": "function",
                            "function": {"name": b["name"], "arguments": json.dumps(b["input"])},
                        }
                        for b in content_parts if b.get("type") == "tool_use"
                    ]
                    assistant_msg: dict[str, Any] = {"role": "assistant"}
                    if text_parts:
                        assistant_msg["content"] = " ".join(text_parts)
                    if tool_calls:
                        assistant_msg["tool_calls"] = tool_calls
                        if "content" not in assistant_msg:
                            assistant_msg["content"] = None
                    else:
                        assistant_msg["content"] = assistant_msg.get("content", "")
                    oai_messages.append(assistant_msg)
        return oai_messages

    def chat_with_tools(self, messages: list[dict], tools: list[dict], system: str) -> dict:
        oai_tools = self._convert_tools_to_openai(tools)
        oai_messages = self._convert_messages_to_openai(messages, system)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=oai_messages,
            tools=oai_tools if oai_tools else None,
        )
        choice = response.choices[0]
        content_blocks = []

        if choice.message.content:
            content_blocks.append({"type": "text", "text": choice.message.content})

        stop_reason = "end"
        if choice.message.tool_calls:
            stop_reason = "tool_use"
            for tc in choice.message.tool_calls:
                content_blocks.append({
                    "type": "tool_use",
                    "id": tc.id,
                    "name": tc.function.name,
                    "input": json.loads(tc.function.arguments),
                })

        return {"stop_reason": stop_reason, "content": content_blocks}


class GoogleProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        from google import genai
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def _convert_tools_to_google(self, tools: list[dict]) -> list[dict]:
        from google.genai import types
        function_declarations = []
        for t in tools:
            schema = t.get("input_schema", {})
            properties = schema.get("properties", {})
            # Clean properties for Google format - remove unsupported fields
            clean_props = {}
            for k, v in properties.items():
                clean_props[k] = {pk: pv for pk, pv in v.items() if pk in ("type", "description", "enum")}
            function_declarations.append(types.FunctionDeclaration(
                name=t["name"],
                description=t.get("description", ""),
                parameters=types.Schema(
                    type="OBJECT",
                    properties={k: types.Schema(**v) for k, v in clean_props.items()} if clean_props else None,
                    required=schema.get("required", []),
                ) if clean_props else None,
            ))
        return [types.Tool(function_declarations=function_declarations)]

    def chat_with_tools(self, messages: list[dict], tools: list[dict], system: str) -> dict:
        from google.genai import types

        google_tools = self._convert_tools_to_google(tools)

        # Build contents from messages
        contents = []
        for msg in messages:
            if msg["role"] == "user":
                if isinstance(msg["content"], list) and msg["content"] and isinstance(msg["content"][0], dict) and msg["content"][0].get("type") == "tool_result":
                    parts = []
                    for tr in msg["content"]:
                        parts.append(types.Part.from_function_response(
                            name=tr.get("_tool_name", "unknown"),
                            response=json.loads(tr["content"]) if isinstance(tr["content"], str) else tr["content"],
                        ))
                    contents.append(types.Content(role="user", parts=parts))
                else:
                    content_text = msg["content"] if isinstance(msg["content"], str) else json.dumps(msg["content"])
                    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=content_text)]))
            elif msg["role"] == "assistant":
                content_parts = msg.get("content", [])
                if isinstance(content_parts, str):
                    contents.append(types.Content(role="model", parts=[types.Part.from_text(text=content_parts)]))
                else:
                    parts = []
                    for b in content_parts:
                        if b.get("type") == "text":
                            parts.append(types.Part.from_text(text=b["text"]))
                        elif b.get("type") == "tool_use":
                            parts.append(types.Part.from_function_call(
                                name=b["name"],
                                args=b["input"],
                            ))
                    if parts:
                        contents.append(types.Content(role="model", parts=parts))

        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system,
                tools=google_tools,
            ),
        )

        content_blocks = []
        stop_reason = "end"

        if response.candidates and response.candidates[0].content:
            for part in response.candidates[0].content.parts:
                if part.text:
                    content_blocks.append({"type": "text", "text": part.text})
                elif part.function_call:
                    stop_reason = "tool_use"
                    content_blocks.append({
                        "type": "tool_use",
                        "id": f"call_{part.function_call.name}_{id(part)}",
                        "name": part.function_call.name,
                        "input": dict(part.function_call.args) if part.function_call.args else {},
                    })

        if not content_blocks:
            content_blocks.append({"type": "text", "text": response.text or "No response generated."})

        return {"stop_reason": stop_reason, "content": content_blocks}


def create_provider(provider: str, api_key: str, model: str | None = None) -> LLMProvider:
    if provider == "anthropic":
        return AnthropicProvider(api_key, model or "claude-sonnet-4-20250514")
    elif provider == "openai":
        return OpenAIProvider(api_key, model or "gpt-4o")
    elif provider == "google":
        return GoogleProvider(api_key, model or "gemini-2.0-flash")
    else:
        raise ValueError(f"Unknown provider: {provider}")


# --- MCP Client Session Manager ---

class MCPClientManager:
    """Manages the MCP client session connected to the in-process MCP server."""

    def __init__(self):
        self._client: ClientSession | None = None
        self._tools: list[dict] = []
        self._task_group = None
        self._exit_stack = None

    @asynccontextmanager
    async def connect(self):
        """Connect to the MCP server and yield the manager."""
        async with create_connected_server_and_client_session(
            mcp_server._mcp_server, raise_exceptions=True
        ) as client:
            self._client = client
            # Discover tools
            tools_result = await client.list_tools()
            self._tools = [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema,
                }
                for tool in tools_result.tools
            ]
            yield self

    @property
    def tools(self) -> list[dict]:
        return self._tools

    async def call_tool(self, name: str, arguments: dict) -> str:
        if not self._client:
            raise RuntimeError("MCP client not connected")
        result = await self._client.call_tool(name, arguments)
        if result.content:
            return result.content[0].text
        return "{}"


# Global MCP client manager
mcp_client = MCPClientManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp_client.connect():
        yield


app = FastAPI(title="StudyBuddy API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request/Response Models ---

class CreateChapterRequest(BaseModel):
    name: str
    description: str = ""


class ChatRequest(BaseModel):
    message: str
    chapter_id: str
    provider: str = "anthropic"  # "anthropic", "openai", "google"
    api_key: str
    model: str | None = None


class ConfigureProviderRequest(BaseModel):
    provider: str  # "anthropic", "openai", "google"
    api_key: str
    model: str | None = None


# --- Routes ---

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/providers")
async def list_providers():
    return {
        "providers": [
            {
                "id": "anthropic",
                "name": "Anthropic",
                "models": ["claude-sonnet-4-20250514", "claude-haiku-4-5-20251001"],
                "default_model": "claude-sonnet-4-20250514",
            },
            {
                "id": "openai",
                "name": "OpenAI",
                "models": ["gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini"],
                "default_model": "gpt-4o",
            },
            {
                "id": "google",
                "name": "Google",
                "models": ["gemini-2.0-flash", "gemini-2.5-pro", "gemini-2.5-flash"],
                "default_model": "gemini-2.0-flash",
            },
        ]
    }


@app.post("/chapters")
async def api_create_chapter(req: CreateChapterRequest):
    result = await mcp_client.call_tool("tool_create_chapter", {"name": req.name, "description": req.description})
    return json.loads(result)


@app.get("/chapters")
async def api_list_chapters():
    result = await mcp_client.call_tool("tool_list_chapters", {})
    return json.loads(result)


@app.delete("/chapters/{chapter_id}")
async def api_delete_chapter(chapter_id: str):
    result = await mcp_client.call_tool("tool_delete_chapter", {"chapter_id": chapter_id})
    return json.loads(result)


@app.post("/chapters/{chapter_id}/upload")
async def upload_pdfs(chapter_id: str, files: list[UploadFile] = File(...)):
    results = []
    for file in files:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            results.append({"filename": file.filename, "error": "Not a PDF file"})
            continue
        content = await file.read()
        file_data = base64.b64encode(content).decode("utf-8")
        result = await mcp_client.call_tool("tool_ingest_pdf", {
            "chapter_id": chapter_id,
            "filename": file.filename,
            "file_data": file_data,
        })
        results.append(json.loads(result))
    return results


class AddLinkRequest(BaseModel):
    url: str


@app.post("/chapters/{chapter_id}/add-link")
async def add_link(chapter_id: str, req: AddLinkRequest):
    result = await mcp_client.call_tool("tool_ingest_url", {
        "chapter_id": chapter_id,
        "url": req.url,
    })
    return json.loads(result)


@app.get("/chapters/{chapter_id}/documents")
async def api_list_documents(chapter_id: str):
    result = await mcp_client.call_tool("tool_list_documents", {"chapter_id": chapter_id})
    return json.loads(result)


@app.delete("/chapters/{chapter_id}/documents/{document_id}")
async def api_remove_document(chapter_id: str, document_id: str):
    result = await mcp_client.call_tool("tool_remove_document", {"chapter_id": chapter_id, "document_id": document_id})
    return json.loads(result)


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        llm = create_provider(req.provider, req.api_key, req.model)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to initialize {req.provider} provider: {str(e)}")

    system_prompt = (
        "You are StudyBuddy, a helpful study assistant. You help users study their PDF documents by "
        "searching through content, generating summaries, creating quizzes, and making flashcards. "
        "You have access to tools that let you interact with the user's study materials. "
        f"The current chapter ID is: {req.chapter_id}. Use this chapter_id when calling tools. "
        "When generating quizzes, return the quiz as valid JSON with the structure: "
        '{"questions": [{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], "correct_answer": "A", "explanation": "..."}]}. '
        "When generating flashcards, return as valid JSON with the structure: "
        '{"flashcards": [{"front": "...", "back": "..."}]}. '
        "Always be helpful, accurate, and base your answers on the actual document content."
    )

    messages: list[dict] = [{"role": "user", "content": req.message}]

    max_iterations = 10
    for _ in range(max_iterations):
        try:
            response = llm.chat_with_tools(messages, mcp_client.tools, system_prompt)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"LLM API error: {str(e)}")

        if response["stop_reason"] == "tool_use":
            messages.append({"role": "assistant", "content": response["content"]})

            tool_results = []
            for block in response["content"]:
                if block["type"] == "tool_use":
                    tool_result = await mcp_client.call_tool(block["name"], block["input"])
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block["id"],
                        "content": tool_result,
                        "_tool_name": block["name"],  # Used by Google provider
                    })

            messages.append({"role": "user", "content": tool_results})
        else:
            text_response = ""
            for block in response["content"]:
                if block["type"] == "text":
                    text_response += block["text"]

            response_type = "text"
            structured_data = None

            try:
                json_start = text_response.find("{")
                json_end = text_response.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    potential_json = text_response[json_start:json_end]
                    parsed = json.loads(potential_json)
                    if "questions" in parsed:
                        response_type = "quiz"
                        structured_data = parsed
                    elif "flashcards" in parsed:
                        response_type = "flashcards"
                        structured_data = parsed
            except (json.JSONDecodeError, ValueError):
                pass

            return {
                "response": text_response,
                "type": response_type,
                "data": structured_data,
            }

    return {
        "response": "I'm sorry, I wasn't able to complete that request. Please try again.",
        "type": "text",
        "data": None,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
