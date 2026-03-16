"use client";

import { useState } from "react";
import type { Chapter, LLMConfig, Provider } from "@/types";
import { createChapter, deleteChapter } from "@/lib/api";
import FileUpload from "./FileUpload";
import DocumentList from "./DocumentList";

interface SidebarProps {
  chapters: Chapter[];
  selectedChapter: Chapter | null;
  onSelectChapter: (chapter: Chapter | null) => void;
  onChaptersChange: () => void;
  providers: Provider[];
  llmConfig: LLMConfig;
  onLlmConfigChange: (config: LLMConfig) => void;
}

export default function Sidebar({
  chapters,
  selectedChapter,
  onSelectChapter,
  onChaptersChange,
  providers,
  llmConfig,
  onLlmConfigChange,
}: SidebarProps) {
  const [showNewChapter, setShowNewChapter] = useState(false);
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [creating, setCreating] = useState(false);

  const selectedProvider = providers.find((p) => p.id === llmConfig.provider);

  async function handleCreateChapter() {
    if (!newName.trim()) return;
    setCreating(true);
    try {
      await createChapter(newName.trim(), newDesc.trim());
      setNewName("");
      setNewDesc("");
      setShowNewChapter(false);
      onChaptersChange();
    } catch (e) {
      console.error("Failed to create chapter:", e);
    } finally {
      setCreating(false);
    }
  }

  async function handleDeleteChapter(id: string) {
    try {
      await deleteChapter(id);
      if (selectedChapter?.id === id) onSelectChapter(null);
      onChaptersChange();
    } catch (e) {
      console.error("Failed to delete chapter:", e);
    }
  }

  return (
    <aside
      className="flex flex-col border-r h-screen"
      style={{
        width: 300,
        minWidth: 300,
        background: "var(--sidebar-bg)",
        borderColor: "var(--border)",
      }}
    >
      {/* Header */}
      <div
        className="flex items-center justify-between px-4 py-4 border-b"
        style={{ borderColor: "var(--border)" }}
      >
        <h1 className="text-lg font-bold" style={{ color: "var(--accent)" }}>
          StudyBuddy
        </h1>
      </div>

      {/* LLM Provider Config */}
      <div
        className="px-4 py-3 border-b space-y-2"
        style={{ borderColor: "var(--border)" }}
      >
        <label className="text-xs font-medium" style={{ color: "var(--muted)" }}>
          LLM Provider
        </label>
        <select
          value={llmConfig.provider}
          onChange={(e) =>
            onLlmConfigChange({
              ...llmConfig,
              provider: e.target.value,
              model: null,
            })
          }
          className="w-full px-2 py-1.5 rounded text-sm border outline-none focus:ring-1"
          style={{
            background: "var(--input-bg)",
            borderColor: "var(--border)",
            color: "var(--foreground)",
          }}
        >
          {providers.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>

        {selectedProvider && (
          <select
            value={llmConfig.model || selectedProvider.default_model}
            onChange={(e) =>
              onLlmConfigChange({ ...llmConfig, model: e.target.value })
            }
            className="w-full px-2 py-1.5 rounded text-sm border outline-none focus:ring-1"
            style={{
              background: "var(--input-bg)",
              borderColor: "var(--border)",
              color: "var(--foreground)",
            }}
          >
            {selectedProvider.models.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        )}

        <input
          type="password"
          placeholder="API Key"
          value={llmConfig.apiKey}
          onChange={(e) =>
            onLlmConfigChange({ ...llmConfig, apiKey: e.target.value })
          }
          className="w-full px-2 py-1.5 rounded text-sm border outline-none focus:ring-1"
          style={{
            background: "var(--input-bg)",
            borderColor: "var(--border)",
            color: "var(--foreground)",
          }}
        />
      </div>

      {/* Chapters */}
      <div className="flex-1 overflow-y-auto">
        <div
          className="flex items-center justify-between px-4 py-2 border-b"
          style={{ borderColor: "var(--border)" }}
        >
          <span className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--muted)" }}>
            Chapters
          </span>
          <button
            onClick={() => setShowNewChapter(!showNewChapter)}
            className="w-6 h-6 flex items-center justify-center rounded hover:opacity-80 text-sm font-bold"
            style={{ background: "var(--accent)", color: "#fff" }}
          >
            +
          </button>
        </div>

        {showNewChapter && (
          <div className="px-4 py-3 space-y-2 border-b" style={{ borderColor: "var(--border)" }}>
            <input
              autoFocus
              placeholder="Chapter name"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleCreateChapter()}
              className="w-full px-2 py-1.5 rounded text-sm border outline-none"
              style={{
                background: "var(--input-bg)",
                borderColor: "var(--border)",
                color: "var(--foreground)",
              }}
            />
            <input
              placeholder="Description (optional)"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleCreateChapter()}
              className="w-full px-2 py-1.5 rounded text-sm border outline-none"
              style={{
                background: "var(--input-bg)",
                borderColor: "var(--border)",
                color: "var(--foreground)",
              }}
            />
            <div className="flex gap-2">
              <button
                onClick={handleCreateChapter}
                disabled={creating || !newName.trim()}
                className="flex-1 py-1.5 rounded text-sm font-medium disabled:opacity-50"
                style={{ background: "var(--accent)", color: "#fff" }}
              >
                {creating ? "Creating..." : "Create"}
              </button>
              <button
                onClick={() => setShowNewChapter(false)}
                className="px-3 py-1.5 rounded text-sm border"
                style={{ borderColor: "var(--border)", color: "var(--muted)" }}
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        <div className="py-1">
          {chapters.map((ch) => (
            <div
              key={ch.id}
              onClick={() => onSelectChapter(ch)}
              className="group flex items-center justify-between px-4 py-2.5 cursor-pointer hover:opacity-90 transition-colors"
              style={{
                background:
                  selectedChapter?.id === ch.id ? "var(--input-bg)" : "transparent",
                borderLeft:
                  selectedChapter?.id === ch.id
                    ? `3px solid var(--accent)`
                    : "3px solid transparent",
              }}
            >
              <div className="min-w-0 flex-1">
                <div className="text-sm font-medium truncate">{ch.name}</div>
                <div className="text-xs" style={{ color: "var(--muted)" }}>
                  {ch.doc_count} doc{ch.doc_count !== 1 ? "s" : ""}
                </div>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDeleteChapter(ch.id);
                }}
                className="opacity-0 group-hover:opacity-100 text-xs px-1.5 py-0.5 rounded hover:bg-red-500/20 text-red-400 transition-opacity"
              >
                Del
              </button>
            </div>
          ))}
          {chapters.length === 0 && (
            <p className="px-4 py-6 text-sm text-center" style={{ color: "var(--muted)" }}>
              No chapters yet. Create one to get started.
            </p>
          )}
        </div>
      </div>

      {/* Documents & Upload for selected chapter */}
      {selectedChapter && (
        <div
          className="border-t flex flex-col"
          style={{ borderColor: "var(--border)", maxHeight: "45%" }}
        >
          <DocumentList
            chapter={selectedChapter}
            onDocumentsChange={onChaptersChange}
          />
          <FileUpload
            chapterId={selectedChapter.id}
            onUploadComplete={onChaptersChange}
          />
        </div>
      )}
    </aside>
  );
}
