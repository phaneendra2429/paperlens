"use client";

import { useState } from "react";
import { api, type NoteItem } from "@/lib/api";
import { Download, Plus, Trash2 } from "lucide-react";

export function NotesPanel({
  paperId,
  activeStage,
  notes,
  onNotesChanged,
}: {
  paperId: string;
  activeStage: number;
  notes: NoteItem[];
  onNotesChanged: () => void;
}) {
  const [content, setContent] = useState("");
  const [saving, setSaving] = useState(false);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!content.trim()) return;
    setSaving(true);
    try {
      await api.createNote(paperId, {
        section_stage: activeStage,
        content: content.trim(),
      });
      setContent("");
      onNotesChanged();
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(noteId: string) {
    await api.deleteNote(paperId, noteId);
    onNotesChanged();
  }

  return (
    <div className="flex h-full flex-col bg-white p-3">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
          Personal Notes
        </h3>
        <a
          href={api.getExportUrl(paperId)}
          className="inline-flex items-center gap-1 rounded-md border border-zinc-200 px-2 py-1 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
        >
          <Download className="h-3.5 w-3.5" />
          Study Pack (.md)
        </a>
      </div>

      <form onSubmit={handleAdd} className="mb-3 space-y-2">
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          rows={3}
          placeholder={`Add a note for Stage ${activeStage}...`}
          className="w-full rounded-lg border border-zinc-200 p-2 text-xs focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={saving || !content.trim()}
          className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          <Plus className="h-3.5 w-3.5" />
          Save Note
        </button>
      </form>

      <div className="flex-1 space-y-2 overflow-y-auto">
        {notes.length === 0 ? (
          <p className="text-xs text-zinc-500">
            No notes yet. Notes are included when you download your Study Pack.
          </p>
        ) : (
          notes.map((n) => (
            <div
              key={n.id}
              className="rounded-lg border border-zinc-200 bg-zinc-50 p-2.5 text-xs"
            >
              <div className="mb-1 flex items-center justify-between text-[11px] text-zinc-500">
                <span>
                  Stage {n.section_stage}
                  {n.page_number ? ` · p.${n.page_number}` : ""}
                </span>
                <button
                  type="button"
                  onClick={() => handleDelete(n.id)}
                  className="text-zinc-400 hover:text-rose-600"
                  aria-label="Delete note"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
              <p className="whitespace-pre-wrap text-zinc-800">{n.content}</p>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
