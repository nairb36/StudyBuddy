"use client";

import { useState } from "react";
import type { FlashcardSet } from "@/types";

interface FlashcardViewProps {
  flashcards: FlashcardSet;
}

export default function FlashcardView({ flashcards }: FlashcardViewProps) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);

  const card = flashcards.flashcards[currentIndex];
  const total = flashcards.flashcards.length;

  function next() {
    setFlipped(false);
    setCurrentIndex((i) => Math.min(i + 1, total - 1));
  }

  function prev() {
    setFlipped(false);
    setCurrentIndex((i) => Math.max(i - 1, 0));
  }

  if (!card) return null;

  return (
    <div className="max-w-lg mx-auto space-y-4">
      <div className="text-center text-xs" style={{ color: "var(--muted)" }}>
        Card {currentIndex + 1} of {total}
      </div>

      <div
        className="flip-card cursor-pointer"
        style={{ height: 220 }}
        onClick={() => setFlipped(!flipped)}
      >
        <div
          className={`flip-card-inner relative w-full h-full ${
            flipped ? "flipped" : ""
          }`}
        >
          {/* Front */}
          <div
            className="flip-card-front absolute inset-0 flex items-center justify-center p-6 rounded-xl border text-center"
            style={{
              background: "var(--card-bg)",
              borderColor: "var(--accent)",
            }}
          >
            <div>
              <p className="text-xs mb-2 uppercase tracking-wide" style={{ color: "var(--accent)" }}>
                Question
              </p>
              <p className="text-sm font-medium">{card.front}</p>
            </div>
          </div>

          {/* Back */}
          <div
            className="flip-card-back absolute inset-0 flex items-center justify-center p-6 rounded-xl border text-center"
            style={{
              background: "var(--accent)",
              borderColor: "var(--accent)",
              color: "#fff",
            }}
          >
            <div>
              <p className="text-xs mb-2 uppercase tracking-wide opacity-80">
                Answer
              </p>
              <p className="text-sm font-medium">{card.back}</p>
            </div>
          </div>
        </div>
      </div>

      <p className="text-center text-xs" style={{ color: "var(--muted)" }}>
        Click card to flip
      </p>

      <div className="flex justify-center gap-3">
        <button
          onClick={prev}
          disabled={currentIndex === 0}
          className="px-4 py-2 rounded-lg text-sm border disabled:opacity-30 transition-colors"
          style={{ borderColor: "var(--border)" }}
        >
          Previous
        </button>
        <button
          onClick={next}
          disabled={currentIndex === total - 1}
          className="px-4 py-2 rounded-lg text-sm font-medium transition-colors"
          style={{ background: "var(--accent)", color: "#fff" }}
        >
          Next
        </button>
      </div>
    </div>
  );
}
