# SIMURGH AI

**سیمرغ — an extensible, multilingual AI platform.**

SIMURGH AI is an open-source-first foundation for a unified AI workspace: conversational AI, research, multimodal files and images, voice, specialist tools, and a governed plugin ecosystem.

> **Current status:** early-stage developer prototype. The repository includes a FastAPI service, mock and OpenAI-compatible text providers, a responsive PWA shell, account registration/login, opaque server-side sessions, and persistent user-owned conversations, explicit opt-in personal memories, bounded document extraction, and vision-capable image requests. It is not production-ready. Email verification, password reset, rate limiting, advanced multimodal understanding, server-side realtime voice, video, specialist tools, plugin isolation, billing, and production operations remain unfinished.

## Product principles

- **Provider-neutral:** use an OpenAI-compatible adapter or add a dedicated provider behind the gateway.
- **Extensible:** add specialist capabilities through versioned plugins and documented APIs.
- **Safe by design:** least-privilege tools, explicit user consent for consequential actions, and isolated plugin execution.
- **Human-governed evolution:** automated evaluation may propose changes; core changes require tests, security review, and maintainer approval.
- **Transparent limits:** communicate usage, latency, and infrastructure constraints honestly.
- **Privacy:** never commit credentials, user conversations, or personal data. Conversation endpoints enforce account ownership.

## Planned capabilities

1. Multilingual chat, web research, and citations.
2. Image and document understanding.
3. Realtime two-way voice.
4. Specialist workspaces for coding, science, engineering, commerce, and electronics/PCB design.
5. Image and video generation through configurable providers.
6. User-controlled memory and account settings.
7. Plugin directory, API, permissions, and marketplace.
8. Usage metering, subscriptions, and cost controls.

## Repository layout

- backend/: FastAPI service, provider abstraction, SQLAlchemy data models, authentication, and API tests.
- frontend/: responsive web client and installable PWA shell.
- plugins/: example plugin manifest and contract.
- docs/: architecture and development guidance.
- .github/workflows/: automated test workflow.

## Run locally

Requirements: Python 3.11+.

~~~bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
~~~

Open http://127.0.0.1:8000/. API liveness: /health; dependency readiness: /ready; interactive docs: /docs.

Run alembic upgrade head from the backend directory before first startup; versioned Alembic migrations manage the schema. The local SQLite database is backend/simurgh.db and is ignored by Git. Set SIMURGH_DATABASE_URL to a PostgreSQL URL when deploying with PostgreSQL. Set SIMURGH_COOKIE_SECURE=true behind HTTPS; it defaults to false for local HTTP development.

## Accounts and conversation privacy

Create an account in the web interface or call POST /api/v1/auth/register with an email and a password of at least 10 characters. Login uses POST /api/v1/auth/login; the API sets an HttpOnly, SameSite=Lax session cookie. Session tokens are random opaque values; only SHA-256 token hashes are stored. Passwords are hashed with Argon2id through argon2-cffi.

Available endpoints:

- POST /api/v1/auth/register, POST /api/v1/auth/login, POST /api/v1/auth/logout
- GET /api/v1/auth/me
- GET /api/v1/conversations, POST /api/v1/conversations
- GET /api/v1/conversations/{id}, DELETE /api/v1/conversations/{id}
- POST /api/v1/chat (JSON response; authenticated; accepts optional conversation_id and up to five owned document_ids)
- POST /api/v1/chat/stream (authenticated server-sent events; streams text deltas and persists only completed responses)
- POST /api/v1/chat/images (vision-capable provider required; accepts up to four JPEG/PNG/WebP images plus optional document_ids)
- POST /api/v1/documents (multipart upload; 8 MB maximum); GET /api/v1/documents; GET/DELETE /api/v1/documents/{id}
- GET /api/v1/account/export; DELETE /api/v1/account (requires password confirmation)
- GET /api/v1/settings; PATCH /api/v1/settings/memory; GET/POST /api/v1/memories; DELETE /api/v1/memories/{id}
- GET /api/v1/plugins (validated public plugin manifests; metadata discovery only)

