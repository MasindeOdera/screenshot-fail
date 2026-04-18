// Thin typed wrapper around the FastAPI service. Kept in one file so the
// rest of the web app never builds URLs by hand.

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type UploadResponse = {
  imageId: string;
  url: string;
  width: number;
  height: number;
};

export type CreateJobRequest = {
  imageId: string;
  prompt: string;
  stylePreset?: string;
  motionPreset?: string;
  aspectRatio?: string;
  durationSeconds?: number;
  seed?: number;
  // Advanced (optional; server falls back to worker defaults when omitted)
  negativePrompt?: string;
  guidanceScale?: number;
  numInferenceSteps?: number;
  numFrames?: number;
};

export type CreateJobResponse = {
  jobId: string;
  status: string;
};

export type JobResponse = {
  id: string;
  status: "queued" | "processing" | "completed" | "failed" | string;
  prompt: string;
  inputImageUrl?: string | null;
  outputVideoUrl?: string | null;
  thumbnailUrl?: string | null;
  errorMessage?: string | null;
};

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  async uploadImage(file: File): Promise<UploadResponse> {
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`${API_BASE}/uploads`, { method: "POST", body: fd });
    return handle<UploadResponse>(res);
  },

  async createJob(req: CreateJobRequest): Promise<CreateJobResponse> {
    const res = await fetch(`${API_BASE}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
    return handle<CreateJobResponse>(res);
  },

  async getJob(jobId: string): Promise<JobResponse> {
    const res = await fetch(`${API_BASE}/jobs/${jobId}`, { cache: "no-store" });
    return handle<JobResponse>(res);
  },
};
