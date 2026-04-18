# Screenshot Fail — AI Video Generator

> _Upload an image, write a prompt, get a short AI-generated video scene._

A prompt-faithful, image-anchored short-video generator. The uploaded image anchors the subject / composition / reference look; the text prompt meaningfully controls the scene, action, style, environment, and camera feel.

Repo: https://github.com/MasindeOdera/screenshot-fail

---

## What this MVP is

This MVP is designed for **image + prompt guided video generation**, not simple image animation.

- **Wan** (Alibaba's Wan family, via Hugging Face Diffusers) is the primary model family because it supports stronger text conditioning than Stable Video Diffusion.
- Exact generated results are **probabilistic** and are **not guaranteed to perfectly follow every prompt detail**.
- Practical inference requires a **strong NVIDIA GPU** (Wan2.2 TI2V-5B comfortably runs on 24GB+ VRAM; smaller Wan variants can run on less).
- **Licensing and acceptable-use review** must be completed before any commercial deployment. Check the Wan model card on Hugging Face for current license terms.
- Future model adapters can be added through the `BaseVideoGenerator` generator interface (see `apps/worker/app/generator_base.py`).

---

## Why not Stable Video Diffusion as the main model?

- **Stable Video Diffusion** is better suited for **image animation** — it mostly extends an input image into a short motion clip and treats prompt text as weak metadata.
- **This product needs stronger prompt-guided scene control** — users write prompts that describe *action*, *environment*, *camera feel*, and *style*, and expect those prompts to matter.
- Therefore the main architecture is based on **Wan** (which has a text-to-video / text+image-to-video design) rather than SVD.
- SVD remains available as a clearly-marked **fallback / simple mode** adapter in the future.

---

## Architecture

```
                ┌────────────┐     POST /uploads, /generate      ┌────────────┐
   browser ──▶  │  Next.js   │  ───────────────────────────▶     │  FastAPI   │
                │  (apps/web)│  ◀───── GET /jobs/{id} poll ───── │ (apps/api) │
                └────────────┘                                   └─────┬──────┘
                                                                       │
                                                              enqueue  │
                                                                       ▼
                                                                 ┌──────────┐
                                                                 │  Redis   │
                                                                 │  queue   │
                                                                 └─────┬────┘
                                                                       │ consume
                                                                       ▼
                                                                 ┌──────────────┐
                                                                 │ GPU Worker   │
                                                                 │ (apps/worker)│
                                                                 │ Wan via HF   │
                                                                 │ Diffusers    │
                                                                 └──────┬───────┘
                                                                        │ write
                                                                        ▼
                                                             ./data/outputs/*.mp4
                                                             ./data/outputs/*.jpg
```

- **web** – Next.js 15, TypeScript, App Router, Tailwind.
- **api** – FastAPI + SQLModel + SQLite + Redis client.
- **worker** – Python GPU worker that lazily loads a Wan pipeline and generates MP4s.
- **storage** – local disk under `./data/uploads` and `./data/outputs`.
- **db** – SQLite file at `./data/app.db`.

---

## Monorepo layout

```
ai-video-generator/
├── apps/
│   ├── web/            # Next.js 15 frontend
│   ├── api/            # FastAPI service
│   └── worker/         # GPU worker (Wan / Diffusers)
├── infra/
│   └── docker-compose.yml
├── data/
│   ├── uploads/        # user-uploaded source images
│   └── outputs/        # generated .mp4 + .jpg thumbnails
└── README.md
```

---

## Quick start (local, with Docker Compose + NVIDIA GPU)

> 📘 **See [DEPLOY.md](./DEPLOY.md)** for the full runbook: CPU-only / no-GPU mode, GPU mode, Vercel hosting of `apps/web`, options for hosting the API + worker, and the production checklist.

Requirements:
- Docker + Docker Compose
- NVIDIA GPU + NVIDIA Container Toolkit (`nvidia-docker2`)
- At least ~40GB free disk for model cache
- (Optional) a Hugging Face access token with Wan model access

```bash
# 1. Clone
git clone https://github.com/MasindeOdera/screenshot-fail.git
cd screenshot-fail

# 2. (Optional) provide a Hugging Face token if the model requires it
export HF_TOKEN=hf_xxx

# 3. Boot everything
docker compose -f infra/docker-compose.yml up --build
```

Then open http://localhost:3000.

The first job will be slow — the worker has to download the Wan weights into the mounted `~/.cache/huggingface` volume. Subsequent runs reuse the cache.

---

## Running pieces individually (dev mode)

```bash
# API
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Worker (needs CUDA + ffmpeg on host)
cd apps/worker
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.worker

# Web
cd apps/web
npm install
npm run dev
```

---

## Environment variables

| Variable               | Where       | Default                                         | Notes |
|------------------------|-------------|-------------------------------------------------|-------|
| `API_PORT`             | api         | `8000`                                          |       |
| `DATABASE_URL`         | api, worker | `sqlite:////data/app.db`                        | shared SQLite file |
| `REDIS_URL`            | api, worker | `redis://redis:6379/0`                          |       |
| `DATA_DIR`             | api, worker | `/data`                                         | root of uploads+outputs |
| `PUBLIC_MEDIA_BASE`    | api         | `http://localhost:8000`                         | used to build public URLs |
| `NEXT_PUBLIC_API_BASE` | web         | `http://localhost:8000`                         | browser → api |
| `WAN_MODEL_ID`         | worker      | `Wan-AI/Wan2.2-TI2V-5B-Diffusers`               | swap without code changes |
| `WAN_FALLBACK_MODEL_ID`| worker      | `Wan-AI/Wan2.1-I2V-14B-480P-Diffusers`          | used if primary fails to load |
| `WAN_DTYPE`            | worker      | `bfloat16`                                      | `float16` / `bfloat16` / `float32` |
| `HF_TOKEN`             | worker      | —                                               | optional, for gated models |

---

## Extending the model layer

Add a new adapter at `apps/worker/app/generator_<name>.py` that implements `BaseVideoGenerator.generate(...)`, then register it in `worker.py`. The rest of the pipeline (queue, DB, thumbnailing, storage) doesn't need to change.

Ideas:
- `generator_wan_i2v.py` – other Wan I2V variants (higher resolution, longer clips)
- Any future text+image-to-video generator

Shipped adapters:

| Adapter  | File                   | How to select          | Notes |
|----------|------------------------|------------------------|-------|
| Wan      | `generator_wan.py`     | default                | Primary. Prompt + image conditioning. Requires NVIDIA GPU. |
| Stub     | `generator_stub.py`    | `USE_STUB_GENERATOR=1` | FALLBACK. CPU-only ffmpeg Ken-Burns clip. For UI/dev/CI without a GPU. |
| SVD      | `generator_svd.py`     | `USE_SVD_GENERATOR=1`  | FALLBACK. Stable Video Diffusion image-animation. **Prompt is not meaningfully used by SVD** — exactly why it is not the primary adapter. |

---

## Honest caveats

- The adapter does not claim exact prompt obedience. Wan treats prompt as a meaningful control input, but diffusion models drift.
- On a first cold run, model download dominates latency. Budget 15–40 minutes for the first job on a decent connection.
- This MVP uses local disk + SQLite + Redis. It is a great dev/demo baseline; it is not a multi-tenant production deployment.
