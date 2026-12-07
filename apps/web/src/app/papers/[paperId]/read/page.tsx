"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type {
  LessonDocument,
  ReadingLevel,
  SourceRef,
} from "@paperlens/schemas";
import { api, type NoteItem } from "@/lib/api";
import { AiTutorDrawer } from "@/components/workspace/AiTutorDrawer";
import { LearningPathNav } from "@/components/workspace/LearningPathNav";
import { LessonRenderer } from "@/components/workspace/LessonRenderer";
import { NotesPanel } from "@/components/workspace/NotesPanel";
import { PdfEvidenceViewer } from "@/components/workspace/PdfEvidenceViewer";
import { ArrowLeft, Download, FileText, StickyNote, Trash2 } from "lucide-react";

export default function ReadWorkspacePage({
  params,
}: {
  params: Promise<{ paperId: string }>;
}) {
  const { paperId } = use(params);
  const router = useRouter();
  const [lesson, setLesson] = useState<LessonDocument | null>(null);
  const [activeStage, setActiveStage] = useState(1);
  const [completedStages, setCompletedStages] = useState<number[]>([]);
  const [readingLevel, setReadingLevel] =
    useState<ReadingLevel>("complete_beginner");
  const [activeCitation, setActiveCitation] = useState<SourceRef | null>(null);
  const [rightTab, setRightTab] = useState<"pdf" | "notes">("pdf");
  const [notes, setNotes] = useState<NoteItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function init() {
      try {
        const [les, prog, nts] = await Promise.all([
          api.getLesson(paperId),
          api.getProgress(paperId),
          api.listNotes(paperId),
        ]);
        setLesson(les);
        setActiveStage(prog.current_stage || 1);
        setCompletedStages(prog.completed_stages || []);
        setReadingLevel(prog.reading_level || "complete_beginner");
        setNotes(nts.notes);
      } catch (err: any) {
        setError(err?.message || "Could not load workspace.");
      }
    }
    init();
  }, [paperId]);

  async function selectStage(stage: number) {
    setActiveStage(stage);
    await api.updateProgress(paperId, { current_stage: stage }).catch(() => {});
  }

  async function toggleComplete(stage: number) {
    const next = completedStages.includes(stage)
      ? completedStages.filter((s) => s !== stage)
      : [...completedStages, stage];
    setCompletedStages(next);
    await api.updateProgress(paperId, { completed_stages: next }).catch(() => {});
  }

  async function changeLevel(lvl: ReadingLevel) {
    setReadingLevel(lvl);
    await api.updateProgress(paperId, { reading_level: lvl }).catch(() => {});
  }

  async function handleDelete() {
    await api.deletePaper(paperId);
    router.push("/dashboard");
  }

  if (error) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#FAF9F6] p-6 text-center">
        <p className="text-sm text-rose-700">{error}</p>
        <Link
          href="/dashboard"
          className="mt-4 rounded-lg bg-zinc-900 px-4 py-2 text-xs font-medium text-white"
        >
          Back to Dashboard
        </Link>
      </div>
    );
  }

  if (!lesson) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF9F6] text-xs text-zinc-500">
        Loading reading workspace...
      </div>
    );
  }

  const currentSection =
    lesson.sections.find((s) => s.stage === activeStage) || lesson.sections[0];

  return (
    <div className="flex h-screen flex-col bg-[#FAF9F6]">
      {/* Top Bar */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-200 bg-white px-4 py-2.5">
        <div className="flex items-center gap-3">
          <Link
            href="/dashboard"
            className="rounded-md p-1.5 text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900"
            aria-label="Back to dashboard"
          >
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <h1 className="max-w-md truncate text-sm font-bold text-zinc-900">
              {lesson.paper_title}
            </h1>
            <div className="text-[11px] text-zinc-500">
              {lesson.paper_types.map((t) => t.replace(/_/g, " ")).join(" · ")} ·{" "}
              {completedStages.length}/12 completed
            </div>
          </div>
        </div>

        {/* Depth Toggle */}
        <div className="flex items-center gap-1 rounded-lg border border-zinc-200 bg-zinc-50 p-0.5 text-xs">
          {(
            [
              ["complete_beginner", "Beginner"],
              ["ai_ml_basics", "Conceptual"],
              ["technical", "Technical"],
            ] as const
          ).map(([val, label]) => (
            <button
              key={val}
              type="button"
              onClick={() => changeLevel(val)}
              className={`rounded-md px-2.5 py-1 font-medium transition ${
                readingLevel === val
                  ? "bg-white text-indigo-700 shadow-sm"
                  : "text-zinc-600 hover:text-zinc-900"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <div className="flex rounded-lg border border-zinc-200 bg-zinc-50 p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setRightTab("pdf")}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-medium ${
                rightTab === "pdf"
                  ? "bg-white text-zinc-900 shadow-sm"
                  : "text-zinc-600"
              }`}
            >
              <FileText className="h-3.5 w-3.5" />
              PDF
            </button>
            <button
              type="button"
              onClick={() => setRightTab("notes")}
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-medium ${
                rightTab === "notes"
                  ? "bg-white text-zinc-900 shadow-sm"
                  : "text-zinc-600"
              }`}
            >
              <StickyNote className="h-3.5 w-3.5" />
              Notes ({notes.length})
            </button>
          </div>

          <a
            href={api.getExportUrl(paperId)}
            className="inline-flex items-center gap-1 rounded-lg border border-zinc-200 px-2.5 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
          >
            <Download className="h-3.5 w-3.5" />
            Study Pack
          </a>

          <button
            type="button"
            onClick={handleDelete}
            className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Delete
          </button>
        </div>
      </header>

      {/* 3-Pane Body */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        <div className="hidden w-56 shrink-0 lg:block">
          <LearningPathNav
            paperId={paperId}
            sections={lesson.sections}
            activeStage={activeStage}
            completedStages={completedStages}
            onSelectStage={selectStage}
          />
        </div>

        <div className="flex min-w-0 flex-1 flex-col">
          <div className="flex-1 overflow-y-auto">
            <LessonRenderer
              paperId={paperId}
              section={currentSection}
              prerequisites={lesson.prerequisites}
              readingLevel={readingLevel}
              isCompleted={completedStages.includes(currentSection.stage)}
              onToggleComplete={() => toggleComplete(currentSection.stage)}
              onSelectCitation={(ref) => {
                setRightTab("pdf");
                setActiveCitation(ref);
              }}
              onNextStage={() =>
                selectStage(Math.min(12, currentSection.stage + 1))
              }
            />
          </div>
          <AiTutorDrawer
            paperId={paperId}
            activeStage={activeStage}
            readingLevel={readingLevel}
            onSelectCitation={(ref) => {
              setRightTab("pdf");
              setActiveCitation(ref);
            }}
          />
        </div>

        <div className="hidden w-[40%] max-w-xl shrink-0 border-l border-zinc-200 md:block">
          {rightTab === "pdf" ? (
            <PdfEvidenceViewer
              pdfUrl={api.getPdfUrl(paperId)}
              activeCitation={activeCitation}
            />
          ) : (
            <NotesPanel
              paperId={paperId}
              activeStage={activeStage}
              notes={notes}
              onNotesChanged={() =>
                api.listNotes(paperId).then((r) => setNotes(r.notes))
              }
            />
          )}
        </div>
      </div>
    </div>
  );
}
