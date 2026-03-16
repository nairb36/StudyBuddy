"use client";

import { useState, useEffect } from "react";
import type { Chapter, Document } from "@/types";
import { listDocuments, removeDocument } from "@/lib/api";

interface DocumentListProps {
  chapter: Chapter;
  onDocumentsChange: () => void;
}

export default function DocumentList({
  chapter,
  onDocumentsChange,
}: DocumentListProps) {
  const [docs, setDocs] = useState<Document[]>([]);

  useEffect(() => {
    listDocuments(chapter.id).then(setDocs).catch(console.error);
  }, [chapter.id, chapter.doc_count]);

  async function handleRemove(docId: string) {
    try {
      await removeDocument(chapter.id, docId);
      setDocs((prev) => prev.filter((d) => d.id !== docId));
      onDocumentsChange();
    } catch (e) {
      console.error("Failed to remove document:", e);
    }
  }

  if (docs.length === 0) return null;

  return (
    <div className="flex-1 overflow-y-auto px-3 py-2">
      <span
        className="text-xs font-semibold uppercase tracking-wide"
        style={{ color: "var(--muted)" }}
      >
        Documents
      </span>
      <div className="mt-1 space-y-1">
        {docs.map((doc) => (
          <div
            key={doc.id}
            className="group flex items-center justify-between py-1 px-2 rounded text-xs"
            style={{ background: "var(--input-bg)" }}
          >
            <span className="truncate flex-1">{doc.filename}</span>
            <button
              onClick={() => handleRemove(doc.id)}
              className="opacity-0 group-hover:opacity-100 ml-2 text-red-400 hover:text-red-300 transition-opacity"
            >
              x
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
