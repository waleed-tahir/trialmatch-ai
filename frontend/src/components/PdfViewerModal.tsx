import { useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";
import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { apiFetchDocumentBase64 } from "../utils/demoApi";
import { Download, FileText, Loader2, Minus, Plus, X } from "lucide-react";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl;

interface PdfViewerModalProps {
  docId: string | null;
  docTitle?: string;
  docMeta?: string;
  onClose: () => void;
}

export function PdfViewerModal({
  docId,
  docTitle,
  docMeta,
  onClose,
}: PdfViewerModalProps) {
  const [pdfDoc, setPdfDoc] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const [numPages, setNumPages] = useState(0);
  const [scale, setScale] = useState(1.25);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pagesRef = useRef<HTMLDivElement>(null);

  // Load PDF bytes via fetch (avoids iframe / IDM download interception)
  useEffect(() => {
    if (!docId) {
      setPdfDoc(null);
      setNumPages(0);
      setError(null);
      return;
    }

    let cancelled = false;
    let loadingTask: pdfjsLib.PDFDocumentLoadingTask | null = null;
    // Fetch as JSON base64 so browser download managers (e.g. IDM) never hijack inline viewing

    setLoading(true);
    setError(null);
    setPdfDoc(null);
    setNumPages(0);

    apiFetchDocumentBase64(docId)
      .then(async (payload) => {
        if (!payload.pdf_base64) {
          throw new Error("Document payload did not contain PDF data.");
        }
        const binaryStr = window.atob(payload.pdf_base64);
        const bytes = new Uint8Array(binaryStr.length);
        for (let i = 0; i < binaryStr.length; i++) {
          bytes[i] = binaryStr.charCodeAt(i);
        }
        loadingTask = pdfjsLib.getDocument({ data: bytes });
        const doc = await loadingTask.promise;
        if (cancelled) {
          void loadingTask.destroy();
          return;
        }
        setPdfDoc(doc);
        setNumPages(doc.numPages);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to render PDF document.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      if (loadingTask) {
        void loadingTask.destroy();
      }
    };
  }, [docId]);

  // Render all pages onto HiDPI canvases whenever pdfDoc or scale changes
  useEffect(() => {
    if (!pdfDoc || !pagesRef.current) return;
    const container = pagesRef.current;
    container.innerHTML = "";
    let cancelled = false;
    const renderTasks: pdfjsLib.RenderTask[] = [];

    (async () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      for (let pageNum = 1; pageNum <= pdfDoc.numPages; pageNum++) {
        if (cancelled) break;
        const page = await pdfDoc.getPage(pageNum);
        const viewport = page.getViewport({ scale });

        const wrapper = document.createElement("div");
        wrapper.className =
          "mx-auto mb-5 overflow-hidden rounded-md border border-[#CBD5E1] bg-white shadow-md";
        wrapper.style.width = `${Math.floor(viewport.width)}px`;

        const canvas = document.createElement("canvas");
        const ctx = canvas.getContext("2d");
        canvas.width = Math.floor(viewport.width * dpr);
        canvas.height = Math.floor(viewport.height * dpr);
        canvas.style.width = `${Math.floor(viewport.width)}px`;
        canvas.style.height = `${Math.floor(viewport.height)}px`;
        canvas.style.display = "block";
        wrapper.appendChild(canvas);

        const caption = document.createElement("div");
        caption.className =
          "border-t border-[#F1F5F9] bg-[#F8FAFC] px-3 py-1 text-right text-[10px] font-medium text-[#64748B]";
        caption.textContent = `Page ${pageNum} of ${pdfDoc.numPages}`;
        wrapper.appendChild(caption);

        container.appendChild(wrapper);

        if (ctx) {
          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
          const task = page.render({ canvasContext: ctx, viewport, canvas });
          renderTasks.push(task);
          try {
            await task.promise;
          } catch {
            // Cancelled render
          }
        }
      }
    })();

    return () => {
      cancelled = true;
      renderTasks.forEach((t) => {
        try {
          t.cancel();
        } catch {
          // Ignore cancel errors
        }
      });
    };
  }, [pdfDoc, scale]);

  useEffect(() => {
    if (!docId) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [docId, onClose]);

  if (!docId) return null;

  const directUrl = `/api/documents/${encodeURIComponent(docId)}/pdf`;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-[2px]"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={`PDF Viewer for ${docId}`}
    >
      <div
        className="flex h-[90vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-[#CBD5E1] bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] bg-[#F8FAFC] px-5 py-3">
          <div className="flex min-w-0 items-center gap-2.5">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#E0F2FE] text-[#0088CA]">
              <FileText className="h-4 w-4" />
            </span>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-sm font-bold text-[#1E293B]">{docId}</span>
                {docTitle && (
                  <span className="rounded bg-[#E2E8F0] px-2 py-0.5 text-[11px] font-medium text-[#334155]">
                    {docTitle}
                  </span>
                )}
                {numPages > 0 && (
                  <span className="text-[11px] font-medium text-[#64748B]">
                    {numPages} page{numPages === 1 ? "" : "s"}
                  </span>
                )}
              </div>
              {docMeta && (
                <div className="truncate text-[11px] text-[#64748B]">{docMeta}</div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Zoom Controls */}
            <div className="inline-flex items-center rounded-lg border border-[#CBD5E1] bg-white">
              <button
                type="button"
                aria-label="Zoom out"
                onClick={() => setScale((s) => Math.max(0.75, +(s - 0.15).toFixed(2)))}
                className="inline-flex h-7 w-7 items-center justify-center text-[#475569] hover:bg-[#F8FAFC]"
              >
                <Minus className="h-3.5 w-3.5" />
              </button>
              <span className="min-w-[44px] border-x border-[#E2E8F0] text-center font-mono text-[11px] font-medium text-[#1E293B]">
                {Math.round(scale * 100)}%
              </span>
              <button
                type="button"
                aria-label="Zoom in"
                onClick={() => setScale((s) => Math.min(2.2, +(s + 0.15).toFixed(2)))}
                className="inline-flex h-7 w-7 items-center justify-center text-[#475569] hover:bg-[#F8FAFC]"
              >
                <Plus className="h-3.5 w-3.5" />
              </button>
            </div>

            <a
              href={directUrl}
              download={`${docId}.pdf`}
              className="inline-flex items-center gap-1 rounded-lg border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs font-medium text-[#333333] transition-colors hover:border-[#0088CA] hover:text-[#006BA1]"
            >
              <Download className="h-3.5 w-3.5" />
              Download
            </a>

            <button
              type="button"
              onClick={onClose}
              aria-label="Close PDF viewer"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#CBD5E1] bg-white text-[#475569] transition-colors hover:border-[#94A3B8] hover:bg-[#F1F5F9] hover:text-[#1E293B]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Rendered PDF Pages Canvas Area */}
        <div className="relative flex-1 overflow-auto bg-[#E2E8F0] p-6">
          {loading && (
            <div className="flex h-full flex-col items-center justify-center gap-3 text-sm text-[#475569]">
              <Loader2 className="h-7 w-7 animate-spin text-[#0088CA]" />
              <span>Rendering document {docId}...</span>
            </div>
          )}

          {error && !loading && (
            <div className="flex h-full flex-col items-center justify-center gap-3 p-6 text-center">
              <p className="text-sm font-medium text-[#B91C1C]">{error}</p>
            </div>
          )}

          <div ref={pagesRef} className={loading || error ? "hidden" : "block"} />
        </div>
      </div>
    </div>
  );
}
