"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import JobStatus from "@/components/JobStatus";
import VideoPlayer from "@/components/VideoPlayer";
import { api, type JobResponse } from "@/lib/api";

// Job detail. Polls GET /jobs/{id} every 3 seconds until completed|failed.
export default function JobPage() {
  const { id } = useParams<{ id: string }>();
  const [job, setJob] = useState<JobResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let stopped = false;

    async function tick() {
      try {
        const next = await api.getJob(id);
        if (stopped) return;
        setJob(next);
        if (next.status !== "completed" && next.status !== "failed") {
          setTimeout(tick, 3000);
        }
      } catch (e: any) {
        if (stopped) return;
        setError(e?.message ?? "Failed to fetch job");
        setTimeout(tick, 3000);
      }
    }
    tick();

    return () => {
      stopped = true;
    };
  }, [id]);

  return (
    <div className="max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-semibold tracking-tight">Job</h1>
        <a href="/create" className="text-sm text-brand-500 hover:underline">
          New job
        </a>
      </div>
      <p className="mt-1 text-xs text-[var(--muted)] font-mono break-all">{id}</p>

      {error && !job && (
        <div className="mt-6 rounded-md border border-red-500/40 bg-red-500/10 text-red-200 text-sm px-4 py-3">
          {error}
        </div>
      )}

      {job && (
        <div className="mt-8 grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <VideoPlayer
              videoUrl={job.outputVideoUrl}
              posterUrl={job.thumbnailUrl || job.inputImageUrl}
              status={job.status}
            />
          </div>
          <div>
            <JobStatus job={job} />
          </div>
        </div>
      )}
    </div>
  );
}
