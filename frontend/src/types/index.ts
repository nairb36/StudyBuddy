export interface Chapter {
  id: string;
  name: string;
  description: string;
  doc_count: number;
}

export interface Document {
  id: string;
  filename: string;
  chapter_id: string;
}

export interface UploadResult {
  document_id?: string;
  filename: string;
  chunk_count?: number;
  page_count?: number;
  error?: string;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  correct_answer: string;
  explanation: string;
}

export interface Quiz {
  questions: QuizQuestion[];
}

export interface Flashcard {
  front: string;
  back: string;
}

export interface FlashcardSet {
  flashcards: Flashcard[];
}

export interface ChatResponse {
  response: string;
  type: "text" | "quiz" | "flashcards";
  data: Quiz | FlashcardSet | null;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  type?: "text" | "quiz" | "flashcards";
  data?: Quiz | FlashcardSet | null;
}

export interface Provider {
  id: string;
  name: string;
  models: string[];
  default_model: string;
}

export interface LLMConfig {
  provider: string;
  apiKey: string;
  model: string | null;
}
