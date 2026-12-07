"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { PaperSummary } from "@paperlens/schemas";
import { api, type DashboardSummary } from "@/lib/api";
import { resetSessionId } from "@/lib/session";
import {
  BookOpen,
  FilePlus2,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";

export default function DashboardPage() {
  const router = useRouter();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [papers, setPapers] = useState<PaperSummary[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [sampleLoading, setSampleLoading] = useState(false);

  async function refresh() {
    setLoading(true);
    try {
      const [s, p] = await Promise.all([
        api.getSummary(),
        api.listPapers({ q: query || undefined }),
      ]);
      setSummary(s);
      setPapers(p.papers);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, [query]);

  async function handleSample() {
    setSampleLoading(true);
    try {
      const res = await api.loadSamplePaper();
      router.push(`/papers/${res.paper_id}/read`);
    } finally {
      setSampleLoading(false);
    }
  }

  async function handleClearSession() {
    await api.clearSession();
    resetSessionId();
    refresh();
  }

  async function handleDeletePaper(id: string) {
    await api.deletePaper(id);
    refresh();
  }

  return (
    <div className="min-h-screen bg-[#FAF9F6]">
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">
              P
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-zinc-900">
                PaperLens
              </span>
              <span className="ml-2 rounded-full bg-zinc-100 px-2 py-0.5 text-[11px] font-medium text-zinc-600">
                Ephemeral Session
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {papers.length > 0 && (
              <button
                type="button"
                onClick={handleClearSession}
                className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 px-3 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
              >
                <Trash2 className="h-3.5 w-3.5" />
                End Session & Delete Data
              </button>
            )}
            <Link
              href="/papers/new"
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <FilePlus2 className="h-4 w-4" />
              Upload PDF
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-6 py-8">
        {/* KPI Strip */}
        <div className="grid gap-4 sm:grid-cols-4">
          {[
            ["Papers Uploaded", summary ? String(summary.papers_uploaded) : "—"],
            ["In Progress", summary ? String(summary.in_progress) : "—"],
            ["Completed", summary ? String(summary.completed) : "—"],
            [
              "Quiz Mastery",
              summary?.quiz_mastery != null
                ? `${Math.round(summary.quiz_mastery * 100)}%`
                : "—",
            ],
          ].map(([label, val]) => (
            <div
              key={label}
              className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm"
            >
              <div className="text-xs font-medium text-zinc-500">{label}</div>
              <div className="mt-1 text-2xl font-bold text-zinc-900">{val}</div>
            </div>
          ))}
        </div>

        {/* Continue Learning Card */}
        {summary?.continue_learning && (
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-indigo-200 bg-indigo-50/70 p-5">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-indigo-700">
                Continue Learning
              </div>
              <h2 className="mt-1 text-lg font-bold text-zinc-900">
                {summary.continue_learning.title}
              </h2>
              <p className="text-xs text-zinc-600">
                Stage {summary.continue_learning.current_stage} ·{" "}
                {summary.continue_learning.completed_count}/12 stages completed
              </p>
            </div>
            <Link
              href={`/papers/${summary.continue_learning.paper_id}/read`}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              Resume Lesson →
            </Link>
          </div>
        )}

        {/* Search & Library */}
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-zinc-800">Session Papers</h2>
          <div className="relative w-64">
            <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search papers..."
              className="w-full rounded-lg border border-zinc-200 bg-white py-1.5 pl-8 pr-3 text-xs focus:border-indigo-500 focus:outline-none"
            />
          </div>
        </div>

        {loading ? (
          <div className="rounded-xl border border-zinc-200 bg-white p-8 text-center text-xs text-zinc-500">
            Loading your session...
          </div>
        ) : papers.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-zinc-300 bg-white p-10 text-center">
            <BookOpen className="mx-auto h-10 w-10 text-indigo-600" />
            <h3 className="mt-3 text-lg font-bold text-zinc-900">
              Learn any research paper step-by-step
            </h3>
            <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-zinc-600">
              Upload a PDF to get a 12-stage beginner-first teaching guide synced
              with the original document, or try our sample paper right now. Your
              session files auto-delete when you leave or expire.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-3">
              <Link
                href="/papers/new"
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                <FilePlus2 className="h-4 w-4" />
                Upload Research PDF
              </Link>
              <button
                type="button"
                onClick={handleSample}
                disabled={sampleLoading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-white px-4 py-2 text-xs font-semibold text-zinc-800 hover:bg-zinc-50"
              >
                <Sparkles className="h-4 w-4 text-amber-600" />
                {sampleLoading ? "Loading Sample..." : "Try Sample Paper"}
              </button>
            </div>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {papers.map((p) => (
              <div
                key={p.id}
                className="flex flex-col justify-between rounded-xl border border-zinc-200 bg-white p-5 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-semibold text-zinc-900">{p.title}</h3>
                    <span className="shrink-0 rounded-full bg-zinc-100 px-2 py-0.5 text-[11px] font-medium text-zinc-700">
                      {p.ingest_status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-zinc-500">
                    {p.page_count} pages · {p.difficulty_estimate}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {p.categories.map((c) => (
                      <span
                        key={c.category}
                        className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-800"
                      >
                        {c.category.replace(/_/g, " ")}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-zinc-100 pt-3">
                  <span className="text-xs text-zinc-500">
                    {p.completed_stages.length}/12 stages
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleDeletePaper(p.id)}
                      className="rounded p-1 text-zinc-400 hover:text-rose-600"
                      aria-label="Delete paper"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                    <Link
                      href={`/papers/${p.id}/read`}
                      className="rounded-lg bg-zinc-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-zinc-800"
                    >
                      Open Workspace
                    </Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
