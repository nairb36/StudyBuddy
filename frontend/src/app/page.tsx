"use client";

import { useState, useEffect, useCallback } from "react";
import type { Chapter, ChatMessage, LLMConfig, Provider } from "@/types";
import { listChapters, getProviders } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import ChatPanel from "@/components/ChatPanel";

export default function Home() {
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [selectedChapter, setSelectedChapter] = useState<Chapter | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [llmConfig, setLlmConfig] = useState<LLMConfig>({
    provider: "anthropic",
    apiKey: "",
    model: null,
  });

  const refreshChapters = useCallback(async () => {
    try {
      const data = await listChapters();
      setChapters(data);
    } catch (e) {
      console.error("Failed to load chapters:", e);
    }
  }, []);

  useEffect(() => {
    refreshChapters();
    getProviders()
      .then((data) => setProviders(data.providers))
      .catch(console.error);
  }, [refreshChapters]);

  useEffect(() => {
    setMessages([]);
  }, [selectedChapter?.id]);

  return (
    <div className="flex h-screen">
      <Sidebar
        chapters={chapters}
        selectedChapter={selectedChapter}
        onSelectChapter={setSelectedChapter}
        onChaptersChange={refreshChapters}
        providers={providers}
        llmConfig={llmConfig}
        onLlmConfigChange={setLlmConfig}
      />
      <ChatPanel
        chapter={selectedChapter}
        messages={messages}
        setMessages={setMessages}
        llmConfig={llmConfig}
      />
    </div>
  );
}
