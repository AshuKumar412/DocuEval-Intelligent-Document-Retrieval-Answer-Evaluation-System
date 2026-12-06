# DocuEval Security Audit

## 1. File Upload Security
- **Extension & MIME Validation**: Only `.pdf`, `.docx`, and `.txt` are permitted (`ALLOWED_EXTENSIONS`).
- **Magic-Byte Signature Verification**:
  - PDF uploads must start with `%PDF-`.
  - DOCX uploads must start with `PK` (OOXML zip header).
  - TXT uploads reject binary null bytes (`\x00`) in the first 4 KB.
- **File Size Limits**: Enforced via `MAX_UPLOAD_SIZE_MB` (default 50 MB).
- **Path Traversal Protection**: `sanitize_filename()` strips directory components via `Path(filename).name` and sanitizes non-alphanumeric characters; files are stored under UUID-prefixed names in `UPLOAD_DIR`.
- **Duplicate Detection**: SHA-256 hashing prevents duplicate ingestion (HTTP 409).

## 2. API & Transport Security
- **CORS**: Restricted to configured `CORS_ORIGINS` (not wildcard `*` in production).
- **Security Headers (`SecurityHeadersMiddleware`)**:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `X-XSS-Protection: 1; mode=block`
  - `Cache-Control: no-store` on `/api/*` responses.
- **Rate Limiting (`RateLimitMiddleware`)**: Sliding-window per-IP rate limiting (`RATE_LIMIT_PER_MINUTE`, default 120; health probes exempted).
- **Safe Error Responses**: Global exception handler logs stack traces server-side while returning sanitized error types to clients.

## 3. Data Privacy & Secrets
- **Private Local Processing**: Document text is never logged in `SystemEvent` or application logs, and never sent to external AI APIs.
- **Safe Deletion**: Deleting a document removes its SQLite `Document` + `DocumentChunk` records, ChromaDB vectors across both collections, and the uploaded file on disk.
## 4. Authentication & User Data Isolation
- **Email/Password Only**: Implemented via `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, and `POST /api/v1/auth/logout` (no Google OAuth).
- **Password Hashing**: `bcrypt` (12 salt rounds) with strong password enforcement (>=8 chars, upper, lower, digit, symbol). Passwords are never stored or returned in plaintext.
- **Session Strategy**: Signed HS256 JWT stored in an `HttpOnly` cookie (`docueval_access_token`) with `withCredentials: true` and an in-memory Bearer fallback (never `localStorage`, avoiding XSS token persistence). Limitation: if cross-site cookies are blocked in strict browsers, the in-memory Bearer token clears on full page reload.
- **User Ownership Isolation**: `documents`, `chat_sessions`, `evaluation_datasets`, `evaluation_runs`, and `benchmark_runs` are scoped by `user_id`. Retrieval and ChromaDB queries filter strictly by the authenticated user's `document_id`s.
