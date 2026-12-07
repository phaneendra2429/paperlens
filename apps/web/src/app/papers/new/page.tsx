"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { PaperSummary, ReadingLevel } from "@paperlens/schemas";
import { api, type JobInfo } from "@/lib/api";
import { ArrowLeft, CheckCircle2, FileUp, Loader2 } from "lucide-react";

const PIPELINE_STEPS = [
  "queued",
  "validating",
  "extracting",
  "analyzing",
  "planning",
  "generating",
  "verifying",
  "ready",
];

export default function NewPaperPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [level, setLevel] = useState<ReadingLevel>("complete_beginner");
  const [uploading, setUploading] = useState(false);
  const [paperId, setPaperId] = useState<string | null>(null);
  const [job, setJob] = useState<JobInfo | null>(null);
  const [paper, setPaper] = useState<PaperSummary | null>(null);
  const [titleEdit, setTitleEdit] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!paperId) return;
    const timer = setInterval(async () => {
      try {
        const j = await api.getJob(paperId);
        setJob(j);
        if (j.status === "ready" || j.status === "needs_review") {
          clearInterval(timer);
          const p = await api.getPaper(paperId);
          setPaper(p);
          setTitleEdit(p.title);
        } else if (j.status === "failed") {
          clearInterval(timer);
          setError(j.error_message || "Processing failed.");
        }
      } catch {
        // ignore transient poll error
      }
    }, 600);
    return () => clearInterval(timer);
  }, [paperId]);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const res = await api.uploadPaper(file, level);
      setPaperId(res.paper_id);
    } catch (err: any) {
      setError(err?.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleSaveAndOpen() {
    if (!paper) return;
    if (titleEdit.trim() && titleEdit.trim() !== paper.title) {
      await api.updatePaper(paper.id, { title: titleEdit.trim() });
    }
    router.push(`/papers/${paper.id}/read`);
  }

  return (
    <div className="min-h-screen bg-[#FAF9F6]">
      <header className="border-b border-zinc-200 bg-white px-6 py-4">
        <div className="mx-auto flex max-w-3xl items-center justify-between">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-zinc-600 hover:text-zinc-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Dashboard
          </Link>
          <span className="text-xs font-semibold text-zinc-900">
            Upload Research Paper
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-3xl space-y-6 px-6 py-8">
        {!paperId && (
          <form
            onSubmit={handleUpload}
            className="space-y-5 rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm"
          >
            <div>
              <h1 className="text-xl font-bold text-zinc-900">
                Upload a PDF to start learning
              </h1>
              <p className="mt-1 text-xs text-zinc-600">
                Your file is stored temporarily for this session and automatically
                deleted when your session ends or expires.
              </p>
            </div>

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-zinc-300 bg-zinc-50 p-8 text-center hover:border-indigo-400 hover:bg-indigo-50/30">
              <FileUp className="h-8 w-8 text-indigo-600" />
              <span className="mt-2 text-sm font-medium text-zinc-900">
                {file ? file.name : "Click to choose a research paper PDF"}
              </span>
              <span className="mt-1 text-xs text-zinc-500">
                PDF up to 20 MB, 80 pages max
              </span>
              <input
                type="file"
                accept="application/pdf,.pdf"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>

            <div>
              <label className="block text-xs font-semibold text-zinc-700">
                Starting Explanation Depth
              </label>
              <div className="mt-2 grid gap-2 sm:grid-cols-3">
                {(
                  [
                    ["complete_beginner", "Complete beginner (default)"],
                    ["ai_ml_basics", "Know AI/ML basics"],
                    ["technical", "Comfortable with technical details"],
                  ] as const
                ).map(([val, label]) => (
                  <button
                    key={val}
                    type="button"
                    onClick={() => setLevel(val)}
                    className={`rounded-lg border px-3 py-2 text-left text-xs font-medium transition ${
                      level === val
                        ? "border-indigo-600 bg-indigo-50 text-indigo-900"
                        : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={!file || uploading}
              className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {uploading ? "Uploading..." : "Process Paper & Build Lesson"}
            </button>
          </form>
        )}

        {paperId && !paper && (
          <div className="rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2.5">
              <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
              <h2 className="text-base font-bold text-zinc-900">
                Building your 12-stage learning pathway...
              </h2>
            </div>
            <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-zinc-100">
              <div
                className="h-full bg-indigo-600 transition-all"
                style={{ width: `${job?.progress_pct || 10}%` }}
              />
            </div>
            <div className="mt-4 grid grid-cols-4 gap-2 text-xs">
              {PIPELINE_STEPS.map((st) => {
                const active = job?.status === st;
                return (
                  <div
                    key={st}
                    className={`rounded-md px-2 py-1.5 text-center capitalize ${
                      active
                        ? "bg-indigo-100 font-semibold text-indigo-900"
                        : "bg-zinc-50 text-zinc-500"
                    }`}
                  >
                    {st}
                  </div>
                );
              })}
            </div>
            {error && (
              <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                {error}
              </div>
            )}
          </div>
        )}

        {paper && (
          <div className="space-y-4 rounded-2xl border border-zinc-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2 text-emerald-700">
              <CheckCircle2 className="h-5 w-5" />
              <span className="text-sm font-bold">
                Lesson Ready! Review Detected Metadata
              </span>
            </div>

            <div>
              <label className="block text-xs font-semibold text-zinc-600">
                Paper Title
              </label>
              <input
                type="text"
                value={titleEdit}
                onChange={(e) => setTitleEdit(e.target.value)}
                className="mt-1 w-full rounded-lg border border-zinc-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div className="grid gap-3 text-xs sm:grid-cols-3">
              <div className="rounded-lg bg-zinc-50 p-3">
                <div className="text-zinc-500">Pages</div>
                <div className="mt-0.5 font-semibold">{paper.page_count}</div>
              </div>
              <div className="rounded-lg bg-zinc-50 p-3">
                <div className="text-zinc-500">Extraction Quality</div>
                <div className="mt-0.5 font-semibold">{paper.parse_quality}</div>
              </div>
              <div className="rounded-lg bg-zinc-50 p-3">
                <div className="text-zinc-500">Categories</div>
                <div className="mt-0.5 font-semibold">
                  {paper.categories
                    .map((c) => c.category.replace(/_/g, " "))
                    .join(", ")}
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={handleSaveAndOpen}
              className="w-full rounded-lg bg-zinc-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-zinc-800"
            >
              Open 3-Pane Reading Workspace →
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
