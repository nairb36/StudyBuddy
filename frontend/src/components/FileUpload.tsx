"use client";

import { useState, useRef, useCallback } from "react";
import { uploadPDFs, addLink } from "@/lib/api";

interface FileUploadProps {
  chapterId: string;
  onUploadComplete: () => void;
}

export default function FileUpload({
  chapterId,
  onUploadComplete,
}: FileUploadProps) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<string[]>([]);
  const [showLinkInput, setShowLinkInput] = useState(false);
  const [linkUrl, setLinkUrl] = useState("");
  const [addingLink, setAddingLink] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    async (files: FileList | File[]) => {
      const pdfFiles = Array.from(files).filter((f) =>
        f.name.toLowerCase().endsWith(".pdf")
      );
      if (pdfFiles.length === 0) return;

      setUploading(true);
      setProgress(pdfFiles.map((f) => `Uploading ${f.name}...`));

      try {
        const results = await uploadPDFs(chapterId, pdfFiles);
        setProgress(
          results.map((r) =>
            r.error
              ? `Failed: ${r.filename} - ${r.error}`
              : `Done: ${r.filename} (${r.chunk_count} chunks)`
          )
        );
        onUploadComplete();
        setTimeout(() => setProgress([]), 3000);
      } catch {
        setProgress(["Upload failed"]);
      } finally {
        setUploading(false);
      }
    },
    [chapterId, onUploadComplete]
  );

  async function handleAddLink() {
    const url = linkUrl.trim();
    if (!url) return;

    setAddingLink(true);
    setProgress([`Fetching ${url}...`]);

    try {
      const result = await addLink(chapterId, url);
      if (result.error) {
        setProgress([`Failed: ${result.error}`]);
      } else {
        setProgress([`Done: ${result.title} (${result.chunk_count} chunks)`]);
        onUploadComplete();
      }
      setLinkUrl("");
      setShowLinkInput(false);
      setTimeout(() => setProgress([]), 3000);
    } catch {
      setProgress(["Failed to fetch link"]);
    } finally {
      setAddingLink(false);
    }
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  }

  return (
    <div className="px-3 pb-3 space-y-2">
      {/* PDF drop zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className="border-2 border-dashed rounded-lg p-3 text-center cursor-pointer transition-colors"
        style={{
          borderColor: dragging ? "var(--accent)" : "var(--border)",
          background: dragging ? "var(--accent)/10" : "transparent",
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          multiple
          className="hidden"
          onChange={(e) => e.target.files && handleFiles(e.target.files)}
        />
        {uploading || addingLink ? (
          <div className="space-y-1">
            {progress.map((p, i) => (
              <p key={i} className="text-xs" style={{ color: "var(--muted)" }}>
                {p}
              </p>
            ))}
          </div>
        ) : progress.length > 0 ? (
          <div className="space-y-1">
            {progress.map((p, i) => (
              <p key={i} className="text-xs" style={{ color: "var(--muted)" }}>
                {p}
              </p>
            ))}
          </div>
        ) : (
          <p className="text-xs" style={{ color: "var(--muted)" }}>
            Drop PDFs here or click to upload
          </p>
        )}
      </div>

      {/* Add Link */}
      {showLinkInput ? (
        <div className="flex gap-1.5">
          <input
            autoFocus
            type="url"
            placeholder="https://..."
            value={linkUrl}
            onChange={(e) => setLinkUrl(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleAddLink()}
            disabled={addingLink}
            className="flex-1 px-2 py-1.5 rounded text-xs border outline-none disabled:opacity-50"
            style={{
              background: "var(--input-bg)",
              borderColor: "var(--border)",
              color: "var(--foreground)",
            }}
          />
          <button
            onClick={handleAddLink}
            disabled={addingLink || !linkUrl.trim()}
            className="px-2 py-1.5 rounded text-xs font-medium disabled:opacity-50"
            style={{ background: "var(--accent)", color: "#fff" }}
          >
            Add
          </button>
          <button
            onClick={() => {
              setShowLinkInput(false);
              setLinkUrl("");
            }}
            className="px-2 py-1.5 rounded text-xs border"
            style={{ borderColor: "var(--border)", color: "var(--muted)" }}
          >
            x
          </button>
        </div>
      ) : (
        <button
          onClick={() => setShowLinkInput(true)}
          disabled={uploading || addingLink}
          className="w-full py-1.5 rounded text-xs border transition-colors hover:opacity-80 disabled:opacity-50"
          style={{ borderColor: "var(--accent)", color: "var(--accent)" }}
        >
          + Add Link
        </button>
      )}
    </div>
  );
}
