"use client";

import type { JobResponse } from "@/lib/api";

// JobStatus: compact status panel shown alongside the video player.
const STATUS_META: Record<string, { label: string; tone: string }> = {
  queued:     { label: "Queued",     tone: "bg-slate-500/20 text-slate-200 border-slate-500/30" },
  processing: { label: "Processing", tone: "bg-amber-500/20 text-amber-200 border-amber-500/30" },
  completed:  { label: "Completed",  tone: "bg-emerald-500/20 text-emerald-200 border-emerald-500/30" },
  failed:     { label: "Failed",     tone: "bg-red-500/20 text-red-200 border-red-500/30" },
};

export default function JobStatus({ job }: { job: JobResponse }) {
  const meta = STATUS_META[job.status] ?? {
    label: job.status,
    tone: "bg-slate-500/20 text-slate-200 border-slate-500/30",
  };

  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-soft)] p-5 space-y-4">
      <div>
        <div className="text-xs uppercase tracking-wider text-[var(--muted)] mb-2">Status</div>
        <span
          className={`inline-flex items-center rounded-full border text-xs px-2.5 py-1 ${meta.tone}`}
        >
          {meta.label}
          {job.status === "processing" && (
            <span className="ml-2 inline-block w-1.5 h-1.5 rounded-full bg-amber-300 animate-pulse" />
          )}
        </span>
      </div>

      <div>
        <div className="text-xs uppercase tracking-wider text-[var(--muted)] mb-2">Prompt</div>
        <p className="text-sm whitespace-pre-wrap break-words">{job.prompt}</p>
      </div>

      {job.inputImageUrl && (
        <div>
          <div className="text-xs uppercase tracking-wider text-[var(--muted)] mb-2">Input</div>
          <img
            src={job.inputImageUrl}
            alt="input"
            className="rounded-md border border-[var(--border)] max-h-40"
          />
        </div>
      )}

      {job.status === "failed" && job.errorMessage && (
        <div>
          <div className="text-xs uppercase tracking-wider text-red-300 mb-2">Error</div>
          <pre className="text-xs text-red-200 whitespace-pre-wrap break-words bg-red-500/5 rounded-md p-3 border border-red-500/30 max-h-40 overflow-auto">
            {job.errorMessage}
          </pre>
        </div>
      )}
    </div>
  );
}
