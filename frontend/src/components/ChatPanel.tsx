"use client";

import { useState, useRef, useEffect } from "react";
import type { Chapter, ChatMessage, LLMConfig, Quiz, FlashcardSet } from "@/types";
import { chat } from "@/lib/api";
import QuizView from "./QuizView";
import FlashcardView from "./FlashcardView";

interface ChatPanelProps {
  chapter: Chapter | null;
  messages: ChatMessage[];
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
  llmConfig: LLMConfig;
}

export default function ChatPanel({
  chapter,
  messages,
  setMessages,
  llmConfig,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSend(messageOverride?: string) {
    const msg = messageOverride || input.trim();
    if (!msg || !chapter || loading) return;
    if (!llmConfig.apiKey) {
      alert("Please enter an API key in the sidebar.");
      return;
    }

    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: msg }]);
    setLoading(true);

    try {
      const res = await chat(
        msg,
        chapter.id,
        llmConfig.provider,
        llmConfig.apiKey,
        llmConfig.model
      );
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.response,
          type: res.type,
          data: res.data,
        },
      ]);
    } catch (e: unknown) {
      const errorMsg = e instanceof Error ? e.message : "Something went wrong";
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${errorMsg}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  const quickActions = [
    { label: "Summarize", message: "Please summarize the content in this chapter." },
    { label: "Quiz me", message: "Create a quiz with 5 questions based on this chapter's content." },
    { label: "Flashcards", message: "Generate 10 flashcards from this chapter's content." },
  ];

  if (!chapter) {
    return (
      <main className="flex-1 flex items-center justify-center">
        <div className="text-center space-y-2">
          <h2 className="text-xl font-bold" style={{ color: "var(--accent)" }}>
            StudyBuddy
          </h2>
          <p className="text-sm" style={{ color: "var(--muted)" }}>
            Select a chapter to start studying
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="flex-1 flex flex-col min-w-0">
      {/* Header */}
      <div
        className="px-6 py-3 border-b flex items-center justify-between"
        style={{ borderColor: "var(--border)" }}
      >
        <div>
          <h2 className="font-semibold text-sm">{chapter.name}</h2>
          {chapter.description && (
            <p className="text-xs" style={{ color: "var(--muted)" }}>
              {chapter.description}
            </p>
          )}
        </div>
        <span className="text-xs px-2 py-1 rounded" style={{ background: "var(--input-bg)", color: "var(--muted)" }}>
          {llmConfig.provider} / {llmConfig.model || "default"}
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="flex items-center justify-center h-full">
            <p className="text-sm" style={{ color: "var(--muted)" }}>
              Upload PDFs and start chatting about your study materials.
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div
            key={i}
            className={`message-appear flex ${
              msg.role === "user" ? "justify-end" : "justify-start"
            }`}
          >
            <div
              className="max-w-[80%] rounded-xl px-4 py-3 text-sm"
              style={{
                background:
                  msg.role === "user" ? "var(--accent)" : "var(--card-bg)",
                color: msg.role === "user" ? "#fff" : "var(--foreground)",
                border:
                  msg.role === "assistant"
                    ? "1px solid var(--border)"
                    : "none",
              }}
            >
              {msg.type === "quiz" && msg.data ? (
                <div>
                  <p className="mb-3 whitespace-pre-wrap">{msg.content.split("{")[0].trim()}</p>
                  <QuizView quiz={msg.data as Quiz} />
                </div>
              ) : msg.type === "flashcards" && msg.data ? (
                <div>
                  <p className="mb-3 whitespace-pre-wrap">{msg.content.split("{")[0].trim()}</p>
                  <FlashcardView flashcards={msg.data as FlashcardSet} />
                </div>
              ) : (
                <p className="whitespace-pre-wrap">{msg.content}</p>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start message-appear">
            <div
              className="rounded-xl px-4 py-3 text-sm border"
              style={{
                background: "var(--card-bg)",
                borderColor: "var(--border)",
              }}
            >
              <span className="inline-flex gap-1">
                <span className="w-1.5 h-1.5 rounded-full animate-bounce" style={{ background: "var(--accent)", animationDelay: "0ms" }} />
                <span className="w-1.5 h-1.5 rounded-full animate-bounce" style={{ background: "var(--accent)", animationDelay: "150ms" }} />
                <span className="w-1.5 h-1.5 rounded-full animate-bounce" style={{ background: "var(--accent)", animationDelay: "300ms" }} />
              </span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Quick actions + Input */}
      <div className="px-6 pb-4 pt-2 space-y-2" style={{ borderTop: "1px solid var(--border)" }}>
        <div className="flex gap-2">
          {quickActions.map((action) => (
            <button
              key={action.label}
              onClick={() => handleSend(action.message)}
              disabled={loading}
              className="px-3 py-1.5 rounded-full text-xs border transition-colors hover:opacity-80 disabled:opacity-50"
              style={{
                borderColor: "var(--accent)",
                color: "var(--accent)",
              }}
            >
              {action.label}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
            placeholder="Ask about your documents..."
            disabled={loading}
            className="flex-1 px-4 py-2.5 rounded-xl text-sm border outline-none focus:ring-1 disabled:opacity-50"
            style={{
              background: "var(--input-bg)",
              borderColor: "var(--border)",
              color: "var(--foreground)",
            }}
          />
          <button
            onClick={() => handleSend()}
            disabled={loading || !input.trim()}
            className="px-4 py-2.5 rounded-xl text-sm font-medium disabled:opacity-50 transition-colors"
            style={{ background: "var(--accent)", color: "#fff" }}
          >
            Send
          </button>
        </div>
      </div>
    </main>
  );
}
