# Phase 12 Deployment Plan — DocuEval

## 1. Repository Audit Summary
- **Backend**: FastAPI + Uvicorn + SQLite (WAL) + ChromaDB + SentenceTransformers + CrossEncoder + BM25 + Ollama client.
- **Local Filesystem Dependencies**: `data/uploads/`, `data/processed/`, `data/chroma_db/`, `data/reports/`, `data/evaluation/`, `data/docueval.db` — all configurable via `.env`.
- **Model Dependencies**: `sentence-transformers/all-MiniLM-L6-v2` (~90 MB), `cross-encoder/ms-marco-MiniLM-L-6-v2` (~90 MB), and Ollama `llama3.2:3b` (~2.0 GB).
- **Frontend Audit**: `frontend/vercel.json` is configured for SPA rewrites. `frontend/src/services/api.js` previously fell back to `http://localhost:8000/api/v1`; updated so production builds use `VITE_API_BASE_URL` or `/api/v1` (no `localhost` in production bundle).

## 2. Target Cloud Architecture
- **Frontend**: **Vercel** (HTTPS, CDN, `VITE_API_BASE_URL=https://api.your-domain.com/api/v1`).
- **Backend + AI + Storage**: **AWS EC2** (Ubuntu 24.04 LTS) with **Nginx** reverse proxy (TLS via Let's Encrypt Certbot) + **Docker Compose**:
  - `backend`: FastAPI + Uvicorn (non-root container user, persistent EBS volume mounted at `/var/lib/docueval/data`).
  - `ollama`: Private container on internal Docker bridge network (`http://ollama:11434`), **port 11434 NOT published to public internet**.
  - `nginx`: Terminates HTTPS (443), forwards `/api/` and `/docs` to `backend:8000`.

## 3. Resource & Storage Requirements
- **Minimum CPU-only Instance (for `llama3.2:3b` + embeddings)**: `t3.xlarge` (4 vCPU, 16 GB RAM) — smaller instances (e.g., 2–4 GB RAM) will OOM or suffer unacceptable LLM latency.
- **Recommended GPU Instance (fast LLM inference)**: `g4dn.xlarge` (4 vCPU, 16 GB RAM, NVIDIA T4 16 GB VRAM).
- **EBS Persistent Storage**: 40 GB `gp3` volume (OS + Docker images + Ollama `llama3.2:3b` + HuggingFace cache + SQLite/ChromaDB/uploads).

## 4. Cloud Platform & Monthly Cost Analysis (INR, Approx. 1 USD ≈ ₹85)

| Platform / Option | Configuration | Free Tier Eligibility | Estimated Paid Monthly Cost (INR) |
|---|---|---|---|
| **Vercel** (Frontend) | React/Vite SPA + Global CDN + HTTPS | Yes (Hobby tier, ₹0 for personal/non-commercial) | ₹0 (Hobby) / ₹1,700/mo (Pro) |
| **AWS EC2 (CPU)** | `t3.xlarge` (4 vCPU, 16 GB RAM) + 40 GB `gp3` EBS | `t2.micro` (1 GB RAM) is Free Tier eligible for 12 mo, **insufficient for `llama3.2:3b`** | ~₹10,550/mo (24/7) or ~₹2,800/mo (stopped when idle) |
| **AWS EC2 (GPU)** | `g4dn.xlarge` (4 vCPU, 16 GB RAM, NVIDIA T4 16 GB) + 40 GB `gp3` | Not Free Tier eligible | ~₹32,570/mo (24/7) or ~₹3,700/mo (~75 hrs/mo demo) |
| **Persistent Linux VPS** (e.g. DigitalOcean / Hetzner) | 4 vCPU, 16 GB RAM, 80–160 GB NVMe | None (no permanent free tier) | ~₹2,000 – ₹6,800/mo |
| **Render / PaaS** | Standard/Pro Web Service + Persistent Disk (40 GB) | Free web service spins down & **has NO persistent disk** | ~₹2,900 – ₹7,500/mo (insufficient RAM for local `llama3.2:3b` on entry tiers) |

> **Recommendation**: Host Frontend on **Vercel (₹0 Hobby)** and Backend + Private Ollama + Persistent SQLite/ChromaDB on **AWS EC2 (`t3.xlarge` or `g4dn.xlarge` started on-demand for demos)** or a **16 GB RAM Persistent Linux VPS**. No paid cloud resources are provisioned without explicit approval.

## 5. Security Group Rules (AWS EC2)
- **Inbound**:
  - `443/TCP` (HTTPS): `0.0.0.0/0` (Nginx reverse proxy)
  - `80/TCP` (HTTP): `0.0.0.0/0` (redirects to HTTPS / ACME challenge)
  - `22/TCP` (SSH): **Your static IP `/32` only**
  - `8000/TCP`, `11434/TCP`: **CLOSED** to public (internal Docker network only)
- **Outbound**: Standard `0.0.0.0/0` for OS/Docker/model pulls.

## 6. Deployment Order
1. Provision EC2 instance + 40 GB `gp3` EBS volume and configure Security Group.
2. Point `api.your-domain.com` A-record to EC2 Elastic IP.
3. Clone repo on EC2, create `.env` from `.env.production.example`, run `docker compose up -d --build`.
4. Pull Ollama model inside private container: `docker compose exec ollama ollama pull llama3.2:3b`.
5. Configure Nginx + Certbot TLS (`scripts/deploy-ec2.sh`).
6. Deploy `frontend/` to Vercel with `VITE_API_BASE_URL=https://api.your-domain.com/api/v1` and set `CORS_ORIGINS` on backend to the Vercel URL.
7. Run live production verification against public HTTPS endpoints.
