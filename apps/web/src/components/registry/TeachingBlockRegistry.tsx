"use client";

import { useEffect, useRef, useState } from "react";
import katex from "katex";
import type { SourceRef, TeachingBlock } from "@paperlens/schemas";
import { AlertTriangle, ArrowRight, Sliders } from "lucide-react";
import { CitationPills, ProvenanceBadge } from "./ProvenanceBadge";

function KatexMath({ latex }: { latex: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    try {
      katex.render(latex, ref.current, {
        displayMode: true,
        throwOnError: false,
      });
    } catch {
      if (ref.current) ref.current.textContent = latex;
    }
  }, [latex]);
  return <div ref={ref} className="overflow-x-auto py-2 text-zinc-900" />;
}

export function TeachingBlockRenderer({
  block,
  onSelectCitation,
}: {
  block: TeachingBlock;
  onSelectCitation: (ref: SourceRef) => void;
}) {
  switch (block.type) {
    case "analogy_card":
      return (
        <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h4 className="font-semibold text-zinc-900">{block.title}</h4>
            <ProvenanceBadge type={block.provenance} />
          </div>
          <p className="text-sm leading-relaxed text-zinc-800">{block.analogy}</p>
          {Object.keys(block.mapping).length > 0 && (
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {Object.entries(block.mapping).map(([k, v]) => (
                <div
                  key={k}
                  className="rounded-lg border border-amber-200/80 bg-white px-3 py-2 text-xs"
                >
                  <span className="font-semibold text-amber-900">{k}</span>
                  <span className="mx-1.5 text-zinc-400">→</span>
                  <span className="text-zinc-700">{v}</span>
                </div>
              ))}
            </div>
          )}
          <p className="mt-3 rounded-lg bg-amber-100/70 px-3 py-2 text-xs text-amber-950">
            <strong>Where this analogy stops:</strong> {block.where_analogy_breaks}
          </p>
        </div>
      );

    case "worked_example":
      return (
        <div className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h4 className="font-semibold text-zinc-900">{block.title}</h4>
            <ProvenanceBadge type={block.provenance} />
          </div>
          <p className="text-sm text-zinc-600">{block.scenario}</p>
          <ol className="mt-3 space-y-1.5 pl-4 text-sm text-zinc-800 list-decimal">
            {block.steps.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ol>
          <div className="mt-3 rounded-lg bg-zinc-50 px-3 py-2 text-xs font-medium text-zinc-800">
            Outcome: {block.outcome}
          </div>
        </div>
      );

    case "diagram_flow":
      return (
        <div className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h4 className="font-semibold text-zinc-900">{block.title}</h4>
            <ProvenanceBadge type={block.provenance} />
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {block.nodes.map((node, idx) => (
              <div key={node.id} className="flex items-center gap-2">
                <div className="rounded-lg border border-indigo-200 bg-indigo-50/70 px-3 py-2 text-left">
                  <div className="text-xs font-semibold text-indigo-950">
                    {node.label}
                  </div>
                  {node.sublabel && (
                    <div className="text-[11px] text-indigo-700">
                      {node.sublabel}
                    </div>
                  )}
                </div>
                {idx < block.nodes.length - 1 && (
                  <ArrowRight className="h-4 w-4 shrink-0 text-zinc-400" />
                )}
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-zinc-500">{block.caption}</p>
        </div>
      );

    case "equation_walkthrough":
      return (
        <div className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h4 className="font-semibold text-zinc-900">{block.title}</h4>
            <ProvenanceBadge type={block.provenance} />
          </div>
          <div className="my-2 rounded-lg bg-zinc-50 px-4 py-2">
            <KatexMath latex={block.latex} />
          </div>
          <p className="text-sm text-zinc-700">{block.intuition}</p>
          {block.symbols.length > 0 && (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-zinc-200 text-zinc-500">
                    <th className="py-1.5 pr-3">Symbol</th>
                    <th className="py-1.5 pr-3">Meaning</th>
                    <th className="py-1.5">Role</th>
                  </tr>
                </thead>
                <tbody>
                  {block.symbols.map((sym, i) => (
                    <tr key={i} className="border-b border-zinc-100">
                      <td className="py-1.5 pr-3 font-mono font-semibold text-indigo-900">
                        {sym.symbol}
                      </td>
                      <td className="py-1.5 pr-3 text-zinc-800">{sym.meaning}</td>
                      <td className="py-1.5 text-zinc-500">{sym.role}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {block.tiny_example && (
            <p className="mt-3 rounded-lg bg-indigo-50/70 px-3 py-2 text-xs text-indigo-950">
              <strong>Tiny example:</strong> {block.tiny_example}
            </p>
          )}
          <div className="mt-2">
            <CitationPills
              refs={block.source_refs}
              onSelectCitation={onSelectCitation}
            />
          </div>
        </div>
      );

    case "comparison_table":
      return (
        <div className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h4 className="font-semibold text-zinc-900">{block.title}</h4>
            <ProvenanceBadge type={block.provenance} />
          </div>
          <div className="mt-2 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-zinc-200 bg-zinc-50 text-zinc-600">
                  {block.columns.map((c, i) => (
                    <th key={i} className="px-3 py-2 font-semibold">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {block.rows.map((row, rIdx) => (
                  <tr key={rIdx} className="border-b border-zinc-100">
                    {row.map((cell, cIdx) => (
                      <td key={cIdx} className="px-3 py-2 text-zinc-800">
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {block.takeaway && (
            <p className="mt-2 text-xs text-zinc-600">{block.takeaway}</p>
          )}
          <div className="mt-2">
            <CitationPills
              refs={block.source_refs}
              onSelectCitation={onSelectCitation}
            />
          </div>
        </div>
      );

    case "interactive_position_demo":
      return <PositionDemoWidget block={block} />;

    case "metric_interpreter":
      return (
        <div className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h4 className="font-semibold text-zinc-900">{block.title}</h4>
            <ProvenanceBadge type={block.provenance} />
          </div>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {block.metrics.map((m, i) => (
              <div
                key={i}
                className="rounded-lg border border-zinc-200 bg-zinc-50 p-3"
              >
                <div className="text-xs font-medium text-zinc-500">{m.name}</div>
                <div className="mt-1 text-xl font-bold text-zinc-900">
                  {m.value}
                  {m.unit ? ` ${m.unit}` : ""}
                </div>
                {m.baseline && (
                  <div className="text-xs text-zinc-500">{m.baseline}</div>
                )}
                <p className="mt-2 text-xs text-zinc-700">{m.interpretation}</p>
                {m.caveat && (
                  <p className="mt-1 text-[11px] text-amber-800">
                    Caveat: {m.caveat}
                  </p>
                )}
              </div>
            ))}
          </div>
          <div className="mt-2">
            <CitationPills
              refs={block.source_refs}
              onSelectCitation={onSelectCitation}
            />
          </div>
        </div>
      );

    case "callout_warning":
      return (
        <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-4">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
            <div>
              <h4 className="text-sm font-semibold text-rose-950">
                {block.title}
              </h4>
              <p className="mt-1 text-xs leading-relaxed text-rose-900">
                {block.message}
              </p>
            </div>
          </div>
        </div>
      );
  }
}

function PositionDemoWidget({
  block,
}: {
  block: Extract<TeachingBlock, { type: "interactive_position_demo" }>;
}) {
  const [pos, setPos] = useState(block.default_position || 10);
  const acc =
    block.accuracy_curve[pos - 1] ??
    0.5;
  const pct = Math.round(acc * 100);

  return (
    <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4">
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Sliders className="h-4 w-4 text-indigo-700" />
          <h4 className="font-semibold text-zinc-900">{block.title}</h4>
        </div>
        <ProvenanceBadge type={block.provenance} />
      </div>
      <p className="text-xs text-zinc-700">{block.description}</p>
      <div className="mt-4 rounded-lg border border-indigo-200 bg-white p-3">
        <div className="flex items-center justify-between text-xs font-medium">
          <span>
            Answer Document Position:{" "}
            <strong className="text-indigo-700">
              {pos} / {block.document_count}
            </strong>
          </span>
          <span>
            Illustrative Recall:{" "}
            <strong
              className={
                pct < 55 ? "text-rose-600" : "text-emerald-700"
              }
            >
              {pct}%
            </strong>
          </span>
        </div>
        <input
          type="range"
          min={1}
          max={block.document_count}
          value={pos}
          onChange={(e) => setPos(Number(e.target.value))}
          className="mt-2 w-full accent-indigo-600"
        />
        <div className="mt-2 flex h-10 items-end gap-0.5">
          {block.accuracy_curve.map((val, idx) => {
            const active = idx + 1 === pos;
            return (
              <div
                key={idx}
                style={{ height: `${Math.round(val * 100)}%` }}
                className={`flex-1 rounded-t transition-all ${
                  active ? "bg-indigo-600" : "bg-indigo-200"
                }`}
                title={`Pos ${idx + 1}: ${Math.round(val * 100)}%`}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
}
