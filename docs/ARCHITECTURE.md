# SIMURGH AI architecture

## Design goals

SIMURGH is organized around a small stable core and replaceable capabilities. The model gateway supports a local mock provider and an explicitly configured OpenAI-compatible chat API. No provider is selected implicitly and no silent fallback sends prompts elsewhere.

## Logical components

1. **Web client / PWA** — responsive chat interface, document/image upload, browser speech input/output, and progressive text rendering for streamed replies.
2. **API and identity** — versioned API, Argon2id password hashing, opaque HttpOnly sessions, user settings, and consent.
3. **Persistence** — SQLAlchemy models for users, sessions, conversations, and messages; SQLite for the prototype and PostgreSQL as the deployment target.
4. **Model gateway** — provider adapters, model selection, timeouts, retries, quotas, and cost accounting.
5. **Conversation and memory** — user-controlled retention, export, deletion, and scoped retrieval. Persistent conversation history, explicit user-authored memory, account export, and deletion exist; automatic memory inference is not implemented.
6. **Document ingestion** — bounded PDF, DOCX, XLSX, TXT, MD, and CSV extraction; extracted text is stored per user and may be explicitly attached to a chat request.
7. **Tool/plugin runtime** — versioned manifests and a validated read-only discovery endpoint exist; signed packages, sandboxing, resource limits, and audit logs remain future work.
8. **Specialist modules** — research, coding, engineering, PCB design, and multimodal generation.
9. **Operations** — liveness and dependency-readiness probes, monitoring, abuse prevention, billing, backups, and incident response.

## Identity and session lifecycle

Registration normalizes email addresses and hashes passwords with Argon2id. Login creates a high-entropy opaque session token; only its SHA-256 hash is persisted. The raw token is delivered as an HttpOnly, SameSite=Lax cookie. Logout revokes the matching server-side session. Session expiry is checked on authenticated requests. Mutating API requests with an Origin header are checked against the request Host; Secure cookies must be enabled behind HTTPS.

The current implementation uses SQLAlchemy with Alembic-managed schema migrations; the initial revision creates the account, session, conversation, message, and document tables. Apply migrations with alembic upgrade head before starting the API. Production deployment still requires database backup/restore procedures, email verification, password recovery, rate limiting, and a security review.

## Conversation ownership

Every conversation belongs to one user. List, read, chat, and delete operations scope the conversation lookup by both conversation ID and authenticated user ID. Messages are persisted only after a provider returns a successful response. Deleting a conversation deletes its associated messages through the ORM relationship. Users can export account data as JSON and delete their account after password confirmation. Personal memory is explicitly saved, individually deletable, off by default, and only injected into prompts when the account-level opt-in is enabled. Uploaded files are limited to 8 MB, parsed into text, and original binary uploads are discarded. Document access and chat attachment are scoped to the owning account.

## Request lifecycle

The client sends a versioned request to the API. The gateway checks identity, consent, quota, and requested capability, then selects an explicitly configured provider or tool. Results are normalized and returned with provenance where applicable. Sensitive operations require user confirmation.

## Current provider adapter

The openai-compatible adapter calls POST {SIMURGH_BASE_URL}/chat/completions with bearer authentication. It supports text messages, streamed text deltas using server-sent events, and image_url data URLs for JPEG, PNG, and WebP when the configured model supports vision. Uploads are validated and bounded before provider transmission; image binaries are not persisted. The model, API root, and credential are supplied through backend environment settings. The adapter validates response shapes, applies a request timeout, and sanitizes upstream errors. Image chat remains non-streaming; tool calls, retries, and per-user provider credentials are not implemented.

## Voice interface

The web client offers browser speech recognition for dictation and optional browser speech synthesis for replies. Recognition availability and Persian voice quality depend on browser support and installed system voices; browser recognition may use an external browser speech service. Server-side realtime audio streaming is not yet implemented.

## Governed self-improvement

Automated evaluators may identify regressions and open a proposed patch. A change to core code must pass unit/integration tests, dependency and security checks, and human maintainer review before merge and release. Production systems must never let a model directly rewrite and deploy its own core.

## Roadmap

- M0: repository, API contract, local mock provider, minimal PWA shell.
- M1: automated tests/CI, configuration and deployment documentation.
- M2: configurable OpenAI-compatible text provider adapter and adapter tests.
- M3: account registration/login, hashed server-side sessions, persistent conversations, ownership checks, and initial privacy controls (prototype complete; production hardening remains).
- M4: bounded document ingestion (PDF/DOCX/XLSX/TXT/MD/CSV), user-owned document storage, explicit document context in chat, image input, and streaming text responses (prototype complete); advanced image/document retrieval and citation-aware research remain open.
- M5: server-side realtime voice, specialist tools, plugin execution SDK, package signing, and sandbox (browser voice prototype and manifest discovery exist; server audio streaming and plugin execution remain disabled).
- M6: billing, marketplace, governance and production hardening.

Each milestone needs acceptance tests and operational documentation before being marked complete.