Conversation reads, writes, and deletion are scoped to the authenticated owner. Deleting a conversation deletes its messages. Logout revokes the server-side session. Document uploads are parsed into extracted text and the original binary is discarded. Image chat accepts up to four JPEG/PNG/WebP images, 5 MB each and 10 MB combined, with a 20-megapixel per-image safety ceiling; original image binaries are not retained. Supported formats are PDF (up to 100 pages), DOCX, XLSX (up to 1,000 rows per sheet), TXT, MD, and CSV. Uploads are limited to 8 MB and extracted text to 120,000 characters per document. Selected documents can be attached to a chat request; their contents are treated as untrusted reference material. The prototype now supports JSON data export and password-confirmed account deletion. It still lacks email verification, password reset, and configurable retention.

## Connect a real model

The default provider is mock, a local echo implementation that makes no external model calls. A real provider can be enabled using an API that implements the OpenAI Chat Completions format:

1. Copy backend/.env.example to backend/.env.
2. Set SIMURGH_PROVIDER=openai-compatible.
3. Set SIMURGH_API_KEY to a valid provider key.
4. Set SIMURGH_MODEL to a model identifier supported by that provider.
5. Set SIMURGH_BASE_URL to the provider's API root, ending before /chat/completions.
6. Restart the backend.

Example API root: https://api.openai.com/v1. Compatible third-party endpoints may use a different URL and model identifier. Check the provider's data handling, retention, and pricing before sending real conversations. Never commit backend/.env or expose API keys in frontend code.

The adapter sends requests to POST {SIMURGH_BASE_URL}/chat/completions. It supports text and image input through the OpenAI-compatible chat-completions format when the selected model supports vision. Text chat is streamed through the /api/v1/chat/stream SSE endpoint; image chat currently uses a non-streaming response. Tool calls, retries, and provider-specific authentication are not implemented. Failed upstream requests return a sanitized HTTP 502 response; there is no silent fallback to another provider.

## Docker

A PostgreSQL-backed local stack is provided:

~~~bash
cp .env.compose.example .env
# Edit .env and set a long random POSTGRES_PASSWORD.
docker compose up --build
~~~

Open http://localhost:8000/. The API container waits for PostgreSQL, applies Alembic migrations, and then starts FastAPI. PostgreSQL data is kept in the named Docker volume simurgh-postgres. The API port is bound to localhost only. Stop the stack with docker compose down; use docker compose down -v only when you intentionally want to erase database data.

### Public HTTPS deployment

The optional Caddy profile provides automatic HTTPS. Before enabling it:

1. Point the domain's DNS A/AAAA records to the server.
2. Allow inbound TCP ports 80 and 443 (and UDP 443 if HTTP/3 is desired).
3. In the root .env file, set a strong POSTGRES_PASSWORD, SIMURGH_DOMAIN, ACME_EMAIL, and SIMURGH_COOKIE_SECURE=true.
4. Start the production profile:

~~~bash
docker compose --profile production up --build -d
~~~

Caddy terminates HTTPS and proxies to the API over the private Compose network. Keep the Caddy data volumes persistent so certificate state survives restarts. Configure real model credentials only through the server's environment file; the default provider remains mock until explicitly changed. This deployment template still needs host firewalling, monitoring, tested backups, abuse controls, and an independent security review before accepting public users.

A single-container SQLite option remains available:

~~~bash
docker build -f backend/Dockerfile -t simurgh-ai .
docker run --rm -p 8000:8000 -v simurgh-data:/data \
  -e SIMURGH_DATABASE_URL=sqlite:////data/simurgh.db simurgh-ai
~~~

The container applies Alembic migrations before starting. The SQLite example stores its database in the named volume simurgh-data.

## Security and production readiness

Keep secrets private; never commit .env, API keys, or user data. Provider integration must be explicit and must not silently transmit prompts to third parties.

Before public production deployment, add email verification, password reset, distributed login/register rate limiting, audit logging, tested database backup/restore procedures, observability, abuse prevention, isolated plugin execution, provider cost controls, and an independent security review. The API already rejects cookie-authenticated mutations carrying a cross-origin Origin header; deployments with cross-site workflows may require a synchronizer-token CSRF mechanism. Configure HTTPS and SIMURGH_COOKIE_SECURE=true. Do not treat the current prototype as a hardened public identity service.

## Development and contribution

See docs/ARCHITECTURE.md, docs/PLUGIN_SDK.md, SECURITY.md, and CONTRIBUTING.md. CI runs backend tests on pushes and pull requests to main.

A feature is complete only after implementation, tests, and documented operational requirements.

## License

Apache-2.0. See LICENSE.
