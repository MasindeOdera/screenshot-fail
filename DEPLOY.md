# Screenshot Fail — Deploy & Operate

This document covers **how to run the app locally**, **how to deploy it**, and **what's still needed before it's operationally solid**. The MVP code lives in this repo; what you'll read here is the ops side.

---

## Architecture reminder

```
browser ──► Vercel-hosted web (apps/web, Next.js) ──► public HTTPS API
                                                            │
                                                            ▼
                                                ┌────────────────────────┐
                                                │  GPU host (1 machine)  │
                                                │  ─────────────────     │
                                                │  - redis               │
                                                │  - apps/api (FastAPI)  │
                                                │  - apps/worker (CUDA)  │
                                                │  - /data persistent    │
                                                └────────────────────────┘
```

Two things **cannot** live on Vercel:

1. `apps/api` — long-lived FastAPI service with shared `/data` disk and Redis connection.
2. `apps/worker` — needs NVIDIA GPU, ffmpeg, ~40 GB HF model cache, and execution time per job well beyond any serverless timeout.

So: **Vercel hosts only `apps/web`**. The API + worker live on a GPU host you control (EC2 g5/g6, RunPod, Lambda Labs, Paperspace, Vast.ai, or a workstation with ngrok / Cloudflare Tunnel).

---

## Run locally — no GPU (stub mode, ~30 seconds)

Zero-ceremony path that actually starts everything — redis, api, worker, web — and gives you a clickable UI. The stub generator uses `ffmpeg` to synthesize a short Ken-Burns clip so you can exercise the full upload → queue → poll → video flow on a laptop with no CUDA.

```bash
git clone https://github.com/MasindeOdera/screenshot-fail.git
cd screenshot-fail

# Compose up with the dev override (no GPU requirement, stub generator)
docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml up --build
```

Then open:

- Web app: <http://localhost:3000>
- API:     <http://localhost:8000/healthz>
- Outputs land in `./data/outputs/`

When you're done: `Ctrl-C`, then `docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml down`.

### Run locally without Docker (advanced)

Four terminals:

```bash
# 1. Redis
redis-server

# 2. API
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
DATABASE_URL=sqlite:///../../data/app.db \
REDIS_URL=redis://localhost:6379/0 \
DATA_DIR=../../data \
PUBLIC_MEDIA_BASE=http://localhost:8000 \
uvicorn app.main:app --reload --port 8000

# 3. Worker (stub mode — no GPU)
cd apps/worker
python -m venv .venv && source .venv/bin/activate
pip install sqlmodel pydantic pydantic-settings redis Pillow imageio imageio-ffmpeg
DATABASE_URL=sqlite:///../../data/app.db \
REDIS_URL=redis://localhost:6379/0 \
DATA_DIR=../../data \
USE_STUB_GENERATOR=1 \
python -m app.worker

# 4. Web
cd apps/web
cp .env.local.example .env.local   # then edit NEXT_PUBLIC_API_BASE if needed
npm install
npm run dev
```

---

## Run locally — with a real GPU (Wan mode)

Requirements:

