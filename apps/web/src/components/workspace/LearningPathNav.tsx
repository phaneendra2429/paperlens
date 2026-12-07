"use client";

import Link from "next/link";
import type { LessonSection } from "@paperlens/schemas";
import { Award, CheckCircle2, Circle } from "lucide-react";

export function LearningPathNav({
  paperId,
  sections,
  activeStage,
  completedStages,
  onSelectStage,
}: {
  paperId: string;
  sections: LessonSection[];
  activeStage: number;
  completedStages: number[];
  onSelectStage: (stage: number) => void;
}) {
  return (
    <nav
      aria-label="12-stage learning path"
      className="flex h-full flex-col justify-between overflow-y-auto border-r border-zinc-200 bg-white p-3"
    >
      <div>
        <div className="mb-2 px-2 text-xs font-semibold uppercase tracking-wider text-zinc-500">
          Learning Path
        </div>
        <ul className="space-y-1">
          {sections.map((sec) => {
            const isActive = sec.stage === activeStage;
            const isDone = completedStages.includes(sec.stage);
            return (
              <li key={sec.id}>
                <button
                  type="button"
                  onClick={() => onSelectStage(sec.stage)}
                  className={`flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-xs transition ${
                    isActive
                      ? "bg-indigo-50 font-semibold text-indigo-900"
                      : "text-zinc-700 hover:bg-zinc-100"
                  }`}
                >
                  {isDone ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                  ) : (
                    <Circle
                      className={`h-4 w-4 shrink-0 ${
                        isActive ? "text-indigo-600" : "text-zinc-300"
                      }`}
                    />
                  )}
                  <span className="truncate">
                    {String(sec.stage).padStart(2, "0")} {sec.title}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </div>

      <div className="mt-4 border-t border-zinc-200 pt-3">
        <Link
          href={`/papers/${paperId}/quiz`}
          className="flex items-center justify-center gap-2 rounded-lg bg-zinc-900 px-3 py-2 text-xs font-medium text-white transition hover:bg-zinc-800"
        >
          <Award className="h-4 w-4" />
          Knowledge Check & Teach-Back
        </Link>
      </div>
    </nav>
  );
}
