"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import UploadForm, { type UploadedImage } from "@/components/UploadForm";
import PromptForm, { type PromptFormValue } from "@/components/PromptForm";
import { api } from "@/lib/api";

// /create page. Flow:
//   1. user picks an image → UploadForm uploads to POST /uploads
//   2. user types a prompt + presets → PromptForm
//   3. "Generate" sends POST /generate, then routes to /jobs/[id]
export default function CreatePage() {
  const router = useRouter();
  const [image, setImage] = useState<UploadedImage | null>(null);
  const [promptValue, setPromptValue] = useState<PromptFormValue>({
    prompt: "",
    stylePreset: "cinematic",
    motionPreset: "static_push",
    aspectRatio: "16:9",
    durationSeconds: 4,
    seed: undefined,
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canGenerate = Boolean(image && promptValue.prompt.trim().length > 0);

  async function handleGenerate() {
    if (!image) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.createJob({
        imageId: image.imageId,
        prompt: promptValue.prompt.trim(),
        stylePreset: promptValue.stylePreset,
        motionPreset: promptValue.motionPreset,
        aspectRatio: promptValue.aspectRatio,
        durationSeconds: promptValue.durationSeconds,
        seed: promptValue.seed,
        // advanced
        negativePrompt: promptValue.negativePrompt,
        guidanceScale: promptValue.guidanceScale,
        numInferenceSteps: promptValue.numInferenceSteps,
        numFrames: promptValue.numFrames,
      });
      router.push(`/jobs/${res.jobId}`);
    } catch (e: any) {
      setError(e?.message ?? "Failed to create job");
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-5xl mx-auto">
      <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">Create a video</h1>
      <p className="mt-2 text-[var(--muted)]">
        Upload one image, describe the scene, pick optional style and motion presets.
      </p>

      {/* Two-column on desktop, stacked on mobile */}
      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <UploadForm onUploaded={setImage} />
        <PromptForm value={promptValue} onChange={setPromptValue} />
      </div>

      {error && (
        <div className="mt-6 rounded-md border border-red-500/40 bg-red-500/10 text-red-200 text-sm px-4 py-3">
          {error}
        </div>
      )}

      <div className="mt-8 flex items-center justify-end gap-3">
        <button
          onClick={handleGenerate}
          disabled={!canGenerate || submitting}
          className="inline-flex items-center justify-center rounded-md bg-brand-600 hover:bg-brand-700 transition text-white px-5 py-3 font-medium disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {submitting ? "Creating job…" : "Generate"}
        </button>
      </div>
    </div>
  );
}
