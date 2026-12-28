"use client";

import React, { useEffect, useRef, useState } from "react";
import { ZoomIn, ZoomOut, RotateCw, ChevronLeft, ChevronRight, FileWarning } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import { resolveBackendUrl } from "@/lib/api";

export interface OverlayRegion {
  id: string;
  label: string;
  pageNumber: number;
  bbox: { x: number; y: number; w: number; h: number };
  tone?: "emerald" | "amber" | "red" | "navy";
}

export function DocumentViewer({
  signedUrl,
  contentType,
  filename,
  overlays = [],
  activeOverlayId,
  onSelectOverlay,
}: {
  signedUrl?: string | null;
  contentType: string;
  filename: string;
  overlays?: OverlayRegion[];
  activeOverlayId?: string | null;
  onSelectOverlay?: (id: string) => void;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [zoom, setZoom] = useState(1);
  const [rotation, setRotation] = useState(0);
  const [page, setPage] = useState(1);
  const [numPages, setNumPages] = useState(1);
  const [pdfError, setPdfError] = useState<string | null>(null);

  const fullUrl = resolveBackendUrl(signedUrl);
  const isPdf = contentType === "application/pdf";

  // Jump to the page of the active highlighted finding/field
  useEffect(() => {
    if (!activeOverlayId) return;
    const target = overlays.find((o) => o.id === activeOverlayId);
    if (target && target.pageNumber !== page && target.pageNumber <= numPages) {
      setPage(target.pageNumber);
    }
  }, [activeOverlayId, overlays, numPages, page]);

  useEffect(() => {
    if (!isPdf || !fullUrl) return;
    let cancelled = false;
    (async () => {
      try {
        setPdfError(null);
        const pdfjs = await import("pdfjs-dist");
        pdfjs.GlobalWorkerOptions.workerSrc = `https://unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;
        const loadingTask = pdfjs.getDocument({ url: fullUrl, withCredentials: true });
        const pdf = await loadingTask.promise;
        if (cancelled) return;
        setNumPages(pdf.numPages);
        const safePage = Math.min(Math.max(1, page), pdf.numPages);
        const pdfPage = await pdf.getPage(safePage);
        const viewport = pdfPage.getViewport({ scale: 1.35 * zoom, rotation });
        const canvas = canvasRef.current;
        if (!canvas || cancelled) return;
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        await pdfPage.render({ canvasContext: ctx, viewport, canvas }).promise;
      } catch {
        if (!cancelled) {
          setPdfError("PDF canvas preview unavailable offline; use the embedded browser viewer below.");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [isPdf, fullUrl, page, zoom, rotation]);

  const pageOverlays = overlays.filter((o) => o.pageNumber === page);

  const toneClass = (tone?: string, active?: boolean) => {
    const ring = active ? "ring-2 ring-offset-1 shadow-md z-20" : "z-10";
    if (tone === "red") return `border-red-500 bg-red-500/20 ${ring} ring-red-500`;
    if (tone === "amber") return `border-amber-500 bg-amber-500/20 ${ring} ring-amber-500`;
    if (tone === "emerald") return `border-emerald-500 bg-emerald-500/20 ${ring} ring-emerald-500`;
    return `border-[#0B1F3A] bg-[#0B1F3A]/15 ${ring} ring-emerald-500`;
  };

  if (!fullUrl) {
    return (
      <div className="flex flex-col items-center justify-center h-[480px] rounded-xl border border-[var(--border)] bg-[var(--surface-muted)] text-[var(--foreground-muted)] text-sm">
        <FileWarning className="h-8 w-8 mb-2" />
        Document preview unavailable.
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full rounded-xl border border-[var(--border)] bg-[var(--surface)] overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center justify-between gap-2 border-b border-[var(--border)] bg-[var(--surface-muted)]/60 px-3 py-2 text-xs">
        <span className="truncate font-medium max-w-[180px]" title={filename}>{filename}</span>
        <div className="flex items-center gap-1">
          {isPdf && numPages > 1 && (
            <>
              <Button variant="ghost" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page <= 1} aria-label="Previous page">
                <ChevronLeft className="h-3.5 w-3.5" />
              </Button>
              <span className="px-1 font-mono tabular-nums">{page}/{numPages}</span>
              <Button variant="ghost" size="sm" onClick={() => setPage((p) => Math.min(numPages, p + 1))} disabled={page >= numPages} aria-label="Next page">
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </>
          )}
          <Button variant="ghost" size="sm" onClick={() => setZoom((z) => Math.max(0.6, +(z - 0.15).toFixed(2)))} aria-label="Zoom out">
            <ZoomOut className="h-3.5 w-3.5" />
          </Button>
          <span className="px-1 font-mono tabular-nums">{Math.round(zoom * 100)}%</span>
          <Button variant="ghost" size="sm" onClick={() => setZoom((z) => Math.min(2.2, +(z + 0.15).toFixed(2)))} aria-label="Zoom in">
            <ZoomIn className="h-3.5 w-3.5" />
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setRotation((r) => (r + 90) % 360)} aria-label="Rotate">
            <RotateCw className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {/* Viewport */}
      <div className="flex-1 overflow-auto bg-slate-200/70 dark:bg-slate-950 p-4 flex items-start justify-center min-h-[520px]">
        {isPdf ? (
          pdfError ? (
            <div className="w-full space-y-2">
              <p className="text-xs text-amber-800 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/40 rounded-lg p-2">{pdfError}</p>
              <iframe src={fullUrl} title={filename} className="w-full h-[640px] rounded-lg border border-[var(--border)] bg-white" />
            </div>
          ) : (
            <div className="relative inline-block shadow-lg bg-white">
              <canvas ref={canvasRef} className="block max-w-none" />
              {pageOverlays.map((ov) => (
                <button
                  key={ov.id}
                  type="button"
                  title={ov.label}
                  onClick={() => onSelectOverlay?.(ov.id)}
                  style={{
                    left: `${ov.bbox.x * 100}%`,
                    top: `${ov.bbox.y * 100}%`,
                    width: `${Math.max(0.02, ov.bbox.w) * 100}%`,
                    height: `${Math.max(0.015, ov.bbox.h) * 100}%`,
                  }}
                  className={`absolute border-2 rounded-xs transition-all cursor-pointer ${toneClass(
                    ov.tone,
                    ov.id === activeOverlayId
                  )}`}
                />
              ))}
            </div>
          )
        ) : (
          <div
            className="relative inline-block shadow-lg bg-white origin-top transition-transform"
            style={{ transform: `scale(${zoom}) rotate(${rotation}deg)` }}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={fullUrl} alt={filename} className="max-w-full max-h-[760px] object-contain block" />
            {pageOverlays.map((ov) => (
              <button
                key={ov.id}
                type="button"
                title={ov.label}
                onClick={() => onSelectOverlay?.(ov.id)}
                style={{
                  left: `${ov.bbox.x * 100}%`,
                  top: `${ov.bbox.y * 100}%`,
                  width: `${Math.max(0.02, ov.bbox.w) * 100}%`,
                  height: `${Math.max(0.015, ov.bbox.h) * 100}%`,
                }}
                className={`absolute border-2 rounded-xs cursor-pointer ${toneClass(
                  ov.tone,
                  ov.id === activeOverlayId
                )}`}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
