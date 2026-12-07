"use client";

import { useState } from "react";
import type {
  LessonSection,
  PrerequisiteItem,
  PrerequisiteMap,
  ReadingLevel,
  SourceRef,
} from "@paperlens/schemas";
import { api } from "@/lib/api";
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Sparkles,
} from "lucide-react";
import { CitationPills, ProvenanceBadge } from "../registry/ProvenanceBadge";
import { TeachingBlockRenderer } from "../registry/TeachingBlockRegistry";

export function LessonRenderer({
  paperId,
  section,
  prerequisites,
  readingLevel,
  isCompleted,
  onToggleComplete,
  onSelectCitation,
  onNextStage,
}: {
  paperId: string;
  section: LessonSection;
  prerequisites: PrerequisiteMap;
  readingLevel: ReadingLevel;
  isCompleted: boolean;
  onToggleComplete: () => void;
  onSelectCitation: (ref: SourceRef) => void;
  onNextStage: () => void;
}) {
  const [showTech, setShowTech] = useState(false);
  const [selectedPrereq, setSelectedPrereq] = useState<PrerequisiteItem | null>(
    null
  );
  const [targetedText, setTargetedText] = useState<string | null>(null);
  const [targetedLoading, setTargetedLoading] = useState(false);
  const [cpAnswers, setCpAnswers] = useState<Record<string, number>>({});

  async function requestTargeted(
    mode: "simpler_analogy" | "more_technical" | "explain_term",
    term?: string
  ) {
    setTargetedLoading(true);
    try {
      const res = await api.explainTargeted(paperId, section.id, mode, term);
      setTargetedText(res.explanation);
    } finally {
      setTargetedLoading(false);
    }
  }

  const mainExplanation =
    readingLevel === "complete_beginner"
      ? section.beginner_explanation
      : readingLevel === "ai_ml_basics"
        ? section.conceptual_explanation
        : `${section.conceptual_explanation}\n\n${section.technical_detail}`;

  return (
    <div className="mx-auto max-w-3xl space-y-5 p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-indigo-700">
            Stage {section.stage} of 12 · {section.learner_question}
          </div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-zinc-900">
            {section.title}
          </h1>
        </div>
        <button
          type="button"
          onClick={onToggleComplete}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
            isCompleted
              ? "border-emerald-300 bg-emerald-50 text-emerald-800"
              : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
          }`}
        >
          <CheckCircle2 className="h-4 w-4" />
          {isCompleted ? "Completed" : "Mark Complete"}
        </button>
      </div>

      {/* 1. One-line takeaway */}
      <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4">
        <div className="mb-1 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wider text-indigo-900">
            Key Takeaway
          </span>
          <ProvenanceBadge type="simplified_explanation" />
        </div>
        <p className="text-sm font-medium leading-relaxed text-indigo-950">
          {section.takeaway}
        </p>
      </div>

      {/* Stage 2 special: Topic-names-only prerequisite chips */}
      {section.stage === 2 && (
        <div className="space-y-4 rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
          {(
            [
              ["Essential", prerequisites.essential, "bg-indigo-50 text-indigo-900 border-indigo-200"],
              ["Helpful", prerequisites.helpful, "bg-emerald-50 text-emerald-900 border-emerald-200"],
              ["Advanced", prerequisites.advanced, "bg-zinc-100 text-zinc-800 border-zinc-200"],
            ] as const
          ).map(([label, items, cls]) => (
            <div key={label}>
              <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-zinc-500">
                {label} Topics (click any to preview)
              </div>
              <div className="flex flex-wrap gap-2">
                {items.map((item) => (
                  <button
                    key={item.topic}
                    type="button"
                    onClick={() => setSelectedPrereq(item)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition hover:opacity-80 ${cls}`}
                  >
                    {item.topic}
                  </button>
                ))}
              </div>
            </div>
          ))}
          {selectedPrereq && (
            <div className="rounded-lg border border-indigo-200 bg-indigo-50/50 p-3 text-xs">
              <div className="font-semibold text-indigo-950">
                {selectedPrereq.topic} (first used in Stage{" "}
                {selectedPrereq.first_section_stage})
              </div>
              <p className="mt-1 text-zinc-700">
                {selectedPrereq.short_explanation}
              </p>
            </div>
          )}
        </div>
      )}

      {/* 2. Main explanation */}
      <div className="rounded-xl border border-zinc-200 bg-white p-5 shadow-sm">
        <p className="whitespace-pre-wrap text-sm leading-relaxed text-zinc-800">
          {mainExplanation}
        </p>

        {section.inline_terms.length > 0 && (
          <div className="mt-4 border-t border-zinc-100 pt-3">
            <div className="mb-1.5 text-xs font-semibold text-zinc-500">
              Concepts in Context:
            </div>
            <div className="flex flex-wrap gap-2">
              {section.inline_terms.map((t) => (
                <button
                  key={t.term}
                  type="button"
                  onClick={() =>
                    setTargetedText(
                      `**${t.term}**: ${t.short_definition} (Example: ${t.in_context_example})`
                    )
                  }
                  className="rounded-md border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs font-medium text-zinc-800 hover:border-indigo-300 hover:bg-indigo-50"
                >
                  {t.term}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 pt-3">
          <CitationPills
            refs={section.source_refs}
            onSelectCitation={onSelectCitation}
          />
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => requestTargeted("simpler_analogy")}
              disabled={targetedLoading}
              className="inline-flex items-center gap-1 rounded-md border border-zinc-200 px-2.5 py-1 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              <Sparkles className="h-3 w-3 text-amber-600" />
              Simpler analogy
            </button>
            <button
              type="button"
              onClick={() => requestTargeted("more_technical")}
              disabled={targetedLoading}
              className="inline-flex items-center gap-1 rounded-md border border-zinc-200 px-2.5 py-1 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              <BookOpen className="h-3 w-3 text-indigo-600" />
              More depth
            </button>
          </div>
        </div>

        {targetedText && (
          <div className="mt-3 rounded-lg border border-indigo-200 bg-indigo-50/50 p-3 text-xs leading-relaxed text-zinc-800">
            {targetedText}
          </div>
        )}
      </div>

      {/* 3. Adaptive Teaching Blocks */}
      {section.teaching_blocks.map((block, idx) => (
        <TeachingBlockRenderer
          key={idx}
          block={block}
          onSelectCitation={onSelectCitation}
        />
      ))}

      {/* 4. Expandable Technical Details */}
      {readingLevel !== "technical" && (
        <div className="rounded-xl border border-zinc-200 bg-white">
          <button
            type="button"
            onClick={() => setShowTech((s) => !s)}
            className="flex w-full items-center justify-between px-4 py-3 text-left text-xs font-semibold text-zinc-700 hover:bg-zinc-50"
          >
            <span>Show Technical Details</span>
            {showTech ? (
              <ChevronDown className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </button>
          {showTech && (
            <div className="border-t border-zinc-100 px-4 py-3 text-xs leading-relaxed text-zinc-700">
              {section.technical_detail}
            </div>
          )}
        </div>
      )}

      {/* 5. Uncertainty Notes */}
      {section.uncertainty_notes.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
          <div className="flex items-center gap-1.5 font-semibold">
            <AlertCircle className="h-4 w-4 text-amber-700" />
            Extraction & Grounding Notes
          </div>
          <ul className="mt-1 list-disc pl-5">
            {section.uncertainty_notes.map((n, i) => (
              <li key={i}>{n}</li>
            ))}
          </ul>
        </div>
      )}

      {/* 6. Inline Checkpoint Question */}
      {section.checkpoint_questions.map((cq) => {
        const picked = cpAnswers[cq.id];
        const answered = picked !== undefined;
        return (
          <div
            key={cq.id}
            className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm"
          >
            <div className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
              Quick Check
            </div>
            <p className="mt-1 text-sm font-medium text-zinc-900">{cq.prompt}</p>
            <div className="mt-3 space-y-1.5">
              {cq.options.map((opt, idx) => {
                const isSelected = picked === idx;
                const isRight = idx === cq.correct_index;
                let cls = "border-zinc-200 bg-white hover:bg-zinc-50";
                if (answered) {
                  if (isRight) cls = "border-emerald-400 bg-emerald-50 text-emerald-900";
                  else if (isSelected) cls = "border-rose-400 bg-rose-50 text-rose-900";
                }
                return (
                  <button
                    key={idx}
                    type="button"
                    onClick={() =>
                      setCpAnswers((prev) => ({ ...prev, [cq.id]: idx }))
                    }
                    className={`w-full rounded-lg border px-3 py-2 text-left text-xs transition ${cls}`}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
            {answered && (
              <p className="mt-2 text-xs text-zinc-700">{cq.rationale}</p>
            )}
          </div>
        );
      })}

      {section.stage < 12 && (
        <div className="flex justify-end pt-2">
          <button
            type="button"
            onClick={onNextStage}
            className="rounded-lg bg-zinc-900 px-4 py-2 text-xs font-medium text-white hover:bg-zinc-800"
          >
            Continue to Stage {section.stage + 1} →
          </button>
        </div>
      )}
    </div>
  );
}
