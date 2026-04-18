"use client";

// VideoPlayer: dark container that shows either the final MP4, a live
// "processing" placeholder, or the input image as a poster while waiting.
export default function VideoPlayer({
  videoUrl,
  posterUrl,
  status,
}: {
  videoUrl?: string | null;
  posterUrl?: string | null;
  status: string;
}) {
  return (
    <div className="rounded-xl border border-[var(--border)] bg-black overflow-hidden aspect-video flex items-center justify-center relative">
      {videoUrl ? (
        <video
          src={videoUrl}
          poster={posterUrl ?? undefined}
          controls
          autoPlay
          loop
          playsInline
          className="w-full h-full object-contain bg-black"
        />
      ) : (
        <>
          {posterUrl && (
            <img
              src={posterUrl}
              alt="input"
              className="w-full h-full object-contain opacity-40 blur-[1px]"
            />
          )}
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <div className="inline-block w-6 h-6 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
              <div className="mt-3 text-sm text-[var(--muted)]">
                {status === "queued" && "Waiting for a worker…"}
                {status === "processing" && "Generating your video…"}
                {status === "failed" && "Generation failed."}
                {status !== "queued" && status !== "processing" && status !== "failed" &&
                  "Preparing…"}
              </div>
              <div className="mt-1 text-xs text-[var(--muted)]">Polling every 3s</div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
