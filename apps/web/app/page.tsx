// Landing page. Explains the product in ~two screens and links to /create.
export default function LandingPage() {
  return (
    <div className="space-y-20">
      {/* Hero */}
      <section className="pt-10 sm:pt-16">
        <div className="max-w-3xl">
          <p className="text-xs uppercase tracking-[0.2em] text-brand-500 mb-4">
            screenshot fail — ai video generator
          </p>
          <h1 className="text-4xl sm:text-6xl font-semibold leading-tight tracking-tight">
            Turn a still image into a{" "}
            <span className="gradient-text">prompt-faithful</span> scene.
          </h1>
          <p className="mt-6 text-lg text-[var(--muted)] max-w-2xl">
            Upload an image. Describe the scene, the action, the style, the camera feel.
            The image anchors the subject; your prompt drives the motion and story.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row gap-3">
            <a
              href="/create"
              className="inline-flex items-center justify-center rounded-md bg-brand-600 hover:bg-brand-700 transition text-white px-5 py-3 font-medium"
            >
              Start generating →
            </a>
            <a
              href="#how"
              className="inline-flex items-center justify-center rounded-md border border-[var(--border)] hover:border-white/40 transition text-white px-5 py-3 font-medium"
            >
              How it works
            </a>
          </div>
        </div>
      </section>

      {/* Three-step */}
      <section id="how" className="grid gap-6 sm:grid-cols-3">
        {[
          {
            k: "01",
            title: "Upload",
            body: "Drop a PNG, JPG, or WebP. This anchors the subject, face, or composition.",
          },
          {
            k: "02",
            title: "Prompt",
            body: "Describe what should happen. Pick a style and motion preset if you want.",
          },
          {
            k: "03",
            title: "Generate",
            body: "We queue your job, run the Wan model on GPU, and hand you an MP4.",
          },
        ].map((s) => (
          <div
            key={s.k}
            className="rounded-xl border border-[var(--border)] bg-[var(--bg-soft)] p-6"
          >
            <div className="text-brand-500 text-sm font-mono">{s.k}</div>
            <h3 className="mt-1 text-lg font-semibold">{s.title}</h3>
            <p className="mt-2 text-sm text-[var(--muted)]">{s.body}</p>
          </div>
        ))}
      </section>

      {/* Why Wan */}
      <section className="rounded-xl border border-[var(--border)] bg-[var(--bg-soft)] p-6 sm:p-8">
        <h2 className="text-xl sm:text-2xl font-semibold">
          Why not Stable Video Diffusion?
        </h2>
        <p className="mt-3 text-[var(--muted)] max-w-3xl">
          SVD is great at animating a still image, but it treats the prompt as weak
          metadata. Screenshot Fail is built on <span className="text-white">Wan</span>,
          a model family designed for text-driven scene generation, so your prompt
          actually steers the result.
        </p>
      </section>
    </div>
  );
}
