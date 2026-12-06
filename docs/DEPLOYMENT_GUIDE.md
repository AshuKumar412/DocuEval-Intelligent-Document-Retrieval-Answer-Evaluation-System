# DocuEval Cloud Deployment Guide

## Target Production Architecture
- **Frontend**: Static React/Vite bundle deployed on **Vercel** (`frontend/vercel.json` handles SPA routing).
- **Backend**: FastAPI + Uvicorn/Gunicorn running on a **persistent VM or container service with attached persistent block storage** (e.g., AWS EC2, Railway/Render with persistent disk, or Azure VM).
- **Storage**: SQLite (`docueval.db`) and ChromaDB (`chroma_db/`) MUST reside on persistent local/block storage—never ephemeral container filesystems or shared network filesystems (NFS/SMB) where SQLite WAL locking can corrupt.
- **Local/Private Ollama**: Hosted on the same private VM or inside a private VPC/tailnet; never expose port `11434` to the public internet.

## 1. Frontend Deployment (Vercel)
1. Set Root Directory to `frontend`.
2. Build Command: `npm run build`
3. Output Directory: `dist`
4. Environment Variable:
   - `VITE_API_BASE_URL=https://api.your-domain.com/api/v1`

## 2. Backend Deployment (AWS EC2 + Docker Compose + Nginx)
1. Provision an Ubuntu 24.04 EC2 instance (`t3.xlarge` minimum for CPU `llama3.2:3b`, or `g4dn.xlarge` GPU) with a 40 GB `gp3` EBS volume.
2. Configure Security Group: allow `443/TCP`, `80/TCP`, and `22/TCP` (your IP `/32` only). Keep `8000` and `11434` closed.
3. Clone the repository and copy `.env.production.example` to `.env`, setting `CORS_ORIGINS=https://your-vercel-app.vercel.app`.
4. Issue TLS certificate with Certbot for `api.your-domain.com`, update `nginx/docueval.conf` with your domain, and run:
   ```bash
   chmod +x scripts/deploy-ec2.sh
   ./scripts/deploy-ec2.sh
   ```
5. Verify probes:
   - Liveness: `https://api.your-domain.com/api/v1/health/live`
   - Readiness: `https://api.your-domain.com/api/v1/health/ready`
   - Dependencies: `https://api.your-domain.com/api/v1/health/dependencies`
