"use client";

import { useEffect, useRef, useState } from "react";
import type { SourceRef } from "@paperlens/schemas";
import { ChevronLeft, ChevronRight, FileText, ZoomIn, ZoomOut } from "lucide-react";

export function PdfEvidenceViewer({
  pdfUrl,
  activeCitation,
}: {
  pdfUrl: string;
  activeCitation: SourceRef | null;
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pdfDoc, setPdfDoc] = useState<any>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [numPages, setNumPages] = useState(1);
  const [scale, setScale] = useState(1.15);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (activeCitation?.page_number) {
      setPageNumber(activeCitation.page_number);
    }
  }, [activeCitation]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        setError(null);
        const pdfjs = await import("pdfjs-dist");
        pdfjs.GlobalWorkerOptions.workerSrc = `https://cdn.jsdelivr.net/npm/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;
        const loadingTask = pdfjs.getDocument(pdfUrl);
        const doc = await loadingTask.promise;
        if (!cancelled) {
          setPdfDoc(doc);
          setNumPages(doc.numPages);
        }
      } catch (err: any) {
        if (!cancelled) {
          setError(err?.message || "Could not load source PDF.");
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [pdfUrl]);

  useEffect(() => {
    let cancelled = false;
    async function renderPage() {
      if (!pdfDoc || !canvasRef.current) return;
      const safePage = Math.max(1, Math.min(pageNumber, pdfDoc.numPages));
      const page = await pdfDoc.getPage(safePage);
      const viewport = page.getViewport({ scale });
      const canvas = canvasRef.current;
      const ctx = canvas.getContext("2d");
      if (!ctx || cancelled) return;
      canvas.height = viewport.height;
      canvas.width = viewport.width;
      await page.render({ canvasContext: ctx, viewport }).promise;
    }
    renderPage();
    return () => {
      cancelled = true;
    };
  }, [pdfDoc, pageNumber, scale]);

  const showBox =
    activeCitation &&
    activeCitation.page_number === pageNumber &&
    activeCitation.bounding_box;

  return (
    <div className="flex h-full flex-col bg-zinc-100">
      <div className="flex items-center justify-between border-b border-zinc-200 bg-white px-3 py-2 text-xs">
        <div className="flex items-center gap-1.5 font-medium text-zinc-700">
          <FileText className="h-3.5 w-3.5 text-zinc-500" />
          <span>
            Page {pageNumber} / {numPages}
          </span>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setPageNumber((p) => Math.max(1, p - 1))}
            disabled={pageNumber <= 1}
            className="rounded p-1 hover:bg-zinc-100 disabled:opacity-40"
            aria-label="Previous page"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setPageNumber((p) => Math.min(numPages, p + 1))}
            disabled={pageNumber >= numPages}
            className="rounded p-1 hover:bg-zinc-100 disabled:opacity-40"
            aria-label="Next page"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
          <span className="mx-1 h-3 w-px bg-zinc-200" />
          <button
            type="button"
            onClick={() => setScale((s) => Math.max(0.7, +(s - 0.15).toFixed(2)))}
            className="rounded p-1 hover:bg-zinc-100"
            aria-label="Zoom out"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setScale((s) => Math.min(2.2, +(s + 0.15).toFixed(2)))}
            className="rounded p-1 hover:bg-zinc-100"
            aria-label="Zoom in"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {activeCitation && activeCitation.page_number === pageNumber && (
        <div className="border-b border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950">
          <div className="font-semibold">
            {activeCitation.is_approximate || !activeCitation.bounding_box
              ? "Approximate source passage (page-level match):"
              : "Highlighted source passage:"}
          </div>
          {activeCitation.quote && (
            <p className="mt-0.5 italic text-amber-900 line-clamp-3">
              “{activeCitation.quote}”
            </p>
          )}
        </div>
      )}

      <div className="flex-1 overflow-auto p-3">
        {error ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
            {error}
          </div>
        ) : (
          <div className="relative mx-auto w-fit bg-white shadow">
            <canvas ref={canvasRef} className="block" />
            {showBox && activeCitation.bounding_box && (
              <div
                className="pointer-events-none absolute border-2 border-amber-500 bg-amber-300/30"
                style={{
                  left: `${activeCitation.bounding_box.x0 * 100}%`,
                  top: `${activeCitation.bounding_box.y0 * 100}%`,
                  width: `${
                    (activeCitation.bounding_box.x1 -
                      activeCitation.bounding_box.x0) *
                    100
                  }%`,
                  height: `${
                    (activeCitation.bounding_box.y1 -
                      activeCitation.bounding_box.y0) *
                    100
                  }%`,
                }}
              />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
