# DocuEval Production Environment Reference

## Environment Profiles
1. **Local Development (`.env` from `.env.example`)**:
   - `APP_ENV=development`
   - `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
   - `OLLAMA_BASE_URL=http://localhost:11434`
   - `VITE_API_BASE_URL=http://localhost:8000/api/v1`
2. **CI / Automated Testing**:
   - `USE_MOCK_EMBEDDINGS=true`
   - Temporary SQLite and ChromaDB directories per test.
3. **Production (`.env` from `.env.production.example`)**:
   - `APP_ENV=production`
   - `CORS_ORIGINS=https://your-vercel-app.vercel.app`
   - `OLLAMA_BASE_URL=http://ollama:11434` (Docker internal network)
   - `DATA_DIR=/var/lib/docueval/data` (Docker persistent volume)
   - `RATE_LIMIT_PER_MINUTE=60`
   - `VITE_API_BASE_URL=https://api.your-domain.com/api/v1` (configured in Vercel)
