import type {
  Chapter,
  Document,
  UploadResult,
  ChatResponse,
  Provider,
} from "@/types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const error = await res.text();
    throw new Error(error || res.statusText);
  }
  return res.json();
}

export async function getProviders(): Promise<{ providers: Provider[] }> {
  return request("/providers");
}

export async function createChapter(
  name: string,
  description: string
): Promise<Chapter> {
  return request("/chapters", {
    method: "POST",
    body: JSON.stringify({ name, description }),
  });
}

export async function listChapters(): Promise<Chapter[]> {
  return request("/chapters");
}

export async function deleteChapter(chapterId: string): Promise<void> {
  return request(`/chapters/${chapterId}`, { method: "DELETE" });
}

export async function uploadPDFs(
  chapterId: string,
  files: File[]
): Promise<UploadResult[]> {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  const res = await fetch(`${API_URL}/chapters/${chapterId}/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export interface LinkResult {
  document_id?: string;
  title?: string;
  url: string;
  chunk_count?: number;
  text_length?: number;
  error?: string;
}

export async function addLink(
  chapterId: string,
  url: string
): Promise<LinkResult> {
  return request(`/chapters/${chapterId}/add-link`, {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function listDocuments(
  chapterId: string
): Promise<Document[]> {
  return request(`/chapters/${chapterId}/documents`);
}

export async function removeDocument(
  chapterId: string,
  documentId: string
): Promise<void> {
  return request(`/chapters/${chapterId}/documents/${documentId}`, {
    method: "DELETE",
  });
}

export async function chat(
  message: string,
  chapterId: string,
  provider: string,
  apiKey: string,
  model: string | null
): Promise<ChatResponse> {
  return request("/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      chapter_id: chapterId,
      provider,
      api_key: apiKey,
      model,
    }),
  });
}
