"use client";

import { useState } from "react";

// PromptForm: textarea + style/motion dropdowns + optional seed + Advanced drawer.

export type PromptFormValue = {
  prompt: string;
  stylePreset?: string;
  motionPreset?: string;
  aspectRatio?: string;
  durationSeconds?: number;
  seed?: number;
  // Advanced
  negativePrompt?: string;
  guidanceScale?: number;
  numInferenceSteps?: number;
  numFrames?: number;
};

const STYLE_OPTIONS = [
  { value: "cinematic", label: "Cinematic" },
  { value: "realistic", label: "Realistic" },
  { value: "anime", label: "Anime" },
  { value: "dreamy", label: "Dreamy" },
];

const MOTION_OPTIONS = [
  { value: "static_push", label: "Static push" },
  { value: "slow_pan", label: "Slow pan" },
  { value: "orbit", label: "Orbit" },
  { value: "dramatic_motion", label: "Dramatic motion" },
];

const ASPECT_OPTIONS = [
  { value: "16:9", label: "16:9 (landscape)" },
  { value: "9:16", label: "9:16 (portrait)" },
  { value: "1:1", label: "1:1 (square)" },
  { value: "4:3", label: "4:3" },
];

export default function PromptForm({
  value,
  onChange,
}: {
  value: PromptFormValue;
  onChange: (v: PromptFormValue) => void;
}) {
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const patch = (p: Partial<PromptFormValue>) => onChange({ ...value, ...p });

  // Number field helper that treats empty string as "leave undefined".
  const numPatch = (k: keyof PromptFormValue) =>
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const raw = e.target.value;
      patch({ [k]: raw === "" ? undefined : Number(raw) } as Partial<PromptFormValue>);
    };

  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-soft)] p-5 space-y-4">
      <div>
        <h2 className="text-lg font-semibold">2. Describe the scene</h2>
        <p className="mt-1 text-xs text-[var(--muted)]">
          This is the main control. Wan will treat your prompt as a first-class input.
        </p>
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">Prompt</label>
        <textarea
          value={value.prompt}
          onChange={(e) => patch({ prompt: e.target.value })}
          placeholder="e.g. the subject walks toward the camera through neon-lit rain, slow push-in"
          rows={5}
          className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium mb-1">Style preset</label>
          <select
            value={value.stylePreset ?? ""}
            onChange={(e) => patch({ stylePreset: e.target.value || undefined })}
            className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
          >
            {STYLE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Motion preset</label>
          <select
            value={value.motionPreset ?? ""}
            onChange={(e) => patch({ motionPreset: e.target.value || undefined })}
            className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
          >
            {MOTION_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Aspect ratio</label>
          <select
            value={value.aspectRatio ?? "16:9"}
            onChange={(e) => patch({ aspectRatio: e.target.value })}
            className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
          >
            {ASPECT_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Duration (seconds)</label>
          <input
            type="number"
            min={1}
            max={8}
            step={1}
            value={value.durationSeconds ?? 4}
            onChange={(e) => patch({ durationSeconds: Number(e.target.value) || 4 })}
            className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
          />
        </div>
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">Seed (optional)</label>
        <input
          type="number"
          placeholder="Leave empty for random"
          value={value.seed ?? ""}
          onChange={numPatch("seed")}
          className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
        />
        <p className="mt-1 text-xs text-[var(--muted)]">
          Same seed + same inputs → same output (useful for iterating).
        </p>
      </div>

      {/* Advanced drawer */}
      <div className="border-t border-[var(--border)] pt-4">
        <button
          type="button"
          onClick={() => setAdvancedOpen((o) => !o)}
          className="w-full flex items-center justify-between text-sm text-[var(--muted)] hover:text-white"
        >
          <span className="font-medium">Advanced</span>
          <span className={"transition-transform " + (advancedOpen ? "rotate-180" : "")}>▾</span>
        </button>

        {advancedOpen && (
          <div className="mt-4 space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">
                Negative prompt{" "}
                <span className="text-xs text-[var(--muted)] font-normal">(optional)</span>
              </label>
              <textarea
                value={value.negativePrompt ?? ""}
                onChange={(e) =>
                  patch({ negativePrompt: e.target.value === "" ? undefined : e.target.value })
                }
                placeholder="Leave empty for a sensible default"
                rows={3}
                className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
              />
              <p className="mt-1 text-xs text-[var(--muted)]">
                Things you don’t want to see. Overrides the default negative prompt.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">Guidance scale</label>
                <input
                  type="number"
                  min={0}
                  max={30}
                  step={0.5}
                  placeholder="5.0"
                  value={value.guidanceScale ?? ""}
                  onChange={numPatch("guidanceScale")}
                  className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Inference steps</label>
                <input
                  type="number"
                  min={1}
                  max={200}
                  step={1}
                  placeholder="40"
                  value={value.numInferenceSteps ?? ""}
                  onChange={numPatch("numInferenceSteps")}
                  className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Frames</label>
                <input
                  type="number"
                  min={8}
                  max={256}
                  step={1}
                  placeholder="81"
                  value={value.numFrames ?? ""}
                  onChange={numPatch("numFrames")}
                  className="w-full rounded-md bg-black/40 border border-[var(--border)] focus:border-brand-500 focus:outline-none px-3 py-2 text-sm"
                />
              </div>
            </div>
            <p className="text-xs text-[var(--muted)]">
              Leave advanced fields empty to use the worker’s configured defaults.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
