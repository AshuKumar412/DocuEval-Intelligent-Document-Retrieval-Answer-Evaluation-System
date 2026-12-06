# DocuEval Cloud Architecture

```mermaid
flowchart TB
    User[Browser / HTTPS] --> Vercel[Vercel CDN - React SPA]
    Vercel -->|HTTPS API Calls| Nginx[EC2 Nginx Reverse Proxy :443]
    Nginx -->|Internal Docker Bridge| Backend[FastAPI Container :8000]
    Backend -->|Internal Docker Bridge| Ollama[Private Ollama Container :11434]
    Backend --> EBS1[(Persistent Volume: SQLite + Uploads + ChromaDB)]
    Backend --> EBS2[(Persistent Volume: SentenceTransformers Cache)]
    Ollama --> EBS3[(Persistent Volume: Ollama Models)]
```

## Security & Network Boundaries
- **Publicly Exposed**: Vercel HTTPS (`443`), EC2 Nginx HTTPS (`443`) + HTTP redirect (`80`), SSH (`22`, restricted to admin IP `/32`).
- **Private Internal Only (`docueval_internal` bridge)**: FastAPI (`8000`) and Ollama (`11434`) have no published host ports.
- **Persistent Data**: All runtime state (`docueval.db`, `chroma_db/`, `uploads/`, `reports/`) resides on Docker named volumes backed by AWS EBS `gp3`.
