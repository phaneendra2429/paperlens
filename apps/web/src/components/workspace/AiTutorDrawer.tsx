"use client";

import { useEffect, useState } from "react";
import type { ReadingLevel, SourceRef, TutorCitation } from "@paperlens/schemas";
import { api } from "@/lib/api";
import { MessageSquare, Send, Sparkles, X } from "lucide-react";

interface ChatMsg {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: TutorCitation[];
}

const STARTER_PROMPTS = [
  "Give me a simpler analogy.",
  "What exactly did the authors demonstrate?",
  "What part is still uncertain?",
];

export function AiTutorDrawer({
  paperId,
  activeStage,
  readingLevel,
  onSelectCitation,
}: {
  paperId: string;
  activeStage: number;
  readingLevel: ReadingLevel;
  onSelectCitation: (ref: SourceRef) => void;
}) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getTutorHistory(paperId)
      .then((res) => setMessages(res.messages))
      .catch(() => {});
  }, [paperId]);

  async function sendQuestion(q: string) {
    if (!q.trim() || loading) return;
    setError(null);
    const userMsg: ChatMsg = {
      id: `local_${Date.now()}`,
      role: "user",
      content: q.trim(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    try {
      const resp = await api.askTutor(paperId, {
        question: q.trim(),
        section_stage: activeStage,
        reading_level: readingLevel,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `asst_${Date.now()}`,
          role: "assistant",
          content: resp.answer,
          citations: resp.citations,
        },
      ]);
    } catch (err: any) {
      setError(err?.message || "Tutor request failed.");
    } finally {
      setLoading(false);
    }
  }

  if (!open) {
    return (
      <div className="border-t border-zinc-200 bg-white px-4 py-2.5">
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="flex w-full items-center justify-between rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2 text-left text-xs text-zinc-600 hover:border-indigo-300 hover:bg-indigo-50/40"
        >
          <span className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-indigo-600" />
            Ask the grounded AI Tutor about Stage {activeStage}...
          </span>
          <span className="font-medium text-indigo-700">Open Tutor</span>
        </button>
      </div>
    );
  }

  return (
    <div className="flex h-72 flex-col border-t border-zinc-200 bg-white shadow-lg">
      <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-2">
        <div className="flex items-center gap-2 text-xs font-semibold text-zinc-800">
          <MessageSquare className="h-4 w-4 text-indigo-600" />
          Source-Grounded AI Tutor (Stage {activeStage})
        </div>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="rounded p-1 text-zinc-500 hover:bg-zinc-100"
          aria-label="Minimize tutor"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-2.5 overflow-y-auto px-4 py-3 text-xs">
        {messages.length === 0 && (
          <div className="flex flex-wrap gap-1.5">
            {STARTER_PROMPTS.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => sendQuestion(p)}
                className="rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-800 hover:bg-indigo-100"
              >
                {p}
              </button>
            ))}
          </div>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            className={`rounded-lg p-2.5 ${
              m.role === "user"
                ? "ml-10 bg-indigo-600 text-white"
                : "mr-10 border border-zinc-200 bg-zinc-50 text-zinc-800"
            }`}
          >
            <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
            {m.citations && m.citations.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {m.citations.map((c, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() =>
                      c.source_ref && onSelectCitation(c.source_ref)
                    }
                    className="rounded border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-800 hover:bg-emerald-100"
                  >
                    p.{c.page_number}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="text-xs text-zinc-500">Searching paper evidence...</div>
        )}
        {error && <div className="text-xs text-rose-600">{error}</div>}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendQuestion(input);
        }}
        className="flex items-center gap-2 border-t border-zinc-200 px-4 py-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask a question about this section or the paper..."
          className="flex-1 rounded-lg border border-zinc-200 px-3 py-1.5 text-xs focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          <Send className="h-3.5 w-3.5" />
          Ask
        </button>
      </form>
    </div>
  );
}
