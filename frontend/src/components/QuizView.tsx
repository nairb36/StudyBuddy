"use client";

import { useState } from "react";
import type { Quiz } from "@/types";

interface QuizViewProps {
  quiz: Quiz;
}

export default function QuizView({ quiz }: QuizViewProps) {
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [submitted, setSubmitted] = useState(false);

  const score = submitted
    ? quiz.questions.filter(
        (q, i) => answers[i] === q.correct_answer
      ).length
    : 0;

  function selectAnswer(questionIndex: number, answer: string) {
    if (submitted) return;
    setAnswers((prev) => ({ ...prev, [questionIndex]: answer }));
  }

  return (
    <div className="space-y-4 max-w-2xl">
      {quiz.questions.map((q, qi) => {
        const selected = answers[qi];
        const isCorrect = submitted && selected === q.correct_answer;
        const isWrong = submitted && selected && selected !== q.correct_answer;

        return (
          <div
            key={qi}
            className="rounded-lg p-4 border"
            style={{
              borderColor: submitted
                ? isCorrect
                  ? "#22c55e"
                  : isWrong
                  ? "#ef4444"
                  : "var(--border)"
                : "var(--border)",
              background: "var(--card-bg)",
            }}
          >
            <p className="font-medium text-sm mb-3">
              {qi + 1}. {q.question}
            </p>
            <div className="space-y-1.5">
              {q.options.map((opt) => {
                const optLetter = opt.charAt(0);
                const isSelected = selected === optLetter;
                const isAnswer = q.correct_answer === optLetter;

                return (
                  <button
                    key={opt}
                    onClick={() => selectAnswer(qi, optLetter)}
                    disabled={submitted}
                    className="w-full text-left px-3 py-2 rounded text-sm border transition-colors"
                    style={{
                      borderColor:
                        submitted && isAnswer
                          ? "#22c55e"
                          : isSelected
                          ? "var(--accent)"
                          : "var(--border)",
                      background:
                        submitted && isAnswer
                          ? "#22c55e20"
                          : isSelected
                          ? "var(--accent)/15"
                          : "transparent",
                    }}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
            {submitted && isWrong && q.explanation && (
              <p className="mt-2 text-xs" style={{ color: "var(--muted)" }}>
                {q.explanation}
              </p>
            )}
          </div>
        );
      })}

      {!submitted ? (
        <button
          onClick={() => setSubmitted(true)}
          disabled={Object.keys(answers).length < quiz.questions.length}
          className="px-6 py-2 rounded-lg text-sm font-medium disabled:opacity-50 transition-colors"
          style={{ background: "var(--accent)", color: "#fff" }}
        >
          Submit Answers
        </button>
      ) : (
        <div
          className="p-4 rounded-lg text-center"
          style={{ background: "var(--card-bg)", border: "1px solid var(--border)" }}
        >
          <p className="text-lg font-bold">
            Score: {score}/{quiz.questions.length}
          </p>
          <p className="text-sm" style={{ color: "var(--muted)" }}>
            {score === quiz.questions.length
              ? "Perfect!"
              : score > quiz.questions.length / 2
              ? "Good job!"
              : "Keep studying!"}
          </p>
        </div>
      )}
    </div>
  );
}
