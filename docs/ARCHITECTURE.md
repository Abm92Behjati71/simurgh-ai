# SIMURGH AI architecture

## Design goals

SIMURGH is organized around a small stable core and replaceable capabilities. The first prototype deliberately uses a mock model provider: this validates the API boundary without incurring inference costs or disclosing prompts to a third party.

## Logical components

1. **Web client / PWA** — accessible chat interface; later adds file upload, voice, and specialist workspaces.
2. **API and identity** — versioned API, authentication, sessions, user settings, and consent.
3. **Model gateway** — provider adapters, model selection, timeouts, retries, quotas, and cost accounting.
4. **Conversation and memory** — user-controlled retention, export, deletion, and scoped retrieval.
5. **Tool/plugin runtime** — signed/versioned manifests, capability permissions, sandboxing, resource limits, and audit logs.
6. **Specialist modules** — research, coding, engineering, PCB design, and multimodal generation.
7. **Operations** — monitoring, abuse prevention, billing, backups, and incident response.

## Request lifecycle

The client sends a versioned request to the API. The gateway checks identity, consent, quota, and requested capability, then selects an explicitly configured provider or tool. Results are normalized and returned with provenance where applicable. Sensitive operations require user confirmation.

## Governed self-improvement

Automated evaluators may identify regressions and open a proposed patch. A change to core code must pass unit/integration tests, dependency and security checks, and human maintainer review before merge and release. Production systems must never let a model directly rewrite and deploy its own core.

## Roadmap

- M0: repository, API contract, local mock provider, minimal PWA shell.
- M1: automated tests/CI, configuration and deployment documentation.
- M2: secure accounts, database, conversation persistence, privacy controls.
- M3: one real provider adapter behind explicit opt-in and usage limits.
- M4: document/image ingestion and citation-aware research.
- M5: voice, specialist tools, plugin SDK and sandbox.
- M6: billing, marketplace, governance and production hardening.

Each milestone needs acceptance tests and operational documentation before being marked complete.