- NVIDIA GPU (24 GB VRAM recommended for Wan2.2 TI2V-5B; 16 GB works with the 14B-480P fallback and cpu-offload)
- NVIDIA driver + [`nvidia-container-toolkit`](https://github.com/NVIDIA/nvidia-container-toolkit)
- ~40 GB free disk for the HF model cache
- Hugging Face token with access to the Wan model (check the model card — some Wan releases are gated)

```bash
# 1. Accept the model license on Hugging Face (open the model page in a browser)
#    https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers
#    https://huggingface.co/Wan-AI/Wan2.1-I2V-14B-480P-Diffusers

# 2. Export your token so the worker container can authenticate
export HF_TOKEN=hf_xxx

# 3. Optional: pick a different model via env
# export WAN_MODEL_ID=Wan-AI/Wan2.1-I2V-14B-480P-Diffusers

# 4. Boot
docker compose -f infra/docker-compose.yml up --build
```

The first job is slow (first-time model download into the mounted `~/.cache/huggingface`). Subsequent jobs reuse cached weights.

---

## Deploy `apps/web` to Vercel

You already have the project at <https://vercel.com/masindeoderas-projects>. Steps:

1. **Add new project** → **Import Git Repository** → pick `MasindeOdera/screenshot-fail`.
2. When Vercel asks for framework + root:
   - **Framework Preset**: `Next.js`
   - **Root Directory**: `apps/web`   ← critical for a monorepo
3. **Environment Variables** (Production + Preview):
   - `NEXT_PUBLIC_API_BASE` = `https://api.your-domain.tld` (the public URL of your FastAPI — see next section)
4. Click **Deploy**.

Once the API is live, any future pushes to `main` will redeploy `apps/web` automatically.

### Important: CORS + HTTPS

- The browser calls the API directly. Your Vercel URL is `https://…vercel.app`; browsers will **block HTTP API calls** from an HTTPS page (mixed content). Your API **must be HTTPS**.
- `apps/api/app/main.py` currently has `allow_origins=["*"]`. Before real users hit it, tighten that to your Vercel domain:

  ```python
  allow_origins=["https://screenshot-fail.vercel.app", "https://your-domain.tld"]
  ```

---

## Deploy `apps/api` + `apps/worker` (GPU host)

Pick one. Cheapest to most turn-key:

| Option | Cost floor | Notes |
|---|---|---|
| Own workstation + Cloudflare Tunnel / ngrok | hardware only | Great for development. Expose API over a public HTTPS URL without opening your router. |
| RunPod / Vast.ai (spot GPU VMs) | ~$0.20–0.50/hr | Rent a CUDA VM, SSH in, `docker compose up`. Cheapest practical option. |
| Lambda Labs / Paperspace | ~$0.60–1.50/hr | Dev-friendly UIs. |
| AWS EC2 g5.xlarge (A10G) | ~$1/hr on-demand | Familiar. Use spot or reserved to cut cost. |
| Modal / Beam / Replicate | pay-per-second | Serverless GPU. **Requires rewriting the worker** from "long-running Redis consumer" to "per-request function". Different architecture. |

Regardless of host, the operational flow is:

```bash
git clone https://github.com/MasindeOdera/screenshot-fail.git
cd screenshot-fail
export HF_TOKEN=hf_xxx
docker compose -f infra/docker-compose.yml up -d --build
```

Then put a TLS-terminating reverse proxy in front of the API (Caddy, Nginx, or Cloudflare Tunnel), and point `NEXT_PUBLIC_API_BASE` on Vercel at that URL.

### Example: expose the API over HTTPS with Caddy (one-liner)

```
api.your-domain.tld {
    reverse_proxy localhost:8000
}
```

Caddy will fetch a Let's Encrypt cert automatically.

### Example: zero-config public URL with Cloudflare Tunnel

```bash
# On the GPU host
cloudflared tunnel --url http://localhost:8000
# Gives you https://some-random.trycloudflare.com — use that as NEXT_PUBLIC_API_BASE
```

---

## What else is needed to be operational

Things the MVP deliberately skipped. Prioritized.

### Must-have before real users

1. **Auth on the API.** Right now anyone with the URL can submit jobs and burn your GPU time. Add at minimum a shared API key header, or real user auth (Clerk / Auth0 / NextAuth).
2. **Tighten CORS** to the actual web origin (see above).
3. **HTTPS everywhere.** Browsers block mixed content.
4. **Rate limiting** on `/uploads` and `/generate`. Use `slowapi` (FastAPI) or put the API behind Cloudflare.
5. **Persistent shared storage** for `./data/uploads` and `./data/outputs`. On a single GPU host a Docker volume is fine; once you scale workers you need S3 / R2 / GCS.
6. **Accept Wan's license** on HF and set `HF_TOKEN`. Do the commercial-use review before shipping paid features.

### Strongly recommended

7. **Postgres instead of SQLite** once api + worker are on separate machines. Change `DATABASE_URL` — SQLModel code doesn't change.
8. **Managed Redis** (Upstash, Redis Cloud) instead of self-hosted for reliability.
9. **Observability:** request logging, Sentry for errors, a health dashboard. `apps/worker/app/worker.py` already logs structured progress — pipe it to a log aggregator.
10. **Model cache as a named volume**, not a bind mount, so you don't accidentally lose the 40 GB download on a container rebuild.
11. **GPU cost guardrails.** GPUs are idle 90% of the time for low-traffic apps. Options:
    - Scale the worker to 0 when the Redis queue is empty; wake up on new jobs (RunPod serverless, Modal, custom autoscaler).
    - Show queue position / ETA in the UI so users don't spam retries.
12. **Queue backpressure.** Cap `LLEN video_generation_jobs`; reject new jobs with 429 when the queue is too long; show "X jobs ahead of you" in the UI.

### Nice-to-have

13. **Negative prompt UI** — already shipped.
14. **Advanced-knobs UI** — already shipped (guidance, steps, frames).
15. **Multi-model selection** at request time (`?adapter=wan|svd`) — the adapter registry is already in `worker.py`.
16. **Webhooks** — finish-job callback URL instead of polling (the UI already degrades gracefully either way).
17. **Preview thumbnails in a gallery** (you have `thumbnailUrl`; make a `/gallery` page).
18. **CI** — GitHub Actions for ruff + tsc + a smoke test against the stub generator.

---

## Quick sanity check

After `docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml up --build`:

```bash
# Health
curl -s http://localhost:8000/healthz
# -> {"ok":true}

# Upload
curl -s -X POST -F "file=@/path/to/any.png" http://localhost:8000/uploads
# -> {"imageId":"...","url":"http://localhost:8000/media/uploads/....png",...}

# Create job  (swap the imageId from the previous response)
curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"imageId":"...","prompt":"a quick demo","stylePreset":"cinematic","motionPreset":"slow_pan"}' \
  http://localhost:8000/generate

# Poll
curl -s http://localhost:8000/jobs/<jobId> | jq .status
```

If you can open the MP4 at the returned `outputVideoUrl`, you're operational end-to-end.
