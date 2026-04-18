import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Screenshot Fail — AI Video Generator",
  description:
    "Upload an image, write a prompt, get a short AI-generated video scene. Image anchors the subject, prompt drives the scene.",
};

// Root layout. Kept intentionally minimal — page-level layouts handle their own containers.
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[var(--bg)] text-[var(--text)] font-sans">
        <header className="border-b border-[var(--border)]">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 py-4 flex items-center justify-between">
            <a href="/" className="flex items-center gap-2">
              <span className="inline-block w-6 h-6 rounded-md bg-gradient-to-br from-indigo-400 to-indigo-700" />
              <span className="font-semibold tracking-tight">Screenshot Fail</span>
            </a>
            <nav className="flex items-center gap-4 text-sm">
              <a className="text-[var(--muted)] hover:text-white transition" href="/">
                Home
              </a>
              <a
                className="inline-flex items-center rounded-md bg-brand-600 hover:bg-brand-700 transition text-white px-3 py-1.5"
                href="/create"
              >
                Create
              </a>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 sm:px-6 py-10">{children}</main>
        <footer className="mt-20 border-t border-[var(--border)]">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 py-6 text-xs text-[var(--muted)]">
            Prompt + image guided short video generation. Wan-backed. Results are probabilistic.
          </div>
        </footer>
      </body>
    </html>
  );
}
