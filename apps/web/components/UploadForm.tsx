"use client";

import { useCallback, useRef, useState } from "react";
import { api } from "@/lib/api";

// Types re-exported so page.tsx can type the uploaded state.
export type UploadedImage = {
  imageId: string;
  url: string;
  width: number;
  height: number;
  previewUrl: string;     // object URL for local preview before/after upload
  filename: string;
};

const ACCEPT = "image/png,image/jpeg,image/webp";

export default function UploadForm({
  onUploaded,
}: {
  onUploaded: (img: UploadedImage | null) => void;
}) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState<UploadedImage | null>(null);
  const [error, setError] = useState<string | null>(null);

  const upload = useCallback(
    async (file: File) => {
      setError(null);
      setUploading(true);
      try {
        const previewUrl = URL.createObjectURL(file);
        const res = await api.uploadImage(file);
        const next: UploadedImage = {
          imageId: res.imageId,
          url: res.url,
          width: res.width,
          height: res.height,
          previewUrl,
          filename: file.name,
        };
        setUploaded(next);
        onUploaded(next);
      } catch (e: any) {
        setError(e?.message ?? "Upload failed");
        setUploaded(null);
        onUploaded(null);
      } finally {
        setUploading(false);
      }
    },
    [onUploaded],
  );

  function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) upload(file);
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) upload(file);
  }

  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-soft)] p-5">
      <h2 className="text-lg font-semibold">1. Upload an image</h2>
      <p className="mt-1 text-xs text-[var(--muted)]">
        PNG, JPG, or WebP. This image anchors the subject/composition.
      </p>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        className={[
          "mt-4 cursor-pointer rounded-lg border-2 border-dashed",
          "transition-colors flex items-center justify-center text-center",
          "p-8 min-h-[14rem]",
          dragOver
            ? "border-brand-500 bg-brand-500/5"
            : "border-[var(--border)] hover:border-white/30",
        ].join(" ")}
      >
        {uploaded ? (
          <div className="w-full">
            {/* Preview. Using plain <img> because the source is a remote static URL. */}
            <img
              src={uploaded.previewUrl}
              alt={uploaded.filename}
              className="mx-auto max-h-56 rounded-md shadow"
            />
            <div className="mt-3 text-xs text-[var(--muted)] truncate">
              {uploaded.filename} — {uploaded.width}×{uploaded.height}
            </div>
            <div className="mt-2 text-xs text-brand-500">Click or drop to replace</div>
          </div>
        ) : uploading ? (
          <div className="text-sm text-[var(--muted)]">Uploading…</div>
        ) : (
          <div>
            <div className="text-sm">
              <span className="text-white font-medium">Click to upload</span> or drop an image
            </div>
            <div className="mt-1 text-xs text-[var(--muted)]">PNG, JPG, JPEG, WebP</div>
          </div>
        )}

        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          className="hidden"
          onChange={onPick}
        />
      </div>

      {error && (
        <div className="mt-3 text-sm text-red-300">{error}</div>
      )}
    </section>
  );
}
