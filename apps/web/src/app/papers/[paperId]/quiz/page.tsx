"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import type { QuizFeedback, QuizQuestion, RubricScore } from "@paperlens/schemas";
import { api } from "@/lib/api";
import { ArrowLeft, Award, Download, Printer } from "lucide-react";

export default function QuizPage({
  params,
}: {
  params: Promise<{ paperId: string }>;
}) {
  const { paperId } = use(params);
  const [title, setTitle] = useState("");
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [feedbacks, setFeedbacks] = useState<Record<string, QuizFeedback>>({});
  const [textAnswers, setTextAnswers] = useState<Record<string, string>>({});

  const [whyWritten, setWhyWritten] = useState("");
  const [whatNew, setWhatNew] = useState("");
  const [howItWorks, setHowItWorks] = useState("");
  const [whatEvidenceShows, setWhatEvidenceShows] = useState("");
  const [teachBackRubric, setTeachBackRubric] = useState<RubricScore | null>(
    null
  );
  const [submittingTb, setSubmittingTb] = useState(false);

  useEffect(() => {
    api.getQuiz(paperId).then((res) => {
      setTitle(res.paper_title);
      setQuestions(res.questions);
      if (res.latest_teach_back) {
        setWhyWritten(res.latest_teach_back.payload.why_written);
        setWhatNew(res.latest_teach_back.payload.what_new);
        setHowItWorks(res.latest_teach_back.payload.how_it_works);
        setWhatEvidenceShows(res.latest_teach_back.payload.what_evidence_shows);
        setTeachBackRubric(res.latest_teach_back.rubric);
      }
    });
  }, [paperId]);

  async function submitMcq(qId: string, optionIdx: number) {
    const fb = await api.submitQuizAttempt(paperId, {
      question_id: qId,
      selected_option_index: optionIdx,
    });
    setFeedbacks((prev) => ({ ...prev, [qId]: fb }));
  }

  async function submitShort(qId: string) {
    const fb = await api.submitQuizAttempt(paperId, {
      question_id: qId,
      text_answer: textAnswers[qId] || "",
    });
    setFeedbacks((prev) => ({ ...prev, [qId]: fb }));
  }

  async function submitTeachBack(e: React.FormEvent) {
    e.preventDefault();
    setSubmittingTb(true);
    try {
      const res = await api.submitTeachBack(paperId, {
        why_written: whyWritten,
        what_new: whatNew,
        how_it_works: howItWorks,
        what_evidence_shows: whatEvidenceShows,
      });
      setTeachBackRubric(res.rubric);
    } finally {
      setSubmittingTb(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#FAF9F6]">
      <header className="no-print border-b border-zinc-200 bg-white px-6 py-4">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-3">
          <Link
            href={`/papers/${paperId}/read`}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-zinc-600 hover:text-zinc-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Reading Workspace
          </Link>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 px-3 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              <Printer className="h-3.5 w-3.5" />
              Print / Save PDF
            </button>
            <a
              href={api.getExportUrl(paperId)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <Download className="h-3.5 w-3.5" />
              Download Study Pack (.md)
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl space-y-6 px-6 py-8">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-700">
            <Award className="h-4 w-4" />
            Stage 12 Knowledge Check
          </div>
          <h1 className="mt-1 text-2xl font-bold text-zinc-900">{title}</h1>
          <p className="mt-1 text-xs text-zinc-600">
            Test your understanding across recall, causal reasoning, evidence,
            limitations, and practical transfer—then download your Study Pack
            before leaving.
          </p>
        </div>

        <div className="space-y-4">
          {questions.map((q, idx) => {
            const fb = feedbacks[q.id];
            return (
              <div
                key={q.id}
                className="rounded-xl border border-zinc-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                  <span>
                    Question {idx + 1} · {q.dimension.replace(/_/g, " ")}
                  </span>
                  <span>Stage {q.section_stage}</span>
                </div>
                <p className="mt-1.5 text-sm font-semibold text-zinc-900">
                  {q.prompt}
                </p>

                {q.question_type === "mcq" ? (
                  <div className="mt-3 space-y-2">
                    {q.options.map((opt, oIdx) => (
                      <button
                        key={oIdx}
                        type="button"
                        onClick={() => submitMcq(q.id, oIdx)}
                        className="w-full rounded-lg border border-zinc-200 px-3 py-2 text-left text-xs text-zinc-800 hover:border-indigo-300 hover:bg-indigo-50/40"
                      >
                        {opt}
                      </button>
                    ))}
                  </div>
                ) : (
                  <div className="mt-3 space-y-2">
                    <textarea
                      rows={3}
                      value={textAnswers[q.id] || ""}
                      onChange={(e) =>
                        setTextAnswers((p) => ({ ...p, [q.id]: e.target.value }))
                      }
                      placeholder="Write 1–3 sentences in your own words..."
                      className="w-full rounded-lg border border-zinc-200 p-2.5 text-xs focus:border-indigo-500 focus:outline-none"
                    />
                    <button
                      type="button"
                      onClick={() => submitShort(q.id)}
                      className="rounded-lg bg-zinc-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-zinc-800"
                    >
                      Check Answer
                    </button>
                  </div>
                )}

                {fb && (
                  <div
                    className={`mt-3 rounded-lg border p-3 text-xs ${
                      fb.rubric.is_correct
                        ? "border-emerald-200 bg-emerald-50 text-emerald-950"
                        : "border-amber-200 bg-amber-50 text-amber-950"
                    }`}
                  >
                    <div className="font-semibold">
                      {fb.rubric.is_correct ? "Solid!" : "Needs Review"} (Score:{" "}
                      {Math.round(fb.rubric.score * 100)}%)
                    </div>
                    <p className="mt-1">{fb.rubric.feedback}</p>
                    <Link
                      href={`/papers/${paperId}/read`}
                      className="mt-1.5 inline-block font-semibold underline"
                    >
                      Review Stage {fb.remediation_stage} →
                    </Link>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Final Teach-Back Exercise */}
        <form
          onSubmit={submitTeachBack}
          className="space-y-4 rounded-2xl border border-indigo-200 bg-white p-6 shadow-sm"
        >
          <div>
            <h2 className="text-lg font-bold text-zinc-900">
              Final Teach-Back Exercise
            </h2>
            <p className="text-xs text-zinc-600">
              Explain the paper in your own words: why, what, how, and what the
              evidence shows.
            </p>
          </div>

          {[
            ["Why was this paper written?", whyWritten, setWhyWritten],
            ["What is actually new?", whatNew, setWhatNew],
            ["How does their method work?", howItWorks, setHowItWorks],
            [
              "What does the evidence show (and not show)?",
              whatEvidenceShows,
              setWhatEvidenceShows,
            ],
          ].map(([label, val, setter]) => (
            <div key={label as string}>
              <label className="block text-xs font-semibold text-zinc-700">
                {label as string}
              </label>
              <textarea
                rows={2}
                value={val as string}
                onChange={(e) =>
                  (setter as (v: string) => void)(e.target.value)
                }
                className="mt-1 w-full rounded-lg border border-zinc-200 p-2 text-xs focus:border-indigo-500 focus:outline-none"
              />
            </div>
          ))}

          <button
            type="submit"
            disabled={submittingTb}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {submittingTb ? "Evaluating..." : "Submit Teach-Back"}
          </button>

          {teachBackRubric && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-950">
              <div className="font-bold">
                Teach-Back Score: {Math.round(teachBackRubric.score * 100)}%
              </div>
              <p className="mt-1">{teachBackRubric.feedback}</p>
              <p className="mt-1 text-[11px] opacity-80">
                {teachBackRubric.certainty_note}
              </p>
            </div>
          )}
        </form>
      </main>
    </div>
  );
}
