"use client";

import type { ClaimProvenanceLabel, SourceRef } from "@paperlens/schemas";
import { AlertTriangle, BookOpen, Lightbulb, Sparkles } from "lucide-react";

const BADGE_CONFIG: Record<
  ClaimProvenanceLabel,
  { label: string; className: string; icon: typeof BookOpen }
> = {
  source_claim: {
    label: "Source claim",
    className: "bg-emerald-50 text-emerald-800 border-emerald-200",
    icon: BookOpen,
  },
  simplified_explanation: {
    label: "Simplified explanation",
    className: "bg-indigo-50 text-indigo-800 border-indigo-200",
    icon: Sparkles,
  },
  illustrative_example: {
    label: "Illustrative example",
    className: "bg-amber-50 text-amber-800 border-amber-200",
    icon: Lightbulb,
  },
  external_context: {
    label: "External context",
    className: "bg-sky-50 text-sky-800 border-sky-200",
    icon: Sparkles,
  },
  uncertain_unavailable: {
    label: "Uncertain / unavailable",
    className: "bg-rose-50 text-rose-800 border-rose-200",
    icon: AlertTriangle,
  },
};

export function ProvenanceBadge({ type }: { type: ClaimProvenanceLabel }) {
  const cfg = BADGE_CONFIG[type] || BADGE_CONFIG.simplified_explanation;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.className}`}
    >
      <Icon className="h-3 w-3" />
      {cfg.label}
    </span>
  );
}

export function CitationPills({
  refs,
  onSelectCitation,
}: {
  refs: SourceRef[];
  onSelectCitation: (ref: SourceRef) => void;
}) {
  if (!refs || refs.length === 0) return null;
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      <span className="text-xs font-medium text-zinc-500">Sources:</span>
      {refs.map((r, idx) => (
        <button
          key={`${r.block_id}_${idx}`}
          type="button"
          onClick={() => onSelectCitation(r)}
          title={r.quote || `Jump to page ${r.page_number}`}
          className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-800 transition hover:bg-emerald-100"
        >
          p.{r.page_number}
          {r.is_approximate && <span className="text-[10px] opacity-75">~</span>}
        </button>
      ))}
    </div>
  );
}
